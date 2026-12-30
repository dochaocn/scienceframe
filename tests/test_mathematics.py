import math, unittest
import numpy as np
from scienceframe.domains import DOMAINS
from scienceframe.domains.mathematics import CylinderSection

class MathematicsTests(unittest.TestCase):
    def test_domain_registry(self):
        self.assertIn("mathematics",DOMAINS)
        self.assertIn("physics",DOMAINS)
    def test_horizontal_circle(self):
        shape=CylinderSection(2,6)
        self.assertEqual(shape.semiaxes,(2,2))
        np.testing.assert_allclose(shape.points(64)[:,2],0,atol=1e-12)
    def test_oblique_section(self):
        shape=CylinderSection(2,8,slope_x=.75,slope_y=.25,offset=.2)
        p=shape.points(128);a,b=shape.semiaxes
        np.testing.assert_allclose(np.sum(p[:,:2]**2,axis=1),4,atol=1e-10)
        np.testing.assert_allclose(p[:,2],.2+.75*p[:,0]+.25*p[:,1],atol=1e-10)
        u,v=shape.axes()
        np.testing.assert_allclose(np.array([u,v])@np.array([u,v]).T,np.eye(2),atol=1e-10)
        d=p-np.array([0,0,.2])
        np.testing.assert_allclose((d@u/a)**2+(d@v/b)**2,1,atol=1e-10)
        self.assertAlmostEqual(a,2*math.sqrt(1+.75**2+.25**2))
    def test_finite_cylinder_clipping_rejected(self):
        with self.assertRaises(ValueError):CylinderSection(2,1,slope_x=1)
        with self.assertRaises(ValueError):CylinderSection(-1,5)
