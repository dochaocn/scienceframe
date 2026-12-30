"""Optional real Blender+OpenGL integration. Set SCIENCEFRAME_TEST_HYBRID=1."""
import json, os, subprocess, tempfile, unittest
from pathlib import Path
import numpy as np
from PIL import Image
from scienceframe.project import DEFAULTS

SCENE = '''
from scienceframe.renderer import Camera
from scienceframe import blender_components as bc, materials as m
class Episode:
    def blender_setup(self, studio):
        import bpy
        self.box=bc.rounded_box(studio,(0,0,0),(2,1,.4),.12,m.BRASS,"beveled box")
        self.ball=bc.sphere(studio,(-1,0,.7),.2,m.ACCENT_VIOLET,"moving electron")
        self.wire=bc.wire(studio,[(-1,0,.3),(0,.6,.3),(1,0,.3)],.04,m.COPPER,"native curve")
        self.render_only=bc.rounded_box(studio,(0,-1,0),(1,.5,.3),.12,m.BRASS,"render-only bevel")
        self.render_only.modifiers[0].show_viewport=False
        self.deform=bc.sphere(studio,(0,1,.5),.15,m.RED,"deformed mesh")
        self.original_x=self.deform.data.vertices[0].co.x
        self.hidden=bc.sphere(studio,(0,0,2),.2,m.RED,"hidden")
        self.hidden.hide_render=True
        self.box.data.materials.append(studio.material(m.STEEL))
        self.box.data.polygons[0].material_index=1
    def blender_frame(self, studio, cue, progress, local_frame, cue_frames):
        studio.camera(Camera(eye=(2,-7,9),target=(0,0,.5),width=4,viewport=(0,0,1,1)))
        self.ball.location.x=-1+2*progress
        self.deform.data.vertices[0].co.x=self.original_x+.12*progress
        self.deform.data.update()
    def validate(self,timeline):
        return [{"name":"test fixture","pass":True}]
'''
@unittest.skipUnless(os.getenv("SCIENCEFRAME_TEST_HYBRID")=="1","requires Blender + ModernGL")
class HybridIntegrationTests(unittest.TestCase):
    def test_native_mesh_material_animation_and_render(self):
        from scienceframe.hybrid_backend import export_jobs, render_jobs
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            (root/"scene.py").write_text(SCENE)
            cfg={**DEFAULTS,"width":240,"height":320}
            t={"frames":2,"fps":24,"rows":[{"id":"a","start_frame":0,"end_frame":2}]}
            manifest=export_jobs(root,cfg,t,[0,1],root/"bridge")
            data=json.loads(manifest.read_text())
            self.assertEqual(data["schema"],1)
            frames=data["frames"]
            self.assertEqual([x["frame"] for x in frames],[0,1])
            a,b=frames
            def parts(f,name):return [x for x in f["objects"] if x["name"]==name]
            self.assertFalse(parts(a,"hidden"))
            self.assertEqual(len(parts(a,"beveled box")),2)
            self.assertNotEqual(parts(a,"beveled box")[0]["material"],parts(a,"beveled box")[1]["material"])
            self.assertTrue(parts(a,"native curve"))
            x,y=parts(a,"moving electron")[0],parts(b,"moving electron")[0]
            self.assertEqual(x["mesh"],y["mesh"])
            self.assertAlmostEqual(x["matrix"][0][3],-1)
            self.assertAlmostEqual(y["matrix"][0][3],1)
            self.assertNotEqual(parts(a,"deformed mesh")[0]["mesh"],parts(b,"deformed mesh")[0]["mesh"])
            bevel=parts(a,"render-only bevel")[0]
            with np.load(manifest.parent/"meshes"/(bevel["mesh"]+".npz"),allow_pickle=False) as mesh:
                self.assertGreater(len(mesh["indices"]),36,"Render-only bevel must be evaluated, not the undeformed cube")
            for part in a["objects"]:
                with np.load(manifest.parent/"meshes"/(part["mesh"]+".npz"),allow_pickle=False) as mesh:
                    self.assertGreater(len(mesh["indices"]),0)
                    np.testing.assert_allclose(np.linalg.norm(mesh["vertices"][:,3:6],axis=1),1,atol=1e-4)
            vp=np.asarray(a["camera"]["view_projection"])
            self.assertEqual(vp.shape,(4,4))
            pos=vp@np.array([0,0,.5,1.])
            np.testing.assert_allclose(pos[:2]/pos[3],[0,0],atol=1e-5)
            imgs=[root/"a.png",root/"b.png"]
            render_jobs(root,cfg,t,list(zip([0,1],imgs)))
            ar,br=[np.asarray(Image.open(f).convert("RGB")) for f in imgs]
            self.assertEqual(ar.shape,(320,240,3))
            self.assertGreater(np.mean(np.abs(ar.astype(float)-br)),.1)
            # Native fallback remains a real Blender render; the Eevee identifier
            # is compatible with both 4.x and 5.x.
            from scienceframe.blender_backend import render_jobs as render_native
            render_native(root,{**cfg,"engine":"blender","blender_render_engine":"BLENDER_EEVEE_NEXT","blender_samples":8},t,[(0,root/"native.png")])
            with Image.open(root/"native.png") as native:
                self.assertEqual(native.size,(240,320))
                self.assertGreater(np.asarray(native).std(),1)

    def test_unsupported_material_fails_explicitly(self):
        from scienceframe.hybrid_backend import export_jobs
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            scene=SCENE.replace('self.box.data.materials.append(studio.material(m.STEEL))',
                'self.box.data.materials[0].node_tree.nodes.get("Principled BSDF").inputs["Alpha"].default_value=.5\n        self.box.data.materials.append(studio.material(m.STEEL))')
            (root/"scene.py").write_text(scene)
            t={"frames":1,"fps":24,"rows":[{"id":"a","start_frame":0,"end_frame":1}]}
            with self.assertRaises(subprocess.CalledProcessError):
                export_jobs(root,{**DEFAULTS,"width":240,"height":320},t,[0],root/"bridge")
