"""Native bpy geometry for analytic cylinder sections. Values and models share one source."""
import math
import numpy as np
from scienceframe import blender_components as bc, materials as m
from scienceframe.domains.models import set_wire_points,set_rod_between

def cylinder_cage(studio,radius,height,origin=(0,0,0),bars=12,material=m.STEEL):
    if min(radius,height)<=0 or bars<3:raise ValueError("invalid cylinder")
    o=np.array(origin);h=height/2
    pts=[np.array((radius*math.cos(a),radius*math.sin(a),0.)) for a in np.arange(160)*2*math.pi/160]
    objects=[bc.wire(studio,[o+p+np.array((0,0,z)) for p in pts],.025,material,"cylinder rim",closed=True) for z in (-h,h)]
    for t in np.arange(bars)*2*math.pi/bars:
        x,y=radius*math.cos(t),radius*math.sin(t)
        objects.append(bc.rod(studio,o+(x,y,-h),o+(x,y,h),.016,material,"cylinder generatrix"))
    return objects

class SectionModel:
    def __init__(self,studio,section,origin=(0,0,0)):
        self.origin=np.array(origin);self.n=160
        self.curve=bc.wire(studio,section.points(self.n)+self.origin,.042,m.GOLD,"actual section ellipse",closed=True)
        self.axes=[];self.lengths=[]
        for endpoints,material in zip(section.axis_endpoints(),(m.CYAN,m.GREEN)):
            a,b=np.asarray(endpoints)+self.origin
            self.axes.append(bc.rod(studio,a,b,.021,material,"section axis"))
            self.lengths.append(float(np.linalg.norm(b-a)))
    def update(self,section):
        set_wire_points(self.curve,section.points(self.n)+self.origin)
        for ob,l,ends in zip(self.axes,self.lengths,section.axis_endpoints()):
            a,b=np.asarray(ends)+self.origin
            set_rod_between(ob,a,b,l)
