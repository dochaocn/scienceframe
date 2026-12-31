import json
import os
import tempfile
import unittest
from pathlib import Path
from scienceframe.project import DEFAULTS

@unittest.skipUnless(os.getenv('SCIENCEFRAME_TEST_HYBRID')=='1','requires Blender + GL')
class RigidExportTests(unittest.TestCase):
    def test_opt_in_matches_dynamic_mesh_export_exactly(self):
        from scienceframe.hybrid_backend import export_jobs,BridgeRenderer
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)
            code="""
from scienceframe import blender_components as bc
from scienceframe import materials as m
from scienceframe.renderer import Camera
class Episode:
    def blender_setup(self,st):
        self.obj=bc.sphere(st,(0,0,0),.4,m.GOLD,'mirror')
        self.dynamic=bc.sphere(st,(0,0,0),.12,m.BLUE,'control')
        self.obj.data['sf_immutable_geometry']=FLAG
    def blender_frame(self,st,cue,u,k,n):
        st.camera(Camera())
        self.obj.location.x=1.-2.*u
        self.obj.active_material=st.material(m.CYAN if k else m.STEEL)
        self.dynamic.data.vertices[0].co.z=.23+.05*u
        self.dynamic.data.update()
    def validate(self,t):return []
"""
            timeline={'frames':3,'rows':[{'id':'test','start_frame':0,'end_frame':3}]}
            cfg={**DEFAULTS,'width':270,'height':480}
            exports=[]
            for enabled in (False,True):
                (p/'scene.py').write_text(code.replace('FLAG',str(enabled)))
                path=export_jobs(p,cfg,timeline,[0,2,1],p/str(enabled))
                bridge=BridgeRenderer(path,cfg)
                data=json.loads(path.read_text())['frames']
                exports.append((data,[bridge.draw(f) for f in data]))
            # Blender can reorder UV-sphere loops between separate processes.
            # Compare the resolved draw calls and the actual rendered RGB instead
            # of process-specific content hashes. Within one export the static
            # mesh must be reused and the deforming control must not be reused.
            for a,b in zip(exports[0][0],exports[1][0]):
                self.assertEqual(a['camera'],b['camera'])
                self.assertEqual(len(a['objects']),len(b['objects']))
                for x,y in zip(a['objects'],b['objects']):
                    for name in ('matrix','name','material'):
                        self.assertEqual(x[name],y[name])
            self.assertTrue(exports[0][1]==exports[1][1])
            self.assertEqual(len({next(q['mesh'] for q in r['objects'] if q['name']=='mirror')
                                for r in exports[1][0]}),1)
            self.assertEqual(len({next(q['mesh'] for q in r['objects'] if q['name']=='control')
                                for r in exports[1][0]}),3)
            self.assertEqual(len({next(q['mesh'] for q in r['objects'] if q['name']=='control')
                                for r in exports[0][0]}),3)
