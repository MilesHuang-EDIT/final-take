"""Build the Final Take plugin from the standalone Agent Skill."""

import argparse
import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile


REPO = Path(__file__).resolve().parents[1]
VERSION = "0.9.0"
SKILL = "video-workflow-guide"
REPOSITORY = "https://github.com/MilesHuang-EDIT/final-take"
ICON = Path("assets/final-take-icon.svg")


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def build(output):
    output.mkdir(parents=True, exist_ok=True)
    package_name = f"Final-Take-Plugin-v{VERSION}"
    archive = output / f"{package_name}.zip"
    with TemporaryDirectory() as staging:
        root = Path(staging) / package_name
        plugin = root / "plugins" / "final-take"
        interface = {
            "displayName": "Final Take",
            "shortDescription": "聊一聊，做一条视频",
            "longDescription": "从想法或素材做到成片。可用本地 Qwen3-TTS 制作中英文旁白，先听试音，再看有声样段。",
            "developerName": "MilesHuang-EDIT",
            "category": "Productivity",
            "websiteURL": REPOSITORY,
            "brandColor": "#1E372A",
            "composerIcon": f"./{ICON.as_posix()}",
            "logo": f"./{ICON.as_posix()}",
            "defaultPrompt": [
                "用 Final Take 帮我做一条视频。先从第一个没确定的步骤开始。",
                "打开 Final Take 风格参考库，给我看五张风格卡和动态预览。",
                "给我看 Final Take 的图形和文字动效示例。",
            ],
        }
        presentation = {"interface": interface, "onboardingSkill": f"./skills/{SKILL}/SKILL.md"}
        identity = {
            "name": "final-take",
            "version": VERSION,
            "description": "Plan, edit and review video projects with optional local Chinese and English narration.",
            "repository": REPOSITORY,
            "license": "MIT",
        }
        write_json(plugin / "plugin.json", {
            "$schema": "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json",
            **identity,
            "extensions": {"com.openai": presentation},
        })
        write_json(plugin / ".codex-plugin/plugin.json", {
            **identity, "skills": "./skills/", **presentation,
        })
        write_json(root / ".agents/plugins/marketplace.json", {
            "name": "final-take",
            "interface": {"displayName": "Final Take"},
            "plugins": [{
                "name": "final-take",
                "source": {"source": "local", "path": "./plugins/final-take"},
                "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
                "category": "Productivity",
            }],
        })

        skill_files = [REPO / name for name in ("SKILL.md", "README.md", "LICENSE", ICON)]
        for folder, suffix in (
            ("docs", "*.png"), ("agents", "*.yaml"), ("docs", "*.md"), ("references", "*.md"), ("templates", "*.json"),
            ("assets/showcase", "*.webp"), ("assets/showcase", "*.gif"),
        ):
            skill_files.extend(sorted((REPO / folder).glob(suffix)))
        skill_files.extend(REPO / "scripts" / name for name in ("audit_draft.py", "build_plugin.py", "check_export.py", "check_stage.py", "preview_receipt.py", "voice_manifest.py", "voiceover.py", "qwen_engine.py"))
        # Keep the references next to the packaged SKILL.md so they also work offline.
        with ZipFile(archive, "w", compression=ZIP_DEFLATED) as zip_file:
            for path in sorted(root.rglob("*.json")):
                zip_file.write(path, path.relative_to(root.parent))
            zip_file.write(REPO / ICON, (plugin / ICON).relative_to(root.parent))
            for path in skill_files:
                target = plugin / "skills" / SKILL / path.relative_to(REPO)
                member = target.relative_to(root.parent)
                if path.relative_to(REPO).as_posix() in {"README.md", "docs/cases.md"}:
                    # Keep animated previews offline and link to the larger MP4s from the repository.
                    content = re.sub(
                        r"\]\((?:\.\./)?(assets/[\w./-]+\.mp4)(?=[?)])",
                        rf"]({REPOSITORY}/blob/main/\1",
                        path.read_text(encoding="utf-8"),
                    )
                    zip_file.writestr(member.as_posix(), content)
                else:
                    zip_file.write(path, member)
    return archive


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_dir", type=Path)
    args = parser.parse_args()
    print(build(args.output_dir))
