from pathlib import Path
import numpy as np,json
G=Path('gl_geometry');meta=json.loads((G/'meta.json').read_text());an=np.load(G/'animation.npz');M=an['models'];fac=an['factors']
names=[x['name'] for x in meta]
norm=np.linalg.norm(M[:,:,:3,:3],axis=(2,3))
visible=norm>.027
radii={}
for i,n in enumerate(names):
 if 'nucleon' in n or 'bead' in n or 'electron' in n or 'density sample' in n or n=='Exaggerated small nucleus':
  p=np.fromfile(G/f'{i:03}.bin',np.float32).reshape(-1,7)[:,:3]
  radii[i]=np.linalg.norm(p,axis=1).max()
def gap(a,b):
 ai=[i for i,n in enumerate(names) if a(n)];bi=[i for i,n in enumerate(names) if b(n)]
 result=(1e9,None)
 for i in ai:
  for j in bi:
   mask=visible[:,i]&visible[:,j]
   if not np.any(mask):continue
   fr=np.flatnonzero(mask)
   g=np.linalg.norm(M[fr,i,:3,3]-M[fr,j,:3,3],axis=1)-(radii[i]*norm[fr,i]/np.sqrt(3)+radii[j]*norm[fr,j]/np.sqrt(3))
   k=np.argmin(g)
   if g[k]<result[0]:result=(float(g[k]),(names[i],names[j],int(fr[k])))
 return result
for name,a,b in [
 ('scatter alpha vs clustered nucleus',lambda n: any(n.startswith(s) for s in ['Far alpha nucleon','Near alpha nucleon','Nearly head-on alpha nucleon']),lambda n:n.startswith('Nucleus bead')),
 ('head-on energy alpha vs nucleus',lambda n:n.startswith('Head-on alpha energy nucleon'),lambda n:n.startswith('Energy nucleus bead')),
 ('diffuse alpha vs density markers',lambda n:n.startswith('Diffuse incoming alpha nucleon'),lambda n:n.startswith('Volume positive density sample') or n.startswith('Embedded electron'))]:
 r,where=gap(a,b);print(name,round(r,5),where);assert r>0
# Validate microscope's swept geometry against the detector exterior r=3.35.
for i,n in enumerate(names):
 if n.startswith('Microscope'):
  p=np.unique(np.fromfile(G/f'{i:03}.bin',np.float32).reshape(-1,7)[:,:3],axis=0);fr=np.flatnonzero(visible[:,i]);m=99
  for k in fr:
   q=p@M[k,i,:3,:3].T+M[k,i,:3,3]
   m=min(m,float(np.linalg.norm(q[:,:2],axis=1).min()))
  print(n,'min radial distance',round(m,5),'clearance',round(m-3.35,5));assert m>3.35
# The rare-particle schematic path lines are physically separate and also visibly separated.
off=np.array([-14.,-8.8,11.]);axis=np.array([1.,0.,0.]);perp=np.cross(off,axis);perp/=np.linalg.norm(perp)
for y,z in [(-1.5,2.2),(-.8,3.2),(.85,3.55),(1.65,2.7),(.4,1.75),(-.45,3.85),(.25,2.1)]:
 r=float(np.linalg.norm([y,z-2.8]));projected=abs(np.dot(perp,[0,y,z-2.8]))
 print('Rare line',y,z,'3D clearance',round(r-.18-.018,4),'projected clearance',round(projected-.18-.018,4))
 assert r>.198 and projected>.198
print('All checked clearances positive.')
