"""Exercise narration with deterministic PCM fixtures; no real synthesis or network."""
import json
import shutil
import subprocess
import sys
import wave
from pathlib import Path
from unittest import TestCase, mock
import test_stages as stages
from scripts import voice_manifest as vm, voiceover as vo
from scripts.check_stage import check


class NarrationTests(TestCase):
    def setUp(self):
        self.fx = stages.StageTests()
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        self.r, self.base = self.fx.record, self.fx.base
        # Use a clean skill profile independent of the developer's preferences.
        pref = mock.patch.object(vm, "PREFERENCES_FILE", self.base / "voice-preferences.local.json")
        pref.start()
        self.addCleanup(pref.stop)
        self.r.update(production_scope="targeted_edit", audio_mode="narrated")
        self.fx.allow_preview("style")
        self.v = self.r["voiceover"]
        self.v["active"] = True
        self.track = dict(voice="Ryan", language="English", script_file="en.json",
                          model="0.6B", backend="mlx", sample_ids=["a"])
        self.v["tracks"]["en"] = self.track
        self.s = dict(pronunciations={"J60":"wrong", "J6015":"J sixty fifteen"},
                      segments=[dict(id="a", text="J6015", target_ms=110, pause_ms=200),
                                dict(id="b", text="Two"), dict(id="c", text="Three")])
        self.write()
        self.calls = []
        def fake(text, lang, speaker, instr, path, **kwargs):
            self.calls.append(text)
            with wave.open(str(path), "wb") as w:
                w.setparams((1,2,24000,0,"NONE","not compressed"))
                w.writeframes(b"\x7f\x00"*4800)
        patch = mock.patch.object(vo.engine, "Engine")
        self.engine = patch.start()
        self.addCleanup(patch.stop)
        self.engine.return_value.synthesize.side_effect = fake

    def write(self):
        vo.save(self.base / "en.json", self.s)

    def approve(self, purpose, name="en"):
        plan = vm.proposal(self.r, self.base, name, purpose)
        vm.get_track(self.r, name, purpose).setdefault("approvals", {})[purpose] = dict(
            digest=vm.digest(plan), user_reply="fixture", source="fixture", proposal=plan)

    def render(self, purpose, name="en", redo=()):
        return vo.render(self.r, self.base, name, purpose, lambda: None, redo)

    def review_fixture(self, purpose, name="en", faster=False, pace="natural", **overrides):
        target = vm.audition(self.r, self.base, name, purpose, faster)
        plan = vm.authorized(self.r, self.base, name, purpose)
        fixture = dict(method="direct_audio_review", coverage="full", source_ref="synthetic test only",
                       reviewer="test fixture", pace=pace, result="passed",
                       sha256=target["sha256"], review_id=target["review_id"],
                       segments={r["id"]:dict(timecode="0-0.2", pronunciation="test", pacing="test",
                                               artifacts="test") for r in plan["segments"]})
        fixture.update(overrides)
        path = target["review_id"] + ".json"
        vo.save(self.base / path, fixture)
        return vm.record_review(self.r, self.base, name, purpose, path, faster)

    def sample(self):
        self.approve("sample")
        out = self.render("sample")
        item = self.fx.gates["sample"]
        self.fx.allow_preview("sample")
        item["style_source"] = self.fx.gates["style"]["approved_preview"]
        self.fx.review(item)
        self.review_fixture("sample")
        item["voice_inputs"] = vm.binding(self.r, self.base, item, ["en"], "sample")
        self.r["reviews"][-1]["voice_inputs"] = item["voice_inputs"]
        check(self.r, self.base, "show-sample")
        return out

    def export(self, name):
        (self.base/name).write_text("fixture" + name)
        e = dict(file=name, version="1", voice_track=name, voice_language=self.v["tracks"][name]["language"])
        self.r["final_exports"].append(e)
        self.fx.review(e)
        self.review_fixture("full", name)
        e["voice_inputs"] = vm.binding(self.r, self.base, e, [name], "full")
        self.r["reviews"][-1]["voice_inputs"] = e["voice_inputs"]
        return e

    def test_trial_is_separate_and_no_approval_never_calls_engine(self):
        self.v["trials"]["en"] = self.track.copy()
        with self.assertRaises(ValueError):
            self.render("trial")
        self.engine.assert_not_called()
        self.approve("trial")
        self.render("trial")
        with self.assertRaises(ValueError):
            self.render("sample")
        self.assertNotIn("clips", self.track)
        self.assertEqual(self.calls[0], "J sixty fifteen")

    def test_full_gate_and_partial_regeneration(self):
        self.approve("full")
        with self.assertRaises(ValueError):
            self.render("full")
        self.engine.assert_not_called()
        out = self.sample()
        self.assertEqual(out["timeline"][0]["over_ms"], 90)
        self.assertEqual(self.render("full")["generated"], ["b","c"])
        self.assertEqual(self.render("full")["duration_ms"], 800)
        self.assertEqual(len(self.calls), 3)
        self.s["segments"][1]["text"] = "Changed"
        self.write()
        with self.assertRaises(ValueError):
            self.render("full")
        self.approve("full")
        self.assertEqual(self.render("full")["generated"], ["b"])
        with self.assertRaises(ValueError):
            self.render("full", redo=["a"])
        self.export("en")
        check(self.r, self.base, "deliver")
        self.s["segments"][0]["spoken"] = "changed sample"
        self.write()
        for stage in ("sample","show-sample","full","deliver"):
            with self.assertRaises(ValueError):
                check(self.r, self.base, stage)
        self.approve("sample")
        with self.assertRaises(ValueError):
            check(self.r, self.base, "show-sample")

    def test_two_languages_require_both_and_bind_export(self):
        self.v["tracks"]["zh"] = dict(self.track, language="Chinese", voice="Serena",
                                      script_file="zh.json", sample_ids=[])
        vo.save(self.base/"zh.json", dict(segments=[dict(id="a", text="测试")]))
        self.sample()
        self.approve("full")
        self.render("full")
        self.approve("full","zh")
        self.export("en")
        with self.assertRaises(ValueError):
            check(self.r, self.base, "deliver")
        self.render("full","zh")
        item = self.export("zh")
        check(self.r, self.base, "deliver")
        item["voice_track"] = "en"
        with self.assertRaises(ValueError):
            check(self.r, self.base, "deliver")
        item["voice_track"] = "zh"
        (self.base/self.track["clips"]["b"]["file"]).write_bytes(b"corrupt")
        with self.assertRaises(ValueError):
            check(self.r, self.base, "deliver")

    def test_failure_resumes_no_silent_skips(self):
        self.sample()
        self.approve("full")
        fake = self.engine.return_value.synthesize.side_effect
        def fail(text, *args, **kw):
            if text == "Three":
                raise RuntimeError("failure")
            fake(text, *args, **kw)
        self.engine.return_value.synthesize.side_effect = fail
        with self.assertRaises(RuntimeError):
            self.render("full")
        self.assertNotIn("full", self.track["renders"])
        self.engine.return_value.synthesize.side_effect = fake
        self.assertEqual(self.render("full")["generated"], ["c"])

    def test_invalid_mode_and_spoken_override(self):
        self.track.update(mode="clone")
        with self.assertRaises(ValueError):
            self.approve("sample")
        (self.base/"ref.wav").write_bytes(b"test")
        self.track.update(consent_source="test",ref_audio="ref.wav",ref_text="reference")
        self.approve("sample")
        (self.base/"ref.wav").write_bytes(b"replaced")
        with self.assertRaises(ValueError):
            self.render("sample")
        self.track.update(mode="custom", instruct="warm")
        with self.assertRaises(ValueError):
            self.approve("sample")
        self.s["segments"][0]["spoken"] = "override"
        self.write()
        self.track.update(model="1.7B")
        self.sample()
        self.assertEqual(self.calls, ["override"])

    def test_cli_changed_plan_cannot_be_recorded(self):
        p = self.base/"p.json"
        vo.save(p,self.r)
        cli = self.base/"scripts"/"voiceover.py"
        shutil.copytree(Path(vo.__file__).parent, cli.parent)
        def run(op,*args):
            return subprocess.run([sys.executable,"-B",str(cli),op,str(p),"sample","en",*args],
                                  capture_output=True,text=True)
        key = json.loads(run("plan").stdout)["digest"]
        flags = ["--reply","fixture","--source","fixture","--digest",key]
        self.assertEqual(run("record-approval",*flags).returncode,0)
        self.track.update(voice="Serena")
        vo.save(p,self.r)
        self.assertNotEqual(run("record-approval",*flags).returncode,0)

    def test_no_rebinding_old_export_or_using_old_audition(self):
        self.sample()
        self.approve("full")
        self.render("full")
        item = self.export("en")
        check(self.r, self.base, "deliver")
        self.s["segments"][1]["text"] = "Replacement"
        self.write()
        self.approve("full")
        self.render("full")
        with self.assertRaises(ValueError):
            vm.binding(self.r, self.base, item, ["en"], "full")
        item.pop("voice_inputs")
        with self.assertRaises(ValueError):
            vm.binding(self.r, self.base, item, ["en"], "full")

    def test_combined_voice_and_review_match(self):
        self.sample()
        self.approve("full")
        self.render("full")
        item = self.export("en")
        review = self.r["reviews"][-1]
        review.pop("voice_inputs")
        with self.assertRaises(ValueError):
            check(self.r, self.base, "deliver")
        review["voice_inputs"] = item["voice_inputs"]
        item.update(voice_language="Chinese")
        with self.assertRaises(ValueError):
            check(self.r, self.base, "deliver")
        item.update(voice_language="English")
        (self.base / self.track["renders"]["full"]["file"]).write_bytes(b"broken")
        with self.assertRaises(ValueError):
            check(self.r, self.base, "deliver")

    def test_explicit_head_trim_keeps_original_and_checks_version(self):
        self.approve("sample")
        self.render("sample")
        original = self.track["clips"]["a"]
        self.track["edits"] = {"a": dict(source_sha256=original["sha256"], trim_start_ms=50, gain_db=2)}
        output = self.sample()
        self.assertEqual(output["generated"], [])
        self.assertEqual(output["timeline"][0]["duration_ms"], 150)
        self.assertEqual(vm.sha(self.base / original["file"]), original["sha256"])
        self.track["edits"]["a"]["trim_start_ms"] = 40
        with self.assertRaises(ValueError):
            check(self.r,self.base,"show-sample")
        self.track["edits"]["a"]["source_sha256"] = "stale"
        with self.assertRaises(ValueError):
            self.render("sample")

    def test_plain_customvoice_defaults_for_both_languages_and_all_stages(self):
        for name, lang, voice, text in (("zh", "Chinese", "Serena", "画出第一条线。"),
                                        ("en", "English", "Ryan", "Draw the first line.")):
            vo.save(self.base / (name+".json"), {"segments":[{"id":"a", "text":text}]})
            track = dict(language=lang, voice=voice, backend="mlx", script_file=name+".json", sample_ids=["a"])
            self.v["trials"][name] = track.copy()
            self.v["tracks"][name] = track
            for purpose in ("trial", "sample", "full"):
                with self.subTest(name=name, purpose=purpose):
                    plan = vm.proposal(self.r, self.base, name, purpose)
                    self.assertEqual(plan["config"]["model"], "0.6B")
                    self.assertEqual(plan["config"]["mode"], "custom")
                    row = plan["segments"][0]
                    self.assertEqual((row["spoken"], row["instruct"], row["pause_ms"]), (text, "", 0))
            self.approve("trial", name)
            self.render("trial", name)
            self.assertEqual(self.engine.return_value.synthesize.call_args.args[:4], (text, lang, voice, ""))

    def test_style_cannot_trigger_automatic_model_switch(self):
        self.track.pop("model")
        self.track["instruct"] = "   "
        self.assertEqual(vm.proposal(self.r, self.base, "en", "sample")["segments"][0]["instruct"], "")
        self.track["instruct"] = "laugh"
        with self.assertRaisesRegex(ValueError, "不支持语气指令"):
            self.approve("sample")
        self.engine.assert_not_called()

    def test_dry_run_review_requires_current_complete_listen(self):
        self.v["trials"]["en"] = self.track
        self.approve("trial")
        out = self.render("trial")
        self.assertEqual(out["status"], "internal_review")
        def show():
            return vm.reviewed(self.r, self.base, "en", "trial")
        with self.assertRaisesRegex(ValueError, "自审"):
            show()
        for bad in (dict(segments={}), dict(coverage="excerpt"), dict(method="asr"),
                    dict(source_ref=""), dict(sha256="old"), dict(review_id="old")):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.review_fixture("trial", **bad)
        self.review_fixture("trial", result="rejected")
        with self.assertRaisesRegex(ValueError, "自审"):
            show()
        proof = self.review_fixture("trial")
        self.assertEqual(show()["file"], out["file"])
        (self.base/proof["file"]).write_text("{}")
        with self.assertRaisesRegex(ValueError, "记录已变化"):
            show()
        self.review_fixture("trial")
        self.track["edits"] = {"a":dict(source_sha256=self.track["clips"]["a"]["sha256"],
                                        gain_db=2)}
        with self.assertRaises(ValueError):
            show()
        self.render("trial")
        with self.assertRaisesRegex(ValueError, "自审"):
            show()

    def test_binding_requires_dry_audio_review_and_preserves_video_check(self):
        self.approve("sample")
        self.render("sample")
        self.fx.allow_preview("sample")
        item = self.fx.gates["sample"]
        with self.assertRaisesRegex(ValueError, "自审"):
            vm.binding(self.r, self.base, item, ["en"], "sample")
        self.review_fixture("sample")
        item["voice_inputs"] = vm.binding(self.r, self.base, item, ["en"], "sample")
        with self.assertRaises(ValueError):
            check(self.r, self.base, "show-sample")
        self.sample()
        self.approve("full")
        self.render("full")
        (self.base/"movie").write_text("video")
        with self.assertRaisesRegex(ValueError, "自审"):
            vm.binding(self.r, self.base, dict(file="movie", version="1", voice_language="English"),
                       ["en"], "full")

    def test_quiet_interval_trim_is_explicit_and_rejects_speech(self):
        raw = b"\xff\x1f"*2000 + bytes(12000) + b"\xff\x1f"*2000
        edit = dict(source_sha256="raw", pause_cuts_ms=[[300, 600]])
        self.assertEqual(vo.apply_edit(raw, 10000, edit, "raw"),
                         raw[:6000] + raw[12000:])
        for cuts in ([[100, 400]], [[250, 380], [320, 480]], [[400, 200]], [[1, 990]]):
            with self.assertRaises(ValueError):
                vo.apply_edit(raw, 10000, dict(edit, pause_cuts_ms=cuts), "raw")

    def test_speed_preview_is_optional_separately_reviewed_and_stale_on_edit(self):
        if not shutil.which("ffmpeg"):
            self.skipTest("needs ffmpeg for speed preview")
        self.v["trials"]["en"] = self.track
        self.approve("trial")
        out = self.render("trial")
        self.review_fixture("trial")
        with self.assertRaisesRegex(ValueError, "偏慢"):
            vo.compare_pace(self.r, self.base, "en", "trial")
        self.review_fixture("trial", pace="slow_after_pause_check")
        fast = vo.compare_pace(self.r, self.base, "en", "trial")
        self.assertLess(fast["duration_ms"], out["duration_ms"])
        self.assertEqual(vm.sha(self.base/out["file"]), out["sha256"])
        with self.assertRaisesRegex(ValueError, "自审"):
            vm.reviewed(self.r, self.base, "en", "trial", True)
        self.review_fixture("trial", faster=True)
        self.assertEqual(vm.reviewed(self.r, self.base, "en", "trial", True)["speed"], 1.12)
        self.track["edits"] = {"b":dict(source_sha256=self.track["clips"]["b"]["sha256"],
                                        trim_end_ms=40)}
        self.render("trial")
        self.review_fixture("trial", pace="slow_after_pause_check")
        with self.assertRaisesRegex(ValueError, "对比"):
            vm.reviewed(self.r, self.base, "en", "trial", True)
