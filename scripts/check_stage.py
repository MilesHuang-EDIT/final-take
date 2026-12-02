"""Check the evidence recorded by Final Take before starting a production stage."""
import argparse
import hashlib
import json
from pathlib import Path


def check(record, base, stage):
    gates = record["gates"]

    def require(condition, message):
        if not condition:
            raise ValueError(message)

    def artifact(name):
        require(isinstance(name, str) and name.strip(), "缺少实际文件路径")
        path = base / name
        require(path.is_file() and path.stat().st_size, f"文件缺失或为空：{path}")
        return path

    def approved(item):
        require(item.get("decision") == "approved" and item.get("user_reply", "").strip(),
                "等待用户在看过本阶段内容后明确确认")

    def preview(name):
        item = gates[name]
        approved(item)
        require(item["version"] and item["version"] == item["shown_version"] == item["approved_version"],
                f"{name} 预览展示和确认版本不一致")
        artifact(item["file"])
        return item

    def reviewed(item):
        path = artifact(item["file"])
        require(item.get("version"), "请登记本次导出的版本")
        matches = [r for r in record.get("reviews", [])
                   if r.get("file") == item["file"] and r.get("version") == item["version"]]
        require(len(matches) == 1, "请记录当前文件和版本的播放自审")
        review = matches[0]
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        require(review.get("sha256") == digest.hexdigest(), "文件内容变更，请复看本次导出")
        require(review.get("notes", "").strip(), "请记录时间码、观看范围和复看结果")
        results = review.get("checks", {})
        for field in ("playback", "creative", "motion", "text"):
            require(results.get(field) == "passed", f"自审未通过：{field}")
        require(type(item.get("has_bgm")) is bool, "请登记本版是否使用 BGM")
        expected = "passed" if item["has_bgm"] else "no_bgm"
        require(results.get("music_energy") == expected, "音乐推进尚待核对")

    if stage == "voice":
        item = gates["voice"]
        approved(item)
        proposal = {"language": item["language"], "voice": item["voice"],
                    "script_sha256": hashlib.sha256(artifact(item["script_file"]).read_bytes()).hexdigest()}
        require(all(proposal.values()) and item["approved_proposal"] == proposal,
                "稿件、语言或声音与用户确认的方案不符")
        return

    refs = record["reference_videos"]
    require(isinstance(refs, list), "请盘点本次提供的所有参考视频")
    for ref in refs:
        require(ref["source"] and ref["observations"] and ref["chosen_aspects"],
                "请先看片并确认用户希望借鉴的具体内容，可明确选择自由设计")
        approved(ref)
    if stage == "design":
        return
    artifact(gates["shotcraft_design_file"])
    if stage == "style":
        return
    style = preview("style")
    if stage in ("show-sample", "full", "deliver"):
        require(gates["sample"].get("style_version") == style["version"], "样段未对应当前视觉版本")
        reviewed(gates["sample"])
    if stage in ("full", "deliver"):
        preview("sample")
    if stage == "deliver":
        exports = record.get("final_exports")
        require(isinstance(exports, list) and exports, "请登记每个交付画幅和语言的导出文件")
        for item in exports:
            reviewed(item)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path)
    parser.add_argument("stage", choices=("design", "style", "sample", "show-sample", "full", "deliver", "voice"))
    args = parser.parse_args()
    try:
        data = json.loads(args.record.read_text(encoding="utf-8"))
        check(data, args.record.parent, args.stage)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        parser.exit(1, f"暂停 {args.stage}：{error}\n")
    print(f"通过 {args.stage}")
