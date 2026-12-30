"""Complete lateral cylinder section: prove the ellipse by an orthogonal basis."""
import numpy as np
from scienceframe.renderer import Camera
from scienceframe.domains.mathematics import CylinderSection
from scienceframe.domains.mathematics.models import cylinder_cage,SectionModel
R,H=1.25,3.6
ORIGIN=np.array((0.,0.,1.9))
CAM=Camera(eye=(-5.2,-8.6,6.9),target=(0,0,1.9),width=5.3,viewport=(0,.20,1,.62))
def shape(cue,p):
    # Horizontal during first comparison; continuous tilt to 0.8 in second.
    p=max(0.,min(1.,p));s=.8*(p*p*(3-2*p)) if cue["id"]=="tilt" else 0.
    return CylinderSection(R,H,slope_x=s)

class Episode:
    def blender_setup(self,studio):
        self.cage=cylinder_cage(studio,R,H,ORIGIN)
        self.section=SectionModel(studio,shape({"id":"circle"},0),ORIGIN)
    def blender_frame(self,studio,cue,progress,local_frame,cue_frames):
        studio.camera(CAM);self.section.update(shape(cue,progress))
    def validate(self,t):
        residual=0.;axeserr=0.;clearance=99.
        for row in t["rows"]:
            n=row["end_frame"]-row["start_frame"]
            for k in range(n):
                s=shape(row,k/max(1,n-1));p=s.points(96);u,v=s.axes();a,b=s.semiaxes
                residual=max(residual,float(np.max(np.abs(np.sum(p[:,:2]**2,axis=1)-R*R))),float(np.max(np.abs(p[:,2]-s.slope_x*p[:,0]))),float(np.max(np.abs((p@u/a)**2+(p@v/b)**2-1))))
                axeserr=max(axeserr,abs(float(u@v)),abs(float(u@u)-1),abs(float(v@v)-1))
                clearance=min(clearance,H/2-float(np.max(abs(p[:,2]))))
        return [{"name":"侧面、切平面、椭圆方程残差","actual":residual,"pass":residual<1e-9},{"name":"平面主轴正交误差","actual":axeserr,"pass":axeserr<1e-9},{"name":"截线距离上下端盖","actual":clearance,"pass":clearance>0}]
