"""Pure CPU mesh primitives. All dimensions use illustrative world units; no hidden 2D paths.
Convention: Z is up. Axial primitives run from local z=0 to z=1, with cylinder base radius 1.
"""
from dataclasses import dataclass
from functools import lru_cache
import math
import numpy as np
PI=math.pi
X=np.array([1.,0.,0.]); Y=np.array([0.,1.,0.]); Z=np.array([0.,0.,1.])

def unit(v):
    v=np.asarray(v,dtype=np.float64); n=np.linalg.norm(v)
    if n<1e-12: raise ValueError("zero-length direction")
    return v/n

def orientation(d):
    z=unit(d); g=Z if abs(z@Z)<.9 else Y
    x=unit(np.cross(g,z)); y=np.cross(z,x)
    return np.stack([x,y,z],axis=1)

def transform(pos=(0,0,0),scale=(1,1,1),basis=None):
    m=np.eye(4,dtype='f4');m[:3,:3]=(np.eye(3) if basis is None else basis)@np.diag(scale)
    if np.any(np.asarray(scale)<=0):raise ValueError("scale must be positive")
    m[:3,3]=pos; return m

def lookat(eye,target,world_up=Z):
    eye=np.array(eye);f=unit(np.asarray(target)-eye);up=unit(world_up)
    if abs(f@up)>.999: up=Y
    r=unit(np.cross(f,up));u=np.cross(r,f)
    m=np.eye(4);m[:3,:3]=np.stack([r,u,-f]);m[:3,3]=-m[:3,:3]@eye
    return m.astype('f4')

def ortho(width,height,near=.05,far=200):
    if min(width,height,near)<=0 or far<=near:raise ValueError("invalid camera bounds")
    return np.array([[2/width,0,0,0],[0,2/height,0,0],[0,0,-2/(far-near),-(far+near)/(far-near)],[0,0,0,1]],'f4')

@dataclass(frozen=True,eq=False)
class Mesh:
    vertices: np.ndarray # rows x,y,z,nx,ny,nz,path_progress (for reveal)
    indices: np.ndarray
    def __post_init__(self):
        v=np.asarray(self.vertices,dtype='f4').reshape(-1,7)
        i=np.asarray(self.indices,dtype='u4').reshape(-1)
        if not len(v) or len(i)%3 or int(i.max())>=len(v) or not np.isfinite(v).all():raise ValueError("invalid mesh")
        if not np.allclose(np.linalg.norm(v[:,3:6],axis=1),1,atol=1e-4):raise ValueError("mesh normals must be unit vectors")
        v.setflags(write=False);i.setflags(write=False)
        object.__setattr__(self,'vertices',v);object.__setattr__(self,'indices',i)

def _v(out,p,n,progress=0):out.append([*p,*n,progress])
def _quad(out,a,b,c,d):out.extend([a,b,c,a,c,d])

@lru_cache(maxsize=32)
def sphere(segments=64,rings=40):
    if segments<8 or rings<4:raise ValueError("sphere resolution too low")
    v=[];i=[]
    for j in range(rings+1):
        t=PI*j/rings
        for k in range(segments+1):
            a=2*PI*k/segments;n=(math.sin(t)*math.cos(a),math.sin(t)*math.sin(a),math.cos(t));_v(v,n,n)
    for j in range(rings):
        for k in range(segments):
            a=j*(segments+1)+k;_quad(i,a,a+1,a+segments+2,a+segments+1)
    return Mesh(v,i)

@lru_cache(maxsize=256)
def rounded_box(dims=(1.,1.,1.),bevel=.08,segments=8):
    """Continuous analytic normals across rounded corners, same approved mesh construction."""
    h=np.asarray(dims,dtype='f8')/2
    if h.shape!=(3,) or min(h)<=0 or bevel<=0:raise ValueError("box dimensions/bevel must be positive")
    r=min(bevel,float(min(h))*.999);core=h-r;v=[];ind=[]
    def grid(hh):return np.r_[np.linspace(-hh,-hh+r,segments+1),np.linspace(hh-r,hh,segments+1)]
    for axis in range(3):
        u=(axis+1)%3;w=(axis+2)%3;aa,bb=grid(h[u]),grid(h[w])
        for sgn in [-1,1]:
            start=len(v)
            for b in bb:
                for a in aa:
                    p=np.zeros(3);p[axis]=h[axis]*sgn;p[u]=a;p[w]=b
                    q=np.clip(p,-core,core);n=unit(p-q);_v(v,q+n*r,n)
            for j in range(len(bb)-1):
                for k in range(len(aa)-1):
                    a=start+j*len(aa)+k;_quad(ind,a,a+1,a+len(aa)+1,a+len(aa))
    return Mesh(v,ind)

@lru_cache(maxsize=64)
def axial(profile,segments=128):
    """Revolved profile as tuples (z1,r1,z2,r2). Separate cap normals."""
    v=[];i=[]
    for z1,r1,z2,r2 in profile:
        st=len(v);dz=z2-z1;dr=r2-r1
        if abs(dz)+abs(dr)<1e-12:continue
        for z,r in [(z1,r1),(z2,r2)]:
            for k in range(segments+1):
                a=2*PI*k/segments;cs,sn=math.cos(a),math.sin(a)
                nr=unit([dz*cs,dz*sn,-dr]);_v(v,[r*cs,r*sn,z],nr)
        for k in range(segments):
            a=st+k;_quad(i,a,a+1,a+segments+2,a+segments+1)
    return Mesh(v,i)

@lru_cache(maxsize=16)
def cylinder(segments=128):
    return axial(((0,0,0,1),(0,1,1,1),(1,1,1,0)),segments)

@lru_cache(maxsize=16)
def cone(segments=64):
    return axial(((0,0,0,1),(0,1,1,0)),segments)

@lru_cache(maxsize=16)
def arrow_mesh(segments=64,head_fraction=.28,shaft_radius=.042,head_radius=.12):
    z=1-head_fraction
    return axial(((0,0,0,shaft_radius),(0,shaft_radius,z,shaft_radius),(z,shaft_radius,z,head_radius),(z,head_radius,1,0)),segments)

def tube(points,radius=.03,segments=32):
    """True swept tube with continuous frame; arclength reveal, works for 3D curves."""
    p=np.asarray(points,dtype='f8')
    if p.ndim!=2 or p.shape[1]!=3 or len(p)<2 or radius<=0:raise ValueError("invalid tube path")
    valid=np.r_[True,np.linalg.norm(np.diff(p,axis=0),axis=1)>1e-9];p=p[valid]
    if len(p)<2:raise ValueError("degenerate tube path")
    lens=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    v=[];ind=[];x=None
    for j,q in enumerate(p):
        d=unit(p[min(j+1,len(p)-1)]-p[max(0,j-1)])
        if x is None:x=orientation(d)[:,0]
        else:
            proj=x-d*(x@d)
            x=unit(proj) if np.linalg.norm(proj)>1e-7 else orientation(d)[:,0]
        y=np.cross(d,x)
        for k in range(segments):
            a=2*PI*k/segments;n=x*math.cos(a)+y*math.sin(a)
            _v(v,q+n*radius,n,lens[j]/lens[-1])
    for j in range(len(p)-1):
        for k in range(segments):
            a=j*segments+k;b=j*segments+(k+1)%segments;_quad(ind,a,b,b+segments,a+segments)
    return Mesh(v,ind)

def ring(radius,z=0,tube_radius=.025,count=320,segments=32):
    a=np.linspace(0,2*PI,count+1)
    return tube(np.c_[radius*np.cos(a),radius*np.sin(a),np.full_like(a,z)],tube_radius,segments)

def point_to_segment(p,a,b):
    p,a,b=map(lambda x:np.asarray(x,dtype='f8'),(p,a,b));d=b-a;t=np.clip((p-a)@d/max(d@d,1e-15),0,1)
    return float(np.linalg.norm(p-a-t*d))
