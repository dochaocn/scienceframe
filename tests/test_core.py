import unittest, numpy as np, json, tempfile
from pathlib import Path
from scienceframe import geometry as g
from scienceframe.production import chunks,wrap,ass_time
from scienceframe.project import read_project,find_frame
class CoreTests(unittest.TestCase):
    def test_meshes(self):
        for mesh in [g.sphere(),g.cylinder(),g.cone(),g.rounded_box((4,2,.3),.12),g.arrow_mesh(),g.ring(2)]:
            self.assertEqual(mesh.vertices.shape[1],7)
            self.assertEqual(len(mesh.indices)%3,0)
            np.testing.assert_allclose(np.linalg.norm(mesh.vertices[:,3:6],axis=1),1,atol=1e-4)
        self.assertEqual(len(g.sphere().vertices),41*65)
    def test_continuous_normals(self):
        a=g.rounded_box((4,2,.3),.12)
        np.testing.assert_allclose(a.vertices[:,:3].max(0),[2,1,.15],atol=1e-6)
    def test_tube_progress(self):
        a=g.tube([(0,0,0),(1,0,0),(1,2,0)],.03)
        self.assertTrue(np.isclose(a.vertices[0,6],0))
        self.assertTrue(np.isclose(a.vertices[32,6],1/3))
        self.assertTrue(np.isclose(a.vertices[-1,6],1))
    def test_orthogonal(self):
        a=g.orientation([2,3,4]);np.testing.assert_allclose(a.T@a,np.eye(3),atol=1e-8)
    def test_distance(self):self.assertAlmostEqual(g.point_to_segment([.5,1,0],[0,0,0],[1,0,0]),1)
    def test_frame_mapping(self):
        t={"frames":4,"rows":[{"start_frame":0,"end_frame":2,"id":"a"},{"start_frame":2,"end_frame":4,"id":"b"}]}
        self.assertEqual(find_frame(t,2)[0]["id"],"b");self.assertEqual(find_frame(t,3)[1:],(1,2))
        with self.assertRaises(ValueError):find_frame(t,4)
    def test_hybrid_default_and_native_import(self):
        from scienceframe import blender_components
        p,c=read_project(Path(__file__).resolve().parents[1]/"examples/physics/lorentz-force")
        self.assertEqual(c["engine"],"hybrid")
        self.assertEqual(c["blender_render_engine"],"CYCLES")
        from scienceframe.project import load_scene
        s=load_scene(p)
        self.assertTrue(callable(s.blender_setup))
        self.assertTrue(callable(s.blender_frame))
    def test_default_publication_crf_and_master_override(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"project.json"
            project={"id":"quality","title":"质量","cues":[{"id":"x","narration":"测试"}]}
            p.write_text(json.dumps(project))
            self.assertEqual(read_project(p.parent)[1]["crf"],18)
            project["crf"]=8
            p.write_text(json.dumps(project))
            self.assertEqual(read_project(p.parent)[1]["crf"],8)
    def test_caption_text_preserved(self):
        t="电子向前运动，受到的磁力始终与速度垂直。";self.assertEqual("".join(chunks(t)),t)
        self.assertEqual(wrap(t).replace(r"\N",""),t);self.assertEqual(ass_time(60),"0:01:00.00")
if __name__=="__main__":unittest.main()
