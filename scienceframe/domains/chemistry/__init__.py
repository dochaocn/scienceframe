"""Molecular graph, schematic conformers, and exact elemental/charge bookkeeping."""
from collections import Counter
from dataclasses import dataclass
import math
import numpy as np

# Explicitly supported atoms, rather than accepting fictitious element symbols.
ELEMENTS=frozenset("H He Li Be B C N O F Ne Na Mg Al Si P S Cl Ar K Ca Sc Ti V Cr Mn Fe Co Ni Cu Zn Ga Ge As Se Br Kr Rb Sr Y Zr Nb Mo Tc Ru Rh Pd Ag Cd In Sn Sb Te I Xe Cs Ba La Ce Pr Nd Pm Sm Eu Gd Tb Dy Ho Er Tm Yb Lu Hf Ta W Re Os Ir Pt Au Hg Tl Pb Bi Po At Rn Fr Ra Ac Th Pa U Np Pu Am Cm Bk Cf Es Fm Md No Lr Rf Db Sg Bh Hs Mt Ds Rg Cn Nh Fl Mc Lv Ts Og".split())

@dataclass(frozen=True)
class Atom:
    element:str
    position:tuple
    def __post_init__(self):
        if self.element not in ELEMENTS:raise ValueError("unknown element "+self.element)
        pos=tuple(self.position)
        if len(pos)!=3 or not all(math.isfinite(v) for v in pos):raise ValueError("finite XYZ required")
        object.__setattr__(self,"position",pos)

@dataclass(frozen=True)
class Bond:
    a:int
    b:int
    order:int=1
    def __post_init__(self):
        if type(self.a) is not int or type(self.b) is not int or min(self.a,self.b)<0 or self.a==self.b or self.order not in (1,2,3):
            raise ValueError("invalid bond")

@dataclass(frozen=True)
class Molecule:
    name:str
    atoms:tuple
    bonds:tuple
    charge:int=0
    def __post_init__(self):
        if not self.name or not self.atoms or type(self.charge) is not int:raise ValueError("invalid molecule")
        atoms,bonds=tuple(self.atoms),tuple(self.bonds)
        if not all(isinstance(a,Atom) for a in atoms):raise ValueError("invalid atom")
        if len({a.position for a in atoms})!=len(atoms):raise ValueError("coincident atom centers")
        used=set()
        for b in bonds:
            if not isinstance(b,Bond) or max(b.a,b.b)>=len(atoms):raise ValueError("invalid bond endpoint")
            key=tuple(sorted((b.a,b.b)))
            if key in used:raise ValueError("duplicate bond")
            used.add(key)
        object.__setattr__(self,"atoms",atoms);object.__setattr__(self,"bonds",bonds)
    @property
    def counts(self):return Counter(a.element for a in self.atoms)
    @property
    def formula(self):
        counts=self.counts
        order=(["C"]+(["H"] if "H" in counts else [])+sorted(set(counts)-{"C","H"})) if "C" in counts else sorted(counts)
        return "".join(e+(str(counts[e]) if counts[e]>1 else "") for e in order)

@dataclass(frozen=True)
class Reaction:
    """Stoichiometric statement, not kinetics or reaction mechanism."""
    reactants:tuple
    products:tuple
    def __post_init__(self):
        for side in (self.reactants,self.products):
            if not side:raise ValueError("reaction needs both sides")
            for coeff,mol in side:
                if type(coeff) is not int or coeff<=0 or not isinstance(mol,Molecule):raise ValueError("positive integer coefficient and Molecule required")
    @staticmethod
    def atom_counts(side):
        result=Counter()
        for coeff,mol in side:
            for el,n in mol.counts.items():result[el]+=coeff*n
        return result
    @staticmethod
    def charge(side):return sum(coeff*mol.charge for coeff,mol in side)
    def delta_atoms(self):
        a,b=self.atom_counts(self.reactants),self.atom_counts(self.products)
        return {e:b[e]-a[e] for e in sorted(a.keys()|b.keys()) if b[e]!=a[e]}
    @property
    def balanced(self):return not self.delta_atoms() and self.charge(self.reactants)==self.charge(self.products)
    def require_balanced(self):
        if not self.balanced:raise ValueError(f"unbalanced reaction: atom delta {self.delta_atoms()}, charge delta {self.charge(self.products)-self.charge(self.reactants)}")
    @staticmethod
    def expanded(side):return [m for n,m in side for _ in range(n)]

# Educational conformers: connectivity/angles are meaningful; radii and lengths
# are stylized and do not claim measured bond distances.
_t=np.asarray([(1,1,1),(1,-1,-1),(-1,1,-1),(-1,-1,1)])*.83/math.sqrt(3)
METHANE=Molecule("methane",(Atom("C",(0.,0.,0.)),)+tuple(Atom("H",tuple(p)) for p in _t),tuple(Bond(0,i) for i in range(1,5)))
OXYGEN=Molecule("oxygen",(Atom("O",(-.48,0,0)),Atom("O",(.48,0,0))),(Bond(0,1,2),))
CARBON_DIOXIDE=Molecule("carbon dioxide",(Atom("C",(0,0,0)),Atom("O",(-.95,0,0)),Atom("O",(.95,0,0))),(Bond(0,1,2),Bond(0,2,2)))
_a=math.radians(104.5/2)
WATER=Molecule("water",(Atom("O",(0,0,0)),Atom("H",(.80*math.sin(_a),.80*math.cos(_a),0)),Atom("H",(-.80*math.sin(_a),.80*math.cos(_a),0))),(Bond(0,1),Bond(0,2)))
HYDROGEN=Molecule("hydrogen",(Atom("H",(-.37,0,0)),Atom("H",(.37,0,0))),(Bond(0,1),))
NITROGEN=Molecule("nitrogen",(Atom("N",(-.48,0,0)),Atom("N",(.48,0,0))),(Bond(0,1,3),))
