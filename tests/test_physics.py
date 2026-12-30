"""Physics belongs to its own domain; canonical imports and old compatibility."""
import math,unittest
from pathlib import Path
import numpy as np
from scienceframe.domains.physics import circular_magnetic_state,rc_charge_fraction
from scienceframe.domains.physics import models as pm,materials as palette
from scienceframe import blender_components,materials

class PhysicsTests(unittest.TestCase):
    def test_lorentz_state(self):
        for t in np.linspace(0,2*math.pi,101):
            p,v,f=circular_magnetic_state(1.55,float(t),.73)
            self.assertAlmostEqual(np.linalg.norm(p[:2]),1.55)
            self.assertAlmostEqual(v@f,0)
            np.testing.assert_allclose(f[:2],-p[:2]/1.55,atol=1e-10)
    def test_rc_charge(self):
        self.assertEqual(rc_charge_fraction(0,1),0)
        self.assertAlmostEqual(rc_charge_fraction(1,1),1-math.exp(-1))
        with self.assertRaises(ValueError):rc_charge_fraction(-1,1)
        with self.assertRaises(ValueError):rc_charge_fraction(1,0)
    def test_subject_boundary(self):
        self.assertFalse(hasattr(materials,"ELECTRON"))
        self.assertFalse(hasattr(blender_components,"magnet"))
        self.assertIs(palette.ELECTRON,materials.ACCENT_VIOLET)
        self.assertEqual(len(pm.plates()),6)
        with self.assertRaises(ValueError):pm.plates(gap=0)
        with self.assertRaises(ValueError):pm.resistor((0,0,0),(0,0,0))
    def test_domain_example_paths(self):
        from scienceframe.domains import DOMAINS
        from scienceframe.project import read_project
        root=Path(__file__).resolve().parents[1]
        expected=["examples/physics/lorentz-force","examples/physics/capacitor"]
        self.assertEqual(DOMAINS["physics"]["examples"],expected)
        for rel in expected:
            p,cfg=read_project(root/rel)
            self.assertEqual(cfg["domain"],"physics")
            self.assertTrue((p/cfg["bgm"]).exists())
        self.assertFalse((root/"examples/lorentz-demo/scene.py").exists())
        self.assertFalse((root/"examples/blender-native-demo/scene.py").exists())
