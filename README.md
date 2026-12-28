# Fuel route planner — Django backend assessment

A fixed-route fuel purchasing optimizer for US trips, using the recruiter-provided
retail-price CSV. Django 6.1.4 (official stable release as of 2026-12-28),
OSRM (keyless assessment demo) or OpenRouteService (ORS), offline US Census place coordinates, and Leaflet.

## Local setup (Python 3.12+)
1. Create and activate a virtual environment:
   `python -m venv .venv` and `source .venv/bin/activate` (Windows PowerShell:
   `.venv\Scripts\Activate.ps1`).
2. `python -m pip install -r requirements.txt`
3. Put the original assessment CSV in `data/fuel-prices.csv`. It is included in
   the private ZIP; it is intentionally gitignored to avoid accidentally publishing
   recruiter-provided data. Reviewers can copy their original CSV to this path.
4. The private ZIP includes a prepared public Census city index. To rebuild it,
   `python -m planner.data` downloads the public 2025 US Census National Places
   Gazetteer and makes a local indexed city CSV. Alternatively download the
   official ZIP manually and run `python -m planner.data /path/to/2025_Gaz_place_national.zip`.
5. **For the city-to-city assessment demo no API key is required.** The default uses the public OSRM demo server with a single request per route, a process-local 1-request/second throttle and caching. The public demo is only for reasonable non-commercial demonstrations; no SLA. For address inputs or production use, configure your own ORS account or a suitable licensed routing service.
   Optional: register for the free Standard API key at
   https://openrouteservice.org/dev/#/signup (or via https://openrouteservice.org/).
   Set `export ORS_API_KEY="your-key"` (PowerShell:
   `$env:ORS_API_KEY="your-key"`). Do not commit the key.
6. `python manage.py check`, then `python manage.py runserver`.
7. Open http://127.0.0.1:8000/ for the map.

## API
POST /api/plan/ with Content-Type: application/json
```json
{"start":"Chicago, IL","finish":"Dallas, TX","initial_fuel_gallons":0}
```
`initial_fuel_gallons` is optional, defaults to zero. Start and finish can be
US city/state or address strings. City/state is preferred for the one-call path;
other strings require an ORS key for geocoding restricted to USA. The keyless mode requires city/state.

The JSON response contains route geometry (GeoJSON longitude,latitude), total
distance, fuel consumed, total estimated USD spent, ordered stops with prices,
gallons, station IDs/addresses, estimated coordinates, and assumptions.
The UI plots route and stops with Leaflet. Import the supplied Postman collection.

Example request:
```bash
curl -X POST http://127.0.0.1:8000/api/plan/ -H 'Content-Type: application/json' \
  -d '{"start":"Chicago, IL","finish":"Dallas, TX"}'
```

## Design
* Data import: city/state lookup loaded once per process, matching CSV rows to
  Census representative city locations, no requests per pump. In the supplied
  8,151 data rows, 7,063 matched and 1,088 were unmatched (86.7% coverage).
* Routing: OSRM route GeoJSON (default) or ORS Directions GeoJSON, one request when the two places exist in
  the offline index; at most two additional geocoding calls on cold misses.
  Small in-process LRU caches prevent repeat network requests.
* Candidate generation: index route segments in a geographic grid; candidate
  stations are snapped to their nearest route projection within eight miles.
  Along-route offset is normalized to provider-reported distance. Reported
  station location is its city centroid, **not** pump-level GPS.
* Optimization: 50-gallon tank, 10 mpg. At each station, buy just enough to reach
  the first strictly cheaper reachable station; if none, fill up or buy just
  enough for the destination. The destination is a zero-price sentinel.
  Existing fuel is used first. In the fixed-route, continuous-gallon model,
  buying more before a cheaper stop is never advantageous, and buying less
  while all reachable prices are higher cannot improve cost. Therefore the
  greedy choice minimizes fuel purchase cost for the modeled stations.
  Validate all successive station gaps against the 500-mile range before buying.
* Complexity: data load O(N), spatial grid build roughly O(S) for short route
  segments, lookup O(N × nearby segments), station sort O(K log K), greedy
  search O(K²) worst-case with a 500-mile look-ahead bound. Here N is number of
  mapped station rows, S route segments, K candidate stations.
* No database needed; immutable source CSV, offline lookup, small in-memory
  caches; layered routing/data/geometry/optimizer/service/view modules.

## Modeling assumptions and limitations
* CSV has no exact lat/lon. Census place positions are approximate; unmatched
  cities are excluded and reported. Route corridor and projected positions do
  **not** account for actual off-route driving, road access, station hours,
  truck restrictions or detour fuel. Output is an estimate, not real-world
  trucking/navigation advice. ORS uses driving-car routing, not truck-specific
  restrictions. More accurate station geocoding and detour distances should be
  added offline for production.
* Origin fuel price is an estimate from the nearest mapped station city within
  25 miles; buys at origin are labeled estimates, not a confirmed pump. If an
  origin price or feasible station coverage is missing, return 400 instead of
  inventing a stop. Default empty tank and initial purchase model avoids
  excluding first-tank cost; pre-existing fuel cost is excluded if supplied.
* Costs are computed in full precision then rounded; output line items may have
  small rounding differences. Prices as of supplied CSV, not real-time fuel prices.
* Distances across unconnected US regions may not be routable; provider failure
  returns 502. Local cache is per process; production should use shared caching,
  validated routing quotas and a proper deployment configuration.
* An actual live Django request was verified using OSRM and the supplied dataset: Chicago, IL → Dallas, TX, HTTP 200, 961.48 miles, 96.148 gallons, estimated $283.53, nine purchase events including the origin, 5.74 seconds cold request. Timing varies with provider latency; this is a single observation, not a benchmark. Before submitting, repeat the request in Postman and check the map.

## Tests
`python -m unittest discover -v` runs deterministic standard-library tests
without Django or network. `python manage.py check` and live Postman demo
require dependencies; the OSRM city demo does not require a key. In the drafting environment all eight deterministic tests passed, including a
mocked service integration;
Django 6.1.4 installed successfully, Django system check reported zero issues,
and mocked HTTP GET/POST/validation smoke checks passed. Live OSRM routing and Django integration passed; optional ORS routing remains unverified until a real key is configured.

References:
- https://www.djangoproject.com/download/
- https://giscience.github.io/openrouteservice/api-reference/endpoints/
- https://www.census.gov/geographies/reference-files/time-series/geo/gazetteer-files.html
- https://www.openstreetmap.org/copyright

- https://github.com/Project-OSRM/osrm-backend/wiki/Demo-server
- https://project-osrm.org/
