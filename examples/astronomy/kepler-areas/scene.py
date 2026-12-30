"""Ideal Kepler ellipse and two actual equal-time swept sectors."""
import math,numpy as np
from scienceframe.renderer import Camera
from scienceframe import materials as m
from scienceframe.domains.astronomy import KeplerOrbit
from scienceframe.domains.astronomy.models import OrbitModel,sector_model
from scienceframe.domains.models import set_visible
O=KeplerOrbit(2.6,.55,8.)
FOCUS=np.array((O.semi_major*O.eccentricity,0.,1.15))
DT=O.period/8
INTERVALS=[(-DT/2,DT/2),(O.period/2-DT/2,O.period/2+DT/2)]
CAM=Camera(eye=(.8,-6.0,14.6),target=(0,0,1.15),width=6.4,viewport=(0,.23,1,.54))
def orbital_time(cue,progress):
    # Start at aphelion, approach perihelion in the first half of the explanation,
    # then move away. Uniform time acceleration preserves Kepler kinematics.
    return O.period/2+O.period*progress if cue["id"]=="motion" else O.period/2
class Episode:
    def blender_setup(self,studio):
        self.model=OrbitModel(studio,O,FOCUS,.25,.13)
        self.sectors=[]
        for (a,b),mat in zip(INTERVALS,(m.hexmat("E7A948",.05,.52,.13),m.hexmat("359DC4",.05,.52,.13))):
            self.sectors+=sector_model(studio,O,a,b,FOCUS,mat)
    def blender_frame(self,studio,cue,progress,local_frame,cue_frames):
        studio.camera(CAM)
        show=cue["id"]=="areas"
        self.model.show_motion(not show);set_visible(self.sectors,show)
        self.model.update(orbital_time(cue,progress))
    def validate(self,t):
        energy=0.;momentum=0.;clearance=99.;ellipse=0.
        other_focus=np.array((-2*O.semi_major*O.eccentricity,0,0))
        h=O.mean_motion*O.semi_major*O.semi_minor
        times=[orbital_time(row,k/max(1,row["end_frame"]-row["start_frame"]-1)) for row in t["rows"] for k in range(row["end_frame"]-row["start_frame"])]
        for time in times:
            p,v=O.state(time);r=np.linalg.norm(p)
            energy=max(energy,abs(float(v@v)/2-O.mu/r+O.mu/(2*O.semi_major)))
            momentum=max(momentum,abs(float(np.cross(p,v)[2])-h))
            clearance=min(clearance,float(r)-.25-.13)
            ellipse=max(ellipse,abs(float(r+np.linalg.norm(p-other_focus))-2*O.semi_major))
        exact=O.swept_area(*INTERVALS[0]);areas=[]
        for a,b in INTERVALS:
            p=O.swept_path(a,b,257)
            areas.append(float(.5*np.sum(p[:-1,0]*p[1:,1]-p[:-1,1]*p[1:,0])))
        areaerr=max(abs(a-exact)/exact for a in areas)
        return [{"name":"能量与角动量守恒","actual":{"energy_error":energy,"angular_momentum_error":momentum},"pass":bool(energy<1e-9 and momentum<1e-9)},
                {"name":"椭圆双焦点距离和约束","actual":ellipse,"pass":ellipse<1e-9},
                {"name":"等时间扫过面积的采样相对误差","actual":areaerr,"pass":areaerr<.001},
                {"name":"两天体最小示意表面间距","actual":clearance,"pass":clearance>0},
                {"name":"近日/远日点速度比","actual":float(np.linalg.norm(O.velocity(0))/np.linalg.norm(O.velocity(O.period/2))),"pass":bool(abs(np.linalg.norm(O.velocity(0))/np.linalg.norm(O.velocity(O.period/2))-(1+O.eccentricity)/(1-O.eccentricity))<1e-9)}]
