"""Native bpy educational CT visualization. Not a medical device design."""
import math
import numpy as np
from scienceframe import blender_components as bc, materials as m
from scienceframe.domains.models import set_visible

def annulus(studio,inner,outer,depth,center,material,name):
    import bpy
    if not (0<inner<outer and depth>0):raise ValueError("annulus dimensions")
    N=128
    verts=[(r*math.cos(t),y,r*math.sin(t)) for r,y in ((outer,-depth/2),(inner,-depth/2),(outer,depth/2),(inner,depth/2)) for t in np.arange(N)*2*np.pi/N]
    faces=[]
    for i in range(N):
        j=(i+1)%N
        faces.extend([(i,j,N+j,N+i),(2*N+i,3*N+i,3*N+j,2*N+j),(i,2*N+i,2*N+j,j),(N+i,N+j,3*N+j,3*N+i)])
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],faces);mesh.update()
    ob=bpy.data.objects.new(name,mesh);studio.scene.collection.objects.link(ob);ob.location=center
    # Mechanical rim curvature smooth; front/back remain planar.
    for f in mesh.polygons:f.use_smooth=(f.index%4>=2)
    return bc.finish(studio,ob,material,name)

def gray_panel(studio,data,center,size,maximum=1.,name="computed attenuation map"):
    """A real planar Blender mesh with grayscale bins sampled from numerical data.
    Array row 0 maps to negative Y. No clinical intensity/window calibration.
    """
    import bpy
    a=np.array(data,float)
    if a.ndim!=2 or min(a.shape)<1 or maximum<=0 or not np.isfinite(a).all():raise ValueError("finite 2d data")
    ny,nx=a.shape
    w,h=size
    if min(w,h)<=0:raise ValueError("positive image dimensions")
    # Grid vertices shared; a material per quantized grayscale bin.
    verts=[(-w/2+w*i/nx,-h/2+h*j/ny,0) for j in range(ny+1) for i in range(nx+1)]
    faces=[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(ny) for i in range(nx)]
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],faces);mesh.update()
    ob=bpy.data.objects.new(name,mesh);studio.scene.collection.objects.link(ob);ob.location=center
    for j in range(16):
        v=.008+.91*(j/15)**2
        mesh.materials.append(studio.material(m.Material((v,v,v),0,.9,.45)))
    bins=np.rint(np.clip(a/maximum,0,1)*15).astype(int).ravel()
    for poly,j in zip(mesh.polygons,bins):poly.material_index=int(j)
    return studio.native(ob)

class GantryModel:
    """Conceptual rotating source/detector, opaque shell removable for teaching."""
    def __init__(self,studio):
        import bpy
        self.center=(0.,0.,2.28)
        self.housing=[annulus(studio,1.54,2.09,.82,self.center,m.CERAMIC,"CT gantry outer shell"),
                      annulus(studio,1.43,1.535,.90,self.center,m.STEEL,"bore liner"),
                      annulus(studio,1.56,1.61,.035,(0,-.435,2.28),m.hexmat("669EAF",.35,.38),"front decorative ring")]
        mod=self.housing[0].modifiers.new("Soft housing edges","BEVEL");mod.width=.035;mod.segments=8
        norm=self.housing[0].modifiers.new("Surface normals","WEIGHTED_NORMAL");norm.keep_sharp=True
        self.internal=[annulus(studio,1.70,2.06,.26,(0,.30,2.28),m.STEEL,"rotating support ring")]
        self.housing.append(bc.rounded_box(studio,(1.68,-.457,2.92),(.27,.07,.19),.025,m.RUBBER,"status display"))
        self.housing.append(bc.rounded_box(studio,(1.68,-.50,2.92),(.18,.015,.055),.006,m.ACCENT_CYAN,"status indicator"))
        self.base=[bc.rounded_box(studio,(0,.04,.33),(4.28,1.35,.54),.12,m.BASE,"machine plinth"),
                   bc.rounded_box(studio,(0,-1.74,.65),(1.05,1.23,1.20),.14,m.CERAMIC,"table pedestal"),
                   bc.rounded_box(studio,(0,-.72,1.48),(1.13,4.7,.14),.04,m.RUBBER,"patient couch")]
        self.rotor=bpy.data.objects.new("source detector assembly",None);studio.scene.collection.objects.link(self.rotor)
        self.rotor.location=self.center
        self.moving=[]
        source=bc.rounded_box(studio,(0,-.08,1.83),(.51,.38,.36),.06,m.BRASS,"X-ray source housing")
        source.parent=self.rotor;self.moving.append(source)
        n=15
        for j in range(n):
            t=(j-(n-1)/2)*.057
            x=1.79*math.sin(t);z=-1.79*math.cos(t)
            ob=bc.rounded_box(studio,(x,-.08,z),(.092,.34,.17),.012,m.CYAN,"detector tile")
            ob.rotation_euler.y=-t;ob.parent=self.rotor;self.moving.append(ob)
            if j%2==0:
                ray=bc.rod(studio,(0,-.08,1.61),(x,-.08,z+.095),.012,m.GOLD,"illustrative X-ray path")
                ray.parent=self.rotor;self.moving.append(ray)
        self.patient=[]
        def ell(pos,scale,color,name):
            ob=bc.sphere(studio,pos,1,color,name);ob.scale=scale;self.patient.append(ob)
        skin=m.hexmat("E9B99A",0,.64)
        cloth=m.hexmat("76B1CA",.04,.63)
        ell((0,.92,1.86),(.34,.42,.29),skin,"head")
        ell((0,.51,1.83),(.20,.25,.18),skin,"neck")
        ell((0,-.26,1.82),(.52,.80,.27),cloth,"torso")
        ell((0,-.96,1.79),(.40,.40,.22),cloth,"pelvis")
        for x in (-.25,.25):
            ell((x,-1.62,1.73),(.19,.70,.15),cloth,"leg")
        for x in (-.56,.56):
            ell((x,-.27,1.77),(.12,.64,.12),skin,"arm")
        self.patient_start=[ob.location.copy() for ob in self.patient]
        self.couch=self.base[-1];self.couch_start=self.couch.location.copy()
    def update(self,angle,visible=True,cutaway=False,table=0.):
        set_visible(self.housing,visible and not cutaway)
        set_visible(self.internal,visible and cutaway)
        set_visible(self.moving,visible and cutaway)
        set_visible(self.base+self.patient,visible)
        self.rotor.rotation_euler.y=angle
        for ob,pos in zip(self.patient,self.patient_start):ob.location=(pos.x,pos.y+table,pos.z)
        p=self.couch_start;self.couch.location=(p.x,p.y+table,p.z)
