"""Check the evidence recorded by Final Take before starting a production stage."""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.parse import urlsplit

if __package__:
    from .check_export import verify_silent_export
else:
    from check_export import verify_silent_export


def artifact(base, name):
    if not isinstance(name, str) or not name.strip():
        raise ValueError("缺少实际文件路径")
    path = base / name
    if not path.is_file() or not path.stat().st_size:
        raise ValueError(f"文件缺失或为空：{path}")
    return path


def snapshot(base, name, version):
    if not isinstance(version, str) or not version.strip():
        raise ValueError("请登记文件版本")
    digest = hashlib.sha256()
    with artifact(base, name).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return {"file": name, "version": version, "sha256": digest.hexdigest()}


def verify_audition(base, listening, digest):
    pending = "待试听：需要能直接收看画面并听到最终混音的审片者，完整审听本版文件"
    if listening.get("method") not in ("human_av_playback", "direct_av_review"):
        raise ValueError(pending)
    evidence_path = listening.get("evidence_file")
    if not evidence_path:
        raise ValueError(pending + "，缺少原始审听出处")
    evidence = json.loads(artifact(base, evidence_path).read_text(encoding="utf-8"))
    for field in ("observation", "timecode", "reviewer"):
        value = evidence.get(field)
        if not isinstance(value, str) or not value.strip() or value != listening.get(field):
            raise ValueError(pending + "，请核对原始审听记录")
    if (listening.get("status") != "heard" or listening.get("coverage") != "full"
            or listening.get("sha256") != digest or evidence.get("sha256") != digest
            or evidence.get("coverage") != "full" or evidence.get("method") != listening["method"]
            or evidence.get("input_kind") != "synchronized_video_and_mix"
            or not isinstance(evidence.get("source_ref"), str) or not evidence["source_ref"].strip()):
        raise ValueError(pending + "，记录须对应同一文件、完整时长及可追溯的原始交互")
    # Known audio-only classifiers cannot be the listening reviewer.
    reviewer = evidence["reviewer"].casefold().replace(" ", "")
    if "soundanalysis" in reviewer or "snclassifysoundrequest" in reviewer:
        raise ValueError(pending + "，声音分类结果只能用于技术分析")


def observed(entry):
    return isinstance(entry, dict) and all(
        isinstance(entry.get(field), str) and entry[field].strip()
        for field in ("timecode", "observation")
    )


def verify_playback(review, field, targets, required, label):
    if not targets:
        return
    rows = review.get(field)
    if not isinstance(rows, list) or not rows:
        raise ValueError(f"缺少本版实际播放的{label}复查")
    checked = set()
    for row in rows:
        if not observed(row):
            raise ValueError(f"{label}待验：请记录本版时间段和播放观察")
        key = (row.get("source"), row.get("target"))
        if key not in targets or row.get("status") != "passed":
            raise ValueError(f"{label}待验：请核对选定目标和本版播放结果")
        checked.add(key)
    if not required.issubset(checked):
        raise ValueError(f"{label}待验：请覆盖全部已要求复查的目标")


def check(record, base, stage, ffmpeg="ffmpeg", ffprobe="ffprobe", *, rendering=None):
    gates = record["gates"]
    scope = record.get("production_scope")
    if scope not in (None, "new_video", "new_packaging", "targeted_edit"):
        raise ValueError("请选择有效的制作范围")
    creative_production = scope in ("new_video", "new_packaging")

    def require(condition, message):
        if not condition:
            raise ValueError(message)

    def approved(item, subject="本阶段内容"):
        require(item.get("decision") == "approved" and item.get("user_reply", "").strip(),
                f"等待用户在看过{subject}后明确确认")

    def preview(name):
        item = gates[name]
        label = "分镜" if name == "storyboard" else name
        approved(item, "当前分镜" if name == "storyboard" else "本阶段内容")
        current = snapshot(base, item["file"], item["version"])
        shown = item.get("shown_previews")
        require(isinstance(shown, list) and current in shown,
                f"{label} 缺少与当前文件一致的展示记录，请重新展示并等用户选择")
        require(item.get("approved_preview") == current,
                f"{label} 当前文件与用户确认的预览不一致，请重新确认")
        return current

    def reviewed(item, *, full_export=False):
        current = snapshot(base, item["file"], item["version"])
        matches = [r for r in record.get("reviews", [])
                   if r.get("file") == item["file"] and r.get("version") == item["version"]]
        require(len(matches) == 1, "请记录当前文件和版本的播放自审")
        review = matches[0]
        require(review.get("sha256") == current["sha256"], "文件内容变更，请复看本次导出")
        require(review.get("notes", "").strip(), "请记录时间码、观看范围和复看结果")
        if item.get("voice_inputs") or review.get("voice_inputs"):
            require(item.get("voice_inputs") == review.get("voice_inputs"), "请对当前合成旁白和导出文件一起复审")
        results = review.get("checks", {})
        for field in ("playback", "creative", "motion", "text"):
            require(results.get(field) == "passed", f"自审未通过：{field}")
        verify_playback(review, "reference_checks", reference_targets,
                        reference_targets if full_export else selected_example_targets, "参考观感")
        verify_playback(review, "shotcraft_checks", shotcraft_targets,
                        shotcraft_targets if full_export else set(), "Shotcraft 动作")
        if creative_production:
            anti_ppt = review.get("anti_ppt")
            require(observed(anti_ppt) and anti_ppt.get("status") == "passed",
                    "动态 PPT 自审待验：记录实际导出中动作怎样推进信息")
        require(type(item.get("has_bgm")) is bool, "请登记本版是否使用 BGM")
        sound = item.get("audio_intent")
        require(sound in ("audible", "silent"), "请登记有声或约定静音；无配乐的口播仍是有声")
        require(not item["has_bgm"] or sound == "audible", "配乐与静音约定冲突")
        require(results.get("audio_technical") == "passed", "请核对本版音轨或约定静音")
        listening = review.get("listening") or {}
        mode = record.get("audio_mode")
        agreement_source = record.get("audio_agreement_source")
        variant = item.get("audio_variant")
        if variant:
            agreement = record.get("audio_variants", {}).get(variant, {})
            mode = agreement.get("mode")
            agreement_source = agreement.get("source")
            require(mode and isinstance(agreement_source, str) and agreement_source.strip(),
                    "请核对该交付版本的声音约定")
        if sound == "audible":
            require(mode != "silent", "有声导出与项目静音约定冲突")
            verify_audition(base, listening, current["sha256"])
        else:
            require(mode == "silent" and isinstance(agreement_source, str) and agreement_source.strip(),
                    "静音约定冲突或缺少出处，请核对原需求中该版本的声音方案")
            require(listening.get("status") == "intentional_silence", "请记录本版约定静音")
            verify_silent_export(base / item["file"], ffmpeg, ffprobe)
        expected = "passed" if item["has_bgm"] else "no_bgm"
        require(results.get("music_energy") == expected, "音乐推进尚待核对")

    if __package__:
        from .voice_manifest import validate_stage
    else:
        from voice_manifest import validate_stage
    voiceover = record.get("voiceover", {})
    require(isinstance(voiceover, dict) and type(voiceover.get("active", False)) is bool,
            "请核对 voiceover 记录，active 应为布尔值")

    # v0.8.9 stored one proposal, without per-track inputs. Keep rechecking it
    # after synthesis, but leave projects that only supplied recordings alone.
    if stage in ("voice", "sample", "show-sample", "full", "deliver"):
        item = gates.get("voice") or {}
        require(isinstance(item, dict), "旧版旁白记录格式错误")
        registered = (item.get("decision") == "approved"
                      or item.get("approved_proposal") is not None
                      or all(item.get(key) for key in ("script_file", "language", "voice")))
        if voiceover.get("active"):
            require(not registered, "新旧旁白方案同时启用，请先归档原记录，再迁移或清空旧版 gates.voice 合成方案")
        elif stage == "voice" or registered:
            approved(item, "旁白合成方案")
            script = artifact(base, item.get("script_file"))
            proposal = {"language": item.get("language"), "voice": item.get("voice"),
                        "script_sha256": hashlib.sha256(script.read_bytes()).hexdigest()}
            require(all(isinstance(value, str) and value.strip() for value in proposal.values())
                    and item.get("approved_proposal") == proposal,
                    "稿件、语言或声音与用户确认的方案不符")
    if rendering is None:
        validate_stage(record, base, stage)
    else:
        validate_stage(record, base, stage, rendering=rendering)
    if stage == "voice":
        return

    refs = record["reference_videos"]
    require(isinstance(refs, list), "请盘点本次提供的所有参考视频")
    reference_targets = set()
    for ref in refs:
        require(ref["source"] and ref["observations"] and ref["chosen_aspects"],
                "请先看片并确认用户希望借鉴的具体内容，可明确选择自由设计")
        approved(ref)
        if "playback_target" in ref:
            require(all(isinstance(ref.get(key), str) and ref[key].strip()
                        for key in ("source", "playback_target")),
                    "请登记参考来源及可在本片播放时观察的目标")
            reference_targets.add((ref["source"], ref["playback_target"]))
    selected_example_targets = set()
    if creative_production:
        require(isinstance(gates.get("materials_summary"), str) and gates["materials_summary"].strip(),
                "请先向用户交代第 3 步素材盘点的结果")
        example = gates.get("motion_example") or {}
        fields = ("source", "timecode", "effect")
        selection = {field: example.get(field) for field in fields}
        require(all(isinstance(value, str) and value.strip() for value in selection.values()),
                "请先选定一个可播放的动效示例，注明具体时间段和画面动作")
        source = selection["source"]
        address = urlsplit(source)
        shown = example.get("shown_examples")
        require(address.scheme in ("https", "http") and address.netloc
                and isinstance(shown, list)
                and any(isinstance(candidate, dict)
                        and all(candidate.get(field) == selection[field] for field in fields)
                        for candidate in shown),
                "请先展示所选动效示例及其时间段和动作")
        approved(example, "当前动效示例")
        selected_example_targets = {
            (source, ref["playback_target"]) for ref in refs
            if ref["source"] == source and ref.get("playback_target")
            and isinstance(ref["chosen_aspects"], list) and selection["effect"] in ref["chosen_aspects"]
        }
        require(selected_example_targets,
                "请记录所选动效在本片的播放目标，并沿用已确认的具体动作")

    if stage == "design":
        return
    artifact(base, gates["shotcraft_design_file"])
    shotcraft_targets = set()
    if creative_production:
        entry = artifact(base, gates.get("shotcraft_skill_file"))
        require(entry.name == "SKILL.md" and "video-shotcraft" in entry.parts,
                "请登记实际执行的 video-shotcraft 入口")
        beats = gates.get("shotcraft_beats")
        require(isinstance(beats, list) and beats, "请登记 Shotcraft 设计的关键镜头动作")
        for beat in beats:
            source = beat.get("source")
            target = beat.get("target")
            artifact(base, source)
            require(isinstance(target, str) and target.strip(),
                    "请写明 Shotcraft 配方在本片中可观察的动作")
            shotcraft_targets.add((source, target))
    if stage == "style":
        return
    style = preview("style")
    storyboard_gate = gates.get("storyboard") or {}
    if creative_production or stage == "storyboard" or storyboard_gate.get("file"):
        require(storyboard_gate.get("file"), "请先展示本片分镜并与用户核对")
        require(storyboard_gate.get("style_source") == style, "分镜未对应当前确认的静态画面")
        if stage == "storyboard":
            snapshot(base, storyboard_gate["file"], storyboard_gate.get("version"))
            return
        storyboard = preview("storyboard")
        require(gates["sample"].get("storyboard_source") == storyboard, "样段未对应当前确认的分镜")
    if stage in ("show-sample", "full", "deliver"):
        require(gates["sample"].get("style_source") == style, "样段未对应当前视觉版本")
        reviewed(gates["sample"])
    if stage in ("full", "deliver"):
        preview("sample")
    if stage == "deliver":
        exports = record.get("final_exports")
        require(isinstance(exports, list) and exports, "请登记每个交付画幅和语言的导出文件")
        for item in exports:
            reviewed(item, full_export=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path)
    parser.add_argument("stage", choices=("design", "style", "storyboard", "sample", "show-sample", "full", "deliver", "voice"))
    parser.add_argument("--ffmpeg", default="ffmpeg", help="FFmpeg executable for silence verification")
    parser.add_argument("--ffprobe", default="ffprobe", help="FFprobe executable for silence verification")
    args = parser.parse_args()
    try:
        data = json.loads(args.record.read_text(encoding="utf-8"))
        check(data, args.record.parent, args.stage, args.ffmpeg, args.ffprobe)
    except (OSError, RuntimeError, ValueError, KeyError, TypeError, AttributeError) as error:
        parser.exit(1, f"暂停 {args.stage}：{error}\n")
    print(f"通过 {args.stage}")
