"""Minimum fuel purchase cost for the fixed route-distance model."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Stop:
    mile: float
    price: float
    name: str
    details: dict

def optimize(stations, distance, mpg=10, capacity=50, initial=0):
    """Buy enough for a cheaper reachable station, or fill to reach the
    next station/destination. Destination acts as a zero-price sentinel.
    Equal-price stations are interchangeable; never buy unused fuel."""
    if not stations or not any(s.mile == 0 for s in stations):
        raise ValueError("A starting-price estimate is required.")
    if not 0 <= initial <= capacity:
        raise ValueError("Invalid initial fuel.")
    stations = sorted((s for s in stations if 0 <= s.mile < distance), key=lambda s: (s.mile, s.price))
    # Multiple stations projected to exactly the same point: retain cheapest.
    unique = {}
    for s in stations:
        unique.setdefault(s.mile, s)
    points = list(unique.values()) + [Stop(distance, 0, "Destination", {})]
    max_range = capacity * mpg
    if any(b.mile-a.mile > max_range+1e-7 for a,b in zip(points,points[1:])):
        raise ValueError("No feasible refuelling route: a mapped station gap exceeds the 500-mile range.")
    fuel = initial
    purchases = []
    total = 0.0
    for i, current in enumerate(points[:-1]):
        if i:
            fuel -= (current.mile-points[i-1].mile)/mpg
        if fuel < -1e-6:
            raise ValueError("Route is not feasible with available stations.")
        fuel = max(0.0, fuel)
        target = min(capacity, (distance-current.mile)/mpg)
        for nxt in points[i+1:]:
            need = (nxt.mile-current.mile)/mpg
            if need > capacity + 1e-8:
                break
            if nxt.price < current.price:
                target = need
                break
        buy = max(0.0, target-fuel)
        if buy > 1e-7:
            cost = buy*current.price
            total += cost
            purchases.append({**current.details, "name":current.name,"route_mile":round(current.mile,2),
                "price_per_gallon":round(current.price,4),"gallons":round(buy,3),"cost_usd":round(cost,2)})
            fuel += buy
    fuel -= (distance-points[-2].mile)/mpg
    return purchases, round(total,2), round(max(0.0,fuel),3)
