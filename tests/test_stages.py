from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
import json
import shutil
import subprocess
from unittest import skipUnless
from scripts.check_stage import check, snapshot


class StageTests(TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.base = Path(directory.name)
        self.record = json.loads((Path(__file__).resolve().parents[1] / "templates/handoff.json").read_text())
        self.record.pop("production_scope")
        self.record["audio_mode"] = "music_only"
        self.gates = self.record["gates"]
        (self.base / "shots.md").write_text("一镜到二镜")
        self.gates["shotcraft_design_file"] = "shots.md"

    def allow_preview(self, key):
        (self.base / key).write_text("test fixture")
        receipt = snapshot(self.base, key, "v1")
        self.gates[key].update(file=key, version="v1", shown_previews=[receipt.copy()], approved_preview=receipt.copy(),
                               decision="approved", user_reply="确认此版")

    def review(self, item, has_bgm=True):
        item.update(has_bgm=has_bgm, audio_intent="audible")
        checks = dict.fromkeys(("playback", "creative", "motion", "text", "audio_technical"), "passed")
        checks["music_energy"] = "passed" if has_bgm else "no_bgm"
        self.record["reviews"].append(dict(file=item["file"], version=item["version"],
            sha256=sha256((self.base / item["file"]).read_bytes()).hexdigest(),
            listening=dict(status="heard", coverage="full", reviewer="测试夹具",
                timecode="00:03", observation="测试夹具：底鼓落下时双窗打开",
                sha256=snapshot(self.base, item["file"], item["version"])["sha256"]),
            checks=checks, notes="00:00–结尾连续观看，接点与小字稳定"))
        listening = self.record["reviews"][-1]["listening"]
        listening.update(method="human_av_playback", evidence_file=item["file"] + ".review.json")
        evidence = dict(listening, input_kind="synchronized_video_and_mix", source_ref="fixture:reply-3")
        (self.base / listening["evidence_file"]).write_text(json.dumps(evidence))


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
        self.gates["sample"]["style_source"] = self.gates["style"]["approved_preview"].copy()
        self.review(self.gates["sample"])
        check(self.record, self.base, "full")
        self.gates["style"].update(version="v2")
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
        sample.update(file="sample", version="v1", style_source=self.gates["style"]["approved_preview"].copy())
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
        self.gates["sample"]["style_source"] = self.gates["style"]["approved_preview"].copy()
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

    def ready_sample(self):
        self.allow_preview("style")
        self.allow_preview("sample")
        sample = self.gates["sample"]
        sample["style_source"] = self.gates["style"]["approved_preview"].copy()
        self.review(sample)
        check(self.record, self.base, "full")
        return sample

    def test_reference_playback_requires_observations_on_the_current_export(self):
        self.ready_sample()
        sources = (
            ("uploaded.mp4", "后拉过程中其他三章依次出现"),
            ("recommended-demo.mp4", "结果先看清，说明文字随后出现"),
        )
        self.record["reference_videos"] = [
            dict(source=source, observations=["00:01–00:05"], chosen_aspects=[target],
                 playback_target=target, decision="approved", user_reply="就是这个感觉")
            for source, target in sources
        ]
        sample_review = self.record["reviews"][-1]
        with self.assertRaisesRegex(ValueError, "参考观感复查"):
            check(self.record, self.base, "show-sample")

        comparisons = [
            dict(source=source, target=target, timecode="00:03–00:07",
                 observation=target, status="passed")
            for source, target in sources
        ]
        sample_review["reference_checks"] = [dict(comparisons[1], status="pending")]
        with self.assertRaisesRegex(ValueError, "参考观感待验"):
            check(self.record, self.base, "show-sample")
        sample_review["reference_checks"] = [dict(comparisons[1], target="旧目标")]
        with self.assertRaisesRegex(ValueError, "参考观感待验"):
            check(self.record, self.base, "show-sample")
        sample_review["reference_checks"] = [dict(comparisons[1], observation="")]
        with self.assertRaisesRegex(ValueError, "参考观感待验"):
            check(self.record, self.base, "show-sample")
        sample_review["reference_checks"] = [comparisons[1]]
        check(self.record, self.base, "show-sample")

        export = dict(file="final", version="v1")
        (self.base / "final").write_text("final test fixture")
        self.record["final_exports"] = [export]
        self.review(export)
        self.record["reviews"][-1]["reference_checks"] = [comparisons[1]]
        with self.assertRaisesRegex(ValueError, "全部已要求复查"):
            check(self.record, self.base, "deliver")
        self.record["reviews"][-1]["reference_checks"] = comparisons
        check(self.record, self.base, "deliver")

    def test_new_production_requires_motion_example_and_actual_shotcraft_review(self):
        sample = self.ready_sample()
        self.record["production_scope"] = "new_video"
        with self.assertRaisesRegex(ValueError, "第 3 步"):
            check(self.record, self.base, "design")
        self.gates["materials_summary"] = "已向用户展示两段素材及工作名"
        with self.assertRaisesRegex(ValueError, "动效示例"):
            check(self.record, self.base, "design")

        url = "https://examples.invalid/demo"
        target = "手贴到卡口，镜头展开后才看清位置"
        self.record["reference_videos"] = [
            dict(source=url, observations=["00:04–00:07 指向卡口"], chosen_aspects=[target],
                 playback_target=target, decision="approved", user_reply="就选它")
        ]
        self.gates["motion_example"] = dict(shown_examples=[dict(source=url)], source=url,
                                           decision="approved", user_reply="就选它")
        with self.assertRaisesRegex(ValueError, "具体时间段和画面动作"):
            check(self.record, self.base, "design")
        demonstration = dict(source=url, timecode="00:04–00:07", effect=target)
        self.gates["motion_example"].update(demonstration, shown_examples=[demonstration])
        check(self.record, self.base, "design")
        with self.assertRaisesRegex(ValueError, "实际文件"):
            check(self.record, self.base, "style")

        entry = self.base / "video-shotcraft" / "SKILL.md"
        entry.parent.mkdir()
        entry.write_text("Shotcraft test fixture")
        recipe = self.base / "recipe.md"
        recipe.write_text("follow the hand from wide to detail")
        beat = dict(source=recipe.name, target="手贴近时展开右栏，再返回整体")
        self.gates.update(shotcraft_skill_file=str(entry), shotcraft_beats=[beat])
        with self.assertRaisesRegex(ValueError, "先展示本片分镜"):
            check(self.record, self.base, "sample")
        self.allow_preview("storyboard")
        board = self.gates["storyboard"]
        board["style_source"] = self.gates["style"]["approved_preview"].copy()
        sample["storyboard_source"] = board["approved_preview"].copy()
        check(self.record, self.base, "sample")

        review = self.record["reviews"][-1]
        observation = dict(timecode="00:04–00:07", observation="观察到手先触碰，右栏随后展开", status="passed")
        review["reference_checks"] = [dict(observation, source=url, target=target)]
        with self.assertRaisesRegex(ValueError, "Shotcraft 动作复查"):
            check(self.record, self.base, "show-sample")
        review["shotcraft_checks"] = [dict(observation, **beat)]
        with self.assertRaisesRegex(ValueError, "动态 PPT"):
            check(self.record, self.base, "show-sample")
        review["anti_ppt"] = observation
        check(self.record, self.base, "show-sample")

        review["listening"]["status"] = "pending"
        with self.assertRaisesRegex(ValueError, "待试听"):
            check(self.record, self.base, "full")
        path = self.base / "project.json"
        path.write_text(json.dumps(self.record))
        receipt_tool = Path(__file__).resolve().parents[1] / "scripts/preview_receipt.py"
        result = subprocess.run([shutil.which("python3"), "-B", str(receipt_tool),
                                 str(path), sample["file"], sample["version"], "--sample"],
                                capture_output=True, text=True, check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("待试听", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_storyboard_requires_own_approval_and_current_sample_binding(self):
        self.allow_preview("style")
        self.allow_preview("storyboard")
        board = self.gates["storyboard"]
        approved_board = board["approved_preview"].copy()
        board.update(style_source=self.gates["style"]["approved_preview"].copy(),
                     decision="pending", approved_preview=None, user_reply="",
                     shown_previews=[])
        check(self.record, self.base, "storyboard")
        with self.assertRaisesRegex(ValueError, "看过当前分镜后明确确认"):
            check(self.record, self.base, "sample")

        board.update(decision="approved", approved_preview=approved_board, user_reply="按这版分镜")
        with self.assertRaisesRegex(ValueError, "分镜.*展示记录"):
            check(self.record, self.base, "sample")
        board["shown_previews"] = [approved_board]
        with self.assertRaisesRegex(ValueError, "样段未对应当前确认的分镜"):
            check(self.record, self.base, "sample")
        self.gates["sample"]["storyboard_source"] = approved_board
        check(self.record, self.base, "sample")

        (self.base / board["file"]).write_text("换了章节顺序")
        with self.assertRaisesRegex(ValueError, "分镜.*展示记录"):
            check(self.record, self.base, "sample")
        updated = snapshot(self.base, board["file"], board["version"])
        board.update(shown_previews=[updated], approved_preview=updated)
        with self.assertRaisesRegex(ValueError, "样段未对应当前确认的分镜"):
            check(self.record, self.base, "show-sample")

    def test_replacing_style_requires_showing_and_approval(self):
        self.ready_sample()
        (self.base / "style").write_text("replacement")
        with self.assertRaisesRegex(ValueError, "展示记录"):
            check(self.record, self.base, "sample")
        updated = snapshot(self.base, "style", "v1")
        self.gates["style"]["shown_previews"] = [updated]
        with self.assertRaisesRegex(ValueError, "用户确认"):
            check(self.record, self.base, "sample")
        self.gates["style"]["approved_preview"] = updated.copy()
        check(self.record, self.base, "sample")
        with self.assertRaisesRegex(ValueError, "视觉版本"):
            check(self.record, self.base, "full")

    def test_reauditing_new_sample_cannot_reuse_user_approval(self):
        sample = self.ready_sample()
        (self.base / "sample").write_text("new render under the same name")
        self.record["reviews"].clear()
        self.review(sample)
        check(self.record, self.base, "show-sample")
        with self.assertRaisesRegex(ValueError, "展示记录"):
            check(self.record, self.base, "full")
        current = snapshot(self.base, "sample", "v1")
        sample["shown_previews"] = [current.copy()]
        with self.assertRaisesRegex(ValueError, "用户确认"):
            check(self.record, self.base, "full")
        sample.update(approved_preview=current, user_reply="新版确认")
        check(self.record, self.base, "full")

    def test_selection_of_second_shown_candidate(self):
        self.allow_preview("style")
        style = self.gates["style"]
        (self.base / "B.png").write_bytes(b"B")
        option_b = snapshot(self.base, "B.png", "v1")
        style.update(file="B.png", approved_preview=option_b.copy(), user_reply="选 B")
        with self.assertRaisesRegex(ValueError, "展示记录"):
            check(self.record, self.base, "sample")
        style["shown_previews"].append(option_b)
        check(self.record, self.base, "sample")

    def test_legacy_approval_requires_reshow(self):
        self.allow_preview("style")
        style = self.gates["style"]
        style.pop("shown_previews")
        style.pop("approved_preview")
        style.update(shown_version="v1", approved_version="v1")
        with self.assertRaisesRegex(ValueError, "展示记录"):
            check(self.record, self.base, "sample")

    def test_technical_metrics_alone_do_not_prove_listening(self):
        self.ready_sample()
        review = self.record["reviews"][0]
        review.update(notes="带轨播放，峰值和相关性达标，环境无音频感知", listening={"status": "pending"})
        for stage in ("show-sample", "full", "deliver"):
            with self.subTest(stage=stage), self.assertRaisesRegex(ValueError, "待试听"):
                check(self.record, self.base, stage)

    def test_listening_requires_complete_current_evidence(self):
        self.ready_sample()
        review = self.record["reviews"][0]
        original = review["listening"].copy()
        for key in original:
            review["listening"] = {**original, key: ""}
            with self.subTest(field=key), self.assertRaisesRegex(ValueError, "待试听"):
                check(self.record, self.base, "show-sample")

    def test_delivery_checks_audio_even_without_music(self):
        self.ready_sample()
        (self.base / "export").write_text("fixture")
        export = dict(file="export", version="v1")
        self.record["final_exports"].append(export)
        self.review(export, has_bgm=False)
        self.record["reviews"][-1]["listening"] = {"status": "pending"}
        with self.assertRaisesRegex(ValueError, "待试听"):
            check(self.record, self.base, "deliver")
        export["audio_intent"] = "silent"
        self.record["reviews"][-1]["listening"] = {"status": "intentional_silence"}
        with self.assertRaisesRegex(ValueError, "静音约定冲突"):
            check(self.record, self.base, "deliver")
        export["has_bgm"] = True
        with self.assertRaisesRegex(ValueError, "静音约定冲突"):
            check(self.record, self.base, "deliver")

    def test_classifier_cannot_supply_creative_review(self):
        self.ready_sample()
        listening = self.record["reviews"][0]["listening"]
        path = self.base / listening["evidence_file"]
        receipt = json.loads(path.read_text())
        listening.update(method="direct_av_review", reviewer="Apple SoundAnalysis v1")
        receipt.update(method="direct_av_review", reviewer=listening["reviewer"])
        path.write_text(json.dumps(receipt))
        with self.assertRaisesRegex(ValueError, "声音分类"):
            check(self.record, self.base, "show-sample")

    def test_audio_only_or_stale_receipt_cannot_pass(self):
        self.ready_sample()
        listening = self.record["reviews"][0]["listening"]
        path = self.base / listening["evidence_file"]
        evidence = json.loads(path.read_text())
        for change in ({"input_kind": "audio_labels"}, {"sha256": "prior"},
                       {"source_ref": ""}, {"coverage": "excerpt"}, {"method": "classifier"}):
            path.write_text(json.dumps({**evidence, **change}))
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "待试听"):
                check(self.record, self.base, "show-sample")
        listening["method"] = "direct_av_review"
        path.write_text(json.dumps({**evidence, "method": "direct_av_review"}))
        check(self.record, self.base, "show-sample")

    @skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg and FFprobe required")
    def test_silent_variants_measure_every_track(self):
        self.ready_sample()
        for name, tracks, valid in (
                ("no-audio", [], True),
                ("zero-samples", ["anullsrc=r=48000"], True),
                ("late-audio", ["anullsrc=r=48000", "sine=f=400:d=0.15,adelay=750"], False)):
            with self.subTest(name=name):
                path = self.base / (name + ".mov")
                command = ["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "color=s=64x64:r=5"]
                for track in tracks:
                    command.extend(["-f", "lavfi", "-i", track])
                command.extend(["-map", "0:v"])
                for index in range(len(tracks)):
                    command.extend(["-map", f"{index+1}:a"])
                subprocess.run(command + ["-t", "1", "-c:v", "png", "-c:a", "aac", str(path)], check=True)
                item = dict(file=path.name, version="v1", audio_variant="silent-display")
                self.record["audio_variants"]["silent-display"] = dict(mode="silent", source="测试需求：另交静音版")
                self.record["final_exports"] = [item]
                self.review(item, has_bgm=False)
                item["audio_intent"] = "silent"
                self.record["reviews"][-1]["listening"] = {"status": "intentional_silence"}
                if valid:
                    check(self.record, self.base, "deliver")
                else:
                    with self.assertRaisesRegex(ValueError, "非零信号"):
                        check(self.record, self.base, "deliver")
