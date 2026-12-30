import os,math,json,time,sys,subprocess,numpy as np
from pathlib import Path
from PIL import Image
import moderngl as gl
G=Path('gl_geometry');meta=json.loads((G/'meta.json').read_text());an=np.load(G/'animation.npz')
M=an['models'];fac=an['factors'];W,H=map(int,os.environ.get('SIZE','1080x1920').split('x'));FPS=24
ctx=gl.create_standalone_context(backend='egl',require=330);ctx.enable(gl.DEPTH_TEST);ctx.depth_func='<='
SAMPLES=int(os.environ.get('MSAA','4'))
color=ctx.renderbuffer((W,H),3,samples=SAMPLES);depth=ctx.depth_renderbuffer((W,H),samples=SAMPLES)
fbo=ctx.framebuffer([color],depth);resolve_fbo=ctx.framebuffer([ctx.texture((W,H),3)])
static_fbo=ctx.framebuffer([ctx.renderbuffer((W,H),3,samples=SAMPLES)],ctx.depth_renderbuffer((W,H),samples=SAMPLES))
VERT="""
#version 330
in vec3 in_pos;in vec3 in_normal;in float in_progress;
uniform mat4 u_model;uniform mat4 u_vp;
out vec3 world;out vec3 local;out vec3 normal;out float progress;
void main(){vec4 p=u_model*vec4(in_pos,1);world=p.xyz;local=in_pos;normal=normalize(mat3(transpose(inverse(u_model)))*in_normal);progress=in_progress;gl_Position=u_vp*p;}
"""
FRAG="""
#version 330
in vec3 world;in vec3 local;in vec3 normal;in float progress;
out vec4 frag;
uniform vec3 u_base;uniform float u_metal;uniform float u_rough;uniform float u_emit;uniform float u_factor;uniform vec3 u_eye;uniform int u_floor;
vec3 direct(vec3 N,vec3 V,vec3 dir,vec3 lc,vec3 f0,float rough){
 vec3 L=normalize(dir);float nl=max(dot(N,L),0.);float nv=max(dot(N,V),.001);
 if(nl<=0.)return vec3(0.);
 vec3 H=normalize(V+L);float nh=max(dot(N,H),0.);float vh=max(dot(V,H),0.);
 float a=max(rough*rough,.022);float a2=a*a;float den=nh*nh*(a2-1.)+1.;
 float D=a2/max(3.14159*den*den,.00001);float k=(rough+1.)*(rough+1.)/8.;
 float G=(nl/(nl*(1.-k)+k))*(nv/(nv*(1.-k)+k));vec3 F=f0+(1.-f0)*pow(1.-vh,5.);
 vec3 spec=D*G*F/max(4.*nl*nv,.001);vec3 diff=(1.-F)*(1.-u_metal)*u_base/3.14159;
 return (diff+spec)*lc*nl;
}
vec3 tone(vec3 c){c=max(c,0.);return clamp((c*(2.51*c+.03))/(c*(2.43*c+.59)+.14),0.,1.);}
void main(){
 if(progress>u_factor+.007)discard;
 if(u_floor==1){
   vec2 uv=gl_FragCoord.xy/vec2(1080.,1920.);
   vec2 p=(uv-vec2(.50,.52))*vec2(1.2,1.85);
   float glow=exp(-dot(p,p)*3.2);
   vec3 c=mix(vec3(.043,.068,.110),vec3(.105,.177,.280),glow);
   frag=vec4(c,1.);return;
 }
 vec3 N=normalize(normal);vec3 V=normalize(u_eye-world);if(dot(N,V)<0.)N=-N;
 vec3 f0=mix(vec3(.04),u_base,u_metal);float rough=max(.34,u_rough);
 // Same neutral studio light, broad reflections, and shadow-free shader as approved photoelectric episode.
 vec3 c=direct(N,V,vec3(-3.0,-4.2,7.8)-world,vec3(1.50,1.42,1.30),f0,rough);
 c+=direct(N,V,vec3(2.8,-3.5,7.5)-world,vec3(1.05,1.09,1.16),f0,rough);
 c+=direct(N,V,vec3(3.,4.5,6.)-world,vec3(.86,1.02,1.22),f0,rough);
 c+=direct(N,V,vec3(-5.,1.2,3.5)-world,vec3(.43,.46,.51),f0,rough);
 vec3 R=reflect(-V,N);float studio=.17+.34*smoothstep(-.4,.85,R.z);
 float r1=pow(max(dot(R,normalize(vec3(-.46,-.64,.75))),0.),6.0);
 float r2=pow(max(dot(R,normalize(vec3(.64,-.2,.80))),0.),5.0);
 float r3=pow(max(dot(R,normalize(vec3(.08,.95,.36))),0.),8.0);
 vec3 env=vec3(.68,.77,.88)*studio+r1*vec3(.88,.86,.81)+r2*vec3(.56,.65,.76)+r3*vec3(.38,.50,.65);
 float fres=pow(1.-max(dot(N,V),0.),5.);
 c*=mix(1.,.52,u_metal);c+=u_base*(1.-u_metal)*(.25+.16*max(N.z,0.));c+=env*(f0+(1.-f0)*fres)*(.62+.44*u_metal);
 float arg=local.x*146.+local.y*12.+local.z*8.;
 float grain=sin(arg+.6*sin(local.y*52.));
 float detail=1.-smoothstep(.65,2.8,fwidth(arg));
 c*=1.+.007*grain*detail*smoothstep(.45,.8,u_metal)*(1.-step(.2,u_emit));
 if(u_emit>.01)c+=u_base*u_emit*.68;
 frag=vec4(pow(tone(c),vec3(1./2.2)),1.);
}
"""
prog=ctx.program(vertex_shader=VERT,fragment_shader=FRAG)
def normalize(v):return v/np.linalg.norm(v)
def lookat(eye,target):
 eye=np.array(eye);f=normalize(np.array(target)-eye);r=normalize(np.cross(f,[0,0,1]));u=np.cross(r,f)
 m=np.eye(4);m[:3,:3]=np.stack([r,u,-f]);m[:3,3]=-m[:3,:3]@eye;return m
def ortho(l,r,b,t,n,f):
 return np.array([[2/(r-l),0,0,-(r+l)/(r-l)],[0,2/(t-b),0,-(t+b)/(t-b)],[0,0,-2/(f-n),-(f+n)/(f-n)],[0,0,0,1]],'f4')
def camera(k):
 t=k/24
 # Fixed upright views. Reconstruct the previously approved diagonal/portrait layouts using the original models.
 if t<37 or t>=163: off=(-8.5,-8.,16.);target=(-.65,.65,1.25);width=10.0
 elif t<55: off=(-11.,-4.7,12.8);target=(0,0,2.3);width=7.65
 elif t<127: off=(-10.5,-3.5,13.5);target=(-.8,0,1.8);width=10.25
 elif t<148: off=(-9.,-6.8,18.);target=(-.35,0,1.5);width=7.8
 else: off=(-14.,-8.8,11.);target=(0,0,2.3);width=8.6
 eye=np.array(target)+off;h=width*H/W
 return ortho(-width/2,width/2,-h/2,h/2,.05,200)@lookat(eye,target),eye
def matwrite(un,a):un.write(np.asarray(a.T,dtype='f4').tobytes())
meshes=[];buffers=[]
for i,m in enumerate(meta):
 if not m['count']:meshes.append(None);continue
 v=ctx.buffer((G/f'{i:03}.bin').read_bytes());buffers.append(v)
 meshes.append(ctx.vertex_array(prog,[(v,'3f 3f 1f','in_pos','in_normal','in_progress')]))
mask=(np.linalg.norm(M[:,:,:3,:3],axis=(2,3))>.027)&np.array([m['count']>0 for m in meta])[None,:]&((fac>.003)|np.array([not m.get('dynamic',False) for m in meta])[None,:])
def draw(k,i):
 m=meta[i];matwrite(prog['u_model'],M[k,i]);prog['u_base']=tuple(m['color']);prog['u_metal']=m['metal'];prog['u_rough']=max(.30,m['rough']);prog['u_emit']=min(m['emission'],.13) if 'energy bar' in m['name'].lower() else m['emission'];prog['u_factor']=fac[k,i] if m['dynamic'] else 1.;prog['u_floor']=int(m['name']=='Dark laboratory ground')
 meshes[i].render(mode=gl.TRIANGLES)
def ranges(k):
 for l,r in zip([0,24*37,24*55,24*127,24*148,24*163],[24*37,24*55,24*127,24*148,24*163,4224]):
  if l<=k<r:return l,r
last_range=None;static=[];dynamic=[]
def render(k):
 global last_range,static,dynamic
 PV,eye=camera(k);matwrite(prog['u_vp'],PV);prog['u_eye']=tuple(eye)
 start,end=ranges(k);skey=(start,end,PV.tobytes())
 if skey!=last_range:
  static=[];dynamic=[]
  for i,m in enumerate(meta):
   if not m['count'] or not np.any(mask[start:end,i]):continue
   if np.all(mask[start:end,i]) and np.allclose(M[start:end,i],M[k,i],rtol=1e-5,atol=1e-6) and np.allclose(fac[start:end,i],fac[k,i],rtol=1e-5,atol=1e-6):static.append(i)
   else:dynamic.append(i)
  static_fbo.use();ctx.viewport=(0,0,W,H);static_fbo.clear(.008,.018,.038,1.,depth=1.)
  for i in static:draw(k,i)
  last_range=skey
 ctx.copy_framebuffer(fbo,static_fbo);fbo.use();ctx.viewport=(0,0,W,H)
 for i in dynamic:
  if mask[k,i]:draw(k,i)
 ctx.copy_framebuffer(resolve_fbo,fbo)
 return resolve_fbo.read(components=3,alignment=1)
if sys.argv[1]=='test':
 for k in map(int,sys.argv[2:]):
  start=time.time();raw=render(k);Image.frombytes('RGB',(W,H),raw).transpose(Image.Transpose.FLIP_TOP_BOTTOM).save(f'../qc/new-{k:04}.png');print(k,round(time.time()-start,2),flush=True)
else:
 output=sys.argv[1];a,b=int(sys.argv[2]),int(sys.argv[3])
 pipe=subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','24','-i','-','-vf','vflip','-c:v','libx264','-threads','1','-preset','veryfast','-crf','6','-pix_fmt','yuv420p','-movflags','+faststart',output],stdin=subprocess.PIPE)
 prevkey=None;raw=None;start=time.time()
 for k in range(a,b):
  ids=np.flatnonzero(mask[k]);pv,_=camera(k);key=(pv.tobytes(),ids.tobytes(),M[k,ids].tobytes(),fac[k,ids].tobytes())
  if key!=prevkey:raw=render(k);prevkey=key
  pipe.stdin.write(raw)
  if (k-a+1)%120==0:print(k-a+1,'/',b-a,'elapsed',round(time.time()-start,1),flush=True)
 pipe.stdin.close();code=pipe.wait()
 if code:raise SystemExit(code)
 print('complete',a,b,time.time()-start,flush=True)
