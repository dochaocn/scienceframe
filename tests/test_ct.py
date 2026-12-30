import unittest,math
import numpy as np
from scienceframe.domains.engineering.ct import *
class CTTest(unittest.TestCase):
    def test_chord(self):
        e=Ellipse(.1,.2,.4,.4,.75)
        self.assertAlmostEqual(float(e.projection(0,.1)),.6)
        self.assertEqual(float(e.projection(0,.8)),0)
    def test_axis_translation(self):
        s=np.linspace(-1,1,100)
        a=Ellipse(.2,-.4,.18,.18,.7);b=Ellipse(.2,.4,.18,.18,.7)
        np.testing.assert_allclose(a.projection(0,s),b.projection(0,s))
        self.assertGreater(np.max(abs(a.projection(np.pi/2,s)-b.projection(np.pi/2,s))),.2)
    def test_scan_reconstruct(self):
        t,s,p=scan()
        self.assertGreaterEqual(p.min(),-1e-10)
        np.testing.assert_allclose(-np.log(transmission(p)),p,atol=1e-10)
        f=reconstruct(t,s,p)
        self.assertLess(normalized_rmse(f,truth()),.055)
        u=reconstruct(t,s,p,filtered=False)
        self.assertGreater(normalized_rmse(u/u.max()*truth().max(),truth()),.2)
    def test_boundaries(self):
        with self.assertRaises(ValueError):Ellipse(0,0,0,1,.2)
        with self.assertRaises(ValueError):scan(angles=0)
        with self.assertRaises(ValueError):reconstruct([0],[0,1],[[1,1],[1,1]])
