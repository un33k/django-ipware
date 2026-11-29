"""PyPI long-description diagrams stay in sync with the README and the version."""

import re
from pathlib import Path

from django.test import SimpleTestCase

from ipware import __version__

ROOT = Path(__file__).resolve().parent.parent
MARKER = re.compile(r"^<!-- pypi-diagram: ([a-z0-9-]+) -->\n```mermaid$", re.M)


class PypiDiagrams(SimpleTestCase):
    def test_image_links_pin_the_current_version(self):
        pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
        self.assertIn(f"/v{__version__}/docs/diagrams/", pyproject)

    def test_every_diagram_is_marked_and_rendered(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        names = MARKER.findall(readme)
        self.assertEqual(len(names), readme.count("```mermaid"), "every Mermaid block needs a marker")
        self.assertEqual(len(names), len(set(names)), "marker names must be unique")
        for name in names:
            with self.subTest(name=name):
                self.assertTrue((ROOT / "docs" / "diagrams" / f"{name}.png").is_file())
