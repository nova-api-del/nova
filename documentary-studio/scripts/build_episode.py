#!/usr/bin/env python3
"""Validate an episode manifest and assemble local scene clips with FFmpeg.

This starter deliberately refuses to invent missing footage or silently replace
unavailable assets. All media paths are resolved relative to documentary-studio/.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_episode(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SystemExit(f"Cannot read episode JSON: {exc}")
    if not isinstance(data, dict):
        raise SystemExit("Episode manifest must be a JSON object.")
    return data


def validate(data: dict) -> list[str]:
    errors: list[str] = []
    for field in ("title", "slug", "language", "scenes", "output"):
        if field not in data:
            errors.append(f"Missing required field: {field}")
    scenes = data.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        errors.append("scenes must be a non-empty array.")
        return errors
    seen: set[str] = set()
    for index, scene in enumerate(scenes, start=1):
        if not isinstance(scene, dict):
            errors.append(f"Scene {index} must be an object.")
            continue
        for field in ("id", "narration", "visual"):
            if not scene.get(field):
                errors.append(f"Scene {index}: missing {field}.")
        scene_id = str(scene.get("id", ""))
        if scene_id in seen:
            errors.append(f"Duplicate scene id: {scene_id}")
        seen.add(scene_id)
    return errors


def render(data: dict, manifest_path: Path) -> Path:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise SystemExit("FFmpeg is required. Install it and retry.")
    clips: list[Path] = []
    for scene in data["scenes"]:
        media = (ROOT / scene["visual"]).resolve()
        if not media.is_file():
            raise SystemExit(
                f"Missing scene asset for '{scene['id']}': {media}\n"
                "Add the licensed/generated clip; the renderer will not substitute stock footage."
            )
        clips.append(media)

    output = (ROOT / data["output"]).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    list_file = output.parent / "concat_list.txt"
    # Re-encode each source to a common format before concat in a production
    # workflow. For now, concat demuxer requires matching stream parameters.
    list_file.write_text(
        "".join(f"file '{p.as_posix().replace(chr(39), chr(39)+chr(92)+chr(39)+chr(39))}'\n" for p in clips),
        encoding="utf-8",
    )
    cmd = [
        ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(list_file),
        "-vf", "scale=1920:1080:force_original_aspect_ratio=decrease,"
               "pad=1920:1080:(ow-iw)/2:(oh-ih)/2,format=yuv420p",
        "-r", str(data.get("fps", 30)), "-c:v", "libx264", "-preset", "medium",
        "-crf", "19", "-c:a", "aac", "-b:a", "192k", str(output),
    ]
    subprocess.run(cmd, check=True)
    return output


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--episode", required=True, help="Path to episode JSON, relative to this folder or absolute")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--validate-only", action="store_true")
    mode.add_argument("--render", action="store_true")
    args = parser.parse_args()

    episode_path = Path(args.episode)
    if not episode_path.is_absolute():
        episode_path = ROOT / episode_path
    data = load_episode(episode_path)
    errors = validate(data)
    if errors:
        print("\n".join(f"ERROR: {e}" for e in errors), file=sys.stderr)
        return 2
    print(f"Manifest valid: {data['title']} ({len(data['scenes'])} scenes)")
    if args.render:
        output = render(data, episode_path)
        print(f"Rendered: {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
