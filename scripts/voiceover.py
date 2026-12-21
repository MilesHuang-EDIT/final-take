"""Local Qwen3-TTS narration. No network access unless 'prepare' is requested."""
import argparse
from array import array
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory, NamedTemporaryFile
import wave

if __package__:
    from . import voice_manifest as vm
    from .check_stage import check
    from . import qwen_engine as engine
else:
    import voice_manifest as vm
    from check_stage import check
    import qwen_engine as engine


def save(path, data):
    payload = json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    with NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as f:
        f.write(payload)
    os.replace(f.name, path)


def read_wav(path):
    with wave.open(str(path), "rb") as wav:
        rate = wav.getframerate()
        vm.require(wav.getsampwidth() == 2 and wav.getnchannels() == 1 and rate >= 8000, "需要单声道 PCM16")
        data = wav.readframes(wav.getnframes())
        vm.require(len(data) == 2 * wav.getnframes() and len(data) >= rate // 5, "旁白文件截断或过短")
    samples = array("h", data)
    if sys.byteorder != "little":
        samples.byteswap()
    vm.require(max(abs(x) for x in samples) > 32, "旁白无声或电平过低")
    return rate, data


def apply_edit(raw, hz, edit, checksum):
    """Explicit, reversible audition fixes. Do not infer where speech starts."""
    if not edit:
        return raw
    vm.require(edit.get("source_sha256") == checksum, "修剪参数与当前干声不符，请重新试听")
    vm.require(set(edit) <= {"source_sha256", "trim_start_ms", "trim_end_ms", "gain_db", "pause_cuts_ms"}, "未知的音频修改")
    head, tail = (edit.get(k, 0) for k in ("trim_start_ms", "trim_end_ms"))
    gain = edit.get("gain_db", 0)
    vm.require(all(type(t) is int and t >= 0 for t in (head, tail)) and -30 <= gain <= 20,
               "请检查修剪时长和增益")
    data = array("h", raw)
    if sys.byteorder != "little":
        data.byteswap()
    # Keep deliberate pauses. Only remove explicitly auditioned quiet intervals.
    start, end = round(head*hz/1000), len(data)-round(tail*hz/1000)
    cuts = edit.get("pause_cuts_ms", [])
    vm.require(isinstance(cuts, list), "句中停顿应为区间列表")
    keep = array("h")
    pad = round(.015*hz)
    for pair in cuts:
        vm.require(isinstance(pair, list) and len(pair) == 2 and all(type(x) is int for x in pair),
                   "请按原始音频毫秒数指定停顿起止")
        a, b = (round(x*hz/1000) for x in pair)
        vm.require(start + pad <= a < b <= end - pad and max(map(abs, data[a-pad:b+pad])) <= 180,
                   "只能缩短已复听的低电平停顿，请避开字音、首尾和重叠区间")
        keep.extend(data[start:a])
        start = b
    keep.extend(data[start:max(start, end)])
    data = keep
    factor = 10 ** (gain / 20)
    vm.require(len(data) >= hz//10 and 32 < max(map(abs, data))*factor <= 32767, "修剪过短、无声或增益将削波")
    fade = round(hz * .005)
    for i, sample in enumerate(data):
        envelope = min(1, i/fade if head else 1, (len(data)-1-i)/fade if tail else 1)
        data[i] = round(sample * envelope * factor)
    if sys.byteorder != "little":
        data.byteswap()
    return data.tobytes()


def assemble(plan, track, base, tmp, output):
    timeline = []
    frames = 0
    rate = None
    with wave.open(str(tmp / "mix.wav"), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        for row in plan["segments"]:
            clip = track["clips"][row["id"]]
            path = vm.local(base, clip["file"])
            vm.require(vm.sha(path) == clip["sha256"], "缓存音频已变化")
            hz, raw = read_wav(path)
            if rate is None:
                rate = hz
                out.setframerate(rate)
            vm.require(rate == hz, "采样率不一致，请核对模型版本")
            edit = track.get("edits", {}).get(row["id"], {})
            if edit:
                raw = apply_edit(raw, hz, edit, clip["sha256"])
                processed = output / (row["id"] + "-edit-" + vm.digest(edit)[:16] + ".wav")
                with wave.open(str(tmp / "edit.wav"), "wb") as part:
                    part.setparams((1, 2, hz, 0, "NONE", "not compressed"))
                    part.writeframes(raw)
                os.replace(tmp / "edit.wav", processed)
                clip = dict(file=processed.relative_to(base).as_posix(), sha256=vm.sha(processed))
            n = len(raw) // 2
            pause = round(row["pause_ms"] * rate / 1000)
            target = row["target_ms"]
            duration = round(n * 1000 / rate)
            timeline.append(dict(**row, edit=edit, file=clip["file"], sha256=clip["sha256"],
                                 start_ms=round(frames * 1000 / rate), duration_ms=duration,
                                 over_ms=max(0, duration-target) if target else None))
            out.writeframesraw(raw)
            out.writeframesraw(bytes(2 * pause))
            frames += n + pause
    uid = vm.digest(timeline)[:16]
    path = output / (plan["purpose"] + "-" + uid + ".wav")
    os.replace(tmp / "mix.wav", path)
    result = dict(file=path.relative_to(base).as_posix(), sha256=vm.sha(path),
                  sample_rate=rate, duration_ms=round(frames * 1000 / rate), timeline=timeline)
    result.update(edits=vm.edit_list(track, plan), proposal=vm.digest(plan),
                  clips=vm.digest([track["clips"][row["id"]] for row in plan["segments"]]),
                  processed=[{"file":r["file"], "sha256":r["sha256"]} for r in timeline if r["edit"]])
    save(path.with_suffix(".json"), result)
    return result


def render(record, base, name, purpose, persist, redo=()):
    # The installation and download step is explicit. Never fetch models while
    # processing user text or reference audio, even through a vendor fallback.
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
    base = base.resolve()
    vo = record["voiceover"]
    vo["request"] = dict(track=name, purpose=purpose)
    check(record, base, "voice")
    if purpose != "trial":
        vm.require(not vo.get("trial_only"), "仅试音的项目不能制作正式配音")
        check(record, base, purpose, rendering=name)
    plan = vm.authorized(record, base, name, purpose)
    track = vm.get_track(record, name, purpose)
    cfg = plan["config"]
    rows = plan["segments"]
    vm.require(set(redo) <= {row["id"] for row in rows}, "指定重做的段落不在本次范围")
    if purpose == "full":
        vm.require(not set(redo).intersection(track.get("sample_ids", [])), "请在样段中修改并重新确认")
    clips = track.setdefault("clips", {})
    output = vm.local(base, "narration/" + ("trials/" if purpose == "trial" else "tracks/") + name)
    output.mkdir(exist_ok=True, parents=True)
    runner = None
    created = []
    with TemporaryDirectory(dir=output) as temp:
        tmp = Path(temp)
        for row in rows:
            sid = row["id"]
            key = vm.audio_key(plan, row)
            old = clips.get(sid, {})
            if sid not in redo and old.get("key") == key:
                path = vm.local(base, old["file"])
                vm.require(path.is_file() and vm.sha(path) == old["sha256"], f"{sid} 缓存已变，请核对后指定 --redo")
                continue
            if runner is None:
                args = (cfg["model"], cfg["backend"], cfg["mode"])
                meta = engine.engine_info(*args)
                existing = {clips[r["id"]].get("revision") for r in rows
                            if r["id"] in clips and r["id"] not in redo
                            and clips[r["id"]].get("key") == vm.audio_key(plan, r)}
                if existing and meta.get("revision"):
                    vm.require(existing == {meta["revision"]}, "模型版本发生变化，请恢复原权重或整轨重新试音")
                runner = engine.Engine(*args)
            ref = {}
            if cfg["mode"] == "clone":
                audio = vm.local(base, cfg["ref_audio"])
                vm.require(vm.sha(audio) == cfg["ref_sha256"], "参考音频变更")
                ref = dict(ref_audio=str(audio), ref_text=cfg["ref_text"])
            raw = tmp / (sid + ".wav")
            runner.synthesize(row["spoken"], cfg["language"], cfg["voice"], row["instruct"], raw, **ref)
            read_wav(raw)
            checksum = vm.sha(raw)
            path = output / (sid + "-" + key[:12] + "-" + checksum[:16] + ".wav")
            os.replace(raw, path)
            clips[sid] = dict(key=key, file=path.relative_to(base).as_posix(), sha256=checksum,
                              repo=meta["repo"], revision=meta.get("revision"), packages=meta.get("packages"))
            created.append(sid)
            persist()
        vm.require(vm.authorized(record, base, name, purpose) == plan, "合成期间方案变更，请重新核对")
        result = assemble(plan, track, base, tmp, output)
        track.setdefault("renders", {})[purpose] = {k:v for k,v in result.items() if k != "timeline"}
        persist()
        target = vm.audition(record, base, name, purpose)
        return dict(result, generated=created, review_id=target["review_id"], status="internal_review")


def compare_pace(record, base, name, purpose, ffmpeg="ffmpeg"):
    source = vm.reviewed(record, base, name, purpose)
    vm.require(source["pace"] == "slow_after_pause_check", "复听并处理多余停顿后仍偏慢才做对比")
    path = vm.local(base, source["file"])
    dest = path.with_name(path.stem + "-112.wav")
    with TemporaryDirectory(dir=path.parent) as tmp:
        out = Path(tmp) / "comparison.wav"
        proc = subprocess.run([ffmpeg, "-nostdin", "-v", "error", "-i", str(path),
                               "-af", "atempo=1.12", "-c:a", "pcm_s16le", str(out)],
                              capture_output=True, text=True)
        vm.require(proc.returncode == 0, "生成提速对比失败 " + proc.stderr)
        hz, raw = read_wav(out)
        vm.require(vm.sha(path) == source["sha256"], "原速音频已变化，请重新审听")
        os.replace(out, dest)
    track = vm.get_track(record, name, purpose)
    track.setdefault("pace_previews", {})[purpose] = dict(
        file=dest.relative_to(base.resolve()).as_posix(), sha256=vm.sha(dest),
        source=source["review_id"], speed=1.12, duration_ms=round(len(raw)*500/hz))
    return dict(vm.audition(record, base, name, purpose, True), status="internal_review")


def cli():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("voices", help="查看本地 0.6B 双语音色偏好，不加载模型")
    p.add_argument("--language", choices=["Chinese", "English"])
    p.add_argument("--compare", action="store_true")
    for op in ("doctor", "prepare"):
        p = sub.add_parser(op)
        p.add_argument("--model", choices=["0.6B","1.7B"], default="0.6B")
        p.add_argument("--backend", choices=["mlx","torch"], required=True)
        p.add_argument("--mode", choices=["custom","design","clone"], default="custom")
    for op in ("plan", "record-approval", "render", "record-review", "compare-pace", "show-voice", "bind"):
        p = sub.add_parser(op)
        p.add_argument("project", type=Path)
        p.add_argument("purpose", choices=["sample","full"] if op=="bind" else ["trial","sample","full"])
        p.add_argument("track", nargs="+" if op=="bind" else None)
        if op == "record-approval":
            p.add_argument("--digest", required=True, help="digest of the proposal shown to the user")
            p.add_argument("--reply", required=True, help="actual user reply")
            p.add_argument("--source", required=True, help="source of the authorizing exchange")
        if op == "render":
            p.add_argument("--redo", nargs="+", default=[])
        if op == "record-review":
            p.add_argument("--evidence", required=True, help="项目内实际审听记录 JSON")
            p.add_argument("--faster", action="store_true")
        if op == "compare-pace":
            p.add_argument("--ffmpeg", default="ffmpeg")
        if op == "show-voice":
            p.add_argument("--compare", action="store_true")
        if op == "bind":
            p.add_argument("--export", help="exact file value from final_exports")
    a = parser.parse_args()
    if a.command == "voices":
        if a.language:
            return dict(language=a.language, candidates=vm.candidates(a.language, a.compare))
        return vm.voice_preferences() or {"presets": vm.SPEAKERS}
    if a.command in ("doctor", "prepare"):
        action = engine.engine_info if a.command=="doctor" else engine.prepare
        return action(a.model, a.backend, a.mode)
    path = a.project.resolve()
    base = path.parent
    original = vm.sha(path)
    record = json.loads(path.read_text(encoding="utf-8"))
    def persist():
        nonlocal original
        vm.require(vm.sha(path) == original, "项目记录已被其他操作修改，已停止写入")
        save(path, record)
        original = vm.sha(path)
    if a.command == "record-review":
        receipt = vm.record_review(record, base, a.track, a.purpose, a.evidence, a.faster)
        persist()
        return receipt
    if a.command == "compare-pace":
        result = compare_pace(record, base, a.track, a.purpose, a.ffmpeg)
        persist()
        return result
    if a.command == "show-voice":
        files = [vm.reviewed(record, base, a.track, a.purpose)]
        if a.compare:
            files.append(vm.reviewed(record, base, a.track, a.purpose, True))
        return dict(status="reviewed", files=files)
    if a.command == "bind":
        if a.purpose == "sample":
            vm.require(not a.export, "样段不需要 --export")
            item = record["gates"]["sample"]
        else:
            matches = [e for e in record["final_exports"] if e["file"] == a.export]
            vm.require(len(matches)==1 and len(a.track)==1, "请指定唯一导出文件和语言轨道")
            item = matches[0]
            vm.require(item.get("voice_track") == a.track[0], "请先在导出项中明确 voice_track")
        item["voice_inputs"] = vm.binding(record, base, item, a.track, a.purpose)
        persist()
        return item["voice_inputs"]
    if a.command == "render":
        return render(record, base, a.track, a.purpose, persist, a.redo)
    plan = vm.proposal(record, base, a.track, a.purpose)
    key = vm.digest(plan)
    if a.command == "plan":
        return dict(plan, digest=key)
    vm.require(key == a.digest and vm.nonempty(a.reply) and vm.nonempty(a.source), "请核对所展示方案、回复和出处")
    track = vm.get_track(record, a.track, a.purpose)
    approvals = track.setdefault("approvals", {})
    if a.purpose in approvals:
        track.setdefault("history", []).append(dict(purpose=a.purpose, **approvals[a.purpose]))
    approvals[a.purpose] = dict(digest=key, user_reply=a.reply, source=a.source, proposal=plan)
    record["voiceover"]["request"] = dict(track=a.track, purpose=a.purpose)
    check(record, base, "voice")
    persist()
    return dict(track=a.track, purpose=a.purpose, digest=key)


if __name__ == "__main__":
    try:
        print(json.dumps(cli(), ensure_ascii=False, indent=2))
    except (ValueError, KeyError, TypeError, AttributeError, RuntimeError, OSError, ImportError, EOFError, wave.Error) as exc:
        sys.exit(f"旁白处理停止：{exc}")
