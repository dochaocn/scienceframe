"""Reusable cutaway teaching models for a spark-ignition inline four, no manufacturing specification."""
import math
from scienceframe import blender_components as bc, materials as m
from scienceframe.domains.models import set_visible,set_rod_between
from .engine_cycle import SliderCrank,cycle_state

BORE=.64
PISTON_R=.59
PISTON_BOTTOM=.23
PISTON_TOP=.27
HEAD_Z=3.14
VALVE_LIFT=.13
VALVE_THICK=.07
CYL_BOTTOM=1.40
PITCH=1.70
INTAKE=m.hexmat("29D9DF",.18,.37,.19)
COMPRESS=m.hexmat("69A7ED",.11,.41,.13)
HOT=m.hexmat("FF8A2E",.12,.34,.42)
EXHAUST=m.hexmat("ADB5BE",.12,.47,.09)
CASE=m.hexmat("647D95",.78,.40)
LINER=m.hexmat("96ABBD",.89,.32)
SHAFT=m.hexmat("8698AF",.91,.32)
VALVE_IN=m.hexmat("50C7DF",.73,.30)
VALVE_OUT=m.hexmat("DB8B52",.73,.32)
SPARK=m.hexmat("FFF2A0",.05,.33,.80)
COLORS={"intake":INTAKE,"compression":COMPRESS,"power":HOT,"exhaust":EXHAUST}

def _empty(studio,name,loc=(0,0,0)):
    import bpy
    ob=bpy.data.objects.new(name,None);studio.scene.collection.objects.link(ob);ob.location=loc
    return ob

def _section(studio,center,inner,outer,bottom,top,mat,name,half=True):
    """Annular rear-half cutaway (no transparent surface) with smooth inner/outer normals."""
    import bpy
    x,y=center;n=64 if half else 128
    span=math.pi if half else 2*math.pi
    verts=[]
    for i in range(n+1):
        a=span*i/n
        for r,z in ((outer,bottom),(outer,top),(inner,bottom),(inner,top)):
            verts.append((x+r*math.cos(a),y+r*math.sin(a),z))
    faces=[]
    for i in range(n):
        a=4*i;b=a+4
        faces.extend(((a,b,b+1,a+1),(a+2,a+3,b+3,b+2),(a+1,b+1,b+3,a+3),(a,a+2,b+2,b)))
    if half:faces.extend(((0,1,3,2),(4*n,4*n+2,4*n+3,4*n+1)))
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],faces);mesh.update()
    ob=bpy.data.objects.new(name,mesh);studio.scene.collection.objects.link(ob)
    for f in mesh.polygons:f.use_smooth=f.index<4*n and f.index%4<2
    return bc.finish(studio,ob,mat,name)

def _ring_x(studio,center,major,minor,material,name):
    import bpy
    bpy.ops.mesh.primitive_torus_add(major_segments=64,minor_segments=24,location=center,rotation=(0,math.pi/2,0),major_radius=major,minor_radius=minor)
    ob=bpy.context.object
    for f in ob.data.polygons:f.use_smooth=True
    return bc.finish(studio,ob,material,name)

def _font(studio,text,pos,size=.20,mat=m.WHITE):
    import bpy
    data=bpy.data.curves.new("number","FONT");data.body=str(text);data.align_x="CENTER";data.size=size
    ob=bpy.data.objects.new("cylinder "+str(text),data);studio.scene.collection.objects.link(ob);ob.location=pos;ob.rotation_euler=(math.pi/2,0,0)
    return bc.finish(studio,ob,mat,ob.name)

def _material(studio,ob,mat):
    ob.material_slots[0].link="OBJECT";ob.material_slots[0].material=studio.material(mat)

class EngineCylinder:
    """Independent cylinder cutaway, with slider-crank, two ideal valves, spark and gas markers.
    Dimensions are illustration units rather than engineering tolerances."""
    def __init__(self,studio,x,index,kin=SliderCrank()):
        import bpy
        self.studio=studio;self.x=x;self.index=index;self.kin=kin;self.objects=[];self.upper=[];self.lower=[]
        def track(ob,group=None):
            self.objects.append(ob)
            if group is not None:group.append(ob)
            return ob
        # Rear half of liner, casing and a head cap; the omitted front is a cutaway.
        track(_section(studio,(x,0),BORE,.72,CYL_BOTTOM,HEAD_Z,LINER,"cylinder liner"),self.upper)
        track(_section(studio,(x,0),.72,.79,1.66,3.08,CASE,"cylinder block cutaway"),self.upper)
        for z in (1.69,2.35,3.02):
            track(_section(studio,(x,0),.79,.835,z,z+.055,SHAFT,"block rib"),self.upper)
        track(_section(studio,(x,0),.46,.80,HEAD_Z,HEAD_Z+.12,CASE,"cylinder head cutaway"),self.upper)
        # Ports show the rear half of the two passage walls. They are physically disjoint.
        self.valves=[]
        for dx,material,port_name in ((-.28,VALVE_IN,"intake"),(.28,VALVE_OUT,"exhaust")):
            vx=x+dx
            track(_section(studio,(vx,0),.16,.21,HEAD_Z+.04,3.59,material,port_name+" port"),self.upper)
            root=_empty(studio,port_name+" valve",(vx,0,HEAD_Z));self.valves.append(root)
            disk=track(bc.rod(studio,(0,0,-VALVE_THICK),(0,0,0),.185,material,port_name+" valve head"),self.upper);disk.parent=root
            stem=track(bc.rod(studio,(0,0,-.01),(0,0,.59),.048,material,port_name+" valve stem"),self.upper);stem.parent=root
        # Spark plug electrode and insulated body at the front center.
        for a,b,r,mat,n in ((3.06,3.19,.035,SHAFT,"plug electrode"),(3.19,3.50,.09,m.CERAMIC,"plug insulator"),(3.50,3.63,.06,m.STEEL,"plug terminal")):
            track(bc.rod(studio,(x,-.24,a),(x,-.24,b),r,mat,n),self.upper)
        self.spark=track(bc.sphere(studio,(x,-.24,3.035),.095,SPARK,"ignition flash"),self.upper)
        # Piston group: true sliding solid and three dark annular bands.
        self.piston=_empty(studio,"piston assembly")
        for a,b,r,mat,n in ((-.23,.16,PISTON_R,LINER,"piston skirt"),(.16,.27,PISTON_R,m.STEEL,"piston crown"),(.055,.092,PISTON_R+.008,m.RUBBER,"oil ring"),(.125,.16,PISTON_R+.008,m.RUBBER,"compression ring"),(.20,.23,PISTON_R+.008,m.RUBBER,"compression ring")):
            ob=track(bc.rod(studio,(0,0,a),(0,0,b),r,mat,n),self.lower);ob.parent=self.piston
        pin=track(bc.rod(studio,(-.52,0,0),(.52,0,0),.095,SHAFT,"wrist pin"),self.lower);pin.parent=self.piston
        # Crankshaft throws: webs, crank pin and counterweights move as one rigid group.
        self.crank=_empty(studio,"crank throw",(x,0,kin.axis_z))
        for a,b,r,mat,n in ((-.19,.19,.102,SHAFT,"crank pin"),(-.49,-.29,.16,SHAFT,"left journal"),(.29,.49,.16,SHAFT,"right journal")):
            z=kin.radius if n=="crank pin" else 0
            ob=track(bc.rod(studio,(a,0,z),(b,0,z),r,mat,n),self.lower);ob.parent=self.crank
        for sx in (-.26,.26):
            ob=track(bc.rounded_box(studio,(sx,0,kin.radius*.44),(.17,.29,kin.radius+.25),.07,SHAFT,"crank web"),self.lower);ob.parent=self.crank
            ob=track(bc.rounded_box(studio,(sx,0,-.29),(.19,.45,.42),.09,CASE,"counterweight"),self.lower);ob.parent=self.crank
        self.big_eye=track(_ring_x(studio,(0,0,0),.151,.036,m.BRASS,"big end bearing"),self.lower)
        self.small_eye=track(_ring_x(studio,(0,0,0),.117,.019,m.BRASS,"small end bearing"),self.lower)
        self.rod=track(bc.rounded_box(studio,(0,0,0),(.16,.15,kin.rod_length-.26),.045,m.BRASS,"connecting rod"),self.lower)
        # Shared mesh for the gas markers; marker density/color represents gas qualitatively.
        self.gas=[]
        proto=bc.sphere(studio,(x,0,2.95),.043,INTAKE,"gas marker")
        self.gas.append(track(proto,self.upper))
        for i in range(11):
            ob=proto.copy();ob.data=proto.data;studio.scene.collection.objects.link(ob);self.gas.append(track(ob,self.upper))
        self.badge=track(bc.rounded_box(studio,(x,-.86,.30),(.86,.17,.32),.05,CASE,"stroke indicator"))
        track(_font(studio,index,(x,-.958,.17),.28,m.RUBBER))
        self.number=self.objects[-1]

    def update(self,crank_degrees,visible=True,cutaway=True,show_gas=True,show_badge=True):
        from mathutils import Vector
        self.state=cycle_state(crank_degrees,self.index);s=self.state
        a=math.radians(s.phase);cp,pp=self.kin.points(a)
        self.crank.rotation_euler.x=a;self.piston.location=(self.x,0,pp[1])
        A=Vector((self.x,*cp));B=Vector((self.x,*pp))
        self.big_eye.location=A;self.small_eye.location=B;self.rod.location=(A+B)/2
        self.rod.rotation_euler=(B-A).to_track_quat("Z","Y").to_euler()
        self.valves[0].location.z=HEAD_Z-VALVE_LIFT*s.inlet
        self.valves[1].location.z=HEAD_Z-VALVE_LIFT*s.exhaust
        set_visible(self.objects,visible)
        if not visible:return
        set_visible(self.upper,cutaway)
        self.badge.hide_render=not show_badge;self.number.hide_render=not show_badge
        _material(self.studio,self.badge,COLORS[s.stroke])
        top=pp[1]+PISTON_TOP
        gap=HEAD_Z-.105-top
        u=(s.phase%180)/180
        count=max(2,round(12*u)) if s.stroke=="intake" else max(1,round(12*(1-u))) if s.stroke=="exhaust" else 12
        color=COLORS[s.stroke]
        for i,ob in enumerate(self.gas):
            ang=i*2.399963+.22*math.sin(a);rad=.16+.26*((i%3)/2)
            # All marker centers remain in the free chamber; symbols are not a particle simulation.
            hh=(i//3+.5)/4
            ob.location=(self.x+rad*math.cos(ang),-.05+rad*math.sin(ang),top+.058+max(0,gap-.11)*hh)
            # Tiny compressed glyphs keep clear of the head and valve discs at TDC.
            ob.scale=(.72,.72,.72) if gap<.15 else (1,1,1)
            _material(self.studio,ob,color);ob.hide_render=not(cutaway and show_gas and i<count)
        self.spark.hide_render=not(cutaway and show_gas and (s.phase<11 or s.phase>711))

class InlineFourModel:
    """Four connected cylinder models, same axis and rigid phase relationships."""
    def __init__(self,studio,kin=SliderCrank()):
        self.studio=studio;self.kin=kin
        self.xs=[(i-1.5)*PITCH for i in range(4)]
        self.cylinders=[EngineCylinder(studio,x,i+1,kin) for i,x in enumerate(self.xs)]
        self.links=[]
        for a,b in zip(self.xs,self.xs[1:]):
            self.links.append(bc.rod(studio,(a+.48,0,kin.axis_z),(b-.48,0,kin.axis_z),.16,SHAFT,"main shaft journal"))
        end=self.xs[-1]+.47
        self.links.append(bc.rod(studio,(end,0,kin.axis_z),(end+.58,0,kin.axis_z),.16,SHAFT,"output shaft"))
        self.flyroot=_empty(studio,"flywheel",(end+.36,0,kin.axis_z))
        self.fly=[]
        for a,b,r,mat,n in ((-.15,.15,.77,SHAFT,"flywheel"),(-.17,-.15,.82,CASE,"flywheel rim"),(.15,.17,.82,CASE,"flywheel rim"),(.17,.27,.24,m.BRASS,"output hub")):
            ob=bc.rod(studio,(a,0,0),(b,0,0),r,mat,n);ob.parent=self.flyroot;self.fly.append(ob)
        mark=bc.rounded_box(studio,(.18,0,.49),(.035,.11,.37),.018,m.GOLD,"flywheel rotation mark");mark.parent=self.flyroot;self.fly.append(mark)
        self.supports=[bc.rounded_box(studio,(0,.23,.055),(7.18,1.60,.19),.07,m.STAGE,"crankcase base")]
    def update(self,degrees,single=False,cutaway=True,show_gas=True,visible=True,show_badge=True):
        for c in self.cylinders:c.update(degrees,visible and (not single or c.index==1),cutaway,show_gas,show_badge)
        set_visible(self.links+self.fly+self.supports,visible and not single)
        self.flyroot.rotation_euler.x=math.radians(degrees)

class TimingRatioModel:
    """Illustrative two-pulley relationship; not a torque or belt design."""
    def __init__(self,studio,origin=(0,0,0)):
        self.groups=[];self.objects=[]
        x,y,z=origin
        for j,(height,radius) in enumerate(((.9,.47),(3.05,.94))):
            root=_empty(studio,"timing rotor",(x,y,z+height));self.groups.append(root)
            for a,b,r,mat,n in ((-.18,.18,radius,SHAFT,"timing pulley"),(.18,.23,.20,m.BRASS,"hub")):
                ob=bc.rod(studio,(a,0,0),(b,0,0),r,mat,n);ob.parent=root;self.objects.append(ob)
            mark=bc.rounded_box(studio,(.24,0,radius*.62),(.045,.095,radius*.52),.015,m.GOLD,"rotation pointer");mark.parent=root;self.objects.append(mark)
        # Open belt around the two pitch-circle silhouettes. Tangency construction
        # is for conceptual timing visualization only.
        r=.47;R=.94;D=2.15;k=(R-r)/D
        alpha=math.asin(k)
        # in yz projection: right side outer tangent normal (+cos(alpha),-sin(alpha)).
        pts=[]
        for j,a in enumerate([(-alpha)+(-math.pi+2*alpha)*i/80 for i in range(81)]):
            pts.append((x,y+r*math.cos(a),z+.9+r*math.sin(a)))
        for i in range(121):
            a=math.pi+alpha-(math.pi+2*alpha)*i/120
            pts.append((x,y+R*math.cos(a),z+3.05+R*math.sin(a)))
        self.objects.append(bc.wire(studio,pts,.065,m.RUBBER,"timing belt",closed=True))
    def update(self,degrees,visible):
        set_visible(self.objects,visible)
        for j,g in enumerate(self.groups):g.rotation_euler.x=math.radians(degrees/(j+1))
