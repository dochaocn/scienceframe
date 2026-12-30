"""Physics-specific apparatus. Shared geometry/materials stay in the core."""
import numpy as np
from ... import materials as m,blender_components as bc
from ...renderer import box,rod,arrow
from . import materials as pm

def _plate_layout(center,gap,thickness,depth,height):
    if min(gap,thickness,depth,height)<=0:raise ValueError("positive clear gap and plate dimensions required")
    x,y,z=center;sep=(gap+thickness)/2;res=[]
    for side in (-1,1):
        px=x+side*sep
        res += [("box",((px,y,z-height/2-.06),(.57,depth+.24,.12),.05,m.BASE,"plate mount")),
                ("box",((px,y,z),(thickness,depth,height),.065,m.BRASS,"plate")),
                ("rod",((px+side*thickness/2,y,z-.25),(px+side*(thickness/2+.32),y,z-.25),.09,m.STEEL,"terminal"))]
    return res

def plates(center=(0,0,.9),gap=1.04,thickness=.24,depth=1.60,height=1.50):
    """Orthogonal capacitor plate descriptors; gap is true clear distance."""
    return [(box if kind=="box" else rod)(*args) for kind,args in _plate_layout(center,gap,thickness,depth,height)]

def native_plates(studio,center=(0,0,.9),gap=1.04,thickness=.24,depth=1.60,height=1.50):
    """The identical physical layout built as native bpy objects."""
    return [(bc.rounded_box if kind=="box" else bc.rod)(studio,*args) for kind,args in _plate_layout(center,gap,thickness,depth,height)]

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
    a,b=np.asarray(a,dtype=float),np.asarray(b,dtype=float);d=b-a;L=np.linalg.norm(d)
    if L<.5:raise ValueError("resistor too short")
    u=d/L
    p=a+.17*d;q=a+.83*d
    out=[rod(a,p,.065,m.STEEL,"resistor lead"),rod(q,b,.065,m.STEEL,"resistor lead"),rod(p,q,radius,m.CERAMIC,"resistor")]
    for frac,ma in [(.30,m.RED),(.43,m.BRASS),(.67,m.BASE)]:
        c=a+frac*d;out.append(rod(c-.035*u,c+.035*u,radius+.002,ma,"color band"))
    return out

def field_grid(origin=(-2,-1,.3),nx=3,ny=2,step=(2,2),direction=(0,0,1),length=1.,material=pm.MAGNETIC):
    x,y,z=origin
    return [arrow((x+i*step[0],y+j*step[1],z),direction,length,material,.8,"field direction glyph") for i in range(nx) for j in range(ny)]

def magnet(studio,center=(0,0,0),length=2.,width=.65,height=.65):
    x,y,z=center
    left=bc.rounded_box(studio,(x-length/4,y,z),(length/2,width,height),.04,m.BLUE,"magnet S")
    right=bc.rounded_box(studio,(x+length/4,y,z),(length/2,width,height),.04,m.RED,"magnet N")
    return left,right
