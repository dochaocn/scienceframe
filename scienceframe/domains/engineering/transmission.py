"""Idealized civilian two-shaft constant-mesh teaching model, not a service/design spec."""
from dataclasses import dataclass
import math
from . import SpurGear,GearPair

MODULE=.08
LOW=GearPair(SpurGear(20,MODULE),SpurGear(40,MODULE))
HIGH=GearPair(SpurGear(36,MODULE),SpurGear(24,MODULE))
PAIRS=(LOW,HIGH)

@dataclass(frozen=True)
class TransmissionState:
    input_angle: float
    output_angle: float
    sleeve: float
    gear: int
    input_speed: float
    output_speed: float

def steady_state(angle,gear=0,speed=1.):
    """0 = neutral, 1/2 engaged. Signed speeds; neutral output held for illustration."""
    if gear not in (0,1,2) or not all(math.isfinite(x) for x in (angle,speed)):
        raise ValueError("gear 0..2 and finite state required")
    if not gear:return TransmissionState(angle,0.,0.,0,speed,0.)
    pair=PAIRS[gear-1]
    return TransmissionState(angle,pair.angles(angle)[1],-.36 if gear==1 else .36,gear,speed,pair.velocity_ratio*speed)

T_SYNC_END=.76
T_SYNC_BEGIN=.15
OUT_SPEED=-2*math.pi*.70
START_SPEED=OUT_SPEED/LOW.velocity_ratio
END_SPEED=OUT_SPEED/HIGH.velocity_ratio

def _integrated_input(t):
    t0,t1=T_SYNC_BEGIN,T_SYNC_END
    if t<=t0:return START_SPEED*t,START_SPEED
    if t<=t1:
        u=t-t0;acc=(END_SPEED-START_SPEED)/(t1-t0)
        return START_SPEED*t0+START_SPEED*u+.5*acc*u*u,START_SPEED+acc*u
    a,_=_integrated_input(t1)
    return a+END_SPEED*(t-t1),END_SPEED

def upshift_state(t):
    """During clutch-open synchronization the vehicle-side speed is held constant.
    The target gear and shaft phase align at synchronization completion by construction;
    this is kinematic instruction, not a friction/torque dynamics simulation."""
    if not math.isfinite(t) or t<0:raise ValueError("nonnegative teaching time required")
    angle,w=_integrated_input(t)
    aligned=HIGH.angles(_integrated_input(T_SYNC_END)[0])[1]
    out=aligned+OUT_SPEED*(t-T_SYNC_END)
    if t<=T_SYNC_BEGIN:slide=.015*t/T_SYNC_BEGIN
    elif t<T_SYNC_END:slide=.015
    else:slide=.015+(.36-.015)*min(1,(t-T_SYNC_END)/(1-T_SYNC_END))
    return TransmissionState(angle,out,slide,2 if t>=1 else 0,w,OUT_SPEED)

def speed_mismatch(state,gear=2):
    return PAIRS[gear-1].velocity_ratio*state.input_speed-state.output_speed
