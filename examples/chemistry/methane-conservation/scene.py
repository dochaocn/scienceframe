"""Stoichiometric before/after snapshot, not a methane reaction mechanism."""
import math,numpy as np
from scienceframe.renderer import Camera
from scienceframe.domains.chemistry import Reaction,METHANE,OXYGEN,CARBON_DIOXIDE,WATER
from scienceframe.domains.chemistry.models import MoleculeModel,appearance
R=Reaction(((1,METHANE),(2,OXYGEN)),((1,CARBON_DIOXIDE),(2,WATER)))
ORIGINS=[(0,1.3,1.1),(-1.45,-.85,1.1),(1.45,-.85,1.1)]
CAM=Camera(eye=(1.6,-4.0,14.0),target=(0,0,1.0),width=5.2,viewport=(0,.23,1,.54))

class Episode:
    def blender_setup(self,studio):
        self.groups=[]
        for side in (R.reactants,R.products):
            self.groups.append([MoleculeModel(studio,m,p) for m,p in zip(R.expanded(side),ORIGINS)])
    def blender_frame(self,studio,cue,progress,local_frame,cue_frames):
        studio.camera(CAM)
        products=cue["id"]=="after"
        for i,group in enumerate(self.groups):
            for j,model in enumerate(group):
                model.show(i==int(products))
                # Rigid rotation reveals spatial conformation, not molecular dynamics.
                model.pose(ORIGINS[j],.22+.50*progress)
    def validate(self,t):
        gap=99.;screen_gap=99.
        direction=np.array(CAM.eye)-CAM.target;direction/=np.linalg.norm(direction)
        projection=np.eye(3)-np.outer(direction,direction)
        for side in (R.reactants,R.products):
            for theta in np.linspace(.22,.72,41):
                c,s=math.cos(theta),math.sin(theta);rot=np.array([[c,-s,0],[s,c,0],[0,0,1]])
                atoms=[]
                for mol,p in zip(R.expanded(side),ORIGINS):
                    for a in mol.atoms:atoms.append((rot@np.array(a.position)+p,appearance(a.element)[0]))
                for i,(p,r) in enumerate(atoms):
                    for q,s in atoms[:i]:
                        gap=min(gap,float(np.linalg.norm(p-q)-r-s))
                        screen_gap=min(screen_gap,float(np.linalg.norm(projection@(p-q))-r-s))
        return [{"name":"原子守恒 C/H/O","pass":not R.delta_atoms(),"actual":dict(R.atom_counts(R.reactants))},
                {"name":"反应电荷守恒","pass":R.charge(R.reactants)==R.charge(R.products),"actual":R.charge(R.reactants)},
                {"name":"球棍示意原子不相交","pass":gap>0,"actual":gap},
                {"name":"固定机位下所有原子可分别计数","pass":screen_gap>0,"actual":screen_gap}]
