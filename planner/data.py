"""Offline Census place index and supplied price dataset."""
import csv, functools, io, re, unicodedata, urllib.request, zipfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
GAZ_URL = "https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2025_Gazetteer/2025_Gaz_place_national.zip"

def normalize(name):
    name = unicodedata.normalize("NFKD",name).encode("ascii","ignore").decode().lower()
    return re.sub(r"[^a-z0-9]", "", name)

def city_key(city, state):
    return normalize(city), state.strip().upper()

def install_gazetteer(source=None):
    raw = Path(source).read_bytes() if source else urllib.request.urlopen(GAZ_URL,timeout=60).read()
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        name = next(n for n in z.namelist() if n.lower().endswith(".txt"))
        content = z.read(name).decode("utf-8-sig")
    lines = content.splitlines()
    delimiter = "|" if "|" in lines[0] else "\t"
    out = DATA / "cities.csv"
    with out.open("w",newline="",encoding="utf-8") as fp:
        writer = csv.writer(fp); writer.writerow(["city","state","lon","lat"])
        for rawrow in csv.DictReader(lines,delimiter=delimiter):
            r = {k.strip():v.strip() for k,v in rawrow.items()}
            city = re.sub(r" (city|town|village|borough|CDP|municipality|urban county|metro government|city and borough)( \(.*\))?$","",r["NAME"],flags=re.I)
            writer.writerow([city,r["USPS"],r["INTPTLONG"],r["INTPTLAT"]])
    print("Created",out)

@functools.lru_cache(maxsize=1)
def cities():
    p = DATA / "cities.csv"
    if not p.exists():
        raise FileNotFoundError("Run python -m planner.data to install offline Census city coordinates.")
    with p.open(encoding="utf-8") as fp:
        return {city_key(r["city"],r["state"]):(float(r["lon"]),float(r["lat"])) for r in csv.DictReader(fp)}

@functools.lru_cache(maxsize=1)
def stations():
    lookup = cities()
    mapped = []
    missing = 0
    with (DATA/"fuel-prices.csv").open(encoding="utf-8-sig",newline="") as fp:
        for r in csv.DictReader(fp):
            point = lookup.get(city_key(r["City"],r["State"]))
            try:
                price = float(r["Retail Price"])
            except ValueError:
                continue
            if not point:
                missing += 1
                continue
            if not 0 < price < 100:
                continue
            mapped.append((point,price,{"station_id":r["OPIS Truckstop ID"],"name":r["Truckstop Name"],
                "address":r["Address"],"city":r["City"],"state":r["State"],
                "coordinates":list(point),"coordinate_precision":"city_centroid"}))
    return mapped, missing

if __name__ == "__main__":
    import sys
    install_gazetteer(sys.argv[1] if len(sys.argv)>1 else None)
