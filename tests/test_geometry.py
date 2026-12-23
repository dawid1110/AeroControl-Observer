import unittest
from observer.geometry import Arc, Mask, Sector, view, bearing_deg

class GeometryTests(unittest.TestCase):
    def test_cardinal(self):
        self.assertEqual([bearing_deg(*p) for p in [(0,1),(1,0),(0,-1),(-1,0)]],[0,90,180,270])
    def test_wrap(self):
        a=Arc(0,40)
        for x in (340,350,0,20): self.assertTrue(a.includes(x))
        for x in (339.9,20.1,180): self.assertFalse(a.includes(x))
    def test_view(self):
        v=view(300,400,500)
        self.assertAlmostEqual(v.horizontal_m,500)
        self.assertAlmostEqual(v.elevation_deg,45)
        self.assertAlmostEqual(v.slant_m,707.10678,places=4)
    def test_zenith(self):
        self.assertIsNone(view(0,0,100).azimuth_deg)
        self.assertTrue(Sector(Arc(0,360),1000,2000).contains(0,0,100))
        self.assertFalse(Sector(Arc(0,90),1000,2000).contains(0,0,100))
    def test_height_distance_and_elevation(self):
        s=Sector(Arc(0,90),1000,2000,20)
        self.assertTrue(s.contains(0,1000,1000))
        for p in [(0,1001,1000),(0,100,2001),(0,1000,10),(0,-500,1000),(0,100,-1)]:
            self.assertFalse(s.contains(*p))
    def test_mask(self):
        s=Sector(Arc(0,90),1000,2000,0,(Mask(Arc(0,20),30),))
        self.assertFalse(s.contains(0,500,100))
        self.assertTrue(s.contains(0,500,500))
        self.assertTrue(s.contains(300,500,100))
    def test_invalid(self):
        for p in [(360,20),(0,0),(0,361),(float('nan'),20)]:
            with self.assertRaises(ValueError): Arc(*p)
        with self.assertRaises(ValueError): view(0,0,0)
        with self.assertRaises(ValueError): view(float('inf'),0,0)
        with self.assertRaises(ValueError): Mask(Arc(0,30),91)
        with self.assertRaises(ValueError): Sector(Arc(0,30),0,100)
