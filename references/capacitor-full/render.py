"""Real shaded 3-D models, parametric editable geometry and animation, no cast shadows."""
import os,math,numpy as np,json,subprocess,sys,time
from pathlib import Path
from PIL import Image
import moderngl as gl
from shader import VERT,FRAG
pi=math.pi
W,H=map(int,os.environ.get('SIZE','1080x1920').split('x')); FPS=24
TL=json.loads(Path('timeline.json').read_text()); F=TL['frames']; T=TL['timeline']
S=lambda i:T[i]['start_frame']/24; E=lambda i:T[i]['end_frame']/24
ctx=gl.create_standalone_context(backend='egl',require=330)
ctx.enable(gl.DEPTH_TEST);ctx.depth_func='<='
MS=int(os.getenv('MSAA','4'))
def fb():return ctx.framebuffer([ctx.renderbuffer((W,H),3,samples=MS)],ctx.depth_renderbuffer((W,H),samples=MS))
fbo=fb();static_fbo=fb();resolve=ctx.framebuffer([ctx.texture((W,H),3)])
prog=ctx.program(vertex_shader=VERT,fragment_shader=FRAG)
bg=ctx.program(vertex_shader='''#version 330
void main(){vec2 p=vec2((gl_VertexID==1)?3.:-1.,(gl_VertexID==2)?3.:-1.);gl_Position=vec4(p,.999,1.);}''',fragment_shader='''#version 330
uniform vec2 u_size;out vec4 frag;
void main(){vec2 uv=gl_FragCoord.xy/u_size;vec2 p=(uv-vec2(.50,.52))*vec2(1.2,1.85);
float glow=exp(-dot(p,p)*3.2);frag=vec4(mix(vec3(.043,.068,.110),vec3(.105,.177,.280),glow),1.);}
''')
bg['u_size']=(W,H); bgvao=ctx.vertex_array(bg,[])
bufs=[]; cache={}
def mesh(name,P,N,tri):
 P=np.asarray(P,'f4').reshape(-1,3);N=np.asarray(N,'f4').reshape(-1,3)
 a=np.c_[P,N,np.zeros(len(P),'f4')].astype('f4')
 vb=ctx.buffer(a.tobytes());ib=ctx.buffer(np.asarray(tri,'i4').reshape(-1).tobytes())
 bufs.extend((vb,ib));v=ctx.vertex_array(prog,[(vb,'3f 3f 1f','in_pos','in_normal','in_progress')],ib)
 cache[name]=v;return v
def sphere():
 P=[];N=[];tri=[];Nlon,Nlat=64,40
 for i in range(Nlat+1):
  th=pi*i/Nlat
  for j in range(Nlon+1):
   a=2*pi*j/Nlon;p=(math.sin(th)*math.cos(a),math.sin(th)*math.sin(a),math.cos(th));P.append(p);N.append(p)
 for i in range(Nlat):
  for j in range(Nlon):
   a=i*(Nlon+1)+j;b=a+Nlon+1;tri.extend((a,b,a+1,a+1,b,b+1))
 return mesh('sphere',P,N,tri)
def cylinder(cone=False):
 n=128 if not cone else 64
 P=[];N=[];tri=[]
 for z,r in [(-.5,1),(.5,0.001 if cone else 1)]:
  for j in range(n+1):
   a=j*2*pi/n;P.append((r*math.cos(a),r*math.sin(a),z));N.append((math.cos(a),math.sin(a),1 if cone else 0))
 for j in range(n):
  a=j;b=j+n+1;tri.extend((a,a+1,b,b,a+1,b+1))
 for z,r,sgn in [(-.5,1,-1),(.5,0.001 if cone else 1,1)]:
  c=len(P);P.append((0,0,z));N.append((0,0,sgn))
  for j in range(n+1):
   a=j*2*pi/n;P.append((r*math.cos(a),r*math.sin(a),z));N.append((0,0,sgn))
  for j in range(n):tri.extend((c,c+j+1,c+j+2))
 return mesh('cone' if cone else 'cyl',P,N,tri)
def rounded(dims,r):
 name=('box',tuple(dims),r)
 if name in cache:return cache[name]
 half=np.asarray(dims)/2;r=min(r,min(half)*.999);inner=half-r
 P=[];N=[];tri=[]
 for ax in range(3):
  j,k=(ax+1)%3,(ax+2)%3
  u=np.r_[np.linspace(-half[j],-inner[j],9),np.linspace(inner[j],half[j],9)]
  v=np.r_[np.linspace(-half[k],-inner[k],9),np.linspace(inner[k],half[k],9)]
  for s in (-1,1):
   off=len(P)
   for a in u:
    for b in v:
     p=np.zeros(3);p[ax]=s*half[ax];p[j]=a;p[k]=b
     core=np.clip(p,-inner,inner);n=p-core;n/=np.linalg.norm(n);P.append(core+r*n);N.append(n)
   for i in range(len(u)-1):
    for b in range(len(v)-1):
     a=off+i*len(v)+b;c=a+len(v);tri.extend((a,a+1,c,c,a+1,c+1))
 return mesh(name,P,N,tri)
SP=sphere();CY=cylinder();CO=cylinder(True)
RGB=lambda h:tuple((int(h[i:i+2],16)/255)**2.2 for i in (0,2,4))
mat=lambda hex,metal=0,rough=.4,emit=0:(RGB(hex),metal,rough,emit)
steel=mat('AABAC8',.88,.37);brass=mat('E2AE53',.83,.36);copper=mat('CF8849',.82,.39)
base=mat('2D4962',.35,.45);ceramic=mat('E0E2D9',.06,.39);red=mat('D76451',.12,.43);rubber=mat('182B38',.09,.60)
blue=mat('5DABE3',.20,.42,.14);gold=mat('FFCF73',.24,.42,.16);purple=mat('D6B7FB',.15,.35,.23);cyan=mat('5BD9EE',.13,.42,.22);green=mat('8BE3AB',.13,.43,.20);white=mat('DAE8EB',.06,.50,.1)
graphAxis=mat('98ABC3',.22,.48,.12)
def M(pos=(0,0,0),scale=(1,1,1),basis=None):
 q=np.eye(4,dtype='f4');q[:3,:3]=np.diag(scale) if basis is None else np.asarray(basis)*np.asarray(scale)[None,:];q[:3,3]=pos;return q
def N(a):a=np.asarray(a,float);return a/np.linalg.norm(a)
def align(a,b):
 a=np.asarray(a);b=np.asarray(b);d=b-a;z=N(d);x=N(np.cross((0,1,0) if abs(z[2])>.96 else (0,0,1),z));y=np.cross(z,x);return (a+b)/2,np.column_stack((x,y,z)),np.linalg.norm(d)
def box(p,dims,r,material):return (rounded(dims,r),M(p),material)
def ball(p,r,material):return (SP,M(p,(r,r,r)),material)
def rod(a,b,r,material,cone=False):
 p,R,L=align(a,b);return (CO if cone else CY,M(p,(r,r,L),R),material)
def poly(pts,r,material,join=True):
 out=[rod(a,b,r,material) for a,b in zip(pts,pts[1:]) if np.linalg.norm(np.asarray(a)-b)>.00001]
 if join:out += [ball(p,r,material) for p in pts[1:-1]]
 return out
def arrow(a,b,r,material):
 a=np.asarray(a);b=np.asarray(b);d=b-a;L=np.linalg.norm(d)
 if L<1e-5:return []
 head=min(L*.31,r*3.8);s=b-N(d)*head
 return [rod(a,s,r,material),rod(s,b,r*2.4,material,True)]
def sign(x,y,z,isplus,r=.016,extent=.115,flat=False,material=None):
 m=material or (gold if isplus else blue)
 if flat:
  rods=[rod((x-extent/2,y,z),(x+extent/2,y,z),r,m)]
  if isplus:rods.append(rod((x,y-extent/2,z),(x,y+extent/2,z),r,m))
 else:
  rods=[rod((x-extent/2,y,z),(x+extent/2,y,z),r,m)]
  if isplus:rods.append(rod((x,y,z-extent/2),(x,y,z+extent/2),r,m))
 return rods
X=2.05;YTOP=2.65;YBAT=-3.05;Z=.29;PX=.64;THICK=.24;PLATEY=1.60;PLATEH=1.50;PZ=.98
plateface=PX-THICK/2
def plate_assembly(standalone=False):
 s=[]
 for side in [-1,1]:
  x=side*PX
  s += [box((x,YTOP,.10),(.57,PLATEY+.28,.20),.065,base),box((x,YTOP,.22),(.28,PLATEY+.02,.16),.05,ceramic),box((x,YTOP,PZ),(THICK,PLATEY,PLATEH),.065,brass)]
  s += [rod((side*(PX+THICK/2),YTOP,.72),(side*(PX+THICK/2+.32),YTOP,.72),.09,steel)]
  if standalone:s+=poly([(side*(PX+THICK/2+.32),YTOP,.72),(side*1.53,YTOP,.72)],.066,copper)
 return s
LEFT_SEGS=[[(-1.0,YBAT,Z),(-X,YBAT,Z),(-X,-2.17,Z)],[(-X,-1.13,Z),(-X,-.55,Z)],[(-X,.55,Z),(-X,YTOP,Z),(-1.12,YTOP,Z),(-1.08,YTOP,.72)]]
RIGHT_SEGS=[[(1.0,YBAT,Z),(X,YBAT,Z),(X,-1.65,Z)],[(X,-.75,Z),(X,YTOP,Z),(1.12,YTOP,Z),(1.08,YTOP,.72)]]
def make_circuit():
 s=plate_assembly()
 s+=[box((0,YBAT,.14),(2.16,1.1,.25),.08,base),box((0,YBAT,.47),(1.80,.9,.53),.1,rubber)]
 for side in [-1,1]:
  color=red if side==-1 else blue
  s+=[box((side*.67,YBAT,.75),(.40,.51,.11),.03,color),rod((side*.90,YBAT,Z),(side*1.0,YBAT,Z),.12,steel)]
  s+=sign(side*.67,YBAT,.824,side==-1,.026,.22,True,white)
 for pts in LEFT_SEGS+RIGHT_SEGS:s+=poly(pts,.069,copper)
 # Independent electrical resistor leads; never bridge or short its body.
 s+=[box((-X,0,.105),(.78,1.36,.21),.08,base),rod((-X,-.55,Z),(-X,-.43,Z),.105,steel),rod((-X,.43,Z),(-X,.55,Z),.105,steel),rod((-X,-.40,.41),(-X,.40,.41),.206,ceramic)]
 for q,m in [(-.27,red),(-.13,brass),(.17,base)]:s += [rod((-X,q-.034,.41),(-X,q+.034,.41),.208,m)]
 for q in [-.43,.43]:s+=[rod((-X,q,Z),(-X,q,.41),.095,steel)]
 my=-1.65
 s += [box((-X,my,.11),(1.03,1.04,.22),.10,base),rod((-X,my,.20),(-X,my,.58),.44,steel),rod((-X,my,.58),(-X,my,.603),.385,ceramic)]
 for q in [-.52,.52]:s += [rod((-X,my+q,Z),(-X,my+q,.39),.096,steel)]
 for a in np.linspace(35,145,9)*pi/180:
  s += [rod((-X+.315*math.cos(a),my+.315*math.sin(a),.612),(-X+.362*math.cos(a),my+.362*math.sin(a),.612),.013,base)]
 s += [box((X,-1.2,.13),(.93,1.40,.26),.09,rubber)]
 for y in [-1.65,-.75]:
  s += [rod((X,y,Z),(X,y,.53),.145,brass),rod((X,y,.53),(X,y,.56),.16,steel)]
 return s
circ=make_circuit();cap=plate_assembly(True)
def switch(angle):
 a=np.array([X,-1.65,.57]);b=a+np.array([0,.90*math.cos(angle),.90*math.sin(angle)])
 p,R,L=align(a,b)
 return [(rounded((.13,.14,.92),.035),M(p,basis=R),steel),box(b+(0,0,.10),(.31,.27,.16),.055,red)]
def needle(I):
 a=(145-110*min(1,max(0,I)))*pi/180;p=(-X,-1.65,.628);q=(-X+.30*math.cos(a),-1.65+.30*math.sin(a),.628)
 return arrow(p,q,.015,red)+[ball(p,.036,red)]
def arc_markers(pts,progress,reverse=False,density=.74):
 p=np.asarray(pts,float);diff=np.diff(p,axis=0);length=np.linalg.norm(diff,axis=1);cumulative=np.r_[0,np.cumsum(length)];L=cumulative[-1]
 count=max(1,int(L/density));result=[]
 for j in range(count):
  d=((j+.30)/count*L+(-1 if reverse else 1)*progress)%L
  k=np.searchsorted(cumulative,d,side='right')-1;a=(d-cumulative[k])/length[k];pos=p[k]+a*diff[k];pos[2]+=.157
  # Markers over copper wire, not inside opaque conductor or penetrating mechanical objects.
  if abs(diff[k,2])>.1 or min(d,L-d)<.17:continue
  result.append(ball(pos,.065,purple))
 return result
def charge(q):
 out=[];n=min(7,max(0,int(q*7+.3)));yg=YTOP-PLATEY/2-.024
 for side in [-1,1]:
  for i in range(n):
   if i<4:out+=sign(side*PX,yg,.45+.33*i,side==-1,.014,.133)
   else:out+=sign(side*PX,YTOP-.48+(i-4)*.48,PZ+PLATEH/2+.018,side==-1,.014,.133,True)
 return out
def field(q):
 out=[];n=min(9,max(0,int(q*9+.4)))
 for k in range(n):
  j=k%3;i=k//3;y=YTOP-.51+j*.51;z=.55+i*.40
  out+=arrow((-plateface+.10,y,z),(plateface-.10,y,z),.018,cyan)
 return out
def Bloop(strength):
 if strength<.08:return []
 p=np.asarray([0,YTOP,.96]);radius=.57
 a=np.linspace(0,2*pi,37);points=[p+np.array([0,radius*math.cos(t),radius*math.sin(t)]) for t in a]
 # B right hand around +X flux; a continuous ring denotes direction only, not a real conductor.
 out=poly(points,.012,green,False)
 for t in [pi/2,3*pi/2]:
  p0=p+np.array([0,radius*math.cos(t-.25),radius*math.sin(t-.25)]);p1=p+np.array([0,radius*math.cos(t+.16),radius*math.sin(t+.16)])
  out+=arrow(p0,p1,.018,green)
 return out
def arrows_wires(I):
 if I<.035:return []
 return arrow((-X-.47,-.85,.29),(-X-.47,.35,.29),.033,gold)+arrow((X+.47,.9,.29),(X+.47,-.30,.29),.033,gold)
X0=-2.2;X1=2.2;Z0=.9;Z1=3.5
chart=[box((0,0,.24),(5.05,.76,.37),.09,base)]
chart+=arrow((X0,0,Z0),(X1+.12,0,Z0),.022,graphAxis)+arrow((X0,0,Z0),(X0,0,Z1+.16),.022,graphAxis)
for a in range(6):
 x=X0+(X1-X0)*a/5;chart+=[rod((x,-.005,Z0-.055),(x,-.005,Z0+.055),.013,graphAxis)]
for q in [0,.5,1]:
 z=Z0+(Z1-Z0)*q;chart+=[rod((X0-.05,0,z),(X0+.05,0,z),.013,graphAxis)]
for typ,material in [('q',cyan),('i',gold)]:
 pts=[]
 for t in np.linspace(0,5,91):
  q=1-math.exp(-t) if typ=='q' else math.exp(-t);pts.append((X0+(X1-X0)*t/5,-.04,Z0+(Z1-Z0)*q))
 chart+=poly(pts,.031,material,False)
def chart_dynamic(tau):
 x=X0+(X1-X0)*tau/5;I=math.exp(-tau);q=1-I
 return [rod((x,-.10,Z0),(x,-.10,Z1),.012,white),ball((x,-.08,Z0+(Z1-Z0)*q),.096,cyan),ball((x,-.08,Z0+(Z1-Z0)*I),.096,gold)]
def dipoles(alignment):
 out=[]
 for i in range(3):
  for j in range(3):
   ctr=np.array([0.,YTOP-.48+i*.48,.55+j*.40]);angle=(1-alignment)*((i*1.35+j*1.17)%5.2-2.6)
   d=N([math.cos(angle),.8*math.sin(angle),.6*math.sin(angle)])*.118;a=ctr-d;b=ctr+d
   out+=[rod(a,b,.019,steel),ball(a,.079,blue),ball(b,.079,gold)]
 return out
dielectric=[]
for x in [-.29,.29]:
 for y in [YTOP-.70,YTOP+.70]:dielectric+=[rod((x,y,.34),(x,y,1.65),.012,blue)]
 for z in [.34,1.65]:dielectric+=[rod((x,YTOP-.70,z),(x,YTOP+.70,z),.012,blue)]
for y in [YTOP-.70,YTOP+.70]:
 for z in [.34,1.65]:dielectric+=[rod((-.29,y,z),(.29,y,z),.012,blue)]
def lookat(eye,target):
 eye=np.array(eye);f=N(np.array(target)-eye);r=N(np.cross(f,[0,0,1]));u=np.cross(r,f)
 m=np.eye(4);m[:3,:3]=np.stack([r,u,-f]);m[:3,3]=-m[:3,:3]@eye;return m
def camera(scene):
 if scene=='circ':target=(0,-.21,.55);off=(2.0,-6.3,12.7);width=6.65
 elif scene=='chart':target=(0,0,2.15);off=(.1,-12.,3.);width=5.5
 else:target=(0,YTOP,.97);off=(3.6,-9.,7.8);width=4.15
 if os.getenv('COVER')=='1' and scene=='circ':target=(0,1.08,.55);width=7.75
 eye=np.asarray(target)+off;h=width*H/W
 proj=np.array([[2/width,0,0,0],[0,2/h,0,0],[0,0,-2/199.95,-200.05/199.95],[0,0,0,1]],'f4')
 return proj@lookat(eye,target),eye
def smooth(a):return np.clip(a,0,1)
def phase(t,a,b,qmax=.99):
 u=float(smooth((t-a)/max(.01,b-a)));tau=-math.log(max(1e-5,1-qmax))*u;q=1-math.exp(-tau);I=math.exp(-tau)
 if t<a:return 0.,0.
 return q,I if t<b else 0.
def scene_state(t,split=False):
 i=next((i for i in range(25,-1,-1) if t>=S(i)-.25),0)
 if i<=1:
  close=S(0)+3.8;angle=1.32*(1-smooth((t-close)/.55));q,I=phase(t,close+.6,E(1),.97);sc='circ'
 elif i<=3:angle=1.32;q=I=0.;sc='circ'
 elif i<=7:
  close=S(4)+.9;angle=1.32*(1-smooth((t-close)/.65));q,I=phase(t,close+1.05,E(7),.78);sc='circ'
 elif i<=13:q,I=phase(t,S(8)-.25,E(13)+.2,.95);angle=0.;sc='cap'
 elif i<=17:q,I=phase(t,S(14)-1.,E(17)+.3,.89);angle=0.;sc='cap'
 elif i==18:
  close=S(18)+.6;angle=1.32*(1-smooth((t-close)/.45));q,I=phase(t,close+.55,E(18),.94);sc='circ'
 elif i<=20:
  sc='chart';tau=5*smooth((t-S(19))/(E(20)-S(19)));return (sc,[],chart_dynamic(tau)) if split else (sc,chart_dynamic(tau))
 elif i==21:q=1.;I=0;angle=0.;sc='cap'
 elif i==22:q=1.;I=0;angle=0.;sc='cap'
 elif i==23:sc='dielectric';q=1.;I=0;angle=0.
 else:
  close=S(24)-.4;angle=0.;q,I=phase(t,close,S(25)+2,.98);sc='circ'
  if t>=S(25)+2:q=1.;I=0.
 fixed=charge(q)+field(q);dynamic=[]
 if sc=='circ':
  fixed+=arrows_wires(I)
  if angle<.001 or angle>1.319:fixed+=switch(angle)
  else:dynamic+=switch(angle)
  dynamic+=needle(I)
  if angle<.08:
   for p in LEFT_SEGS:dynamic+=arc_markers(p,q*1.18,True)
   for p in RIGHT_SEGS:dynamic+=arc_markers(p,q*1.18,False)
 elif sc=='cap' and 14<=i<=17:fixed+=Bloop(I)
 if sc=='dielectric':fixed=charge(q);dynamic=dipoles(smooth((t-S(23))/(E(23)-S(23))*.75+.25))
 return (sc,fixed,dynamic) if split else (sc,fixed+dynamic)
def matwrite(un,a):un.write(np.asarray(a.T,dtype='f4').tobytes())
def draw(ob):
 vao,a,m=ob;matwrite(prog['u_model'],a);prog['u_base']=m[0];prog['u_metal']=m[1];prog['u_rough']=m[2];prog['u_emit']=m[3];prog['u_factor']=1.;prog['u_floor']=0;vao.render(gl.TRIANGLES)
last=None
def render(k):
 global last
 t=k/FPS;scene,fixed,dynamic=scene_state(t,True);css='cap' if scene=='dielectric' else scene
 pv,eye=camera(css);matwrite(prog['u_vp'],pv);prog['u_eye']=tuple(eye)
 skey=(scene,tuple((id(ob[0]),ob[1].tobytes(),ob[2]) for ob in fixed))
 if last!=skey:
  static_fbo.use();ctx.viewport=(0,0,W,H);static_fbo.clear(0,0,0,1.,depth=1.);ctx.disable(gl.DEPTH_TEST);bgvao.render(gl.TRIANGLES,vertices=3);ctx.enable(gl.DEPTH_TEST)
  for ob in (circ if scene=='circ' else chart if scene=='chart' else cap+(dielectric if scene=='dielectric' else [])):draw(ob)
  for ob in fixed:draw(ob)
  last=skey
 ctx.copy_framebuffer(fbo,static_fbo);fbo.use();ctx.viewport=(0,0,W,H)
 for ob in dynamic:draw(ob)
 ctx.copy_framebuffer(resolve,fbo)
 return resolve.read(components=3,alignment=1)
def pos(scene,p):
 pv,_=camera(scene);v=pv@np.r_[p,1];return ((v[0]/v[3]+1)*540,(1-v[1]/v[3])*960)
if sys.argv[1]=='cover':
 raw=render(round((S(6)+2)*24));Image.frombytes('RGB',(W,H),raw).transpose(Image.Transpose.FLIP_TOP_BOTTOM).save('cover-native.png')
elif sys.argv[1]=='test':
 Path('qc').mkdir(exist_ok=True)
 samples=[S(0)+1,S(0)+5,S(2)+1,S(4)+4,S(6)+2,S(7)+2,S(8)+4,S(10)+2,S(12)+2,S(15)+3,S(17)+2,S(19)+2,S(20)+4,S(21)+3,S(23)+3,S(25)+4]
 for i,t in enumerate(samples):
  start=time.time();raw=render(min(F-1,int(t*24)));Image.frombytes('RGB',(W,H),raw).transpose(Image.Transpose.FLIP_TOP_BOTTOM).save(f'qc/test-{i:02d}-{t:.2f}.png');print(i,t,round(time.time()-start,3),flush=True)
 locs={'circ':{'battery':(0,YBAT,.85),'ammeter':(-X,-1.65,.65),'resistor':(-X,0,.62),'sw':(X,-1.2,.7),'plateplus':(-PX,YTOP,.98),'plateminus':(PX,YTOP,.98)},'cap':{'plateplus':(-PX,YTOP,.98),'plateminus':(PX,YTOP,.98),'gap':(0,YTOP,.98)},'chart':{'x0':(X0,0,Z0),'x1':(X1,0,Z0),'y1':(X0,0,Z1)}}
 print(json.dumps({s:{k:pos(s,p) for k,p in locs[s].items()} for s in locs},ensure_ascii=False),flush=True)
else:
 output=sys.argv[1];a,b=map(int,sys.argv[2:])
 pipe=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','24','-i','-','-vf','vflip','-c:v','libx264','-threads','2','-preset','veryfast','-crf','6','-pix_fmt','yuv420p','-movflags','+faststart',output],stdin=subprocess.PIPE)
 prevkey=None;raw=None;start=time.time()
 for k in range(a,b):
  sc,dyn=scene_state(k/24);key=(sc,tuple((id(ob[0]),ob[1].tobytes(),ob[2]) for ob in dyn))
  if key!=prevkey:raw=render(k);prevkey=key
  pipe.stdin.write(raw)
  if (k-a+1)%120==0:print(k-a+1,'/',b-a,'elapsed',round(time.time()-start,1),flush=True)
 pipe.stdin.close();code=pipe.wait()
 if code:raise SystemExit(code)
 print('complete',a,b,time.time()-start,flush=True)
