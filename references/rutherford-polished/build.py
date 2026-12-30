import bpy, math, os, sys, time
from mathutils import Vector, Matrix, Quaternion
from math import sin,cos,pi
from pathlib import Path
OUT=Path.cwd()
FPS=24; SEC=176; END=FPS*SEC
SAMPLE=True
def remap(t):return float(np.interp(t,[0,11.96,12.4,21.66,21.7,26.65,27.1,32.8,33.12,40.05,44],[0,24,55.8,67.9,68,83,85,100,102,119,127]))
def f(t):return int((remap(t) if SAMPLE else t)*FPS)+1
def V(*v):return Vector(v)
def key(obj,prop,t,value):
    setattr(obj,prop,value);obj.keyframe_insert(data_path=prop,frame=f(t))
def keys(obj,prop,values):
    for t,v in values:key(obj,prop,t,v)
def lin(obj,prop=None):
    if obj.animation_data and obj.animation_data.action:
        for fc in obj.animation_data.action.fcurves:
            if prop is None or fc.data_path==prop:
                for k in fc.keyframe_points:k.interpolation='LINEAR'
def mat(name,col,metal=0,rough=.4,emission=0):
    m=bpy.data.materials.new(name);m.diffuse_color=(*col,1);m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(*col,1);bs.inputs['Metallic'].default_value=metal;bs.inputs['Roughness'].default_value=rough
    if emission:bs.inputs['Emission Color'].default_value=(*col,1);bs.inputs['Emission Strength'].default_value=emission
    return m
def assign(o,m):o.data.materials.append(m);return o
def smooth(o):
    if o.type=='MESH':
        for p in o.data.polygons:p.use_smooth=True
    return o
def cube(name,loc,dims,ma,bevel=0.05):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=dims;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);assign(o,ma)
    if bevel:mod=o.modifiers.new('Precision bevel','BEVEL');mod.width=bevel;mod.segments=8
    mod=o.modifiers.new('Weighted normals','WEIGHTED_NORMAL');mod.keep_sharp=True
    return o
def mesh(name,verts,faces,ma):
    me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update();o=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(o);assign(o,ma);smooth(o);return o
def empty(name,loc=(0,0,0)):
    o=bpy.data.objects.new(name,None);bpy.context.collection.objects.link(o);o.location=loc;return o
def parent(o,par):
    o.parent=par;return o
def sphere(name,loc,r,ma,par=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=40,radius=r,location=loc);o=bpy.context.object;o.name=name;assign(o,ma);smooth(o)
    if par:o.parent=par
    return o
def tube(name,points,r,ma,par=None):
    cr=bpy.data.curves.new(name,'CURVE');cr.dimensions='3D';cr.resolution_u=3;cr.bevel_depth=r;cr.bevel_resolution=5;cr.resolution_u=1
    sp=cr.splines.new('POLY');sp.points.add(len(points)-1)
    for p,v in zip(sp.points,points):p.co=(*v,1)
    o=bpy.data.objects.new(name,cr);bpy.context.collection.objects.link(o);assign(o,ma)
    if par:o.parent=par
    return o
def arrow(name,org,vec,ma,par=None,r=.027):
    org,vec=Vector(org),Vector(vec);L=vec.length;d=vec.normalized();e=empty(name,org);e.rotation_mode='QUATERNION';e.rotation_quaternion=d.to_track_quat('Z','Y')
    if par:e.parent=par
    head=min(.19,L*.28);shaft=L-head
    bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=r,depth=shaft,location=(0,0,shaft/2));o=bpy.context.object;o.name=name+' shaft';o.parent=e;assign(o,ma);smooth(o)
    bpy.ops.mesh.primitive_cone_add(vertices=64,radius1=r*2.7,radius2=0,depth=head,location=(0,0,shaft+head/2));o=bpy.context.object;o.name=name+' head';o.parent=e;assign(o,ma);smooth(o)
    return e
def appear(o,a,b,c=None,d=None):
    arr=[(0,(.001,)*3),(a,(.001,)*3),(b,(1,1,1))]
    if c is not None:arr += [(c,(1,1,1)),(d,(.001,)*3)]
    keys(o,'scale',arr)
def look(obj,at):
    obj.rotation_euler=(Vector(at)-obj.location).to_track_quat('-Z','Y').to_euler()
def text(name,body,loc,size,ma,rot=None,par=None,billboard=False):
    cu=bpy.data.curves.new(name,'FONT');cu.body=body;cu.align_x='CENTER';cu.align_y='CENTER';cu.size=size;cu.extrude=.002;cu.bevel_depth=.001
    o=bpy.data.objects.new(name,cu);bpy.context.collection.objects.link(o);o.location=loc;assign(o,ma)
    if par:o.parent=par
    if rot is not None:o.rotation_mode='QUATERNION';o.rotation_quaternion=rot
    if billboard:
        con=o.constraints.new('COPY_ROTATION');con.target=cam;con.target_space='WORLD';con.owner_space='WORLD'
    return o
import numpy as np,json
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
s=bpy.context.scene;s.render.engine='BLENDER_EEVEE_NEXT';s.render.resolution_x=1920;s.render.resolution_y=1080;s.render.resolution_percentage=100;s.render.fps=FPS;s.frame_start=1;s.frame_end=END
s.world.use_nodes=True;s.world.node_tree.nodes['Background'].inputs[0].default_value=(.025,.052,.095,1);s.world.node_tree.nodes['Background'].inputs[1].default_value=.38;s.view_settings.view_transform='AgX'
stage=mat('Dark slate',(.018,.032,.055),.15,.52)
base=mat('Machined steel pedestal',(.036,.066,.095),.4,.3)
steel=mat('Brushed steel',(.25,.36,.47),.78,.25)
gold=mat('Metallic gold foil',(.88,.52,.075),.75,.25,.18)
detector=mat('Zinc sulfide screen',(.18,.37,.56),.2,.42)
rim=mat('Detector edge',(.05,.14,.22),.64,.3)
cyan=mat('Forward alpha trail',(.045,.69,.92),.16,.25,1.3)
near_col=mat('Deflected alpha trail',(.96,.64,.08),.2,.25,1.4)
back_col=mat('Backscattered alpha trail',(.94,.16,.38),.16,.24,1.7)
proton=mat('Positive proton',(.66,.035,.05),.35,.29)
neutron=mat('Neutral neutron',(.065,.24,.58),.34,.29)
alpha_p=mat('Alpha proton',(.97,.22,.11),.40,.22,.4)
alpha_n=mat('Alpha neutron',(.13,.46,.95),.4,.23,.25)
white=mat('Etched lettering',(.9,.97,1),.1,.35,.18)
force=mat('Repulsive force',(.93,.10,.27),.16,.27,1.5)
dat=mat('Datum',(.036,.14,.19),.1,.6,.4)
floor=cube('Dark laboratory ground',(0,0,-.20),(200,200,.35),stage,.04)
macro=empty('Experiment apparatus')
micro=empty('Microscopic scattering plane')
# Visibility switches between physically separate model groups, never via a moving zoom.
def hard_visible(o,segments):
 keys(o,'scale',[(t,((1.,1.,1.) if v else (.001,.001,.001))) for t,v in segments])
 for fc in o.animation_data.action.fcurves:
  for q in fc.keyframe_points:q.interpolation='CONSTANT'
hard_visible(macro,[(0,True),(11.96,False)])
hard_visible(micro,[(0,False),(11.96,True)])
# Cylinder with axis aligned to X, used in the physical collimator.
def cyl(name,loc,r,depth,ma,par=None,rot=(0,pi/2,0),verts=128):
 bpy.ops.mesh.primitive_cylinder_add(vertices=verts,radius=r,depth=depth,location=loc,rotation=rot)
 o=bpy.context.object;o.name=name;assign(o,ma);smooth(o);o.parent=par
 # Subtle edge radius for machined cylinders; preserve outside dimensions.
 mod=o.modifiers.new('Machined edge radius','BEVEL');mod.width=min(.018,depth*.15,r*.10);mod.segments=8;mod.harden_normals=True
 wn=o.modifiers.new('Weighted normals','WEIGHTED_NORMAL');wn.keep_sharp=True
 return o
def alpha(name,loc,par,scale=1.0):
 g=empty(name,loc);g.parent=par;g.scale=(scale,)*3
 # Two protons and two neutrons as a schematic helium nucleus; not four independent projectiles.
 for j,(xyz,ma) in enumerate([((-.070,-.065,.045),alpha_p),((.073,.065,.045),alpha_p),((.073,-.067,-.045),alpha_n),((-.070,.065,-.045),alpha_n)]):
  sphere(name+' nucleon '+str(j),xyz,.095,ma,g)
 return g
# Source, lead collimator and gold sheet.
cube('Source pedestal',(-4.30,0,.33),(1.6,1.25,.6),base,.12).parent=macro
cube('Collimator support',(-4.30,0,1.0),(1.13,.7,.76),base,.08).parent=macro
cyl('Lead alpha source',(-4.28,0,1.62),.52,1.15,steel,macro)
cyl('Source face aperture',(-3.685,0,1.62),.22,.025,rim,macro)
cyl('Source hollow center',(-3.665,0,1.62),.105,.025,base,macro)
# gold foil deliberately thin, thicker than physical scale for visibility.
cube('Gold foil sheet',(0,0,1.55),(.055,1.78,1.86),gold,.012).parent=macro
for y in [-.97,.97]:cube('Foil upright',(0,y,1.53),(.16,.11,2.02),steel,.025).parent=macro
for z in [.59,2.52]:cube('Foil frame',(0,0,z),(.17,2.03,.09),steel,.025).parent=macro
cube('Foil holder base',(0,0,.24),(.72,2.19,.4),base,.08).parent=macro
# Curved fluorescent screen with an open front (cutaway).
def arc_panel(name,a0,a1,r0,r1,z0,z1,ma,par,n=60):
 vs=[]
 for i in range(n+1):
  a=a0+(a1-a0)*i/n
  for r,z in [(r0,z0),(r1,z0),(r1,z1),(r0,z1)]:
   vs.append((r*cos(a),r*sin(a),z))
 fs=[]
 for i in range(n):
  for j in range(4):fs.append((4*i+j,4*(i+1)+j,4*(i+1)+(j+1)%4,4*i+(j+1)%4))
 fs.extend([(0,1,2,3),(4*n+3,4*n+2,4*n+1,4*n)])
 o=mesh(name,vs,fs,ma);o.parent=par
 for i,p in enumerate(o.data.polygons):p.use_smooth=(i<4*n and i%4 in (1,3))
 return o
a0,a1=math.radians(-12),math.radians(176)
arc_panel('Screen backing',a0,a1,3.22,3.35,.66,2.53,rim,macro,180)
arc_panel('Fluorescent detection surface',a0,a1,3.19,3.225,.81,2.4,detector,macro,180)
for z in [.68,2.48]:
 tube('Detector support track',[(3.28*cos(a),3.28*sin(a),z) for a in np.linspace(a0,a1,200)],.046,steel,macro)
for deg in range(0,171,15):
 a=math.radians(deg);tube('Detector segment',[(3.185*cos(a),3.185*sin(a),.81),(3.185*cos(a),3.185*sin(a),2.4)],.013,rim,macro)
for deg in [0,45,90,135,175]:
 a=math.radians(deg);cube('Detector pedestal',(3.28*cos(a),3.28*sin(a),.35),(.36,.36,.70),base,.06).parent=macro
# start paths at source aperture, rays spread to the foil; illustrative representative trajectories.
def reveal_path(name,pts,start,end,ma,par,r=.025):
 o=tube(name,pts,r,ma,par);c=o.data
 for t,v in [(0,0),(max(0,start-.01),0),(end,1)]:
  c.bevel_factor_end=v;c.keyframe_insert(data_path='bevel_factor_end',frame=f(t))
 for fc in c.animation_data.action.fcurves:
  for p in fc.keyframe_points:p.interpolation='LINEAR'
 return o
def macro_path(i,y,z,deg,start,length,ma):
 a=math.radians(deg);end=(3.175*cos(a),3.175*sin(a),z)
 # trajectories cross thin foil before deviating, not bouncing off the foil surface.
 v0=np.array([-3.60,0,1.62]);v1=np.array([-.12,y,z]);v2=np.array([.08,y,z]);v3=np.array(end)
 pts=[tuple(v0+(v1-v0)*q) for q in np.linspace(0,1,15)]
 pts += [tuple(v1+(v2-v1)*q) for q in np.linspace(0,1,4)[1:]]
 pts += [tuple(v2+(v3-v2)*q) for q in np.linspace(0,1,18)[1:]]
 path=reveal_path('Macro field line track '+str(i),pts,start,start+length,ma,macro,.023)
 p=alpha('Experimental alpha '+str(i),pts[0],macro,.54)
 # particle visibility independent of root scale.
 keys(p,'scale',[(0,(.001,)*3),(max(0,start-.04),(.001,)*3),(start,(.54,)*3),(start+length,(.54,)*3),(start+length+.12,(.001,)*3)])
 arr=np.array(pts);dist=np.r_[0,np.cumsum(np.linalg.norm(np.diff(arr,axis=0),axis=1))]
 for u in np.linspace(0,dist[-1],32):
  q=np.array([np.interp(u,dist,arr[:,j]) for j in range(3)])
  key(p,'location',start+length*u/dist[-1],tuple(q))
 lin(p,'location')
 flash=sphere('Detector flash '+str(i),(end[0]*.994,end[1]*.994,end[2]),.10,ma,macro)
 keys(flash,'scale',[(0,(.001,)*3),(start+length-.06,(.001,)*3),(start+length,(1.5,)*3),(start+length+.18,(.8,)*3),(11.94,(.8,)*3)])
 return path
for i,(y,z,deg,t,d,ma) in enumerate([
 (-.23,1.48,-5,2.2,2.55,cyan),(.22,1.75,4,2.75,2.55,cyan),(.43,1.35,12,3.3,2.55,cyan),(-.47,1.95,-9,3.75,2.55,cyan),(.62,1.61,53,5.1,2.85,near_col),(.05,1.88,164,7.4,3.1,back_col)]):
 macro_path(i,y,z,deg,t,d,ma)
# Micro model: a tiny positive nucleus within a much larger scattering plane.
Z=1.80
nuc=empty('Gold nucleus',(0,0,Z));nuc.parent=micro
# Small 3D central cluster (not a literal nucleon count).
nucleons=[(0,0,0),(.18,0,0),(-.18,0,0),(0,.18,0),(0,-.18,0),(0,0,.18),(0,0,-.18),(.115,.115,.115),(-.115,-.115,.115),(-.115,.115,-.115),(.115,-.115,-.115)]
for j,loc in enumerate(nucleons):sphere('Nucleus bead '+str(j),loc,.14,proton if j%2==0 else neutron,nuc)
# Ground/reference ring around nucleus: clean spatial guide only, not the atom boundary.
for rad in [1.1,2.0,3.0]:
 tube('Datum radius '+str(rad),[(rad*cos(a),rad*sin(a),Z-.035) for a in np.linspace(0,2*pi,180)],.010,dat,micro)
for x in range(0):
 tube('Datum baseline '+str(x),[(x,-3.2,.05),(x,-3.05,.05)],.01,dat,micro)
# Numerically integrate repulsive inverse-square force for three trajectories, common incident energy.
# Simulation units are normalized (no implied physical distance/time). 
K=2.65; E=3.5
def scatter(b):
 r=np.array([-4.75,b],float);v=np.array([math.sqrt(2*(E-K/np.linalg.norm(r))),0.0])
 dt=.008;pts=[];vel=[]
 for i in range(4000):
  pts.append(r.copy());vel.append(v.copy())
  a=K*r/np.linalg.norm(r)**3;vhalf=v+a*dt/2;r=r+vhalf*dt
  anew=K*r/np.linalg.norm(r)**3;v=vhalf+anew*dt/2
  if i>60 and (r[0]>4.75 or r[0]<-4.75 or abs(r[1])>3.05):break
 return np.asarray(pts),np.asarray(vel)
tracks=[]
for name,b,t0,t1,ma in [('Far',-2.25,21.7,26.65,cyan),('Near',.78,27.10,32.8,near_col),('Nearly head-on',.045,33.12,40.05,back_col)]:
 rr,vv=scatter(b)
 # decimate to 75 animation keys, with uniform simulated time, retaining speed change.
 inds=np.linspace(0,len(rr)-1,90).astype(int);r=rr[inds]
 v=vv[inds]
 pts=[(float(a),float(b),Z) for a,b in r]
 dist=np.r_[0,np.cumsum(np.linalg.norm(np.diff(r,axis=0),axis=1))];frac=dist/dist[-1]
 time=np.linspace(t0,t1,len(pts))
 # show a complete, physically curved trail as the particle travels.
 path=tube(name+' trajectory field line',pts,.025,ma,micro)
 for t,x in [(0,0),(t0,0)]+list(zip(time,frac)):
  path.data.bevel_factor_end=float(x);path.data.keyframe_insert('bevel_factor_end',frame=f(t))
 for fc in path.data.animation_data.action.fcurves:
  for p in fc.keyframe_points:p.interpolation='LINEAR'
 p=alpha(name+' alpha',pts[0],micro,1.0)
 pre=12.4 if name=='Far' else t0
 keys(p,'scale',[(0,(.001,)*3),(pre-.09,(.001,)*3),(pre,(1,)*3),(t1,(1,)*3),(t1+.16,(.001,)*3)])
 for t,pos in zip(time,pts):key(p,'location',float(t),pos)
 lin(p,'location')
 # Velocity arrow moves with particle; force arrow's direction points radially away from the nucleus.
 va=arrow(name+' velocity arrow',(pts[0]),(1,0,0),ma,micro,.022)
 fa=arrow(name+' force arrow',(pts[0]),(1,0,0),force,micro,.025)
 for o in [va,fa]:
  key(o,'scale',0,(.001,)*3);key(o,'scale',t0-.09,(.001,)*3)
 for t,pos,vel in zip(time,pts,v):
  if name=='Nearly head-on' and t>t1-.04:pass
  vel3=Vector((float(vel[0]),float(vel[1]),0));rad=Vector((pos[0],pos[1],0));direction=rad.normalized()
  for o,w,L in [(va,vel3.normalized(),max(.16,min(.85,vel3.length/3*.82))),(fa,direction,max(.12,min(1.23,1.07/rad.length**2)))]:
   key(o,'location',float(t),pos)
   key(o,'rotation_quaternion',float(t),w.to_track_quat('Z','Y'))
   key(o,'scale',float(t),(L,L,L))
 for o in [va,fa]:
  key(o,'scale',t1+.10,(.001,)*3);lin(o,'location');lin(o,'scale')
 # final arrowhead shows outgoing direction and all prior paths.
 v3=Vector((float(v[-1,0]),float(v[-1,1]),0)).normalized()
 end=Vector(pts[-1]);ar=arrow(name+' outgoing direction',end-v3*.22,v3*.23,ma,micro,.029)
 keys(ar,'scale',[(0,(.001,)*3),(t1-.09,(.001,)*3),(t1,(1,)*3)])
 tracks.append(dict(name=name,b=b,t0=t0,t1=t1,pts=pts,time=time.tolist(),min_r=float(np.min(np.linalg.norm(rr,axis=1))),min_speed=float(np.min(np.linalg.norm(vv,axis=1))),end_v=vv[-1].tolist()))
# Camera: wide experiment -> spatial relation at the microscopic level -> track plan.
bpy.ops.object.camera_add();cam=bpy.context.object;s.camera=cam
cam.data.type='ORTHO';cam.data.clip_start=.1;cam.data.clip_end=280
for t,loc,target,ortho_size in [(0,(5.8,-11,8.2),(-.40,.35,1.30),11.9),(11.96,(0,-8.8,8.5),(-.10,0,1.5),11.0),(21.70,(0,-6.5,13.2),(0,0,1.35),11.2)]:
 cam.location=loc;look(cam,target)
 cam.keyframe_insert('location',frame=f(t));cam.keyframe_insert('rotation_euler',frame=f(t))
 cam.data.ortho_scale=ortho_size;cam.data.keyframe_insert('ortho_scale',frame=f(t))
for ob in (cam,cam.data):
 for fc in ob.animation_data.action.fcurves:
  for k in fc.keyframe_points:k.interpolation='CONSTANT'
exec(Path('extra.py').read_text())
# Scene lights support editable Blender preview (OpenGL rendition also has physically shaded studio lighting).
def area(name,location,energy,size,target):
 bpy.ops.object.light_add(type='AREA',location=location);ob=bpy.context.object;ob.name=name;ob.data.energy=energy;ob.data.shape='DISK';ob.data.size=size;look(ob,target)
area('Studio key',(.3,6,8),1600,6,(0,0,1.3))
area('Blue rim',(2,-6,5.6),1100,5,(0,0,1.5))
area('Warm fill',(-4.5,1,5),600,4,(0,0,1.3))
Path('tracks.json').write_text(json.dumps(tracks,ensure_ascii=False,indent=2))
s.frame_set(1);bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'rutherford-full.blend'))
for t in tracks:print('scattering',t['name'],'minimum r',t['min_r'],'minimum speed',t['min_speed'],'outgoing v',t['end_v'],flush=True)
