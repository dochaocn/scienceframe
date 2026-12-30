"""Native Blender capacitor demonstration; ideal RC and no carrier in the gap."""
import numpy as np
from scienceframe import materials as m
from scienceframe.domains.physics import models as c,rc_charge_fraction
from scienceframe.renderer import Camera,arrow
GAP=1.45;T=.24;SIDE=(GAP+T)/2
CAM=Camera(eye=(3.8,-12.,8.8),target=(0,0,.9),width=5.1,viewport=(0,.265,1,.56))

def dynamic_objects(cue,progress):
    q=rc_charge_fraction(3*progress if cue["id"]!="field" else 3+2*progress,1)
    k=min(8,int(q*9));out=[]
    for i in range(k):
        for side in (-1,1):
            p=(side*SIDE,-.927,.38+(i%4)*.36) if i<4 else (side*SIDE,-.6+(i-4)*.4,1.83)
            out.extend(c.charge_mark(p,side==-1,.135,.014,flat=i>=4))
        y=-.6+(i%3)*.60;z=.45+(i//3)*.42
        out.append(arrow((-GAP/2+.12,y,z),(1,0,0),GAP-.24,m.CYAN,.32,"field"))
    return q,out

def world_x_bounds(ob):
    vertices=ob.mesh.vertices[:,:3]
    x=vertices@ob.matrix[0,:3]+ob.matrix[0,3]
    return float(x.min()),float(x.max())

class Episode:
    def blender_setup(self,studio):
        self.native_plates=c.native_plates(studio,(0,0,.98),GAP,T,1.8,1.65)
    def blender_frame(self,studio,cue,progress,local_frame,cue_frames):
        studio.camera(CAM)
        _,objects=dynamic_objects(cue,progress)
        studio.draw_all(objects)
    def validate(self,timeline):
        # Validate actual emitted descriptor bounds instead of hard-coded pass flags.
        plate_bounds=sorted(world_x_bounds(ob) for ob in c.plates((0,0,.98),GAP,T,1.8,1.65) if ob.name=="plate")
        gap=plate_bounds[1][0]-plate_bounds[0][1]
        clearance=99.;mark_gap=99.;unknown=[];last=0.;monotonic=True
        for cue in timeline["rows"]:
            if cue["id"]=="__title__":continue
            n=cue["end_frame"]-cue["start_frame"]
            for i in range(n):
                q,objs=dynamic_objects(cue,i/max(1,n-1))
                monotonic=monotonic and 0<=q<=1 and q+1e-12>=last;last=q
                for obj in objs:
                    lo,hi=world_x_bounds(obj)
                    if obj.name=="field":clearance=min(clearance,lo+GAP/2,GAP/2-hi)
                    elif obj.name=="charge sign":mark_gap=min(mark_gap,lo-GAP/2 if lo>0 else -GAP/2-hi)
                    else:unknown.append(obj.name)
        return [{"name":"actual plate gap","actual":gap,"pass":abs(gap-GAP)<1e-5},
                {"name":"field arrow clearance from plate","actual":clearance,"pass":clearance>.1},
                {"name":"charge markers outside free gap; no unexpected carriers","actual":{"marker_margin":mark_gap,"unexpected":unknown},"pass":mark_gap>0 and not unknown},
                {"name":"RC normalized charge monotone","actual":last,"pass":bool(monotonic)}]
