"""Physics-specific analytic state functions, importable without Blender."""
import math
import numpy as np

def circular_magnetic_state(radius,theta,height=0.):
    """Ideal electron in uniform static +Z B; equal speed, v tangent, F inward.

    Returns position, unit tangent velocity, unit force direction. The lesson
    independently chooses speed and world scale; no measured SI data is implied.
    """
    if not all(math.isfinite(x) for x in (radius,theta,height)) or radius<=0:
        raise ValueError("positive finite radius and finite state required")
    p=np.array((radius*math.sin(theta),-radius*math.cos(theta),height))
    v=np.array((math.cos(theta),math.sin(theta),0.))
    f=np.array((-math.sin(theta),math.cos(theta),0.))
    return p,v,f

def rc_charge_fraction(elapsed_time,time_constant):
    """Normalized ideal RC step charging, Q/Q_final=1-exp(-t/RC)."""
    if not all(math.isfinite(x) for x in (elapsed_time,time_constant)) or elapsed_time<0 or time_constant<=0:
        raise ValueError("nonnegative t and positive RC required")
    return -math.expm1(-elapsed_time/time_constant)
