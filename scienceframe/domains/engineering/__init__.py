"""Teaching models for ordinary external spur gears.

Analytic pitch kinematics and illustrative involute flanks, not a manufacturing,
strength, lubrication, contact stress, or tolerance design tool.
"""
from dataclasses import dataclass
from functools import lru_cache
import math
import numpy as np

def _inv(a):return math.tan(a)-a

@dataclass(frozen=True)
class SpurGear:
    teeth:int
    module:float
    # Deliberate thin-tooth clearance for schematic meshing, not a tolerance spec.
    thickness_fraction:float=.90
    def __post_init__(self):
        if type(self.teeth) is not int or self.teeth<18:raise ValueError("teaching involute model requires >=18 teeth")
        if not math.isfinite(self.module) or self.module<=0:raise ValueError("positive module required")
        if not .70<=self.thickness_fraction<=1:raise ValueError("invalid schematic tooth thickness")
    @property
    def pitch_radius(self):return self.teeth*self.module/2
    @property
    def base_radius(self):return self.pitch_radius*math.cos(math.radians(20))
    @property
    def tip_radius(self):return self.pitch_radius+self.module
    @property
    def root_radius(self):return self.pitch_radius-1.25*self.module
    def half_angle(self,r):
        if not self.base_radius<=r<=self.tip_radius+1e-12:raise ValueError("radius outside involute flank")
        return math.pi/(2*self.teeth)*self.thickness_fraction+_inv(math.radians(20))-_inv(math.acos(min(1,self.base_radius/r)))
    @lru_cache(maxsize=64)
    def outline(self):
        """CCW sampled planar tooth outline. Root connectors are schematic."""
        pitch=2*math.pi/self.teeth;rb=max(self.base_radius,self.root_radius)
        rr,ra=self.root_radius,self.tip_radius
        rad=np.linspace(rb,ra,9);h0=self.half_angle(rb);ht=self.half_angle(ra)
        if not 0<ht<h0<pitch/2:raise ValueError("bad sampled tooth geometry")
        pts=[]
        def add(radius,theta):
            v=(radius*math.cos(theta),radius*math.sin(theta))
            if not pts or math.dist(v,pts[-1])>1e-10:pts.append(v)
        for i in range(self.teeth):
            c=i*pitch
            for a in np.linspace(-pitch/2,-h0,5):add(rr,c+a)
            for r in rad:add(r,c-self.half_angle(float(r)))
            for a in np.linspace(-ht,ht,5):add(ra,c+a)
            for r in rad[::-1]:add(r,c+self.half_angle(float(r)))
            for a in np.linspace(h0,pitch/2,5):add(rr,c+a)
        if math.dist(pts[0],pts[-1])<1e-10:pts.pop()
        p=np.asarray(pts);p.setflags(write=False);return p

def _rot(points,angle):
    c,s=math.cos(angle),math.sin(angle)
    return np.asarray(points)@np.array(((c,s),(-s,c)))

def polygons_overlap(a,b,tol=1e-10):
    """Strict interior overlap for simple CCW planar polygons, including containment.

    Broad-phase bounding box limits segment tests for gear teeth. Exact edge touch
    is permitted; the educational gears have deliberate clearance.
    """
    a,b=np.asarray(a,float),np.asarray(b,float)
    lo=np.maximum(a.min(0),b.min(0));hi=np.minimum(a.max(0),b.max(0))
    if np.any(hi-lo<=tol):return False
    def near_edges(p):
        q=np.roll(p,-1,axis=0);keep=np.all(np.maximum(p,q)>=lo-tol,axis=1)&np.all(np.minimum(p,q)<=hi+tol,axis=1)
        return p[keep],q[keep]
    p,q=near_edges(a);r,s=near_edges(b)
    def cross(x,y):return x[...,0]*y[...,1]-x[...,1]*y[...,0]
    if len(p) and len(r):
        pq=(q-p)[:,None,:];rs=(s-r)[None,:,:]
        a1=cross(pq,r[None,:,:]-p[:,None,:]);a2=cross(pq,s[None,:,:]-p[:,None,:])
        b1=cross(rs,p[:,None,:]-r[None,:,:]);b2=cross(rs,q[:,None,:]-r[None,:,:])
        if np.any((((a1>tol)&(a2<-tol))|((a1<-tol)&(a2>tol)))&(((b1>tol)&(b2<-tol))|((b1<-tol)&(b2>tol)))):return True
    def contains_outer(points,poly):
        # Include contained vertices on the shared broad-phase bbox boundary.
        # Inward edge samples catch coincident boundaries without treating touch
        # itself as an intersection.
        d=np.roll(points,-1,axis=0)-points
        length=np.linalg.norm(d,axis=1)
        inward=np.column_stack((-d[:,1],d[:,0]))/np.maximum(length[:,None],tol)
        points=np.vstack((points,points+d*.5+inward*(100*tol)))
        points=points[np.all(points>=lo-tol,axis=1)&np.all(points<=hi+tol,axis=1)]
        if not len(points):return False
        x,y=points[:,0,None],points[:,1,None]
        p,q=poly,np.roll(poly,-1,axis=0)
        span=((p[None,:,1]>y)!=(q[None,:,1]>y))
        d=q[:,1]-p[:,1]
        crossx=p[None,:,0]+(y-p[None,:,1])*(q-p)[None,:,0]/np.where(abs(d)>tol,d,1)
        diff=points[:,None,:]-p[None,:,:]
        edge=(q-p)[None,:,:]
        on=(abs(cross(edge,diff))<=tol*np.maximum(np.linalg.norm(edge,axis=2),tol))&np.all(points[:,None,:]>=np.minimum(p,q)[None,:,:]-tol,axis=2)&np.all(points[:,None,:]<=np.maximum(p,q)[None,:,:]+tol,axis=2)
        return bool(np.any((np.count_nonzero(span&(x<crossx),axis=1)%2!=0)&~np.any(on,axis=1)))
    return contains_outer(a,b) or contains_outer(b,a)

@dataclass(frozen=True)
class GearPair:
    driver:SpurGear
    driven:SpurGear
    def __post_init__(self):
        if not isinstance(self.driver,SpurGear) or not isinstance(self.driven,SpurGear) or not math.isclose(self.driver.module,self.driven.module,rel_tol=1e-12):raise ValueError("same module required")
    @property
    def center_distance(self):return self.driver.pitch_radius+self.driven.pitch_radius
    @property
    def velocity_ratio(self):return -self.driver.teeth/self.driven.teeth
    @property
    def phase(self):
        pitch=2*math.pi/self.driven.teeth
        return (math.pi-pitch/2)%pitch
    def angles(self,driver_angle):return driver_angle,self.phase+self.velocity_ratio*driver_angle
    def overlaps(self,driver_angle):
        a,b=self.angles(driver_angle)
        p=_rot(self.driver.outline(),a);q=_rot(self.driven.outline(),b)+np.array((self.center_distance,0.))
        return polygons_overlap(p,q)
