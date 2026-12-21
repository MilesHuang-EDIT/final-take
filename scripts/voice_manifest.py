"""Immutable proposal inputs and stage checks for local Final Take narration."""
import hashlib
import json
import re
from pathlib import Path

SPEAKERS = ("Vivian", "Serena", "Uncle_Fu", "Dylan", "Eric", "Ryan", "Aiden", "Ono_Anna", "Sohee")
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    raw = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(raw.encode()).hexdigest()


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1048576), b""):
            h.update(block)
    return h.hexdigest()


def local(base, name):
    require(isinstance(name, str) and name.strip(), "请填写项目相对路径")
    path = (base / name).resolve()
    require(not Path(name).is_absolute() and base.resolve() in path.parents, "旁白文件须在本项目内")
    return path


def nonempty(s):
    return isinstance(s, str) and bool(s.strip())


PREFERENCES_FILE = Path(__file__).resolve().parents[1] / "voice-preferences.local.json"


def voice_preferences():
    """Optional local 0.6B CustomVoice choices. Never ship personal data."""
    try:
        raw = PREFERENCES_FILE.read_text(encoding="utf-8")
    except FileNotFoundError:
        return {}
    profile = json.loads(raw)
    require(isinstance(profile, dict) and profile.get("model") == "0.6B"
            and profile.get("mode") == "custom", "个人选声表只适用于 0.6B CustomVoice")
    for language in ("Chinese", "English"):
        row = profile.get(language)
        require(isinstance(row, dict) and row.get("default") in SPEAKERS,
                f"{language} 请核对个人默认音色")
        voices = [row["default"]]
        for field in ("regular", "backup", "blocked"):
            require(isinstance(row.get(field), list), f"{language} 请核对 {field}")
            voices.extend(row[field])
        require(all(v in SPEAKERS for v in voices) and sorted(voices) == sorted(SPEAKERS),
                f"{language} 个人选声表须完整，音色不能重复")
        notes = row.get("notes", {})
        require(isinstance(notes, dict) and all(n in SPEAKERS and nonempty(t) for n, t in notes.items()),
                f"{language} 请核对音色备注")
    return profile


def candidates(language, compare=False):
    """Suggestions only. Never enqueue synthesis or confer permission."""
    row = voice_preferences().get(language)
    if not row:
        return ["Vivian", "Ryan"] if language == "Chinese" else ["Aiden", "Vivian"]
    return [row["default"]] + (row["regular"][:1] if compare else [])


def get_track(record, name, purpose):
    vo = record["voiceover"]
    require(vo.get("active") is True, "未启用合成旁白")
    require(purpose in ("trial", "sample", "full") and ID.fullmatch(name), "请核对旁白用途与轨道 ID")
    key = "trials" if purpose == "trial" else "tracks"
    require(name in vo[key], f"缺少 {key} 中的 {name}")
    return vo[key][name]


def proposal(record, base, name, purpose):
    """Read once. Render these exact sentences, never a second unverified input."""
    track = get_track(record, name, purpose)
    cfg = {k: track[k] for k in ("language", "backend", "script_file")}
    cfg["model"] = track.get("model", "0.6B")
    mode = cfg["mode"] = track.get("mode", "custom")
    cfg["voice"] = track.get("voice", "")
    require(cfg["language"] in ("Chinese", "English"), "请选择 Chinese 或 English")
    require(cfg["model"] in ("0.6B", "1.7B") and cfg["backend"] in ("mlx", "torch"), "请核对 Qwen3-TTS 规格")
    require(mode in ("custom", "design", "clone"), "旁白模式无效")
    if mode == "custom":
        if cfg["model"] == "0.6B":
            choices = voice_preferences().get(cfg["language"])
            if choices:
                if cfg["voice"] == "":
                    cfg["voice"] = choices["default"]
                require(cfg["voice"] not in choices["blocked"],
                        f"{cfg['language']} 已禁用 {cfg['voice']}，请重新选声并核对授权")
        require(cfg["voice"] in SPEAKERS, "请指定 Qwen3-TTS 的预设音色")
    elif mode == "design":
        require(cfg["model"] == "1.7B", "自定义音色描述需要 1.7B")
    else:
        for key in ("ref_audio", "ref_text", "consent_source"):
            require(nonempty(track.get(key)), f"克隆缺少 {key}，须有本人授权和参考音频原文")
            cfg[key] = track[key]
        cfg["ref_sha256"] = sha(local(base, cfg["ref_audio"]))
    raw = local(base, cfg["script_file"]).read_bytes()
    script = json.loads(raw.decode("utf-8-sig"))
    terms = script.get("pronunciations", {})
    require(isinstance(terms, dict) and all(nonempty(k) and nonempty(v) for k,v in terms.items()), "发音表格式错误")
    pattern = re.compile("|".join(re.escape(k) for k in sorted(terms, key=len, reverse=True))) if terms else None
    rows = []
    seen = set()
    for item in script["segments"]:
        sid = item["id"]
        require(ID.fullmatch(sid) and sid not in seen, f"段落 ID 无效或重复 {sid}")
        seen.add(sid)
        text = item["text"]
        spoken = item.get("spoken", pattern.sub(lambda m: terms[m.group()], text) if pattern else text)
        require(nonempty(text) and nonempty(spoken), f"{sid} 缺原稿或朗读稿")
        instruct = item.get("instruct", track.get("instruct", ""))
        require(isinstance(instruct, str), f"{sid} 语气指令须为文字")
        if instruct.strip():
            require(cfg["model"] == "1.7B" and mode != "clone", f"{sid} 当前规格不支持语气指令")
        else:
            require(mode != "design", f"{sid} 需要音色描述")
            instruct = ""
        row = dict(id=sid, text=text, spoken=spoken, instruct=instruct, shot=item.get("shot", ""))
        for key in ("pause_ms", "target_ms"):
            value = item.get(key, 0)
            require(type(value) is int and 0 <= value <= (30000 if key == "pause_ms" else 3600000), f"{sid} {key} 无效")
            row[key] = value
        rows.append(row)
    require(rows, "旁白稿为空")
    if purpose == "sample":
        ids = track["sample_ids"]
        rows = [row for row in rows if row["id"] in ids]
        require(rows and [r["id"] for r in rows] == ids, "样段 ID 缺失、重复或顺序与原稿不符")
    result = dict(track=name, purpose=purpose, config=cfg, segments=rows)
    # Changes outside a sample do not invalidate that sample's permission.
    if purpose != "sample":
        result["script_sha256"] = hashlib.sha256(raw).hexdigest()
    return result


def authorized(record, base, name, purpose):
    plan = proposal(record, base, name, purpose)
    receipt = get_track(record, name, purpose).get("approvals", {}).get(purpose, {})
    require(receipt.get("digest") == digest(plan) and receipt.get("proposal") == plan and nonempty(receipt.get("user_reply"))
            and nonempty(receipt.get("source")), f"{name} {purpose} 尚未授权或稿件、声音、用途已改变")
    return plan


def audio_key(plan, row):
    cfg = dict(plan["config"])
    for field in ("script_file", "consent_source"):
        cfg.pop(field, None)
    return digest([plan["track"], plan["purpose"] == "trial", cfg, row["id"], row["spoken"], row["instruct"]])


def edit_list(track, plan):
    edits = track.get("edits", {})
    return {row["id"]: dict(edits[row["id"]]) for row in plan["segments"] if row["id"] in edits}


def inputs(record, base, name, purpose):
    plan = authorized(record, base, name, purpose)
    track = get_track(record, name, purpose)
    clips = []
    for row in plan["segments"]:
        info = track.get("clips", {}).get(row["id"], {})
        require(info.get("key") == audio_key(plan, row), f"{name}/{row['id']} 旁白缺失或需重新合成")
        path = local(base, info["file"])
        require(path.is_file() and sha(path) == info["sha256"], f"{name}/{row['id']} 音频已变更")
        clips.append(info)
    mix = track.get("renders", {}).get(purpose, {})
    require(mix.get("proposal") == digest(plan) and mix.get("clips") == digest(clips)
            and mix.get("edits", {}) == edit_list(track, plan),
            f"{name} 请重新合并当前版本的分段音频")
    require(sha(local(base, mix["file"])) == mix["sha256"], f"{name} 合并音轨已变更")
    for edited in mix.get("processed", []):
        require(sha(local(base, edited["file"])) == edited["sha256"], "已修剪的旁白片段发生变化")
    return {"proposal": digest(plan), "clips": digest(clips), "mix": mix["sha256"]}


def audition(record, base, name, purpose, faster=False):
    """Compute the current review target from the authorized render on disk."""
    current = inputs(record, base, name, purpose)
    track = get_track(record, name, purpose)
    mix = track["renders"][purpose]
    token = digest([current, mix.get("edits", {}), mix["file"]])
    if faster:
        review = reviewed(record, base, name, purpose)
        require(review["pace"] == "slow_after_pause_check", "先复听原速并检查多余停顿，仍偏慢才做对比")
        mix = track.get("pace_previews", {}).get(purpose, {})
        require(mix.get("source") == token and mix.get("speed") == 1.12,
                "当前版本缺少 1.12× 对比，请重新生成对比")
        require(sha(local(base, mix["file"])) == mix["sha256"], "提速对比文件已变化")
        token = digest([token, mix])
    return dict(file=mix["file"], sha256=mix["sha256"], review_id=token,
                duration_ms=mix["duration_ms"], speed=1.12 if faster else 1.0)


def verify_review(track, purpose, target, evidence):
    require(evidence.get("review_id") == target["review_id"]
            and evidence.get("sha256") == target["sha256"], "审听记录与当前版本不符，请复听")
    require(evidence.get("method") in ("direct_audio_review", "human_audio_playback")
            and evidence.get("coverage") == "full"
            and all(nonempty(evidence.get(k)) for k in ("reviewer", "source_ref")),
            "需制作方完整听取实际音频并保留审听出处")
    require(evidence.get("result") in ("passed", "rejected"), "请记录审听结论")
    if evidence["result"] == "passed":
        require(evidence.get("pace") in ("natural", "slow_after_pause_check")
                and (target["speed"] == 1 or evidence["pace"] == "natural"),
                "请复核停顿和语速")
    rows = evidence.get("segments")
    ids = {r["id"] for r in track["approvals"][purpose]["proposal"]["segments"]}
    require(isinstance(rows, dict) and set(rows) == ids, "逐句自审须覆盖本版全部台词")
    for sid, note in rows.items():
        require(isinstance(note, dict) and all(nonempty(note.get(k)) for k in
                ("timecode", "pronunciation", "pacing", "artifacts")),
                f"{sid} 缺少时间码、发音与完整性、节奏或异常声音的实际听感")


def review_key(purpose, faster):
    return purpose + ("-112" if faster else "")


def record_review(record, base, name, purpose, evidence_file, faster=False):
    target = audition(record, base, name, purpose, faster)
    track = get_track(record, name, purpose)
    raw = local(base, evidence_file).read_bytes()
    evidence = json.loads(raw)
    verify_review(track, purpose, target, evidence)
    receipt = dict(file=evidence_file, sha256=hashlib.sha256(raw).hexdigest(),
                   result=evidence["result"], review_id=target["review_id"])
    track.setdefault("audio_reviews", {})[review_key(purpose, faster)] = receipt
    return receipt


def reviewed(record, base, name, purpose, faster=False):
    target = audition(record, base, name, purpose, faster)
    track = get_track(record, name, purpose)
    receipt = track.get("audio_reviews", {}).get(review_key(purpose, faster), {})
    require(receipt.get("review_id") == target["review_id"] and receipt.get("result") == "passed",
            f"{name} 当前版本尚未通过旁白自审，不能送出")
    raw = local(base, receipt["file"]).read_bytes()
    require(hashlib.sha256(raw).hexdigest() == receipt["sha256"], "审听记录已变化，请重新核对")
    evidence = json.loads(raw)
    verify_review(track, purpose, target, evidence)
    require(evidence["result"] == "passed", "旁白自审未通过")
    return dict(target, pace=evidence["pace"])


def binding(record, base, item, names, purpose):
    require(names and len(names) == len(set(names)), "请指定实际使用的旁白轨道")
    require(item.get("version") and item.get("file"), "请先登记导出版本与文件")
    if purpose == "full":
        language = get_track(record, names[0], purpose)["language"]
        require(item.get("voice_language") == language, "导出项 voice_language 与配音不一致")
    require(purpose in ("sample", "full"), "试音不能用于视频交付")
    for name in names:
        reviewed(record, base, name, purpose)
    result = dict(version=item["version"], export_sha256=sha(base / item["file"]),
                  tracks={name: inputs(record, base, name, purpose) for name in names})
    previous = item.get("voice_inputs") or {}
    if previous.get("export_sha256") == result["export_sha256"]:
        require(previous["tracks"] == result["tracks"], "旁白变动后需重新导出，不能复用原视频")
    for review in record.get("reviews", []):
        if review.get("sha256") == result["export_sha256"] and review.get("voice_inputs"):
            require(review["voice_inputs"]["tracks"] == result["tracks"], "旁白已变，不能复用旧版审听")
    return result


def validate_stage(record, base, stage, rendering=None):
    vo = record.get("voiceover") or {}
    sample = record["gates"].get("sample", {})
    exports = record.get("final_exports", [])
    if not vo.get("active"):
        if stage in ("sample", "show-sample", "full", "deliver", "voice"):
            require(not vo.get("tracks") and not any(x.get("voice_inputs") for x in [sample, *exports]),
                    "已登记合成旁白，不能仅关闭开关")
        return
    if stage == "voice":
        request = vo.get("request") or {}
        authorized(record, base, request.get("track", ""), request.get("purpose", ""))
        return
    if stage not in ("sample", "show-sample", "full", "deliver"):
        return
    tracks = vo.get("tracks", {})
    if not tracks:
        require(not sample.get("voice_inputs") and not any(x.get("voice_inputs") for x in exports),
                "缺少导出引用的旁白轨道")
        require(vo.get("trial_only") is True, "请指定正式旁白轨道或明确仅试音")
        return
    require(not vo.get("trial_only"), "仅试音的项目不能包含正式轨道")
    require(record.get("audio_mode") != "silent", "已约定静音，不能合成正式旁白")
    names = [name for name, track in tracks.items() if track.get("sample_ids")]
    require(names, "请至少指定一条参与动态样段的旁白及段落")
    for name in names:
        authorized(record, base, name, "sample")
    if stage == "sample":
        return
    require(sample.get("audio_intent") == "audible" and
            sample.get("voice_inputs") == binding(record, base, sample, names, "sample"),
            "请核对当前样段实际使用的合成旁白和导出版本")
    if stage in ("full", "deliver"):
        for name in ([rendering] if rendering and stage == "full" else tracks):
            authorized(record, base, name, "full")
    if stage == "deliver":
        used = set()
        for item in exports:
            if item.get("audio_intent") == "silent":
                require(not item.get("voice_inputs"), "静音版本不可绑定旁白")
                continue
            if item.get("voice_source") in ("original", "provided", "none"):
                require(nonempty(item.get("voice_source_agreement")) and not item.get("voice_inputs"),
                        "请记录该版本沿用原声、外部旁白或无旁白的约定")
                continue
            name = item.get("voice_track")
            require(name in tracks, "有声版本缺少对应语言的合成旁白轨道")
            require(item.get("voice_inputs") == binding(record, base, item, [name], "full"),
                    f"{name} 请核对交付文件与实际使用的旁白")
            used.add(name)
        require(used == set(tracks), "仍有正式配音语言没有交付")
