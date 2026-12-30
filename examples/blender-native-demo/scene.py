"""A short runnable true-3D reference, using only ScienceFrame shared APIs."""
import math
import numpy as np
from scienceframe import geometry as g, materials as m, components as c
from scienceframe.renderer import Scene, Camera, ball, arrow, curve, rod
from scienceframe import blender_components as bc
R=1.55
Z=.73
RAD=.23
OMEGA=.72 # illustrative radians/second; same across both cues
CAM=Camera(eye=(1.55,-11.4,14.8),target=(0,0,.9),width=7.4,viewport=(0,.25,1,.57))
def state(theta):
    # electron q<0, B=+z, p=(r*sin theta,-r*cos theta), v tangent, F inward
    p=np.array([R*math.sin(theta),-R*math.cos(theta),Z])
    v=g.unit([math.cos(theta),math.sin(theta),0]);f=g.unit(np.cross(g.Z,v))
    return p,v,f
class Episode(Scene):
    def __init__(self):
        self.fixed=c.platform((6.1,4.7,.26),pos=(0,0,0))
        for x in (-2.60,2.60):
            for y in (-1.42,1.42):self.fixed.append(arrow((x,y,.25),g.Z,1.13,m.MAGNETIC,.8))
        self.fixed.append(curve(g.ring(R,.24,.026,320),m.PATH))
        self.fixed.append(rod((0,0,.17),(0,0,.20),.057,m.WHITE))
    def blender_setup(self,studio):
        self.base=bc.rounded_box(studio,(0,0,0),(6.1,4.7,.26),.10,m.STAGE,"laboratory stage")
        self.electron=bc.sphere(studio,(0,-R,Z),RAD,m.ELECTRON)
        pts=[(R*math.cos(a),R*math.sin(a),.24) for a in np.linspace(0,2*math.pi,321)[:-1]]
        self.orbit=bc.wire(studio,pts,.026,m.PATH,"orbit guide",closed=True)
        self.center=bc.rod(studio,(0,0,.17),(0,0,.20),.057,m.WHITE,"orbit center")
    def blender_frame(self,studio,cue,progress,local_frame,cue_frames):
        studio.camera(CAM)
        theta=OMEGA*(cue["start_frame"]+local_frame)/24
        p,v,f=state(theta)
        self.electron.location=p
        for x in (-2.6,2.6):
            for y in (-1.42,1.42):studio.draw(arrow((x,y,.25),g.Z,1.13,m.MAGNETIC,.8))
        studio.draw(arrow(p+v*(RAD+.09),v,1.08,m.VELOCITY,.94,"velocity"))
        studio.draw(arrow(p+f*(RAD+.09),f,.92,m.FORCE,.94,"magnetic force"))
        if cue["id"]=="circular":
            a=p+.58*v+.16*f;b=p+.58*v+.58*f;d=p+.16*v+.58*f
            studio.draw(rod(a,b,.014,m.WHITE));studio.draw(rod(b,d,.014,m.WHITE))
    def static_key(self,cue):return "orbit"
    def static(self,studio,cue):
        studio.camera(CAM);studio.draw_all(self.fixed)
    def dynamic(self,studio,cue,progress,local_frame,cue_frames):
        studio.camera(CAM)
        phase=OMEGA*(cue["start_frame"]+local_frame)/24
        p,v,f=state(phase);studio.draw(ball(p,RAD,m.ELECTRON,"electron"))
        studio.draw(arrow(p+v*(RAD+.09),v,1.08,m.VELOCITY,.94,"velocity"))
        studio.draw(arrow(p+f*(RAD+.09),f,.92,m.FORCE,.94,"magnetic force"))
        if cue["id"]=="circular":
            a=p+.58*v+.16*f;b=p+.58*v+.58*f;d=p+.16*v+.58*f
            studio.draw(rod(a,b,.014,m.WHITE));studio.draw(rod(b,d,.014,m.WHITE))
    def validate(self,timeline):
        orth=0;raderr=0;mingap=99.
        for row in timeline["rows"]:
            for k in range(row["end_frame"]-row["start_frame"]):
                theta=OMEGA*(row["start_frame"]+k)/timeline["fps"]
                p,v,f=state(theta)
                orth=max(orth,abs(float(v@f)),abs(float(g.Z@f)))
                raderr=max(raderr,abs(float(np.linalg.norm(p[:2]))-R),abs(float(np.linalg.norm(v))-1))
                mingap=min(mingap,Z-RAD-.24-.026,float(np.linalg.norm(p[:2]))-RAD)
        return [{"name":"F perpendicular to v and B","pass":orth<1e-9,"actual":orth},{"name":"fixed radius and normalized speed","pass":raderr<1e-9,"actual":raderr},{"name":"electron vs trail / center clearance","pass":mingap>0,"actual":mingap,"unit":"illustrative world units"}]
