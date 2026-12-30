import numpy as np,json,math
from pathlib import Path
T=json.load(open('timeline.json'));S={}
for r in T['rows']:S.setdefault(r['scene'],[r['start_frame'],r['end_frame']])[1]=r['end_frame']
R=1.72;PZ=.74;RAD=.245;H_R=1.15;HP=2.9/(2*np.pi);PHIM=2*np.pi*1.3
Z=np.array([0.,0,1]);X=np.array([1.,0,0]);Y=np.array([0.,1,0])
def unit(x):return x/np.linalg.norm(x)
def orbit(phi,r=R):
 p=np.array([r*np.sin(phi),-r*np.cos(phi),PZ]);v=np.array([np.cos(phi),np.sin(phi),0]);f=np.cross(Z,v);return p,v,f
def arrow(p,d,L,offset=0):return p+unit(d)*(RAD+.09)+offset,unit(d),L
def arrows(p,vecs):return [arrow(p,d,L) for d,L in vecs]
def frame_bounds(j=None,tall=False):
 if j is not None:eye=np.array([1.5,-12.4,11.8]);target=np.array([0,0,.75]);w=8.8;h=w*545/1080
 elif tall:eye=np.array([3.8,-15.,8.2]);target=np.array([0,0,2.45]);w=8.6;h=w*1150/1080
 else:eye=np.array([1.9,-11.3,15.2]);target=np.array([0,0,.86]);w=7.;h=w*1110/1080
 f=unit(target-eye);r=unit(np.cross(f,Z));u=np.cross(r,f);return target,r,u,w,h
def margin(p,r,j,tall):
 at,right,up,w,h=frame_bounds(j,tall);v=p-at
 return min(w/2-abs(v@right)-r,h/2-abs(v@up)-r)
min_dynamic_view=10.;min_trail_to_vectors=10.;min_vec_to_sphere=.09;min_ball_base=10.
def add(p,vecs,j=None,tall=False,trail=None):
 global min_dynamic_view,min_trail_to_vectors,min_ball_base
 min_dynamic_view=min(min_dynamic_view,margin(p,RAD,j,tall));min_ball_base=min(min_ball_base,p[2]-RAD-.20)
 for a,d,L in vecs:
  # conservative .125 maximum radius even at arrow tip.
  min_dynamic_view=min(min_dynamic_view,margin(a,.125,j,tall),margin(a+d*L,.125,j,tall))
  if trail is not None and len(trail):
   q=a+np.linspace(0,L,25)[:,None]*d
   min_trail_to_vectors=min(min_trail_to_vectors,np.min(np.linalg.norm(q[:,None,:]-trail[None,:,:],axis=2))-.125-.035)
for s,(a,b) in S.items():
 for k in range(a,b):
  t=(k-a)/max(1,b-a-1)
  if s=='intro':
   p=np.array([-2.52+4.6*t,0,PZ]);add(p,arrows(p,[(X,1.08)]),0)
   p,v,f=orbit(4.6*t/R);add(p,arrows(p,[(v,1.08)]),1)
  elif s=='charge':
   for j in range(2):
    p=np.array([-.6,0,PZ]);add(p,arrows(p,[(X,1.3),(-Y if j==0 else Y,1.)]),j)
  elif s in ('orbit','work','summary'):
   p,v,f=orbit((0 if s=='orbit' else .45)+2*np.pi*(1.9 if s=='orbit' else 1.35)*t)
   add(p,arrows(p,[(v,1.08),(f,.92)]))
  elif s=='electric':
   p,v,f=orbit(3.2*t/R);add(p,arrows(p,[(v,1.08),(f,.92)]),0)
   p=np.array([-2.55+3.2*t+.8*t*t,0,PZ]);add(p,[arrow(p,X,1.08*(1+.5*t)),arrow(p,X,.86,offset=np.array([0,0,.55]))],1)
  elif s=='radius':
   for j,r in enumerate((R,R/2)):
    p,v,f=orbit(9*t/r,r);add(p,arrows(p,[(v,1.08)]),j)
  elif s=='parallel':
   p=np.array([0,0,.8+3.5*t]);add(p,arrows(p,[(Z,1.03)]),tall=True)
  elif s=='helix':
   phi=PHIM*t;p=np.array([H_R*np.sin(phi),-H_R*np.cos(phi),.76+HP*phi])
   per=np.array([H_R*np.cos(phi),H_R*np.sin(phi),0]);par=HP*Z
   v=per+par;f=np.cross(Z,v);mag=np.linalg.norm(v)
   vecs=arrows(p,[(v,1.44),(f,.8),(per,1.44*np.linalg.norm(per)/mag),(par,1.44*HP/mag)])
   phi_end=phi-.49/math.hypot(H_R,HP)
   trace=None
   if phi_end>0:
    ph=np.linspace(0,phi_end,300);trace=np.column_stack([H_R*np.sin(ph),-H_R*np.cos(ph),.76+HP*ph])
   add(p,vecs,tall=True,trail=trace)
result=dict(min_dynamic_safe_frame_margin_model_units=min_dynamic_view,
 min_helix_dynamic_vector_to_trail_gap=min_trail_to_vectors,
 min_vector_to_its_electron_gap=min_vec_to_sphere,min_electron_to_platform_gap=min_ball_base,
 min_electric_parallel_force_velocity_gap=.55-.25,max_drawable_arrow_head_radius=.12*.98)
print(json.dumps(result,indent=2))
assert min_dynamic_view>0 and min_trail_to_vectors>0 and min_vec_to_sphere>0 and min_ball_base>0
