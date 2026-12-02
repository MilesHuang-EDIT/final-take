from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
import json
from scripts.check_stage import check


class StageTests(TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.base = Path(directory.name)
        self.record = json.loads((Path(__file__).resolve().parents[1] / "templates/handoff.json").read_text())
        self.gates = self.record["gates"]
        (self.base / "shots.md").write_text("一镜到二镜")
        self.gates["shotcraft_design_file"] = "shots.md"

    def allow_preview(self, key):
        (self.base / key).write_text("test fixture")
        self.gates[key].update(file=key, version="v1", shown_version="v1", approved_version="v1",
                               decision="approved", user_reply="确认此版")

    def review(self, item, has_bgm=True):
        item["has_bgm"] = has_bgm
        checks = dict.fromkeys(("playback", "creative", "motion", "text"), "passed")
        checks["music_energy"] = "passed" if has_bgm else "no_bgm"
        self.record["reviews"].append(dict(file=item["file"], version=item["version"],
            sha256=sha256((self.base / item["file"]).read_bytes()).hexdigest(),
            checks=checks, notes="00:00–结尾连续观看，接点与小字稳定"))

    def test_reference_requires_discussion_before_design(self):
        ref = dict(source="ref.mp4", observations=["0:02 镜头后拉"], chosen_aspects=[], decision="pending")
        self.record["reference_videos"].append(ref)
        with self.assertRaises(ValueError):
            check(self.record, self.base, "design")
        ref.update(chosen_aspects=["后拉转场"], decision="approved", user_reply="只参考后拉")
        check(self.record, self.base, "design")
        with self.assertRaises(ValueError):
            check(self.record, self.base, "sample")

    def test_all_materials_do_not_approve_full(self):
        with self.assertRaises(ValueError):
            check(self.record, self.base, "full")
        self.allow_preview("style")
        check(self.record, self.base, "sample")
        with self.assertRaises(ValueError):
            check(self.record, self.base, "full")
        self.allow_preview("sample")
        self.gates["sample"]["style_version"] = "v1"
        self.review(self.gates["sample"])
        check(self.record, self.base, "full")
        self.gates["style"].update(version="v2", shown_version="v2", approved_version="v2")
        with self.assertRaises(ValueError):
            check(self.record, self.base, "full")

    def test_shotcraft_required(self):
        self.gates["shotcraft_design_file"] = ""
        with self.assertRaises(ValueError):
            check(self.record, self.base, "style")

    def test_narration_needs_separate_approval(self):
        voice = self.gates["voice"]
        script = self.base / "vo.txt"
        script.write_text("VO")
        voice.update(script_file=script.name, language="中文", voice="A")
        with self.assertRaises(ValueError):
            check(self.record, self.base, "voice")
        voice.update(decision="approved", user_reply="按这版生成", approved_proposal={
            "script_sha256": sha256(script.read_bytes()).hexdigest(), "language": "中文", "voice": "A"})
        check(self.record, self.base, "voice")
        script.write_text("新稿")
        with self.assertRaises(ValueError):
            check(self.record, self.base, "voice")

    def test_sample_review_before_showing_and_after_reexport(self):
        self.allow_preview("style")
        sample = self.gates["sample"]
        (self.base / "sample").write_bytes(b"export A")
        sample.update(file="sample", version="v1", style_version="v1")
        with self.assertRaises(ValueError):
            check(self.record, self.base, "show-sample")
        self.review(sample)
        check(self.record, self.base, "show-sample")
        checks = self.record["reviews"][0]["checks"]
        for field in checks:
            before = checks[field]
            checks[field] = "pending"
            with self.assertRaises(ValueError):
                check(self.record, self.base, "show-sample")
            checks[field] = before
        checks["music_energy"] = "no_bgm"
        with self.assertRaises(ValueError):
            check(self.record, self.base, "show-sample")
        checks["music_energy"] = "passed"
        (self.base / "sample").write_bytes(b"export B")
        with self.assertRaises(ValueError):
            check(self.record, self.base, "show-sample")

    def test_delivery_checks_every_export(self):
        self.allow_preview("style")
        self.allow_preview("sample")
        self.gates["sample"]["style_version"] = "v1"
        self.review(self.gates["sample"])
        for filename in ("horizontal", "vertical"):
            (self.base / filename).write_text(filename)
            self.record["final_exports"].append(dict(file=filename, version="v2"))
        first, second = self.record["final_exports"]
        self.review(first, has_bgm=False)
        with self.assertRaises(ValueError):
            check(self.record, self.base, "deliver")
        self.review(second)
        check(self.record, self.base, "deliver")
