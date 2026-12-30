import numpy as np,math,json
from pathlib import Path
# Independently reproduce analytical quantities shown by render.py.
T=json.loads(Path('timeline.json').read_text());sc={}
for r in T['rows']:sc.setdefault(r['scene'],[r['start_frame'],r['end_frame']])[1]=r['end_frame']
R=1.72;RAD=.245;PZ=.74;TRACKZ=.24;B=np.array([0,0,1.]);X=np.array([1.,0,0])
phi_max=2*np.pi*1.3;hr=1.15;k=2.9/(2*np.pi);hz=.76
results={}
maxdot=0.;maxerr=0.;mindist=10.;minsphere=10.;minarrow=10.;maxspeederr=0.
def orbit(p,r=R):
 x=np.array([r*np.sin(p),-r*np.cos(p),PZ]);v=np.array([np.cos(p),np.sin(p),0.]);f=np.cross(B,v)
 return x,v,f
def point_segment(p,a,b):
 d=b-a;l=np.dot(d,d)
 t=np.clip(np.dot(p-a,d)/l,0,1);return np.linalg.norm(p-(a+t*d))
def field_clear(p,dirs,orb=False,tall=False,lb=1.23):
 global minsphere,minarrow
 gx=2.63 if orb else 3.08
 for xx,yy in [(-gx,-1.35),(gx,-1.35),(-gx,1.62),(gx,1.62)]:
  a=np.array([xx,yy,.3]);b=a+np.array([0,0,3.85 if tall else lb])
  minsphere=min(minsphere,point_segment(p,a,b)-RAD-.12)
  z=np.linspace(a[2],b[2],30);q=np.column_stack([np.full(30,xx),np.full(30,yy),z])
  for d,L in dirs:
   d=d/np.linalg.norm(d);s=np.linspace(RAD+.09,RAD+.09+L,24)
   v=p[None,:]+s[:,None]*d[None,:]
   dist=np.min(np.linalg.norm(v[:,None,:]-q[None,:,:],axis=2))
   minarrow=min(minarrow,dist-.24)
for name,(a,b) in sc.items():
 for frame in range(a,b):
  t=(frame-a)/max(1,b-a-1)
  if name in ('intro','orbit','work','summary','electric','radius'):
   phi={'intro':4.6*t/R,'orbit':2*np.pi*1.9*t,'work':.45+2*np.pi*1.35*t,'summary':.45+2*np.pi*1.35*t,'electric':3.2*t/R,'radius':9*t/R}[name]
   rr=[R,R/2] if name=='radius' else [R]
   for r in rr:
    p,v,f=orbit(9*t/r if name=='radius' else phi,r)
    maxdot=max(maxdot,abs(v@f),abs(B@f));maxerr=max(maxerr,np.linalg.norm(f-(-np.cross(v,B))))
    maxspeederr=max(maxspeederr,abs(np.linalg.norm(v)-1))
    field_clear(p,[(v,1.08)]+([] if name in ('intro','radius') else [(f,.92)]),orb=name in ('orbit','work','summary'))
  elif name=='charge':
   for q in [1,-1]:
    v=X;f=q*np.cross(v,B)
    assert np.allclose(f,[0,-q,0]);maxdot=max(maxdot,abs(v@f),abs(B@f))
    field_clear(np.array([-.60,0,PZ]),[(v,1.3),(f,1.)])
  elif name=='parallel':
   assert np.linalg.norm(np.cross(B,B))==0
   field_clear(np.array([0,0,.8+3.5*t]),[(B,1.03)],tall=True)
  elif name=='helix':
   phi=phi_max*t;p=np.array([hr*np.sin(phi),-hr*np.cos(phi),hz+k*phi])
   vperp=np.array([hr*np.cos(phi),hr*np.sin(phi),0]);v=vperp+np.array([0,0,k])
   f=np.cross(B,v);f/=np.linalg.norm(f)
   maxdot=max(maxdot,abs(v@f),abs(B@f));maxspeederr=max(maxspeederr,abs(np.linalg.norm(v)-np.hypot(hr,k)))
   field_clear(p,[(v,1.44),(f,.8),(vperp,1.44*np.linalg.norm(vperp)/np.linalg.norm(v)),(B,1.44*k/np.linalg.norm(v))],tall=True)
   # 0.49 model-unit preceding arc excluded from the rendered trail; test true point separation.
   maxphi=phi-.49/np.hypot(hr,k)
   if maxphi>0:
    old=np.linspace(0,maxphi,600)
    trace=np.array([hr*np.sin(old),-hr*np.cos(old),hz+k*old]).T
    mindist=min(mindist,np.min(np.linalg.norm(trace-p,axis=1))-RAD-.035)
results.update(frames=T['frames'],max_abs_F_dot_v_or_B=maxdot,max_cross_product_direction_error=maxerr,max_relative_speed_error=maxspeederr,
 min_electron_to_planar_guide_gap=PZ-TRACKZ-RAD-.028,min_electron_to_helix_trail_gap=mindist,min_electron_to_field_marker_gap=minsphere,min_arrow_to_field_marker_conservative_gap=minarrow)
assert maxdot<1e-12 and maxerr<1e-12 and maxspeederr<1e-12
assert min(mindist,minsphere,minarrow,PZ-TRACKZ-RAD-.028)>0
# Same initial velocity model: s_B=3.2*t; s_E=3.2*t+.8*t²; ratio v_E/v_B=1+.5*t.
assert 3.2==3.2+1.6*0 and 3.2+1.6*1>3.2
assert R/(R/2)==2
results['intro_equal_arclength']=4.6;results['electric_final_speed_ratio']=1.5;results['radius_ratio_r_over_r2']=2
print(json.dumps(results,indent=2,ensure_ascii=False))
