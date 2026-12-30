"""Educational four-stroke, inline-four slider-crank kinematics, not engine design data."""
from dataclasses import dataclass
import math

FIRING_ORDER=(1,3,4,2)
OFFSETS_DEG=(0,540,180,360)  # crank degrees at each power-stroke start
STROKES=("power","exhaust","intake","compression")

@dataclass(frozen=True)
class SliderCrank:
    radius: float=.48
    rod_length: float=1.28
    axis_z: float=.85

    def __post_init__(self):
        if not all(math.isfinite(x) for x in (self.radius,self.rod_length,self.axis_z)) or not self.rod_length>self.radius>0:
            raise ValueError("finite geometry, rod longer than positive crank radius required")

    def points(self,angle):
        """angle in radians; crank pin, piston pin in the plane perpendicular to X."""
        y=-self.radius*math.sin(angle)
        z=self.axis_z+self.radius*math.cos(angle)
        return (y,z),(0.,z+math.sqrt(self.rod_length**2-y*y))

@dataclass(frozen=True)
class CylinderState:
    phase: float
    stroke: str
    inlet: float
    exhaust: float
    burned: bool

def cycle_state(crank_degrees,cylinder=1):
    """Ideal 720-degree cyclic timing with normalized illustrated valve lifts."""
    if cylinder not in FIRING_ORDER or not math.isfinite(crank_degrees):
        raise ValueError("cylinder 1–4 and finite angle required")
    phase=(crank_degrees-OFFSETS_DEG[cylinder-1])%720.
    index=int(phase//180)
    u=(phase%180)/180
    lift=math.sin(math.pi*u)**.75
    return CylinderState(phase,STROKES[index],lift if index==2 else 0.,lift if index==1 else 0.,index in (0,1))
