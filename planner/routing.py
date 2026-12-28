"""One directions API call, up to two optional US geocoding requests."""
import json, os, functools, urllib.request, urllib.parse, urllib.error, threading, time
from .data import cities, city_key
BASE="https://api.openrouteservice.org"
OSRM_BASE="https://router.project-osrm.org"
_rate_lock=threading.Lock()
_last_request=0.0

def provider():
    return "openrouteservice" if os.environ.get("ORS_API_KEY") else "osrm-demo"
class RoutingError(Exception): pass

def request(path, params=None, body=None):
    key=os.environ.get("ORS_API_KEY")
    if not key: raise RoutingError("Set ORS_API_KEY before using live routing.")
    url=BASE+path+("?" + urllib.parse.urlencode(params) if params else "")
    headers={"Authorization":key,"Accept":"application/json"}
    data=None
    if body is not None:
        headers["Content-Type"]="application/json"; data=json.dumps(body).encode()
    try:
        with urllib.request.urlopen(urllib.request.Request(url,data=data,headers=headers),timeout=25) as response:
            return json.load(response)
    except (OSError, ValueError) as e:
        raise RoutingError("Routing provider unavailable or rejected the request.") from e

@functools.lru_cache(maxsize=256)
def resolve(location):
    parts=[s.strip() for s in location.split(",")]
    if len(parts)==2:
        point=cities().get(city_key(*parts))
        if point: return point
    if not os.environ.get("ORS_API_KEY"):
        raise ValueError("Unknown city/state. Enter a US Census city, e.g. Chicago, IL, or configure ORS_API_KEY for address search.")
    result=request("/geocode/search",{"text":location,"boundary.country":"USA","size":1})
    features=result.get("features",[])
    if not features or features[0].get("properties",{}).get("country_a")!="USA":
        raise ValueError("No matching US location: "+location)
    return tuple(features[0]["geometry"]["coordinates"])

def osrm_directions(start, finish):
    global _last_request
    coordinates=f"{start[0]},{start[1]};{finish[0]},{finish[1]}"
    url=OSRM_BASE+"/route/v1/driving/"+coordinates+"?overview=full&geometries=geojson&steps=false"
    req=urllib.request.Request(url,headers={"User-Agent":"SpotterFuelAssessmentDemo/1.0","Accept":"application/json"})
    try:
        with _rate_lock:
            time.sleep(max(0,1.0-(time.monotonic()-_last_request)))
            _last_request=time.monotonic()
            with urllib.request.urlopen(req,timeout=25) as response:
                result=json.load(response)
        if result.get("code")!="Ok":
            raise RoutingError("No drivable route found.")
        route=result["routes"][0]
        return route["geometry"]["coordinates"],route["distance"]/1609.344
    except (OSError,ValueError,KeyError,IndexError,TypeError) as e:
        raise RoutingError("OSRM demo unavailable or could not find a route.") from e

@functools.lru_cache(maxsize=64)
def directions(start, finish):
    if not os.environ.get("ORS_API_KEY"):
        return osrm_directions(start,finish)
    result=request("/v2/directions/driving-car/geojson",body={"coordinates":[start,finish]})
    try:
        route=result["features"][0]
        return route["geometry"]["coordinates"],route["properties"]["summary"]["distance"]/1609.344
    except (KeyError,IndexError,TypeError) as e:
        raise RoutingError("Routing provider returned no usable route.") from e
