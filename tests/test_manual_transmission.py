import math,unittest
from scienceframe.domains.engineering.transmission import LOW,HIGH,PAIRS,steady_state,upshift_state,speed_mismatch,T_SYNC_END
class ManualTransmissionTests(unittest.TestCase):
    def test_gear_ratios_and_center_distance(self):
        self.assertAlmostEqual(LOW.center_distance,HIGH.center_distance)
        self.assertEqual(LOW.velocity_ratio,-.5)
        self.assertEqual(HIGH.velocity_ratio,-1.5)
        for pair in PAIRS:
            for i in range(25):
                self.assertFalse(pair.overlaps(2*math.pi*i/(24*pair.driver.teeth)))
    def test_neutral_and_locked_gears(self):
        neutral=steady_state(.2,0)
        self.assertEqual(neutral.output_angle,0.)
        self.assertEqual(neutral.gear,0)
        for k,pair in enumerate(PAIRS,1):
            state=steady_state(2.,k)
            self.assertAlmostEqual(state.output_angle,pair.angles(state.input_angle)[1])
            self.assertAlmostEqual(state.output_speed,pair.velocity_ratio*state.input_speed)
    def test_sync_before_dog_engagement(self):
        before=upshift_state(0)
        self.assertGreater(abs(speed_mismatch(before)),1)
        previous=abs(speed_mismatch(before))
        for i in range(101):
            t=i/100;s=upshift_state(t);m=abs(speed_mismatch(s))
            self.assertLessEqual(m,previous+1e-12);previous=m
            if t<T_SYNC_END:
                self.assertLessEqual(s.sleeve,.015+1e-12)
                self.assertEqual(s.gear,0)
            else:
                self.assertAlmostEqual(m,0.)
                self.assertAlmostEqual(s.output_angle,HIGH.angles(s.input_angle)[1])
        self.assertEqual(upshift_state(1).gear,2)
