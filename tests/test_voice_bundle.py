"""The plugin archive must include the same scripts as the standalone skill."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

from scripts.build_plugin import build


class BundleTests(unittest.TestCase):
    def test_offline_plugin(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = build(Path(tmp))
            with ZipFile(archive) as bundle:
                self.assertIsNone(bundle.testzip())
                self.assertFalse(any(s.endswith((".wav", ".safetensors", ".pyc", "voice-preferences.local.json")) for s in bundle.namelist()))
                bundle.extractall(tmp)
            root = next(Path(tmp).glob("*/plugins/final-take/skills/video-workflow-guide"))
            for page in ("README.md", "docs/cases.md", "references/motion-examples.md", "references/style-library.md"):
                doc = root / page
                content = doc.read_text(encoding="utf-8")
                for asset in re.findall(r"\]\(((?:\.\./)?assets/[^)]+)\)", content):
                    self.assertTrue((doc.parent / asset).is_file(), asset)
            self.assertEqual(len(list((root / "assets/showcase").glob("*.gif"))), 9)
            self.assertFalse(list(root.rglob("*.mp4")))
            self.assertIn("/blob/main/assets/showcase/Final-Take.mp4", (root / "README.md").read_text(encoding="utf-8"))
            for name in ("references/voiceover.md", "templates/voice-script.json", "scripts/voice_manifest.py"):
                self.assertTrue((root/name).is_file())
            subprocess.run([sys.executable, "-B", "scripts/voiceover.py", "doctor", "--backend", "mlx"],
                           cwd=root, check=True, capture_output=True)
            subprocess.run([sys.executable, "-B", "scripts/check_stage.py", "--help"],
                           cwd=root, check=True, capture_output=True)
