"""Grid index of route segments; nearest projections in local miles."""
import math
from collections import defaultdict
CELL = 0.25
def distance(a,b):
    x,y = map(math.radians,a); u,v = map(math.radians,b)
    q=math.sin((v-y)/2)**2+math.cos(y)*math.cos(v)*math.sin((u-x)/2)**2
    return 3958.7613*2*math.asin(min(1,math.sqrt(q)))

class RouteIndex:
    def __init__(self, coordinates, route_miles, corridor=8):
        self.grid=defaultdict(list); self.segments=[]; self.corridor=corridor
        cumulative=0.0
        for a,b in zip(coordinates,coordinates[1:]):
            length=distance(a,b)
            if length < 1e-8: continue
            i=len(self.segments); self.segments.append((a,b,cumulative,length))
            cumulative+=length
            pad_y=corridor/69
            pad_x=pad_y/max(0.15,math.cos(math.radians(max(abs(a[1]),abs(b[1])))))
            for x in range(math.floor((min(a[0],b[0])-pad_x)/CELL),math.floor((max(a[0],b[0])+pad_x)/CELL)+1):
                for y in range(math.floor((min(a[1],b[1])-pad_y)/CELL),math.floor((max(a[1],b[1])+pad_y)/CELL)+1):
                    self.grid[x,y].append(i)
        if cumulative==0: raise ValueError("Route geometry has zero length.")
        self.scale=route_miles/cumulative

    def project(self,p):
        best=None
        for i in self.grid.get((math.floor(p[0]/CELL), math.floor(p[1]/CELL)),()):
            a,b,start,length=self.segments[i]
            k=69*math.cos(math.radians(p[1]))
            ax,ay=(a[0]-p[0])*k,(a[1]-p[1])*69
            bx,by=(b[0]-p[0])*k,(b[1]-p[1])*69
            dx,dy=bx-ax,by-ay
            t=max(0,min(1,-(ax*dx+ay*dy)/(dx*dx+dy*dy)))
            lateral=math.hypot(ax+t*dx,ay+t*dy)
            if best is None or lateral<best[1]:
                best=((start+t*length)*self.scale,lateral)
        return best if best and best[1]<=self.corridor else None
