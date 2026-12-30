"""Native Blender teaching components for reversible mechanical drivetrain visualizations."""
import math
import numpy as np
from scienceframe import blender_components as bc,materials as m
from scienceframe.domains.models import set_visible
from . import SpurGear,GearPair
from .models import GearModel
from .transmission import PAIRS,steady_state

INPUT=m.hexmat("E4B865",.82,.34)
OUTPUT=m.hexmat("4E9FD4",.81,.32)
INACTIVE=m.hexmat("8293A4",.78,.37)
DARK=m.hexmat("344C60",.78,.41)
ACTIVE=m.hexmat("62D8EC",.73,.31,.12)
RING=m.hexmat("DF9C42",.84,.34)
SLEEVE=m.hexmat("C3D3DE",.88,.32)
Z_GEARS=(1.40,3.30)
X_INPUT=-1.20
X_OUTPUT=1.20
HUB_Z=2.35
SHAFT_R=.14
GEAR_BORE=.155
GEAR_THICK=.32

def _empty(studio,name,loc=(0,0,0)):
    import bpy
    ob=bpy.data.objects.new(name,None);studio.scene.collection.objects.link(ob);ob.location=loc;return ob

def _mesh(studio,verts,faces,mat,name,smooth=None):
    import bpy
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],faces);mesh.update()
    ob=bpy.data.objects.new(name,mesh);studio.scene.collection.objects.link(ob)
    for p in mesh.polygons:p.use_smooth=bool(smooth and smooth(p.index))
    return bc.finish(studio,ob,mat,name)

def _set_mat(studio,ob,mat):
    ob.material_slots[0].link="OBJECT";ob.material_slots[0].material=studio.material(mat)

def _ring(studio,inner,outer0,outer1,z0,z1,mat,name,n=128):
    """Annular cylinder or frustum with an actual bore."""
    points=[2*math.pi*i/n for i in range(n)]
    v=[]
    for a in points:
        for r,z in ((outer0,z0),(outer1,z1),(inner,z0),(inner,z1)):
            v.append((r*math.cos(a),r*math.sin(a),z))
    f=[]
    for i in range(n):
        a=i*4;b=(i+1)%n*4
        f.extend(((a,b,b+1,a+1),(a+2,a+3,b+3,b+2),(a+1,b+1,b+3,a+3),(a,a+2,b+2,b)))
    return _mesh(studio,v,f,mat,name,lambda i:i%4<2)

def bored_spur_gear(studio,gear,bore=.155,thickness=.32,material=m.STEEL):
    """Extruded exact teaching outline with a real annular bore."""
    if not 0<bore<gear.root_radius or thickness<=0:raise ValueError("bore inside root radius required")
    outline=gear.outline();n=len(outline);v=[]
    for i,(x,y) in enumerate(outline):
        a=2*math.pi*i/n-math.pi/gear.teeth
        for u,w,z in ((x,y,-thickness/2),(x,y,thickness/2),(bore*math.cos(a),bore*math.sin(a),-thickness/2),(bore*math.cos(a),bore*math.sin(a),thickness/2)):
            v.append((float(u),float(w),float(z)))
    f=[]
    for i in range(n):
        a=4*i;b=4*((i+1)%n)
        f.extend(((a,b,b+1,a+1),(a+2,a+3,b+3,b+2),(a+1,b+1,b+3,a+3),(a,a+2,b+2,b)))
    return _mesh(studio,v,f,material,"bored constant mesh gear",lambda i:i%4==1)

DOG_TEETH=12
DOG_BASE=.29
DOG_TIP=.40
SLEEVE_ROOT=.445
SLEEVE_TIP=.335
SLEEVE_OUTER=.57
SLEEVE_HALF=.29

def dog_profiles(samples_per_tooth=16):
    """Teaching rectangular spline profiles. The sleeve pockets have explicit clearance."""
    n=DOG_TEETH*samples_per_tooth;result=[]
    for i in range(n):
        u=(i%samples_per_tooth)/samples_per_tooth
        dog=DOG_TIP if .31<=u<=.63 else DOG_BASE
        inner=SLEEVE_ROOT if .19<=u<=.75 else SLEEVE_TIP
        result.append((2*math.pi*i/n,dog,inner))
    return result

def _dog_ring(studio,z0,z1,inner,mat,name,sleeve=False,cutaway=False):
    """Axially extruded matched dog or sleeve profile, sleeve has a sector removed for visibility."""
    p=dog_profiles()
    # Open a front-view sector to expose internal dogs and the hub. This is a cutaway.
    if cutaway:p=[p[i%len(p)] for i in range(168,313)]
    v=[]
    for a,d,s in p:
        outer=SLEEVE_OUTER if sleeve else d
        r=s if sleeve else inner
        for rad,z in ((outer,z0),(outer,z1),(r,z0),(r,z1)):
            v.append((rad*math.cos(a),rad*math.sin(a),z))
    f=[];n=len(p)
    for i in range(n-1 if cutaway else n):
        a=4*i;b=4*((i+1)%n)
        f.extend(((a,b,b+1,a+1),(a+2,a+3,b+3,b+2),(a+1,b+1,b+3,a+3),(a,a+2,b+2,b)))
    if cutaway:f.extend(((0,1,3,2),(4*(n-1),4*(n-1)+2,4*(n-1)+3,4*(n-1)+1)))
    return _mesh(studio,v,f,mat,name,lambda i:i%4<2)

class FreeGearModel:
    """Bored gear with independent root angle, dog teeth, cone and synchronized ring."""
    def __init__(self,studio,gear,center,side):
        self.studio=studio;self.side=side;self.root=_empty(studio,"free gear hub",center);self.objects=[]
        self.body=bored_spur_gear(studio,gear,material=INACTIVE)
        self.objects.append(self.body)
        def own(o):o.parent=self.root;self.objects.append(o);return o
        self.body.parent=self.root
        if side==1:
            self.cone=own(_ring(studio,.155,.36,.27,.16,.29,RING,"friction cone"))
            self.dogs=own(_dog_ring(studio,.29,.64,.155,SLEEVE,"low gear dog teeth"))
            self.ring=own(_ring(studio,.35,.48,.48,.23,.29,RING,"synchronizer friction ring"))
        else:
            self.cone=own(_ring(studio,.155,.27,.36,-.29,-.16,RING,"friction cone"))
            self.dogs=own(_dog_ring(studio,-.64,-.29,.155,SLEEVE,"high gear dog teeth"))
            self.ring=own(_ring(studio,.35,.48,.48,-.29,-.23,RING,"synchronizer friction ring"))
        r=gear.pitch_radius
        own(bc.rod(studio,(.49,0,.173),(r*.78,0,.173),.025,m.WHITE,"gear speed marker"))
    def update(self,angle,shaft_angle,visible,active=False,sync=False):
        self.root.rotation_euler.z=angle;set_visible(self.objects,visible)
        self.ring.rotation_euler.z=shaft_angle-angle;self.ring.location.z=-.055*self.side if sync else 0.
        _set_mat(self.studio,self.body,ACTIVE if active else INACTIVE)
        _set_mat(self.studio,self.ring,HOT_RING if sync else RING)
HOT_RING=m.hexmat("FFD06D",.65,.30,.32)

class SynchronizerModel:
    """Shaft-fixed splined hub with matched axially sliding cutaway sleeve."""
    def __init__(self,studio,center):
        self.center=center;self.root=_empty(studio,"synchronizer fixed hub",center);self.objects=[]
        self.hub=_dog_ring(studio,-.24,.24,.145,OUTPUT,"splined fixed hub")
        self.hub.parent=self.root;self.objects.append(self.hub)
        self.sleeve_root=_empty(studio,"axially sliding sleeve");self.sleeve_root.parent=self.root
        # Front-sector cutaway makes the mating teeth visible.
        self.sleeve=_dog_ring(studio,-SLEEVE_HALF,SLEEVE_HALF,.0,SLEEVE,"sliding sleeve",sleeve=True,cutaway=True)
        self.sleeve.parent=self.sleeve_root;self.objects.append(self.sleeve)
        self.mark=bc.rod(studio,(0,.46,.30),(0,.56,.30),.022,m.GOLD,"sleeve speed marker");self.mark.parent=self.sleeve_root;self.objects.append(self.mark)
    def update(self,angle,slide,visible):
        self.root.rotation_euler.z=angle;self.sleeve_root.location.z=slide;set_visible(self.objects,visible)

def _freeze_rigid_meshes(objects):
    """Bake native Blender evaluated modifiers once for rigidly rotating gear meshes."""
    import bpy
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    evaluated=[(o,bpy.data.meshes.new_from_object(o.evaluated_get(dg),preserve_all_data_layers=True,depsgraph=dg)) for o in objects if o.modifiers]
    for o,mesh in evaluated:
        o.modifiers.clear();o.data=mesh

class ConstantMeshModel:
    """Two teaching forward ratios sharing shaft center distance; not a production gearbox."""
    def __init__(self,studio):
        self.studio=studio
        self.input_root=_empty(studio,"input shaft",(X_INPUT,0,0))
        self.output_root=_empty(studio,"output shaft",(X_OUTPUT,0,0))
        self.input=bc.rod(studio,(0,0,.28),(0,0,3.86),SHAFT_R,INPUT,"input shaft");self.input.parent=self.input_root
        self.output=bc.rod(studio,(0,0,.35),(0,0,3.98),SHAFT_R,OUTPUT,"output shaft");self.output.parent=self.output_root
        self.fixed=[];self.free=[]
        for j,pair in enumerate(PAIRS):
            z=Z_GEARS[j]
            g=GearModel(studio,pair.driver,(X_INPUT,0,z),thickness=GEAR_THICK,material=INPUT,mark=m.WHITE)
            self.fixed.append(g)
            self.free.append(FreeGearModel(studio,pair.driven,(X_OUTPUT,0,z),1 if j==0 else -1))
        self.synchro=SynchronizerModel(studio,(X_OUTPUT,0,HUB_Z))
        self.base=bc.rounded_box(studio,(0,0,.05),(5.30,3.25,.20),.08,m.STAGE,"cutaway case base")
        self.ends=[]
        for x in (X_INPUT,X_OUTPUT):
            self.ends.append(bc.rod(studio,(x,0,.19),(x,0,.32),.30,DARK,"shaft bearing seat"))
        self.input_mark=bc.rod(studio,(0,.15,.42),(0,.15,.76),.028,m.WHITE,"input shaft witness mark");self.input_mark.parent=self.input_root
        self.output_mark=bc.rod(studio,(0,.15,3.60),(0,.15,3.90),.028,m.GOLD,"output shaft witness mark");self.output_mark.parent=self.output_root
        _freeze_rigid_meshes([g.body for g in self.fixed]+[self.base])
    def update(self,state,visible=True,focus_output=False,sync=False):
        self.input_root.rotation_euler.z=state.input_angle;self.output_root.rotation_euler.z=state.output_angle
        set_visible([self.input,self.input_mark,self.base,*self.ends],visible and not focus_output)
        set_visible([self.output,self.output_mark],visible)
        for j,pair in enumerate(PAIRS):
            a,b=pair.angles(state.input_angle);g=self.fixed[j]
            g.angle(a);set_visible([g.body,g.hub,g.marker],visible and not focus_output);g.show_pitch(False)
            _set_mat(self.studio,g.body,INPUT if state.gear==j+1 else INACTIVE)
            self.free[j].update(b,state.output_angle,visible,state.gear==j+1,sync and j==1)
        self.synchro.update(state.output_angle,state.sleeve,visible)

class FrictionClutchModel:
    """Friction clutch teaching cutaway. Engine and driven disk rotate independently when open."""
    def __init__(self,studio,center=(0,0,0)):
        self.center=center;self.engine=_empty(studio,"engine flywheel rotator",center);self.driven=_empty(studio,"clutch driven disk",center)
        self.press=_empty(studio,"pressure plate slide");self.press.parent=self.engine;self.objects=[]
        def own(o,parent):o.parent=parent;self.objects.append(o);return o
        own(bc.rod(studio,(0,0,.10),(0,0,.74),.20,INPUT,"engine shaft"),self.engine)
        own(bc.rod(studio,(0,0,.72),(0,0,.94),1.03,INPUT,"flywheel"),self.engine)
        own(bc.rod(studio,(.25,0,.685),(.85,0,.685),.035,m.WHITE,"engine angle marker"),self.engine)
        own(_ring(studio,.20,.91,.91,.945,1.11,DARK,"friction disc lining"),self.driven)
        own(bc.rod(studio,(0,0,1.0),(0,0,2.1),.19,OUTPUT,"transmission input shaft"),self.driven)
        own(bc.rod(studio,(.25,0,1.125),(.84,0,1.125),.032,m.GOLD,"driven disk marker"),self.driven)
        own(_ring(studio,.25,1.00,1.00,1.115,1.32,SLEEVE,"pressure plate"),self.press)
        own(bc.rod(studio,(.31,0,1.335),(.90,0,1.335),.032,m.WHITE,"pressure plate mark"),self.press)
        # Perimeter drive lugs connect cover/pressure plate visually, leaving front open.
        for a in (0,2*math.pi/3,4*math.pi/3):
            own(bc.rod(studio,(1.08*math.cos(a),1.08*math.sin(a),.83),(1.08*math.cos(a),1.08*math.sin(a),1.58),.065,INPUT,"pressure cover lug"),self.engine)
    def update(self,angle,driven_angle,release,visible):
        self.engine.rotation_euler.z=angle;self.driven.rotation_euler.z=driven_angle;self.press.location.z=.26*release;self.driven.location.z=self.center[2]+.07*release
        set_visible(self.objects,visible)

class ReverseIdlerModel:
    """Three ordinary gears demonstrating two direction inversions."""
    def __init__(self,studio):
        self.gear=SpurGear(24,.062);self.pair=GearPair(self.gear,self.gear)
        D=self.pair.center_distance
        self.g=[GearModel(studio,self.gear,(x,0,1.0),thickness=.33,material=mat,mark=m.WHITE) for x,mat in zip((-D,0,D),(INPUT,SLEEVE,OUTPUT))]
        self.ped=bc.rounded_box(studio,(0,0,.10),(5.2,2.8,.22),.08,m.STAGE,"idler stage")
        _freeze_rigid_meshes([g.body for g in self.g]+[self.ped])
    def update(self,a,visible):
        _,b=self.pair.angles(a);_,c=self.pair.angles(b)
        self.ped.hide_render=not visible
        for g,x in zip(self.g,(a,b,c)):
            g.angle(x);set_visible([g.body,g.hub,g.marker],visible);g.show_pitch(False)
