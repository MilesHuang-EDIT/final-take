"""Print the receipt to store when a specific preview is actually shown."""
import argparse
import json
from pathlib import Path

from check_stage import check, snapshot


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path, help="project JSON; media paths are relative to this file")
    parser.add_argument("file", help="the actual preview sent to the user")
    parser.add_argument("version")
    parser.add_argument("--sample", action="store_true", help="require the formal dynamic sample gate")
    parser.add_argument("--ffmpeg", default="ffmpeg")
    parser.add_argument("--ffprobe", default="ffprobe")
    args = parser.parse_args()
    try:
        project = json.loads(args.record.read_text(encoding="utf-8"))
        base = args.record.parent
        sample = project.get("gates", {}).get("sample", {})
        current = sample.get("file")
        is_sample = bool(current and (base / current).resolve() == (base / args.file).resolve())
        if args.sample or is_sample:
            if not is_sample or sample.get("version") != args.version:
                raise ValueError("请先登记当前样段文件与版本")
            check(project, base, "show-sample", args.ffmpeg, args.ffprobe)
        receipt = snapshot(base, args.file, args.version)
    except (ValueError, OSError, RuntimeError, KeyError, TypeError, AttributeError) as error:
        parser.exit(1, f"{error}\n")
    print(json.dumps(receipt, ensure_ascii=False))
