"""The plugin archive must include the same scripts as the standalone skill."""
from pathlib import Path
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
            for name in ("references/voiceover.md", "templates/voice-script.json", "scripts/voice_manifest.py"):
                self.assertTrue((root/name).is_file())
            subprocess.run([sys.executable, "-B", "scripts/voiceover.py", "doctor", "--backend", "mlx"],
                           cwd=root, check=True, capture_output=True)
            subprocess.run([sys.executable, "-B", "scripts/check_stage.py", "--help"],
                           cwd=root, check=True, capture_output=True)
