import unittest
from unittest.mock import patch
from planner.service import build_plan

class ServiceTests(unittest.TestCase):
    @patch("planner.service.stations")
    @patch("planner.service.directions")
    @patch("planner.service.resolve")
    def test_mocked_route(self,resolve,directions,stations):
        resolve.side_effect=[(-95,40),(-85,40)]
        directions.return_value=([[-95,40],[-90,40],[-85,40]],600)
        stations.return_value=([
            ((-95,40),4,{"name":"Origin","coordinates":[-95,40]}),
            ((-90,40),3,{"name":"Midpoint","coordinates":[-90,40]})
        ],0)
        result=build_plan("A","B")
        self.assertEqual(result["total_fuel_cost_usd"],210)
        self.assertEqual(result["fuel_consumed_gallons"],60)
        self.assertEqual(len(result["fuel_stops"]),2)
        self.assertEqual(result["route"]["geometry"]["type"],"LineString")
        directions.assert_called_once()
