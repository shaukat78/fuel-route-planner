from .data import stations
from .geometry import RouteIndex,distance
from .optimizer import Stop,optimize
from .routing import resolve,directions,provider

def build_plan(start, finish, initial=0):
    a,b=resolve(start),resolve(finish)
    if a==b: raise ValueError("Start and finish must be different.")
    coords,miles=directions(a,b)
    if miles<=0: raise ValueError("Route must have positive distance.")
    all_stations,unmapped=stations()
    index=RouteIndex(coords,miles)
    candidates=[]
    nearest=None
    for point,price,info in all_stations:
        d=distance(a,point)
        if nearest is None or d<nearest[0] or (d==nearest[0] and price<nearest[1]):
            nearest=(d,price,info)
        projected=index.project(point)
        if projected:
            mile,offset=projected
            if 0.01<mile<miles:
                candidates.append(Stop(mile,price,info["name"],{**info,"estimated_offset_miles":round(offset,2)}))
    if nearest is None or nearest[0]>25:
        raise ValueError("No start-area price found within 25 miles; cannot estimate initial fuel purchase.")
    _,price,info=nearest
    start_info={"coordinates":list(a),"coordinate_precision":"origin","reference_station":info,"estimated_price":True}
    candidates.append(Stop(0,price,"Initial fuel at origin",start_info))
    stops,cost,remaining=optimize(candidates,miles,initial=initial)
    return {"start":start,"finish":finish,"routing_provider":provider(),"distance_miles":round(miles,2),"mpg":10,"tank_capacity_gallons":50,
        "maximum_range_miles":500,"initial_fuel_gallons":initial,"fuel_consumed_gallons":round(miles/10,3),
        "fuel_purchased_gallons":round(sum(s["gallons"] for s in stops),3),"total_fuel_cost_usd":cost,
        "remaining_fuel_gallons":remaining,"fuel_stops":stops,
        "route":{"type":"Feature","geometry":{"type":"LineString","coordinates":coords},"properties":{"attribution":"© OpenStreetMap contributors; routing: "+provider()}},
        "candidate_stations":len(candidates)-1,"unmapped_station_rows":unmapped,
        "assumptions":["Station locations are city centroids, not verified pump coordinates.",
            "Fixed route; detour mileage ignored. Verify actual truck access before travelling.",
            "Initial fuel purchase uses nearest mapped city price; pre-existing fuel cost is excluded.",
            "Prices are from supplied CSV, not live prices."]}
