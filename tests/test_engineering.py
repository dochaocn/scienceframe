import math,unittest
import numpy as np
from scienceframe.domains.engineering import SpurGear,GearPair,polygons_overlap

class EngineeringTests(unittest.TestCase):
    def test_geometry_and_exact_tooth_count(self):
        g=SpurGear(18,.12)
        p=g.outline();r=np.linalg.norm(p,axis=1)
        self.assertAlmostEqual(g.pitch_radius,1.08)
        self.assertAlmostEqual(r.min(),g.root_radius)
        self.assertAlmostEqual(r.max(),g.tip_radius)
        top=np.isclose(r,g.tip_radius,atol=1e-8)
        self.assertEqual(int(np.sum(top & ~np.roll(top,1))),18)
        self.assertGreater(np.sum(p[:,0]*np.roll(p[:,1],-1)-p[:,1]*np.roll(p[:,0],-1)),0)
    def test_speed_centers_and_phase(self):
        a,b=SpurGear(18,.12),SpurGear(36,.12);p=GearPair(a,b)
        self.assertAlmostEqual(p.center_distance,3.24)
        self.assertEqual(p.velocity_ratio,-.5)
        t1,t2=p.angles(2*math.pi);initial=p.angles(0)
        self.assertAlmostEqual(t2-initial[1],-math.pi)
        self.assertAlmostEqual(a.pitch_radius*(t1-initial[0]),-b.pitch_radius*(t2-initial[1]))
    def test_meshing_clearance(self):
        p=GearPair(SpurGear(18,.12),SpurGear(36,.12))
        self.assertTrue(all(not p.overlaps(a) for a in np.linspace(0,2*math.pi/18,61)))
    def test_collision_detector(self):
        a=np.array([[0,0],[1,0],[1,1],[0,1]],float)
        self.assertTrue(polygons_overlap(a,a+.5))
        self.assertTrue(polygons_overlap(a,a*.3+.2))
        self.assertFalse(polygons_overlap(a,a+2))
    def test_invalid_pair(self):
        with self.assertRaises(ValueError):SpurGear(8,.1)
        with self.assertRaises(ValueError):GearPair(SpurGear(18,.12),SpurGear(36,.15))
