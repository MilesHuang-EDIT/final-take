"""Print the receipt to store when a specific preview is actually shown."""
import argparse
import json
from pathlib import Path

from check_stage import snapshot


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path, help="project JSON; media paths are relative to this file")
    parser.add_argument("file", help="the actual preview sent to the user")
    parser.add_argument("version")
    args = parser.parse_args()
    try:
        receipt = snapshot(args.record.parent, args.file, args.version)
    except (ValueError, OSError) as error:
        parser.exit(1, f"{error}\n")
    print(json.dumps(receipt, ensure_ascii=False))
