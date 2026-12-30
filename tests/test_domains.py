"""Ensure the subject registry, agent instruction paths, and CLI agree."""
import contextlib,io,json,tempfile,unittest
from pathlib import Path
from scienceframe.cli import main
from scienceframe.domains import DOMAINS
from scienceframe.project import read_project

class DomainRoutingTests(unittest.TestCase):
    def test_registry_and_runnable_example_manifests(self):
        root=Path(__file__).resolve().parents[1]
        self.assertEqual(list(DOMAINS),["physics","mathematics","chemistry","engineering","astronomy"])
        for name,data in DOMAINS.items():
            with self.subTest(domain=name):
                self.assertTrue((root/data["skill"]).is_file())
                for rel in data["examples"]:
                    p,cfg=read_project(root/rel)
                    self.assertTrue((p/"scene.py").is_file())
                    self.assertEqual(Path(rel).parts[1],name)
                    self.assertTrue((p/cfg["bgm"]).is_file())
                    self.assertEqual(cfg["domain"],name)
                    self.assertEqual(cfg["engine"],"hybrid")
    def test_new_uses_one_common_backend_for_each_domain(self):
        with tempfile.TemporaryDirectory() as td, contextlib.redirect_stdout(io.StringIO()):
            for name in DOMAINS:
                p=Path(td)/name
                main(["new",str(p),"--domain",name,"--title","测试"])
                _,cfg=read_project(p)
                self.assertEqual(cfg["domain"],name)
                self.assertEqual(cfg["engine"],"hybrid")
    def test_list_domains(self):
        s=io.StringIO()
        with contextlib.redirect_stdout(s):main(["domains"])
        self.assertEqual(json.loads(s.getvalue()),DOMAINS)

    def test_no_legacy_production_path(self):
        root=Path(__file__).resolve().parents[1]
        self.assertFalse((root/"references").exists())
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)
            d={"id":"old","title":"Test","engine":"moderngl","cues":[{"id":"x","narration":"x"}]}
            (p/"project.json").write_text(json.dumps(d))
            with self.assertRaises(ValueError):read_project(p)
            (p/"scene.py").write_text("class Episode:\n    def validate(self,t):return []\n")
            from scienceframe.project import load_scene
            with self.assertRaises(ValueError):load_scene(p)
