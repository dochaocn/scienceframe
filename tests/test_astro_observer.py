"""Physics sign conventions and a real bpy export of the astronomical instruments."""
import json
import os
import tempfile
import unittest
from pathlib import Path

import numpy as np
from scienceframe.domains.astronomy.parallax import AnnualParallax, PolarField
from scienceframe.domains.astronomy.photospheres import land_mask, surface_tiles, globe
from scienceframe.domains.astronomy.telescope import SpaceTelescope

class PolarFieldTests(unittest.TestCase):
    def test_fixed_direction_and_distance_scaling(self):
        camera = PolarField(200)
        for t in np.linspace(0,1,41):
            p=AnnualParallax(.2)
            # Sky tangent plane basis is (+X, -Y); the physical far star has
            # 2.5 times the distance and the same initial line of sight.
            projected=camera.project(p.observer(t),[[0,0,1000],[0,0,2500]])
            # AnnualParallax uses +Y as its SECOND tangent coordinate at +90°.
            # Looking into +Z, a right-handed camera with right +X has up -Y.
            np.testing.assert_allclose(projected[0],p.offset(t)*[1.,-1.],atol=1e-12)
            np.testing.assert_allclose(projected[1]*2.5,projected[0],atol=1e-12)
        np.testing.assert_allclose(camera.project(AnnualParallax.observer(.25),[0,0,1000]),[0,-.2],atol=1e-12)
        np.testing.assert_allclose(camera.project([.3,2.,1.],[.5,1.,3.]),[20.,100.])

    def test_invalid(self):
        for f in (0,-3,np.nan,np.inf):
            with self.assertRaises(ValueError): PolarField(f)
            with self.assertRaises(ValueError): SpaceTelescope(None,f)
            with self.assertRaises(ValueError): globe(None,'test',f,'sun')
        for p in [[1,2],[1,2,-1],[0,0,0],[np.nan,0,1]]:
            with self.assertRaises(ValueError): PolarField(2).project([0,0,0],p)

    def test_surface_and_coastline(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'test.shp'
            path.write_bytes(b'short')
            with self.assertRaises(ValueError): land_mask(path,90,50)
        for kind in ('sun','gold','earth','venus'):
            a,mat=surface_tiles(104,50,kind,np.zeros((50,104),bool))
            self.assertEqual(a.shape,(50,104))
            self.assertTrue(0<=int(a.min())<int(a.max())<len(mat))
            np.testing.assert_equal(a,surface_tiles(104,50,kind,np.zeros_like(a))[0])
            if kind=='venus':
                self.assertEqual(len(mat),8)
                self.assertFalse(np.array_equal(a,surface_tiles(104,50,kind,seed=48)[0]))
        for w,h,kind in [(63,40,'sun'),(100,39,'gold'),(64,40,'earth'),(90,80,'other')]:
            with self.assertRaises(ValueError): surface_tiles(w,h,kind)

    @unittest.skipUnless(os.environ.get('SCIENCEFRAME_TEST_HYBRID')=='1','requires Blender + GL')
    def test_optical_axis_and_mesh_extents(self):
        from scienceframe.hybrid_backend import export_jobs,BridgeRenderer
        from scienceframe.project import DEFAULTS
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            (p/'scene.py').write_text("""
from scienceframe.renderer import Camera
from scienceframe.domains.astronomy.telescope import SpaceTelescope
from scienceframe.domains.astronomy.photospheres import globe
class Episode:
    def blender_setup(self,st):
        self.t=SpaceTelescope(st,2)
        self.sun=globe(st,'sphere',.4,'sun',resolution=(80,48))
        self.sun.location=(0,0,-1.8)
    def blender_frame(self,st,cue,u,k,n):
        st.camera(Camera(eye=(4,-8,4),target=(0,0,-.6),width=4))
        self.t.pose((.5*u,0,0),(0,0,1))
    def validate(self,t): return []
""")
            cfg={**DEFAULTS,'width':270,'height':480}
            timeline={'frames':2,'rows':[{'id':'test','start_frame':0,'end_frame':2}]}
            manifest=export_jobs(p,cfg,timeline,[0,1],p/'data')
            renderer=BridgeRenderer(manifest,cfg)
            frames=json.loads(manifest.read_text())['frames']
            self.assertNotEqual(renderer.draw(frames[0]),renderer.draw(frames[1]))
            for i,frame in enumerate(frames):
                clouds=[]
                for part in frame['objects']:
                    if part['name']=='sphere': continue
                    matrix=np.asarray(part['matrix'])
                    with np.load(p/'data'/'meshes'/(part['mesh']+'.npz')) as mesh:
                        pts=mesh['vertices'][:,:3]@matrix[:3,:3].T+matrix[:3,3]-[i*.5,0,0]
                    clouds.append(pts)
                points=np.concatenate(clouds)
                self.assertTrue(np.all(np.abs(points).max(0)<=SpaceTelescope.HALF_EXTENT+1.e-5))
                self.assertAlmostEqual(float(points[:,2].min()),-1.,places=5)
                self.assertAlmostEqual(float(points[:,2].max()),1.,places=5)
                self.assertGreater(points[:,2].min()-(-1.8+.4),.39999)
