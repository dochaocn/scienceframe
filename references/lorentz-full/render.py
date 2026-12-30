"""True 3D analytic Lorentz-force scenes. Model coordinates and timing are illustrative.
Every moving particle shares the same exact analytic motion as the displayed force and velocity."""
import os,sys,math,json,time,subprocess
from pathlib import Path
import numpy as np
from PIL import Image
import moderngl as gl
from shader import VERT,FRAG
os.environ.setdefault('MESA_SHADER_CACHE_DIR',str(Path('cache').resolve()))
W,H=1080,1920;FPS=24;PI=math.pi
T=json.loads(Path('timeline.json').read_text());ROWS=T['rows'];N=T['frames']
SCENES={}
for r in ROWS:
 a,b=r['start_frame'],r['end_frame'];s=r['scene']
 if s not in SCENES:SCENES[s]=[a,b]
 else:SCENES[s][1]=b
R=1.72;E_RADIUS=.245;PZ=.74;TRACKZ=.24
Z=np.array([0.,0,1]);X=np.array([1.,0,0]);Y=np.array([0.,1,0])
def unit(x):
 x=np.asarray(x,dtype='f4');return x/np.linalg.norm(x)
def lookat(eye,target):
 eye=np.array(eye,dtype='f4');f=unit(np.array(target)-eye);r=unit(np.cross(f,Z));u=np.cross(r,f)
 m=np.eye(4,dtype='f4');m[:3,:3]=np.stack([r,u,-f]);m[:3,3]=-m[:3,:3]@eye;return m
def ortho(w,h,n=.05,f=200):
 return np.array([[2/w,0,0,0],[0,2/h,0,0],[0,0,-2/(f-n),-(f+n)/(f-n)],[0,0,0,1]],'f4')
def model(p=(0,0,0),s=(1,1,1),rot=None):
 m=np.eye(4,dtype='f4');m[:3,:3]=(np.eye(3,dtype='f4') if rot is None else rot)@np.diag(s);m[:3,3]=p;return m
def orient(d):
 z=unit(d);g=Z if abs(z@Z)<.88 else Y;x=unit(np.cross(g,z));y=np.cross(z,x);return np.stack([x,y,z],axis=1)
class Primitive:
 def __init__(self,vertices,indices):
  self.vertices=np.array(vertices,dtype='f4').reshape(-1,7);self.indices=np.array(indices,dtype='u4').reshape(-1)
  self.buf=ctx.buffer(self.vertices.tobytes());self.idx=ctx.buffer(self.indices.tobytes())
  self.vao=ctx.vertex_array(prog,[(self.buf,'3f 3f 1f','in_pos','in_normal','in_progress')],index_buffer=self.idx)
 def draw(self,p,m,factor=1.):
  setmat(prog['u_model'],p);prog['u_base']=m[0];prog['u_metal']=m[1];prog['u_rough']=m[2];prog['u_emit']=m[3];prog['u_factor']=factor;prog['u_floor']=0
  self.vao.render(gl.TRIANGLES)
def appendv(v,p,n,progress=0.):v.append([*p,*n,progress])
def quad(i,a,b,c,d):i.extend([a,b,c,a,c,d])
def sphere():
 v=[];i=[];nu=64;nv=40
 for j in range(nv+1):
  t=PI*j/nv
  for k in range(nu+1):
   a=2*PI*k/nu;n=(math.sin(t)*math.cos(a),math.sin(t)*math.sin(a),math.cos(t));appendv(v,n,n)
 for j in range(nv):
  for k in range(nu):
   a=j*(nu+1)+k;quad(i,a,a+1,a+nu+2,a+nu+1)
 return Primitive(v,i)
def round_box(h=(.5,.5,.5),radius=.1,seg=8):
 v=[];ind=[];h=np.array(h,dtype='f4');core=np.maximum(h-radius,0.)
 def grid(hh):return np.r_[np.linspace(-hh,-hh+radius,seg+1),np.linspace(hh-radius,hh,seg+1)]
 for axis in range(3):
  u=(axis+1)%3;w=(axis+2)%3;aa,bb=grid(h[u]),grid(h[w])
  for sgn in [-1,1]:
   start=len(v)
   for b in bb:
    for a in aa:
     p=np.zeros(3);p[axis]=h[axis]*sgn;p[u]=a;p[w]=b
     q=np.clip(p,-core,core);n=unit(p-q);appendv(v,q+n*radius,n)
   for j in range(len(bb)-1):
    for k in range(len(aa)-1):
     a=start+j*len(aa)+k;quad(ind,a,a+1,a+len(aa)+1,a+len(aa))
 return Primitive(v,ind)
def axial(profile,n=128):
 v=[];i=[]
 for z1,r1,z2,r2 in profile:
  st=len(v);dz=z2-z1;dr=r2-r1
  for z,r in [(z1,r1),(z2,r2)]:
   for k in range(n+1):
    a=2*PI*k/n;cs,sn=math.cos(a),math.sin(a)
    nr=unit([dz*cs,dz*sn,-dr]);appendv(v,[r*cs,r*sn,z],nr)
  for k in range(n):
   a=st+k;quad(i,a,a+1,a+n+2,a+n+1)
 return Primitive(v,i)
def tube(points,r=.03,segs=32):
 v=[];ind=[];points=np.array(points,dtype='f4')
 for j,p in enumerate(points):
  d=unit(points[min(j+1,len(points)-1)]-points[max(0,j-1)]);f=orient(d)
  for k in range(segs):
   a=2*PI*k/segs;n=f[:,0]*math.cos(a)+f[:,1]*math.sin(a)
   appendv(v,p+n*r,n,j/(len(points)-1))
 for j in range(len(points)-1):
  for k in range(segs):
   a=j*segs+k;b=j*segs+(k+1)%segs;quad(ind,a,b,b+segs,a+segs)
 return Primitive(v,ind)
ctx=gl.create_standalone_context(backend='egl',require=330)
ctx.enable(gl.DEPTH_TEST);ctx.depth_func='<='
samples=4
fbo=ctx.framebuffer([ctx.renderbuffer((W,H),3,samples=samples)],ctx.depth_renderbuffer((W,H),samples=samples))
static_fbo=ctx.framebuffer([ctx.renderbuffer((W,H),3,samples=samples)],ctx.depth_renderbuffer((W,H),samples=samples))
resolve_fbo=ctx.framebuffer([ctx.texture((W,H),3)])
prog=ctx.program(vertex_shader=VERT,fragment_shader=FRAG)
bgp=ctx.program(vertex_shader="""#version 330
in vec2 p;void main(){gl_Position=vec4(p,0.,1.);}""",fragment_shader="""#version 330
out vec4 frag;void main(){vec2 uv=gl_FragCoord.xy/vec2(1080.,1920.);vec2 p=(uv-vec2(.5,.53))*vec2(1.22,1.5);float g=exp(-dot(p,p)*3.1);frag=vec4(mix(vec3(.043,.068,.110),vec3(.105,.177,.280),g),1.);}""")
bg=ctx.simple_vertex_array(bgp,ctx.buffer(np.array([[-1,-1],[1,-1],[-1,1],[1,1]],dtype='f4').tobytes()),'p')
def setmat(un,a):un.write(np.asarray(a.T,dtype='f4').tobytes())
MATS={
 'stage':((.027,.051,.083),.48,.52,0.),'inlay':((.045,.082,.13),.40,.55,0.),'bolt':((.48,.56,.65),.78,.38,0.),'path':((.12,.33,.46),.3,.64,.18),
 'b':((.13,.65,.33),.24,.43,.23),'e':((.49,.17,.82),.22,.34,.42),'pos':((.87,.13,.20),.2,.34,.36),
 'v':((.055,.76,.87),.22,.38,.5),'f':((.98,.52,.06),.24,.38,.44),'e_field':((.045,.18,.88),.12,.42,.85),
 'white':((.74,.85,.92),.24,.44,.18),'parallel':((.83,.89,.98),.26,.4,.32),'perp':((.16,.35,.96),.24,.38,.38),
 'trail':((.44,.33,.86),.22,.46,.42),'datum':((.38,.47,.58),.45,.48,.1)
}
SPHERE=sphere();CYL=axial([(0,0,0,.5),(0,.5,1,.5),(1,.5,1,0)],128)
ARROW=axial([(0,0,0,.042),(0,.042,.72,.042),(.72,.042,.72,.12),(.72,.12,1,0)],64)
BASE=round_box((3.82,2.42,.16),.12,8);INLAY=round_box((3.66,2.26,.055),.05,8)
TALL=round_box((3.48,2.48,.16),.12,8)
ORBBASE=round_box((2.95,2.53,.16),.12,8);ORBINLAY=round_box((2.80,2.38,.055),.05,8)
def ring(rad):return tube([(rad*math.sin(2*PI*j/320),-rad*math.cos(2*PI*j/320),TRACKZ) for j in range(321)],.028,32)
RINGS={a:ring(a) for a in [R,R/2]}
def draw(prim,p,m,factor=1.):prim.draw(p,MATS[m],factor)
def seg(a,b,r=.025,m='datum'):
 a=np.array(a);b=np.array(b);d=b-a;L=np.linalg.norm(d)
 if L>.005:draw(CYL,model(a,(r*2,r*2,L),orient(d)),m)
def arrow(a,d,L,m,width=1.):
 if L>=.06:draw(ARROW,model(a,(width,width,L),orient(d)),m)
def ball(p,m='e'):draw(SPHERE,model(p,(E_RADIUS,)*3),m)
def velocity(p,d,L=1.,m='v',offset=None):
 d=unit(d);a=np.array(p)+d*(E_RADIUS+.09)
 if offset is not None:a+=np.array(offset)
 arrow(a,d,L,m,.98)
def static_base(tall=False,orb=False):
 draw(TALL if tall else ORBBASE if orb else BASE,model((0,0,-.03)), 'stage')
 if not tall:draw(ORBINLAY if orb else INLAY,model((0,0,.145)),'inlay')
 xs=[-2.53,2.53] if orb else [-3.1,3.1] if tall else [-3.38,3.38]
 for x in xs:
  for y in [-2.,2.]:draw(CYL,model((x,y,.205),(.19,.19,.05)),'bolt')
def field_b(tall=False,orb=False):
 # Direction arrows are outside the motion sweep volume.
 gx=2.63 if orb else 3.08
 for x,y in [(-gx,-1.35),(gx,-1.35),(-gx,1.62),(gx,1.62)]:
  arrow((x,y,.30),Z,3.85 if tall else 1.23,'b',.85 if tall else .85)
def field_e():
 for x in [-1.9,0,1.9]:arrow((x+.68,1.37,.83),-X,1.22,'e_field',1.04)
def track_circle(r=R):
 draw(RINGS[r],model(), 'path');draw(CYL,model((0,0,.21),(.11,.11,.032)),'datum')
def straight_track():seg((-2.70,0,TRACKZ),(2.75,0,TRACKZ),.023,'path')
def phi_state(phi,r=R,z=PZ):
 p=np.array([r*math.sin(phi),-r*math.cos(phi),z],dtype='f4');v=unit([math.cos(phi),math.sin(phi),0]);f=unit(np.cross(Z,v))
 return p,v,f
def bracket(p,v,f):
 p=np.array(p);a=p+.55*v+.17*f;b=p+.55*v+.55*f;c=p+.17*v+.55*f
 seg(a,b,.017,'white');seg(b,c,.017,'white')
def orbit(phi,r=R,show_f=True,show_bracket=False,show_radius=False):
 p,v,f=phi_state(phi,r);ball(p);velocity(p,v,1.08)
 if show_f:velocity(p,f,.92,'f')
 if show_bracket:bracket(p,v,f)
 if show_radius:seg((0,0,TRACKZ),(p[0],p[1],TRACKZ),.018,'datum')
# Helix: actual 3D trail ends before the moving electron, protecting physical clearances.
PHIMAX=2*PI*1.30;HR=1.15;PITCH=2.90;K=PITCH/(2*PI);STARTZ=.76
HPATH=tube([(HR*math.sin(j*PHIMAX/460),-HR*math.cos(j*PHIMAX/460),STARTZ+K*j*PHIMAX/460) for j in range(461)],.035,32)
def helix_state(t):
 phi=PHIMAX*t;p=np.array([HR*math.sin(phi),-HR*math.cos(phi),STARTZ+K*phi],dtype='f4')
 vp=np.array([HR*math.cos(phi),HR*math.sin(phi),0],dtype='f4');par=np.array([0,0,K],dtype='f4');v=vp+par;f=unit(np.cross(Z,v))
 return p,vp,par,v,f
def helix_motion(t,components):
 p,vp,par,v,f=helix_state(t);ball(p)
 fac=t-.49/(PHIMAX*math.sqrt(HR*HR+K*K))
 if fac>0:draw(HPATH,model(),'trail',min(fac,1.))
 velocity(p,v,1.44,'v');velocity(p,f,.80,'f')
 if components:
  scale=1.44/np.linalg.norm(v);velocity(p,vp,np.linalg.norm(vp)*scale,'perp');velocity(p,par,np.linalg.norm(par)*scale,'parallel')
def viewport(rect,eye,target,width):
 x,y,w,h=rect;ctx.viewport=(x,H-y-h,w,h)
 setmat(prog['u_vp'],ortho(width,width*h/w)@lookat(eye,target));prog['u_eye']=tuple(eye)
def view(j=None,tall=False):
 if j is not None:viewport((0,445 if j==0 else 1045,1080,545),(1.5,-12.4,11.8),(0,0,.75),8.8)
 elif tall:viewport((0,455,1080,1150),(3.8,-15.,8.2),(0,0,2.45),8.6)
 else:viewport((0,490,1080,1110),(1.9,-11.3,15.2),(0,0,.86),7.0)
DUAL={'intro','charge','electric','radius'}
def static_scene(s):
 if s in DUAL:
  for j in range(2):
   view(j);static_base()
   if s=='intro':
    if j==0:straight_track()
    else:field_b();track_circle()
   elif s=='charge':field_b()
   elif s=='electric':
    if j==0:field_b();track_circle()
    else:field_e();straight_track()
   elif s=='radius':field_b();track_circle(R if j==0 else R/2)
 elif s in {'parallel','helix'}:view(tall=True);static_base(tall=True);field_b(tall=True)
 else:view();static_base(orb=True);field_b(orb=True);track_circle()
def fprogress(k,s):
 a,b=SCENES[s];return (k-a)/max(1,b-a-1)
def active(k):return next(r for r in ROWS if r['start_frame']<=k<r['end_frame'])
def dynamic(s,k):
 t=fprogress(k,s);i=active(k)['i']
 if s=='intro':
  d=4.60*t;view(0);p=np.array([-2.52+d,0,PZ]);ball(p);velocity(p,X,1.08)
  view(1);orbit(d/R,show_f=False)
 elif s=='charge':
  for j in range(2):
   view(j);p=np.array([-.60,0,PZ]);ball(p,'pos' if j==0 else 'e');velocity(p,X,1.30);velocity(p,-Y if j==0 else Y,1.0,'f');bracket(p,X,-Y if j==0 else Y)
 elif s in ('orbit','work','summary'):
  view();phi=(0. if s=='orbit' else .45)+(2*PI*1.9 if s=='orbit' else 2*PI*1.35)*t
  orbit(phi,show_f=True,show_bracket=(s!='orbit' or i>=7))
  if s=='work' and i==10:
   p,v,f=phi_state(phi);a=np.array([p[0],p[1],TRACKZ]);seg(a+.32*v,a+1.1*v,.022,'white')
 elif s=='electric':
  view(0);orbit(3.2*t/R,show_f=True)
  view(1);p=np.array([-2.55+3.2*t+.8*t*t,0,PZ]);ball(p);velocity(p,X,1.08*(1+.5*t));velocity(p,X,.86,'f',offset=(0,0,.55))
 elif s=='radius':
  for j,rad in enumerate([R,R/2]):view(j);orbit(9.0*t/rad,r=rad,show_f=False,show_radius=True)
 elif s=='parallel':
  view(tall=True);p=np.array([0,0,.80+3.50*t]);ball(p);velocity(p,Z,1.03)
 elif s=='helix':
  view(tall=True);helix_motion(t,i>=20)
last=None
def render(k):
 global last
 s=active(k)['scene']
 if s!=last:
  static_fbo.use();ctx.viewport=(0,0,W,H);static_fbo.clear(.043,.068,.11,1.,depth=1.)
  ctx.disable(gl.DEPTH_TEST);bg.render(gl.TRIANGLE_STRIP);ctx.enable(gl.DEPTH_TEST)
  static_scene(s);last=s
 ctx.copy_framebuffer(fbo,static_fbo);fbo.use();dynamic(s,k)
 ctx.copy_framebuffer(resolve_fbo,fbo)
 return resolve_fbo.read(components=3,alignment=1)
def save_frame(k,path):
 raw=render(k);Image.frombytes('RGB',(W,H),raw).transpose(Image.Transpose.FLIP_TOP_BOTTOM).save(path)
if __name__=='__main__':
 if sys.argv[1]=='test':
  Path('qc').mkdir(exist_ok=True)
  for s,(a,b) in SCENES.items():
   for ratio in [.16,.63,.92]:
    k=a+int((b-a-1)*ratio);p=f'qc/{s}-{k:05d}.png';tm=time.time();save_frame(k,p);print(p,round(time.time()-tm,2),flush=True)
 elif sys.argv[1]=='cover':
  a,b=SCENES['orbit'];save_frame(a+int((b-a)*.23),'cover-model.png')
 else:
  a,b=int(sys.argv[2]),int(sys.argv[3])
  pipe=subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-vf','vflip','-c:v','libx264','-threads','1','-preset','veryfast','-crf','6','-pix_fmt','yuv420p','-movflags','+faststart',sys.argv[1]],stdin=subprocess.PIPE)
  start=time.time();cached=None
  for k in range(a,b):
   if active(k)['scene']=='charge':
    if cached is None:cached=render(k)
    raw=cached
   else:raw=render(k);cached=None
   pipe.stdin.write(raw)
   if (k-a+1)%120==0:print(k-a+1,'/',b-a,'elapsed',round(time.time()-start,1),flush=True)
  pipe.stdin.close();code=pipe.wait()
  if code:raise SystemExit(code)
  print('complete',a,b,time.time()-start,flush=True)
