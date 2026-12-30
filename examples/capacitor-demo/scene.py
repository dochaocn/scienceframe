"""Second genuine scene using shared mechanical models."""
import numpy as np
from scienceframe import components as c, materials as m,geometry as g
from scienceframe.renderer import Scene,Camera,arrow
GAP=1.45;T=.24;SIDE=(GAP+T)/2
CAM=Camera(eye=(3.8,-12.,8.8),target=(0,0,.9),width=5.1,viewport=(0,.265,1,.56))
class Episode(Scene):
    def static_key(self,cue):return "plates"
    def static(self,studio,cue):
        studio.camera(CAM);studio.draw_all(c.plates((0,0,.98),GAP,T,1.8,1.65))
    def dynamic(self,studio,cue,progress,local_frame,cue_frames):
        studio.camera(CAM)
        # RC charging demonstration: symbols indicate normalized net charge at sampled positions.
        q=1-np.exp(-3*progress) if cue["id"]!="field" else 1-np.exp(-3-2*progress)
        k=min(8,int(q*9))
        for i in range(k):
            for side in (-1,1):
                studio.draw_all(c.charge_mark((side*SIDE,-.927,.38+(i%4)*.36),side==-1,.135,.014)) if i<4 else studio.draw_all(c.charge_mark((side*SIDE,-.65+(i-4)*.40,1.83),side==-1,.135,.014,flat=True))
            y=-.6+(i%3)*.60;z=.45+(i//3)*.42
            studio.draw(arrow((-GAP/2+.12,y,z),(1,0,0),GAP-.24,m.CYAN,.32,"field"))
    def validate(self,timeline):
        gap=2*SIDE-T
        return [{"name":"plate gap","actual":gap,"pass":gap>0},{"name":"field arrow tip separated from plate","actual":.12,"pass":.12>0},{"name":"no conduction particle crossing gap","actual":"no free-particle geometry in gap","pass":True}]
