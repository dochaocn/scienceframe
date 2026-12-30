"""Reusable mechanical and educational models, composed from physically spaced mesh primitives."""
import math,numpy as np
from . import geometry as g,materials as m
from .renderer import box,ball,rod,arrow,curve,Object3D

def platform(dims=(6.8,4.8,.32),pos=(0,0,0)):
    x,y,z=pos;w,h,d=dims
    base=box(pos,dims,.12,m.STAGE,"machined pedestal")
    inset=box((x,y,z+d/2+.025),(w-.28,h-.28,.05),.024,m.INLAY,"inlaid top")
    return [base,inset]

def wire(points,radius=.067,material=m.COPPER):
    # Geometric union-like contacts at adjacent joints are intentional, not accidental collisions.
    p=[np.asarray(x) for x in points]
    result=[rod(a,b,radius,material,"wire") for a,b in zip(p,p[1:]) if np.linalg.norm(b-a)>1e-9]
    result += [ball(x,radius,material,"wire rounded joint") for x in p[1:-1]]
    return result

def strip_magnet(center=(0,0,.8),length=3.5,depth=.9,height=.6):
    x,y,z=center
    return [box((x-length/4,y,z),(length/2,depth,height),.08,m.BLUE,"S pole"),
            box((x+length/4,y,z),(length/2,depth,height),.08,m.RED,"N pole")]

def plates(center=(0,0,.9),gap=1.04,thickness=.24,depth=1.60,height=1.50):
    """Orthogonal x-directed capacitor plates; gap is true clear distance."""
    x,y,z=center;sep=(gap+thickness)/2;res=[]
    for side in (-1,1):
        px=x+side*sep
        res += [box((px,y,z-height/2-.06),(.57,depth+.24,.12),.05,m.BASE,"plate mount"),
                box((px,y,z),(thickness,depth,height),.065,m.BRASS,"plate"),
                rod((px+side*thickness/2,y,z-.25),(px+side*(thickness/2+.32),y,z-.25),.09,m.STEEL,"terminal")]
    return res

def charge_mark(pos,positive=True,extent=.12,r=.014,flat=False,material=None):
    x,y,z=pos;ma=material or (m.GOLD if positive else m.BLUE)
    objs=[rod((x-extent/2,y,z),(x+extent/2,y,z),r,ma,"charge sign")]
    if positive:
        a,b=((x,y-extent/2,z),(x,y+extent/2,z)) if flat else ((x,y,z-extent/2),(x,y,z+extent/2))
        objs.append(rod(a,b,r,ma,"charge sign"))
    return objs

def battery(center=(0,0,.45),length=1.8,depth=.9,height=.5):
    x,y,z=center;res=[box(center,(length,depth,height),.1,m.RUBBER,"battery case")]
    for side,ma in [(-1,m.RED),(1,m.BLUE)]:
        px=x+side*(length/2-.22);pz=z+height/2+.04
        res += [box((px,y,pz),(.36,.47,.08),.025,ma,"terminal"),
                rod((x+side*length/2,y,z),(x+side*(length/2+.14),y,z),.11,m.STEEL,"contact")]
        res += charge_mark((px,y,pz+.045),side==-1,.17,.019,flat=True,material=m.WHITE)
    return res

def resistor(a,b,radius=.20):
    """Ceramic body and concentric color bands; connect wires to the two endpoints."""
    a,b=np.asarray(a,dtype=float),np.asarray(b,dtype=float);d=b-a;L=np.linalg.norm(d);u=d/L
    if L<.5:raise ValueError("resistor too short")
    p=a+.17*d;q=a+.83*d
    out=[rod(a,p,.065,m.STEEL,"resistor lead"),rod(q,b,.065,m.STEEL,"resistor lead"),rod(p,q,radius,m.CERAMIC,"resistor")]
    for frac,ma in [(.30,m.RED),(.43,m.BRASS),(.67,m.BASE)]:
        c=a+frac*d;out.append(rod(c-.035*u,c+.035*u,radius+.002,ma,"color band"))
    return out

def field_grid(origin=(-2,-1,.3),nx=3,ny=2,step=(2,2),direction=(0,0,1),length=1.,material=m.MAGNETIC):
    x,y,z=origin
    return [arrow((x+i*step[0],y+j*step[1],z),direction,length,material,.8,"field direction glyph") for i in range(nx) for j in range(ny)]
