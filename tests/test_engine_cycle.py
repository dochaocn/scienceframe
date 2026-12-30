import math, unittest
from scienceframe.domains.engineering.engine_cycle import SliderCrank,cycle_state,FIRING_ORDER

class EngineCycleTests(unittest.TestCase):
    def test_full_crank_geometry(self):
        c=SliderCrank()
        for i in range(721):
            a,b=c.points(math.radians(i))
            self.assertAlmostEqual(math.dist(a,b),c.rod_length)
            self.assertAlmostEqual(math.hypot(a[0],a[1]-c.axis_z),c.radius)
            self.assertEqual(b[0],0)
        self.assertAlmostEqual(c.points(0)[1][1]-c.points(math.pi)[1][1],2*c.radius)
        with self.assertRaises(ValueError):SliderCrank(1,.5)
    def test_four_stroke_sequence_and_valves(self):
        for deg, expected in ((90,"power"),(270,"exhaust"),(450,"intake"),(630,"compression")):
            s=cycle_state(deg)
            self.assertEqual(s.stroke,expected)
            self.assertEqual(s.inlet>0,expected=="intake")
            self.assertEqual(s.exhaust>0,expected=="exhaust")
            self.assertEqual(s,cycle_state(deg+720))
    def test_evenly_spaced_power_strokes_and_paired_pistons(self):
        c=SliderCrank()
        for k,deg in enumerate((90,270,450,630)):
            self.assertEqual([i for i in range(1,5) if cycle_state(deg,i).stroke=="power"],[FIRING_ORDER[k]])
        for d in range(0,720,5):
            p=[c.points(math.radians(cycle_state(d,i).phase))[1][1] for i in range(1,5)]
            self.assertAlmostEqual(p[0],p[3])
            self.assertAlmostEqual(p[1],p[2])
        self.assertEqual(cycle_state(0,1).stroke,"power")
        self.assertEqual(cycle_state(0,4).stroke,"intake")
