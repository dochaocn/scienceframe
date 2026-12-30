"""Reusable ModernGL studio: no shadow map, real depth-tested geometry, 4x MSAA.
Scene-specific directions and measurements belong in scene.py, not renderer.
"""
import os
from pathlib import Path
from dataclasses import dataclass
from collections import OrderedDict
import numpy as np
from . import geometry as g, materials as mat
from .shader import VERT, FRAG

@dataclass(frozen=True)
class Camera:
    eye: tuple=(1.8,-11.5,12.3)
    target: tuple=(0.,0.,1.)
    width: float=7.8
    # viewport top-left normalized x,y,w,h; default leaves safe title and subtitle bands.
    viewport: tuple=(0.,.21,1.,.60)
    def projection(self,pixels):
        x,y,w,h=pixels
        return g.ortho(self.width,self.width*h/w)@g.lookat(self.eye,self.target)

@dataclass(frozen=True)
class Object3D:
    mesh: g.Mesh
    matrix: np.ndarray
    material: mat.Material
    factor: float=1.
    name: str=""

def box(pos,dims,bevel=.08,material=mat.STEEL,name=""):
    return Object3D(g.rounded_box(tuple(dims),bevel),g.transform(pos),material,name=name)
def ball(pos,radius=.18,material=mat.ELECTRON,name=""):
    return Object3D(g.sphere(),g.transform(pos,(radius,)*3),material,name=name)
def rod(a,b,radius=.045,material=mat.COPPER,name=""):
    d=np.asarray(b)-a;length=np.linalg.norm(d)
    return Object3D(g.cylinder(),g.transform(a,(radius,radius,length),g.orientation(d)),material,name=name)
def arrow(a,d,length=1.,material=mat.VELOCITY,width=1.,name=""):
    return Object3D(g.arrow_mesh(),g.transform(a,(width,width,length),g.orientation(d)),material,name=name)
def curve(mesh,material=mat.PATH,factor=1.,name=""):
    return Object3D(mesh,g.transform(),material,factor,name)

class Studio:
    def __init__(self,width=1080,height=1920,samples=4,backend="auto"):
        global gl
        import moderngl as gl
        os.environ.setdefault("MESA_SHADER_CACHE_DIR",str(Path(".cache").resolve()))
        self.width,self.height=int(width),int(height)
        if min(self.width,self.height)<=0 or self.width%2 or self.height%2:raise ValueError("even positive dimensions required")
        if samples not in (0,2,4,8):raise ValueError("MSAA must be 0/2/4/8")
        if backend=="auto":backend="egl" if os.name=="posix" and os.uname().sysname=="Linux" else "default"
        self.ctx=gl.create_standalone_context(require=330,**({} if backend=="default" else {"backend":backend}))
        if samples>self.ctx.max_samples:raise RuntimeError(f"requested {samples} samples; GPU supports {self.ctx.max_samples}")
        self.samples=samples;self.ctx.enable(gl.DEPTH_TEST);self.ctx.depth_func='<='
        def fb():return self.ctx.framebuffer([self.ctx.renderbuffer((width,height),3,samples=samples)],self.ctx.depth_renderbuffer((width,height),samples=samples))
        self.fbo=fb();self.static=fb()
        self.resolve=self.ctx.framebuffer([self.ctx.texture((width,height),3)])
        self.program=self.ctx.program(vertex_shader=VERT,fragment_shader=FRAG)
        self.bg=self.ctx.program(vertex_shader='''#version 330
void main(){vec2 p=vec2((gl_VertexID==1)?3.:-1.,(gl_VertexID==2)?3.:-1.);gl_Position=vec4(p,0.,1.);}''',fragment_shader='''#version 330
uniform vec2 u_size;out vec4 frag;void main(){
vec2 uv=gl_FragCoord.xy/u_size;vec2 p=(uv-vec2(.50,.52))*vec2(1.2,1.85);
float glow=exp(-dot(p,p)*3.2);frag=vec4(mix(vec3(.043,.068,.110),vec3(.105,.177,.280),glow),1.);}''')
        self.bg['u_size']=(width,height);self.bgvao=self.ctx.vertex_array(self.bg,[])
        self.cache=OrderedDict();self.static_key=None
    def _mat(self,name,x):self.program[name].write(np.asarray(x.T,dtype='f4').tobytes())
    def clear(self,fb):
        fb.use();self.ctx.viewport=(0,0,self.width,self.height);fb.clear(.043,.068,.11,1.,depth=1.)
        self.ctx.disable(gl.DEPTH_TEST);self.bgvao.render(gl.TRIANGLES,vertices=3);self.ctx.enable(gl.DEPTH_TEST)
    def camera(self,camera):
        x,y,w,h=camera.viewport
        if min(x,y)<0 or x+w>1.000001 or y+h>1.000001 or min(w,h)<=0:raise ValueError("invalid viewport")
        w,h=round(w*self.width),round(h*self.height);x=round(x*self.width);y=round(y*self.height)
        self.ctx.viewport=(x,self.height-y-h,w,h)
        self._mat('u_vp',camera.projection((x,y,w,h)))
        self.program['u_eye']=camera.eye
    def camera_matrix(self,view_projection,eye):
        """Use Blender's evaluated camera projection for the full output canvas."""
        self.ctx.viewport=(0,0,self.width,self.height)
        self._mat('u_vp',np.asarray(view_projection,dtype='f4'))
        self.program['u_eye']=tuple(eye)
    def _gpu(self,mesh):
        if mesh in self.cache:self.cache.move_to_end(mesh);return self.cache[mesh][0]
        v=self.ctx.buffer(mesh.vertices.tobytes());i=self.ctx.buffer(mesh.indices.tobytes())
        vao=self.ctx.vertex_array(self.program,[(v,'3f 3f 1f','in_pos','in_normal','in_progress')],i,index_element_size=4)
        self.cache[mesh]=(vao,v,i)
        if len(self.cache)>256:
            _,old=self.cache.popitem(last=False)
            for x in old:x.release()
        return vao
    def draw(self,obj):
        m=obj.material;p=self.program
        self._mat('u_model',obj.matrix);p['u_base']=m.color;p['u_metal']=m.metallic;p['u_rough']=m.roughness;p['u_emit']=m.emission;p['u_factor']=min(1.,max(0.,obj.factor));p['u_floor']=0
        self._gpu(obj.mesh).render(gl.TRIANGLES)
    def draw_all(self,objects):
        for obj in objects:self.draw(obj)
    def render(self,scene,cue,local_frame,cue_frames):
        # Cache only for a FIXED camera and static geometry within this cue.
        # New scene/shot or changing camera must produce a new key or opt out.
        key=scene.static_key(cue)
        if key is None or key!=self.static_key:
            self.clear(self.static);scene.static(self,cue)
            self.static_key=key
        self.ctx.copy_framebuffer(self.fbo,self.static);self.fbo.use()
        progress=local_frame/max(1,cue_frames-1)
        scene.dynamic(self,cue,progress,local_frame,cue_frames)
        self.ctx.copy_framebuffer(self.resolve,self.fbo)
        return self.resolve.read(components=3,alignment=1)
    def image(self,scene,cue,local_frame,cue_frames):
        from PIL import Image
        return Image.frombytes('RGB',(self.width,self.height),self.render(scene,cue,local_frame,cue_frames)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)

class Scene:
    def static_key(self,cue):return cue["id"]
    def static(self,studio,cue):pass
    def dynamic(self,studio,cue,progress,local_frame,cue_frames):raise NotImplementedError
    def validate(self,timeline):
        """Must return a list of named measurements: pass/actual/details. This is episode-specific."""
        raise NotImplementedError("Implement episode-specific scientific and geometry checks")
