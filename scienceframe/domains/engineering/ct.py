"""Educational monoenergetic parallel-beam CT: analytic ellipse projections and FBP.

Dimensionless 2-D synthetic phantom, not clinical scanner software or a dose model.
All regions are additive attenuation contrast; no real anatomical or clinical data.
"""
from dataclasses import dataclass
import numpy as np
import math

@dataclass(frozen=True)
class Ellipse:
    x:float
    y:float
    a:float
    b:float
    mu:float
    def __post_init__(self):
        if not all(math.isfinite(v) for v in (self.x,self.y,self.a,self.b,self.mu)) or min(self.a,self.b)<=0:
            raise ValueError("finite ellipse with positive semiaxes")
    def sample(self,x,y):
        return self.mu*(((x-self.x)/self.a)**2+((y-self.y)/self.b)**2<=1)
    def projection(self,theta,s):
        c=np.cos(theta); t=np.sin(theta)
        radius=np.sqrt((self.a*c)**2+(self.b*t)**2)
        q=(np.asarray(s)-self.x*c-self.y*t)/radius
        return self.mu*2*self.a*self.b/radius*np.sqrt(np.maximum(0,1-q*q))

# Positive outer attenuation; negative lung contrasts are inside the outer ellipse.
PHANTOM=(Ellipse(0,0,.83,.67,.45),Ellipse(-.35,.08,.23,.42,-.32),
         Ellipse(.35,.08,.23,.42,-.32),Ellipse(0,-.40,.15,.13,.68),
         Ellipse(-.32,.10,.075,.075,.45),Ellipse(.15,-.14,.16,.11,.18))

def attenuation_map(regions,x,y):
    return sum(e.sample(x,y) for e in regions)
def projection(regions,theta,s):
    return sum(e.projection(theta,s) for e in regions)
def transmission(p):
    return np.exp(-np.asarray(p))
def scan(regions=PHANTOM,angles=180,detectors=128):
    if not isinstance(angles,int) or angles<1 or not isinstance(detectors,int) or detectors<16:
        raise ValueError("positive angles and at least 16 detectors")
    theta=np.arange(angles)*np.pi/angles
    s=np.linspace(-1.2,1.2,detectors)
    return theta,s,projection(regions,theta[:,None],s[None,:])
def reconstruct(theta,s,p,res=72,filtered=True):
    theta,s,p=np.asarray(theta),np.asarray(s),np.asarray(p)
    if len(theta)<1 or p.shape!=(len(theta),len(s)) or len(s)<2 or res<8:
        raise ValueError("invalid projection dimensions")
    ds=float(s[1]-s[0])
    if ds<=0 or not np.allclose(np.diff(s),ds):raise ValueError("uniform increasing detector coordinates required")
    # Zero padding avoids circular wrap; ramp in cycles per unit length.
    if filtered:
        size=2**math.ceil(math.log2(2*len(s)))
        data=np.fft.rfft(p,n=size,axis=1)
        data*=abs(np.fft.rfftfreq(size,ds))[None,:]
        p=np.fft.irfft(data,n=size,axis=1)[:,:len(s)]
    a=np.linspace(-1,1,res);x,y=np.meshgrid(a,a)
    result=np.zeros_like(x)
    for th,row in zip(theta,p):
        result+=np.interp(x*np.cos(th)+y*np.sin(th),s,row,left=0,right=0)
    return result*np.pi/len(theta)

def truth(res=72):
    a=np.linspace(-1,1,res);x,y=np.meshgrid(a,a)
    return attenuation_map(PHANTOM,x,y)

def normalized_rmse(a,b):
    return float(np.sqrt(np.mean((np.asarray(a)-b)**2))/max(1e-9,float(np.max(abs(b)))))
