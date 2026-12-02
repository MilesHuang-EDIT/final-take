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
    if stage == "full":
        sample = preview("sample")
        require(sample.get("style_version") == style["version"], "请按当前视觉版本重新送审样段")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path)
    parser.add_argument("stage", choices=("design", "style", "sample", "full", "voice"))
    args = parser.parse_args()
    try:
        data = json.loads(args.record.read_text(encoding="utf-8"))
        check(data, args.record.parent, args.stage)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        parser.exit(1, f"暂停 {args.stage}：{error}\n")
    print(f"通过 {args.stage}")
