import unittest
from planner.optimizer import Stop,optimize
from planner.geometry import RouteIndex

class CoreTests(unittest.TestCase):
    def stop(self,mile,price):
        return Stop(mile,price,str(mile),{})
    def test_cheaper_station(self):
        stops,cost,left=optimize([self.stop(0,4),self.stop(300,3)],700)
        self.assertEqual([s["gallons"] for s in stops],[30,40])
        self.assertEqual(cost,240)
        self.assertEqual(left,0)
    def test_fill_at_cheapest(self):
        stops,cost,left=optimize([self.stop(0,2),self.stop(400,4)],700)
        self.assertEqual([s["gallons"] for s in stops],[50,20])
        self.assertEqual(cost,180)
    def test_range_gap(self):
        with self.assertRaises(ValueError): optimize([self.stop(0,3)],501)
    def test_exact_range(self):
        self.assertEqual(optimize([self.stop(0,3)],500)[1],150)
    def test_initial_fuel(self):
        self.assertEqual(optimize([self.stop(0,3)],100,initial=10)[1],0)
    def test_duplicate(self):
        self.assertEqual(optimize([self.stop(0,4),self.stop(0,2)],100)[1],20)
    def test_projection(self):
        index=RouteIndex([[-90,40],[-89,40]],50)
        p=index.project([-89.5,40])
        self.assertAlmostEqual(p[0],25,places=5)
        self.assertIsNone(index.project([-89.5,41]))

if __name__=="__main__": unittest.main()
