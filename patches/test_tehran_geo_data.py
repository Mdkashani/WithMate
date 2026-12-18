import json
import unittest

def point_in_ring(point, ring):
    x, y = point
    inside = False
    j = len(ring) - 1
    for i in range(len(ring)):
        xi, yi = ring[i][0], ring[i][1]
        xj, yj = ring[j][0], ring[j][1]
        crosses = ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / ((yj - yi) or 1e-15) + xi)
        if crosses:
            inside = not inside
        j = i
    return inside

class GeoFenceFixtureTests(unittest.TestCase):
    def test_point_in_polygon_inside_and_outside(self):
        ring = [[51.0, 35.0], [52.0, 35.0], [52.0, 36.0], [51.0, 36.0], [51.0, 35.0]]
        self.assertTrue(point_in_ring((51.5, 35.5), ring))
        self.assertFalse(point_in_ring((52.5, 35.5), ring))

    def test_geojson_fixture_shape_is_supported(self):
        fixture = {"type":"FeatureCollection","features":[
            {"type":"Feature","properties":{"name":"نمونه","district":13},
             "geometry":{"type":"Polygon","coordinates":[[[51,35],[52,35],[52,36],[51,36],[51,35]]]}}
        ]}
        self.assertEqual(fixture["type"], "FeatureCollection")
        self.assertEqual(fixture["features"][0]["geometry"]["type"], "Polygon")
        self.assertTrue(point_in_ring((51.5, 35.5), fixture["features"][0]["geometry"]["coordinates"][0]))

if __name__ == "__main__":
    unittest.main()
