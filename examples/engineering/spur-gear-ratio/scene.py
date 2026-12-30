"""Ordinary external spur-gear demonstration; not a load-bearing mechanism design."""
import math,numpy as np
from scienceframe import blender_components as bc,materials as m
from scienceframe.renderer import Camera
from scienceframe.domains.engineering import SpurGear,GearPair
from scienceframe.domains.engineering.models import GearModel
PAIR=GearPair(SpurGear(18,.12),SpurGear(36,.12))
X=-(PAIR.center_distance+PAIR.driven.tip_radius-PAIR.driver.tip_radius)/2
CENTERS=[(X,0,.90),(X+PAIR.center_distance,0,.90)]
CAM=Camera(eye=(.65,-7.8,12.8),target=(0,0,.7),width=7.95,viewport=(0,.23,1,.54))
OMEGA=2*math.pi/5.5

class Episode:
    def blender_setup(self,studio):
        self.stage=bc.rounded_box(studio,(0,0,0),(7.05,4.8,.24),.10,m.STAGE,"demonstration support")
        self.gears=[GearModel(studio,g,c,.32,mat,mark) for g,c,mat,mark in zip((PAIR.driver,PAIR.driven),CENTERS,(m.BRASS,m.STEEL),(m.WHITE,m.GOLD))]
        self.axes=[bc.rod(studio,(x,y,.12),(x,y,.83),.15,m.RUBBER,"support shaft") for x,y,z in CENTERS]
    def blender_frame(self,studio,cue,progress,local_frame,cue_frames):
        studio.camera(CAM)
        theta=OMEGA*(cue["start_frame"]+local_frame)/24
        for model,q in zip(self.gears,PAIR.angles(theta)):
            model.angle(q);model.show_pitch(cue["id"]=="ratio")
    def validate(self,t):
        a,b=PAIR.driver,PAIR.driven;err=0.;phase=0.
        for k in range(t["frames"]):
            theta=OMEGA*k/t["fps"];q1,q2=PAIR.angles(theta)
            err=max(err,abs(a.pitch_radius*q1+b.pitch_radius*(q2-PAIR.phase)))
            phase=max(phase,abs(a.teeth*q1+b.teeth*(q2-PAIR.phase)))
        collisions=sum(PAIR.overlaps(float(q)) for q in np.linspace(0,2*math.pi/a.teeth,81))
        return [{"name":"节圆相切中心距","actual":PAIR.center_distance,"pass":abs(PAIR.center_distance-3.24)<1e-9},
                {"name":"角速度比及相位约束","actual":PAIR.velocity_ratio,"pass":PAIR.velocity_ratio==-.5 and phase<1e-8 and err<1e-9},
                {"name":"一齿周期81个轮廓样本的意外重叠","actual":int(collisions),"pass":collisions==0}]
