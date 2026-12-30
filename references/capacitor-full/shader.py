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
