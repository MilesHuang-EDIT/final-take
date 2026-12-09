"""Check the evidence recorded by Final Take before starting a production stage."""
import argparse
import hashlib
import json
from pathlib import Path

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



def verify_reference_playback(review, targets, *, require_all):
    if not targets:
        return
    comparisons = review.get("reference_checks")
    if not isinstance(comparisons, list) or not comparisons:
        raise ValueError("缺少本版实际播放的参考观感复查")
    checked = set()
    for entry in comparisons:
        key = (entry.get("source"), entry.get("target"))
        has_observation = all(
            isinstance(entry.get(field), str) and entry[field].strip()
            for field in ("timecode", "observation")
        )
        if key not in targets or not has_observation or entry.get("status") != "passed":
            raise ValueError("参考观感待验：请核对选定目标、时间段和本版播放结果")
        checked.add(key)
    if require_all and checked != targets:
        raise ValueError("参考观感待验：成片须覆盖全部已采用参考的目标")


def check(record, base, stage, ffmpeg="ffmpeg", ffprobe="ffprobe"):
    gates = record["gates"]

    def require(condition, message):
        if not condition:
            raise ValueError(message)

    def approved(item):
        require(item.get("decision") == "approved" and item.get("user_reply", "").strip(),
                "等待用户在看过本阶段内容后明确确认")

    def preview(name):
        item = gates[name]
        approved(item)
        current = snapshot(base, item["file"], item["version"])
        shown = item.get("shown_previews")
        require(isinstance(shown, list) and current in shown,
                f"{name} 缺少与当前文件一致的展示记录，请重新展示并等用户选择")
        require(item.get("approved_preview") == current,
                f"{name} 当前文件与用户确认的预览不一致，请重新确认")
        return current

    def reviewed(item, *, full_export=False):
        current = snapshot(base, item["file"], item["version"])
        matches = [r for r in record.get("reviews", [])
                   if r.get("file") == item["file"] and r.get("version") == item["version"]]
        require(len(matches) == 1, "请记录当前文件和版本的播放自审")
        review = matches[0]
        require(review.get("sha256") == current["sha256"], "文件内容变更，请复看本次导出")
        require(review.get("notes", "").strip(), "请记录时间码、观看范围和复看结果")
        results = review.get("checks", {})
        for field in ("playback", "creative", "motion", "text"):
            require(results.get(field) == "passed", f"自审未通过：{field}")
        verify_reference_playback(review, reference_targets, require_all=full_export)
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

    if stage == "voice":
        item = gates["voice"]
        approved(item)
        proposal = {"language": item["language"], "voice": item["voice"],
                    "script_sha256": hashlib.sha256(artifact(base, item["script_file"]).read_bytes()).hexdigest()}
        require(all(proposal.values()) and item["approved_proposal"] == proposal,
                "稿件、语言或声音与用户确认的方案不符")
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
    if stage == "design":
        return
    artifact(base, gates["shotcraft_design_file"])
    if stage == "style":
        return
    style = preview("style")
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
    parser.add_argument("stage", choices=("design", "style", "sample", "show-sample", "full", "deliver", "voice"))
    parser.add_argument("--ffmpeg", default="ffmpeg", help="FFmpeg executable for silence verification")
    parser.add_argument("--ffprobe", default="ffprobe", help="FFprobe executable for silence verification")
    args = parser.parse_args()
    try:
        data = json.loads(args.record.read_text(encoding="utf-8"))
        check(data, args.record.parent, args.stage, args.ffmpeg, args.ffprobe)
    except (OSError, RuntimeError, ValueError, KeyError, TypeError, AttributeError) as error:
        parser.exit(1, f"暂停 {args.stage}：{error}\n")
    print(f"通过 {args.stage}")
