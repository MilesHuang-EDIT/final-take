"""Check voice authorization through delivery with the existing review fixtures."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from scripts.check_stage import check

if __package__:
    from . import test_stages
else:
    import test_stages


LATE_STAGES = ("sample", "show-sample", "full", "deliver")


class LegacyVoiceTests(TestCase):
    def setUp(self):
        fixture = test_stages.StageTests()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        self.record, self.base = fixture.record, fixture.base
        self.record.pop("voiceover")
        self.record["production_scope"] = "targeted_edit"
        self.record["audio_mode"] = "narration"
        fixture.gates["sample"].pop("voice_inputs")
        fixture.ready_sample()
        export = {"file": "film", "version": "v1"}
        (self.base / "film").write_text("export fixture")
        self.record["final_exports"].append(export)
        fixture.review(export, has_bgm=False)
        self.voice = fixture.gates["voice"]
        self.script = self.base / "vo.txt"
        self.script.write_text("Script version A")
        self.voice.update(script_file=self.script.name, language="English", voice="Ryan")

    def approve_fixture(self):
        self.voice.update(decision="approved", user_reply="test fixture only",
                          approved_proposal={
                              "script_sha256": hashlib.sha256(self.script.read_bytes()).hexdigest(),
                              "language": "English", "voice": "Ryan"})

    def expect_blocked(self, message):
        for stage in ("voice", *LATE_STAGES):
            with self.subTest(stage=stage), self.assertRaisesRegex(ValueError, message):
                check(self.record, self.base, stage)

    def test_changes_rechecked_after_synthesis(self):
        self.approve_fixture()
        for stage in ("voice", *LATE_STAGES):
            check(self.record, self.base, stage)
        for field, change in (("language", "Chinese"), ("voice", "Aiden")):
            old = self.voice[field]
            self.voice[field] = change
            self.expect_blocked("稿件、语言或声音")
            self.voice[field] = old
        self.script.write_text("Script version B")
        self.expect_blocked("稿件、语言或声音")
        self.script.unlink()
        self.expect_blocked("文件缺失")

    def test_pending_or_revoked_proposal(self):
        self.expect_blocked("旁白合成方案")
        self.approve_fixture()
        self.voice.update(decision="pending", voice="")
        self.expect_blocked("旁白合成方案")
        self.voice.update(decision="approved", approved_proposal=None)
        self.expect_blocked("稿件、语言或声音")

    def test_original_recording_needs_no_synthesis_permission(self):
        self.voice.update(voice="")
        for stage in LATE_STAGES:
            check(self.record, self.base, stage)
        self.record["gates"].pop("voice")
        for stage in LATE_STAGES:
            check(self.record, self.base, stage)
        with self.assertRaisesRegex(ValueError, "旁白合成方案"):
            check(self.record, self.base, "voice")

    def test_active_manifest_dispatches_every_stage(self):
        self.record["voiceover"] = {"active": True, "tracks": {}, "trials": {}}
        self.voice.clear()
        with patch("scripts.voice_manifest.validate_stage") as validate:
            check(self.record, self.base, "voice")
            validate.assert_called_once_with(self.record, self.base, "voice")
            validate.side_effect = ValueError("manifest validation error")
            for stage in ("design", "style", "storyboard", "voice", *LATE_STAGES):
                with self.subTest(stage=stage), self.assertRaisesRegex(ValueError, "manifest validation"):
                    check(self.record, self.base, stage)
                validate.assert_called_with(self.record, self.base, stage)

    def test_text_flag_cannot_bypass_legacy_recheck(self):
        self.record["voiceover"] = {"active": "false", "trial_only": True}
        self.expect_blocked("active")

    def test_trial_only_cannot_mask_legacy_record(self):
        self.approve_fixture()
        self.script.write_text("Changed script")
        self.record["voiceover"] = {"active": True, "trial_only": True, "tracks": {}, "trials": {}}
        self.expect_blocked("归档.*gates.voice")
        self.voice.clear()
        for stage in LATE_STAGES:
            check(self.record, self.base, stage)

    def test_cli_rechecks_approved_script(self):
        self.approve_fixture()
        project = self.base / "project.json"
        project.write_text(json.dumps(self.record))
        tool = Path(__file__).resolve().parents[1] / "scripts/check_stage.py"
        command = [sys.executable, "-B", str(tool), str(project), "deliver"]
        result = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.script.write_text("Changed script")
        result = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn("稿件、语言或声音", result.stderr)
