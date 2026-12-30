import math,unittest
import numpy as np
from scienceframe.domains.astronomy import KeplerOrbit

class AstronomyTests(unittest.TestCase):
    def test_ellipse_and_focus(self):
        o=KeplerOrbit(3,.55,10)
        p=o.path(256);focus2=np.array((-2*o.semi_major*o.eccentricity,0,0))
        np.testing.assert_allclose(np.linalg.norm(p,axis=1)+np.linalg.norm(p-focus2,axis=1),6,atol=1e-10)
        self.assertAlmostEqual(np.linalg.norm(o.position(0)),o.periapsis)
        self.assertAlmostEqual(np.linalg.norm(o.position(o.period/2)),o.apoapsis)
    def test_kepler_equation_period_and_velocity(self):
        o=KeplerOrbit(2,.95,5)
        for t in [-3,-.01,0,.001,.4,2.5,5,12]:
            E=o.eccentric_anomaly(t)
            self.assertAlmostEqual(E-o.eccentricity*math.sin(E),o.mean_motion*t,places=10)
            np.testing.assert_allclose(o.position(t),o.position(t+o.period),atol=1e-10)
        t=.8
        np.testing.assert_allclose(o.velocity(t),(o.position(t+1e-5)-o.position(t-1e-5))/2e-5,rtol=1e-7)
    def test_conservation_and_speed(self):
        o=KeplerOrbit(2.6,.55,8)
        energies=[];momenta=[]
        for t in np.linspace(0,o.period,101):
            p,v=o.state(float(t));energies.append(.5*float(v@v)-o.mu/np.linalg.norm(p));momenta.append(np.cross(p,v)[2])
        np.testing.assert_allclose(energies,-o.mu/(2*o.semi_major),atol=1e-10)
        np.testing.assert_allclose(momenta,o.mean_motion*o.semi_major*o.semi_minor,atol=1e-10)
        self.assertAlmostEqual(np.linalg.norm(o.velocity(0))/np.linalg.norm(o.velocity(o.period/2)),(1+o.eccentricity)/(1-o.eccentricity))
    def test_equal_swept_area(self):
        o=KeplerOrbit(2.6,.55,8)
        a=o.swept_area(-.5,.5);b=o.swept_area(3.5,4.5)
        self.assertAlmostEqual(a,b)
        for start in (-.5,3.5):
            p=o.swept_path(start,start+1,512)
            estimate=.5*np.sum(p[:-1,0]*p[1:,1]-p[:-1,1]*p[1:,0])
            self.assertAlmostEqual(estimate,a,places=4)
    def test_invalid_orbit(self):
        for args in [(0,.4,5),(2,1,5),(2,-.1,5),(2,.5,0)]:
            with self.assertRaises(ValueError):KeplerOrbit(*args)
