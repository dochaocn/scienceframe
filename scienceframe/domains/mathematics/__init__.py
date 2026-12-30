"""Mathematical geometry in analytic coordinates, independent of Blender."""
from dataclasses import dataclass
import math
import numpy as np

@dataclass(frozen=True)
class CylinderSection:
    """Lateral intersection x²+y²=r² with z=offset+slope_x*x+slope_y*y.

    Cylinder axis is +Z and ends are at ±height/2. Only complete, unclipped
    sections are accepted. Lengths use a common mathematical unit.
    """
    radius: float
    height: float
    slope_x: float=0.
    slope_y: float=0.
    offset: float=0.

    def __post_init__(self):
        if not all(math.isfinite(v) for v in (self.radius,self.height,self.slope_x,self.slope_y,self.offset)):
            raise ValueError("finite section parameters required")
        if min(self.radius,self.height)<=0:raise ValueError("positive radius and height required")
        if abs(self.offset)+self.radius*self.slope>self.height/2+1e-12:
            raise ValueError("section clips cylinder ends; not a full ellipse")

    @property
    def slope(self):return math.hypot(self.slope_x,self.slope_y)
    @property
    def semiaxes(self):return self.radius*math.hypot(1,self.slope),self.radius
    @property
    def tilt_radians(self):return math.atan(self.slope)
    def axes(self):
        """Unit major/minor directions in the cutting plane."""
        s=self.slope
        dx,dy=(self.slope_x/s,self.slope_y/s) if s else (1.,0.)
        return np.array((dx,dy,s))/math.hypot(1,s),np.array((-dy,dx,0.))
    def points(self,n=160):
        if not isinstance(n,int) or n<16:raise ValueError("at least 16 section samples required")
        t=np.arange(n)*2*math.pi/n
        x=self.radius*np.cos(t);y=self.radius*np.sin(t)
        return np.column_stack((x,y,self.offset+self.slope_x*x+self.slope_y*y))
    def axis_endpoints(self):
        a,b=self.semiaxes;u,v=self.axes();c=np.array((0,0,self.offset))
        return (c-a*u,c+a*u),(c-b*v,c+b*v)
