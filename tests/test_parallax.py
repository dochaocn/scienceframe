import math
import unittest
import numpy as np
from scienceframe.domains.astronomy.parallax import AnnualParallax
from scienceframe.domains.astronomy.models import ParallaxSightlines


class SkyTests(unittest.TestCase):
    def test_halving_and_distance(self):
        p = AnnualParallax(.1)
        a, b = [p.position(t) for t in (0., .5)]
        np.testing.assert_allclose(a - b, [.2, 0.], atol=1e-13)
        self.assertAlmostEqual(p.distance_pc, 10.)
        np.testing.assert_allclose(p.offset(.25), [0., .1], atol=1e-13)

    def test_latitudes_and_drift(self):
        for beta in (90., 30., 0., -90.):
            p = AnnualParallax(.2, beta, (.08, -.3))
            self.assertAlmostEqual(p.offset(.25)[1], .2 * math.sin(math.radians(beta)))
            for t in (-2.35, 0., .5, 1.23):
                np.testing.assert_allclose(p.position(t+1)-p.position(t), p.proper_motion, atol=1e-12)
                self.assertAlmostEqual(np.linalg.norm(p.observer(t)), 1.)
                self.assertAlmostEqual(p.offset(t)[0], -.2*p.observer(t)[0])

    def test_invalid(self):
        for args in [(0,), (-1,), (math.inf,), (math.nan,), (1, 91), (1, -91),
                     (1, math.nan), (1, 0, (1,)), (1, 0, (0, math.inf))]:
            with self.assertRaises(ValueError):
                AnnualParallax(*args)
        with self.assertRaises(ValueError):
            AnnualParallax(.1).offset(math.nan)

    def test_surface_contacts(self):
        obs = np.array([[-2., 0, 0], [2., 0, 0]])
        star = np.array([0., 0, 6])
        lines = ParallaxSightlines.segments(obs, star, .3, .25)
        np.testing.assert_allclose(np.linalg.norm(lines[:, 0] - obs, axis=1), .3)
        np.testing.assert_allclose(np.linalg.norm(lines[:, 1] - star, axis=1), .25)
        np.testing.assert_allclose(np.cross(lines[:, 1]-lines[:, 0], star-obs), 0., atol=1e-14)
        for args in [(obs, star, -1, 0), (obs, star, 4, 4), (obs, obs[0], 0, 0),
                     (obs[0], star, 0, 0), (obs, [0, 1, math.inf], 0, 0)]:
            with self.assertRaises(ValueError):
                ParallaxSightlines.segments(*args)
