from __future__ import annotations

import hashlib
import math
import re
import subprocess
from pathlib import Path
from typing import Any

import imageio_ffmpeg
from flask import Flask, jsonify, render_template, request, send_file

VIDEO_EXTENSIONS = {".mp4", ".mov", ".mkv", ".avi", ".flv", ".wmv", ".webm", ".m4v"}
BASE_DIR = Path(__file__).resolve().parent
CACHE_DIR = BASE_DIR / "cache"
FRAME_ROOT = CACHE_DIR / "frames"

app = Flask(__name__, template_folder="templates", static_folder="static")


DURATION_RE = re.compile(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)")
RESOLUTION_RE = re.compile(r"Video:.*?(\d{2,5})x(\d{2,5})")
FPS_RE = re.compile(r"(\d+(?:\.\d+)?)\s*fps")


def format_duration(seconds: float) -> str:
    seconds = max(0, int(seconds))
    h = seconds // 3600
    m = (seconds % 3600) // 60
    s = seconds % 60
    if h:
        return f"{h:02d}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"


def get_ffmpeg_exe() -> str:
    return imageio_ffmpeg.get_ffmpeg_exe()


def parse_ffmpeg_probe(stderr_text: str) -> dict[str, Any]:
    duration = 0.0
    fps = 0.0
    width = 0
    height = 0

    duration_match = DURATION_RE.search(stderr_text)
    if duration_match:
        h, m, s = duration_match.groups()
        duration = int(h) * 3600 + int(m) * 60 + float(s)

    resolution_match = RESOLUTION_RE.search(stderr_text)
    if resolution_match:
        width = int(resolution_match.group(1))
        height = int(resolution_match.group(2))

    fps_match = FPS_RE.search(stderr_text)
    if fps_match:
        fps = float(fps_match.group(1))

    frame_count = int(duration * fps) if duration > 0 and fps > 0 else 0

    return {
        "duration": round(duration, 2),
        "duration_text": format_duration(duration),
        "fps": round(fps, 2),
        "frame_count": frame_count,
        "width": width,
        "height": height,
    }


def safe_video_metadata(video_path: Path) -> dict[str, Any]:
    ffmpeg_exe = get_ffmpeg_exe()
    cmd = [ffmpeg_exe, "-hide_banner", "-i", str(video_path)]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    stderr_text = proc.stderr or ""
    return parse_ffmpeg_probe(stderr_text)


def discover_videos(root_path: Path) -> list[dict[str, Any]]:
    videos: list[dict[str, Any]] = []
    for file_path in root_path.rglob("*"):
        if not file_path.is_file() or file_path.suffix.lower() not in VIDEO_EXTENSIONS:
            continue

        stat = file_path.stat()
        meta = safe_video_metadata(file_path)
        videos.append(
            {
                "id": hashlib.md5(str(file_path).encode("utf-8")).hexdigest()[:12],
                "name": file_path.name,
                "path": str(file_path),
                "folder": str(file_path.parent),
                "size_mb": round(stat.st_size / (1024 * 1024), 2),
                **meta,
            }
        )

    videos.sort(key=lambda x: x["name"].lower())
    return videos


def extract_keyframes(video_path: Path, max_frames: int = 6) -> list[str]:
    ffmpeg_exe = get_ffmpeg_exe()
    video_hash = hashlib.md5(str(video_path).encode("utf-8")).hexdigest()
    output_dir = FRAME_ROOT / video_hash
    output_dir.mkdir(parents=True, exist_ok=True)

    existing = sorted(output_dir.glob("*.jpg"))
    if existing:
        return [f"/static_cache/frames/{video_hash}/{p.name}" for p in existing]

    meta = safe_video_metadata(video_path)
    duration = float(meta.get("duration") or 0.0)

    count = max(1, min(int(max_frames), 12))
    if duration <= 0:
        timestamps = [i for i in range(1, count + 1)]
    else:
        segment = duration / (count + 1)
        timestamps = [(i + 1) * segment for i in range(count)]

    saved_urls: list[str] = []
    for idx, ts in enumerate(timestamps, start=1):
        filename = f"frame_{idx:02d}.jpg"
        save_path = output_dir / filename

        cmd = [
            ffmpeg_exe,
            "-hide_banner",
            "-loglevel",
            "error",
            "-ss",
            f"{ts:.3f}",
            "-i",
            str(video_path),
            "-frames:v",
            "1",
            "-q:v",
            "3",
            "-y",
            str(save_path),
        ]

        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0 or not save_path.exists():
            continue

        saved_urls.append(f"/static_cache/frames/{video_hash}/{filename}?t={math.floor(ts)}")

    return saved_urls


@app.route("/")
def index() -> str:
    return render_template("index.html")


@app.route("/api/videos", methods=["GET"])
def api_videos():
    root = request.args.get("root", "").strip()
    if not root:
        return jsonify({"ok": False, "error": "请提供本地目录路径"}), 400

    root_path = Path(root)
    if not root_path.exists() or not root_path.is_dir():
        return jsonify({"ok": False, "error": "目录不存在或不可访问"}), 400

    videos = discover_videos(root_path)
    return jsonify({"ok": True, "count": len(videos), "videos": videos})


@app.route("/api/keyframes", methods=["POST"])
def api_keyframes():
    payload = request.get_json(force=True, silent=True) or {}
    video_path_text = str(payload.get("video_path", "")).strip()
    max_frames = int(payload.get("max_frames", 6))

    if not video_path_text:
        return jsonify({"ok": False, "error": "缺少视频路径"}), 400

    video_path = Path(video_path_text)
    if not video_path.exists() or not video_path.is_file():
        return jsonify({"ok": False, "error": "视频文件不存在"}), 404

    frames = extract_keyframes(video_path, max_frames=max_frames)
    return jsonify({"ok": True, "frames": frames})


@app.route("/static_cache/frames/<video_hash>/<filename>")
def serve_cached_frame(video_hash: str, filename: str):
    frame_path = FRAME_ROOT / video_hash / filename
    if not frame_path.exists():
        return jsonify({"ok": False, "error": "图片不存在"}), 404
    return send_file(frame_path)


if __name__ == "__main__":
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    FRAME_ROOT.mkdir(parents=True, exist_ok=True)
    app.run(host="127.0.0.1", port=5050, debug=True)

