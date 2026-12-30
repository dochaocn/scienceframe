"""Static architecture checks: subject modules depend only on their own domain and common code."""
import ast
import json
import unittest
from importlib.util import resolve_name
from pathlib import Path

from scienceframe.domains import DOMAINS

ROOT = Path(__file__).resolve().parents[1]


def referenced_domains(source, package):
    """Resolve ordinary absolute/relative imports (not dynamic Python execution)."""
    result = set()
    prefix = "scienceframe.domains."
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            names = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            if node.level and not package:
                continue  # project-local relative imports; each local module is scanned separately
            base = resolve_name("." * node.level + (node.module or ""), package) if node.level else node.module
            names = [base] + [f"{base}.{alias.name}" for alias in node.names]
        else:
            continue
        for name in names:
            if name and name.startswith(prefix):
                domain = name[len(prefix):].split(".")[0]
                if domain in DOMAINS:
                    result.add(domain)
    return result


class ComponentBoundariesTests(unittest.TestCase):
    def test_detects_absolute_and_relative_cross_domain_imports(self):
        package = "scienceframe.domains.physics"
        for source in (
            "import scienceframe.domains.chemistry.models",
            "from scienceframe.domains import chemistry as chem",
            "from .. import chemistry",
            "from ..chemistry.models import MoleculeModel",
        ):
            with self.subTest(source=source):
                self.assertEqual(referenced_domains(source, package), {"chemistry"})
        self.assertEqual(referenced_domains(
            "from ... import geometry\nfrom ..models import set_visible\nfrom . import materials",
            package), {"physics"})
        self.assertEqual(referenced_domains("from .domains import DOMAINS", "scienceframe"), set())

    def test_core_and_domains_do_not_depend_on_other_domains(self):
        for path in (ROOT / "scienceframe").rglob("*.py"):
            relative = path.relative_to(ROOT)
            parts = relative.parts
            owner = parts[2] if len(parts) > 3 and parts[1] == "domains" and parts[2] in DOMAINS else None
            package = ".".join(parts[:-1])
            with self.subTest(path=str(relative)):
                expected = {owner} if owner else set()
                self.assertLessEqual(referenced_domains(path.read_text(), package), expected)

    def test_episode_imports_stay_within_manifest_domain(self):
        # Check registered examples and new locally authored episodes.
        for subdir in ("examples", "episodes"):
            for manifest in (ROOT / subdir).rglob("project.json"):
                if any(part.startswith(".") or part in {"output", "segments", "voice_segments"} for part in manifest.relative_to(ROOT).parts):
                    continue
                config = json.loads(manifest.read_text())
                domain = config.get("domain", "physics")
                self.assertIn(domain, DOMAINS, str(manifest))
                for source in manifest.parent.rglob("*.py"):
                    if any(part.startswith(".") or part in {"output", "segments", "voice_segments"} for part in source.relative_to(manifest.parent).parts):
                        continue
                    with self.subTest(path=str(source.relative_to(ROOT)), domain=domain):
                        self.assertLessEqual(referenced_domains(source.read_text(), ""), {domain})

    def test_catalog_and_production_entrypoints(self):
        catalog = (ROOT / "docs/COMPONENT_CATALOG.md").read_text()
        for domain, info in DOMAINS.items():
            self.assertIn(f"scienceframe.domains.{domain}", catalog)
            self.assertIn("docs/COMPONENT_STANDARD.md", (ROOT / info["skill"]).read_text())
        for rel in ("AGENTS.md", "docs/AGENT_PROMPT.md", "docs/PRODUCTION_STANDARD.md"):
            self.assertIn("COMPONENT_STANDARD.md", (ROOT / rel).read_text())
        self.assertIn("组件沉淀", (ROOT / "docs/REVIEW_TEMPLATE.md").read_text())
