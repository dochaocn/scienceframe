import math, unittest
import numpy as np
from scienceframe.domains.chemistry import Atom,Bond,Molecule,Reaction,METHANE,OXYGEN,CARBON_DIOXIDE,WATER

class ChemistryTests(unittest.TestCase):
    def test_methane_atom_and_charge_conservation(self):
        r=Reaction(((1,METHANE),(2,OXYGEN)),((1,CARBON_DIOXIDE),(2,WATER)))
        self.assertTrue(r.balanced)
        self.assertEqual(dict(r.atom_counts(r.reactants)),{"C":1,"H":4,"O":4})
        self.assertEqual(r.delta_atoms(),{})
        r.require_balanced()
    def test_unbalanced_and_charge_mismatch(self):
        r=Reaction(((1,METHANE),(1,OXYGEN)),((1,CARBON_DIOXIDE),(2,WATER)))
        self.assertFalse(r.balanced)
        self.assertEqual(r.delta_atoms(),{"O":2})
        with self.assertRaises(ValueError):r.require_balanced()
        a=Molecule("H", (Atom("H",(0,0,0)),), (),0)
        ion=Molecule("H+",a.atoms,(),1)
        self.assertFalse(Reaction(((1,a),),((1,ion),)).balanced)
    def test_geometry_and_bonds(self):
        pos=np.array([a.position for a in METHANE.atoms]);v=pos[1:]-pos[0];v/=np.linalg.norm(v,axis=1)[:,None]
        np.testing.assert_allclose((v@v.T)[np.triu_indices(4,1)],-1/3,atol=1e-12)
        p=np.array([a.position for a in WATER.atoms]);a,b=p[1:]-p[0]
        self.assertAlmostEqual(math.degrees(math.acos(a@b/np.linalg.norm(a)/np.linalg.norm(b))),104.5)
        self.assertEqual([b.order for b in CARBON_DIOXIDE.bonds],[2,2])
    def test_invalid_graph_rejected(self):
        atom=Atom("H",(0,0,0))
        with self.assertRaises(ValueError):Molecule("bad",(atom,), (Bond(0,1),))
        with self.assertRaises(ValueError):Molecule("bad",(atom,atom),())
        with self.assertRaises(ValueError):Reaction(((0,METHANE),),((1,WATER),))
