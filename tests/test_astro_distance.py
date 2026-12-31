import math
import unittest
import numpy as np
from scienceframe.domains.astronomy.parallax import AnnualParallax,fit_positions
from scienceframe.domains.astronomy.photometry import irradiance,luminosity_from_flux,luminosity_distance

class DistanceTests(unittest.TestCase):
    def test_irregular_epochs(self):
        t=np.array([0.,.45,.8,1.,1.42,2.55,3.6])
        for beta in (-90.,0.,35.,90.):
            data=AnnualParallax(.10,beta,(.06,-.013))
            y=np.array([data.position(q)+[.18,-.234] for q in t])
            start,drift,p=fit_positions(t,y,beta)
            np.testing.assert_allclose(start,[.18,-.234],atol=1e-12)
            np.testing.assert_allclose(drift,data.proper_motion,atol=1e-12)
            self.assertAlmostEqual(p,.1)
    def test_no_seasonal_information(self):
        for times in ([0,1,2],[0.,.5],[0,1,math.nan],[.25,.25,.25]):
            with self.assertRaises(ValueError):
                fit_positions(times,np.zeros((len(times),2)),90.)
        with self.assertRaises(ValueError):
            fit_positions([0,.25,.5,1],np.zeros((4,3)),80)
    def test_flux(self):
        value=irradiance(12.,3.)
        self.assertAlmostEqual(irradiance(12.,6.),value/4)
        self.assertAlmostEqual(luminosity_from_flux(value,3.),12.)
        self.assertAlmostEqual(luminosity_distance(12.,value),3.)
        for f in (irradiance,luminosity_distance,luminosity_from_flux):
            for bad in (0.,math.inf,-1.,math.nan):
                with self.assertRaises(ValueError):f(bad,1.)
                with self.assertRaises(ValueError):f(2.,bad)
