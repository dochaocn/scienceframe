import bpy,numpy as np,json,time,os
from pathlib import Path
from mathutils import Vector
s=bpy.context.scene
d=Path('gl_geometry');d.mkdir(exist_ok=True)
objects=[o for o in s.objects if o.type in ('MESH','CURVE','FONT') and o.data.materials and o.data.materials[0]]
objects.sort(key=lambda o:o.name)
N=len(objects);F=s.frame_end
model=np.empty((F,N,4,4),dtype=np.float32)
factors=np.ones((F,N),dtype=np.float32)
vp=np.empty((F,4,4),dtype=np.float32);eyes=np.empty((F,3),dtype=np.float32)
for frame in range(1,F+1):
 s.frame_set(frame)
 dg=bpy.context.evaluated_depsgraph_get();c=s.camera.evaluated_get(dg)
 view=np.array(c.matrix_world.inverted(),dtype=np.float32);pr=np.array(c.calc_matrix_camera(dg,x=1280,y=720),dtype=np.float32)
 vp[frame-1]=pr@view;eyes[frame-1]=tuple(c.matrix_world.translation)
 for i,o in enumerate(objects):
  eo=o.evaluated_get(dg);model[frame-1,i]=np.array(eo.matrix_world,dtype=np.float32)
  if o.type=='CURVE':factors[frame-1,i]=o.data.bevel_factor_end
 if frame%120==0: print('frames',frame,flush=True)
np.savez_compressed(d/'animation.npz',models=model,factors=factors,vp=vp,eyes=eyes)
s.frame_set(F)
meta=[]
for i,o in enumerate(objects):
 # Full evaluated bevel geometry; animation factor later clips along the real centerline.
 dynamic=o.type=='CURVE' and factors[:,i].min()<.999
 if dynamic:
  o.data.animation_data_clear();o.data.bevel_factor_start=0;o.data.bevel_factor_end=1
for o in objects:
 if o.type=='CURVE':
  for sp in o.data.splines:sp.use_smooth=True
bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()
for i,o in enumerate(objects):
 eo=o.evaluated_get(dg);me=eo.to_mesh()
 me.calc_loop_triangles()
 dynamic=o.type=='CURVE' and factors[:,i].min()<.999
 a=[]
 for tri in me.loop_triangles:
  for lidx in tri.loops:
   loop=me.loops[lidx];v=me.vertices[loop.vertex_index]
   try:n=me.corner_normals[lidx].vector
   except Exception:n=v.normal
   a.append([*v.co,*n,0.])
 arr=np.asarray(a,dtype='f4')
 # Continuous analytic rounded-box normals remove bands at bevel edges.
 if o.type=='MESH' and len(o.data.vertices)==8 and len(arr):
  mods=[m for m in o.modifiers if m.type=='BEVEL']
  if mods:
   P=arr[:,:3].astype('f8');lo=P.min(0);hi=P.max(0);center=(hi+lo)/2;half=(hi-lo)/2
   radius=min(float(mods[0].width),float(half.min())*.999)
   inner=np.maximum(half-radius,0.)
   q=P-center-np.clip(P-center,-inner,inner)
   norms=np.linalg.norm(q,axis=1);valid=norms>1e-7
   arr[valid,3:6]=q[valid]/norms[valid,None]

 if len(arr)==0:
  meta.append({'name':o.name,'count':0});eo.to_mesh_clear();continue
 if dynamic:
  pts=[]
  for sp in o.data.splines:
   if sp.type=='POLY':pts.extend([np.array(p.co[:3],dtype='f4') for p in sp.points])
  pts=np.array(pts,dtype='f4')
  if len(pts)>1:
   ab=pts[1:]-pts[:-1];ln=np.linalg.norm(ab,axis=1);cum=np.r_[0,np.cumsum(ln)];P=arr[:,:3]
   # Nearest centerline segment, computed in bounded blocks.
   for start in range(0,len(P),1000):
    q=P[start:start+1000,None,:]-pts[:-1][None,:,:]
    v=np.clip((q*ab[None,:,:]).sum(axis=2)/np.maximum(ln[None,:]**2,1e-9),0,1)
    dist=((q-v[:,:,None]*ab[None,:,:])**2).sum(axis=2)
    idx=np.argmin(dist,axis=1)
    arr[start:start+len(idx),6]=(cum[idx]+v[np.arange(len(idx)),idx]*ln[idx])/max(cum[-1],1e-7)
 ma=o.data.materials[0]
 bs=ma.node_tree.nodes.get('Principled BSDF') if ma.use_nodes else None
 col=list(bs.inputs['Base Color'].default_value[:3]) if bs else list(ma.diffuse_color[:3])
 met=float(bs.inputs['Metallic'].default_value) if bs else 0
 rough=float(bs.inputs['Roughness'].default_value) if bs else .45
 emi=float(bs.inputs['Emission Strength'].default_value) if bs else 0
 # render the enormous background stage as a regular mesh; field lines and tiny labels don't cast shadows.
 shadow=not any(k in o.name.lower() for k in ('field line','direction','label','component','resultant','motion','velocity','lorentz','force','current','electron','datum','tick'))
 arr.tofile(d/f'{i:03}.bin')
 meta.append(dict(name=o.name,count=len(arr),color=col,metal=met,rough=rough,emission=emi,dynamic=bool(dynamic),shadow=shadow))
 eo.to_mesh_clear()
(d/'meta.json').write_text(json.dumps(meta));print('meshes',len(meta),'triangles',sum(m.get('count',0)//3 for m in meta),flush=True)
