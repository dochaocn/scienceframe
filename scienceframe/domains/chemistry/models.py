"""Ball-and-stick models built as native Blender objects; no molecular simulation."""
import numpy as np
from scienceframe import blender_components as bc,materials as m
from scienceframe.geometry import unit
from scienceframe.domains.models import set_visible

# Consistent pedagogical palette, explicitly not an atom size measurement.
APPEARANCE={
    "C":(.27,m.hexmat("64748B",.18,.39)),
    "H":(.16,m.WHITE),
    "O":(.24,m.hexmat("E25E54",.10,.40)),
    "N":(.24,m.BLUE),
    "Cl":(.27,m.GREEN),
    "S":(.26,m.GOLD),
}
def appearance(element):
    return APPEARANCE.get(element,(.23,m.STEEL))

class MoleculeModel:
    def __init__(self,studio,molecule,origin=(0,0,0),scale=1.):
        import bpy
        if scale<=0:raise ValueError("scale must be positive")
        root=bpy.data.objects.new(molecule.name+" group",None);studio.scene.collection.objects.link(root)
        self.root=root;self.objects=[];self.atoms=[];self.bonds=[]
        p=np.asarray([a.position for a in molecule.atoms])*scale
        for i,atom in enumerate(molecule.atoms):
            r,mat=appearance(atom.element)
            ob=bc.sphere(studio,p[i],r*scale,mat,atom.element+" atom")
            self.atoms.append(ob)
        for b in molecule.bonds:
            a,c=p[b.a],p[b.b];direction=unit(c-a);axis=np.array((0,0,1.)) if abs(direction[2])<.9 else np.array((0,1,0.))
            side=unit(np.cross(direction,axis))
            for j in range(b.order):
                delta=side*(j-(b.order-1)/2)*.085*scale
                self.bonds.append(bc.rod(studio,a+delta,c+delta,.032*scale,m.STEEL,"bond"))
        self.objects=self.atoms+self.bonds
        for ob in self.objects:ob.parent=root
        root.location=origin
    def pose(self,origin,angle=0.):
        self.root.location=origin;self.root.rotation_euler.z=angle
    def show(self,visible):set_visible(self.objects,visible)
