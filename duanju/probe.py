"""ffprobe / ffmpeg 探测。只读容器、静帧和黑场，不改画面。"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

VIDEO_SUFFIXES = {".mp4", ".mov", ".mkv", ".webm", ".m4v"}


@dataclass(frozen=True)
class MediaInfo:
    path: Path
    duration: float
    fps: float | None
    width: int | None
    height: int | None
    has_video: bool
    has_audio: bool


def tool(name: str) -> str:
    env = os.environ.get(name.upper())
    if env and Path(env).is_file():
        return env
    found = shutil.which(name)
    if found:
        return found
    fallback = Path(r"D:\Tools\ffmpeg\bin") / f"{name}.exe"
    if fallback.is_file():
        return str(fallback)
    raise FileNotFoundError(f"找不到 {name}。把 ffmpeg/bin 加进 PATH，或设置环境变量 {name.upper()}。")


def _run(bin_name: str, args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [tool(bin_name), "-hide_banner", *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        stdin=subprocess.DEVNULL,
    )


def parse_rate(text: str | None) -> float | None:
    if not text or text == "0/0" or "/" not in text:
        return None
    num, den = text.split("/", 1)
    den_f = float(den)
    if den_f == 0:
        return None
    return float(num) / den_f


def probe(path: Path) -> MediaInfo:
    proc = _run(
        "ffprobe",
        [
            "-v",
            "error",
            "-print_format",
            "json",
            "-show_format",
            "-show_streams",
            str(path),
        ],
    )
    if proc.returncode != 0:
        raise RuntimeError(f"ffprobe 失败：{path}\n{proc.stderr}")
    data = json.loads(proc.stdout)
    duration = float(data.get("format", {}).get("duration", 0))
    has_video = False
    has_audio = False
    width = height = None
    fps = None
    for stream in data.get("streams", []):
        kind = stream.get("codec_type")
        if kind == "video" and not has_video:
            has_video = True
            width = stream.get("width")
            height = stream.get("height")
            fps = parse_rate(stream.get("avg_frame_rate")) or parse_rate(stream.get("r_frame_rate"))
        elif kind == "audio":
            has_audio = True
    return MediaInfo(path, duration, fps, width, height, has_video, has_audio)


@dataclass(frozen=True)
class Span:
    start: float
    end: float


@dataclass(frozen=True)
class Analysis:
    info: MediaInfo
    freezes: tuple[Span, ...]
    blacks: tuple[Span, ...]
    suggested_in: float
    suggested_out: float
    suggested_speed: float


def _spans(text: str, start_key: str, end_key: str) -> list[Span]:
    starts = [float(v) for v in re.findall(rf"{start_key}:\s*([0-9.]+)", text)]
    ends = [float(v) for v in re.findall(rf"{end_key}:\s*([0-9.]+)", text)]
    durations = [float(v) for v in re.findall(rf"{start_key.split('_')[0]}_duration:\s*([0-9.]+)", text)]
    spans: list[Span] = []
    for index, start in enumerate(starts):
        if index < len(ends):
            end = ends[index]
        elif index < len(durations):
            end = start + durations[index]
        else:
            continue
        if end > start:
            spans.append(Span(start, end))
    return spans


def analyze_media(path: Path, target_shot: float = 2.2, max_speed: float = 1.4) -> Analysis:
    info = probe(path)
    if not info.has_video:
        raise RuntimeError(f"没有视频轨：{path}")
    proc = _run(
        "ffmpeg",
        [
            "-i",
            str(path),
            "-vf",
            "freezedetect=n=-50dB:d=0.30,blackdetect=d=0.15:pic_th=0.98:pix_th=0.12",
            "-an",
            "-f",
            "null",
            "-",
        ],
    )
    log = proc.stderr
    freezes = _spans(log, "freeze_start", "freeze_end")
    blacks = _spans(log, "black_start", "black_end")
    src_in, src_out = _suggest_window(info.duration, info.fps or 30.0, freezes, blacks)
    span = src_out - src_in
    if span <= target_shot:
        speed = 1.0
    else:
        speed = min(max_speed, span / target_shot)
    return Analysis(info, tuple(freezes), tuple(blacks), src_in, src_out, round(speed, 3))


def _suggest_window(
    duration: float,
    fps: float,
    freezes: list[Span],
    blacks: list[Span],
) -> tuple[float, float]:
    head = 0.0
    tail = duration
    for span in [*freezes, *blacks]:
        if span.start <= head + 0.08:
            head = max(head, span.end)
        if span.end >= duration - 0.08:
            tail = min(tail, span.start)
    if tail - head < 0.45:
        return 0.0, duration
    pad = 0.5 / fps
    head = min(head + pad, tail - 0.45)
    tail = max(tail - pad, head + 0.45)
    return head, min(tail, duration)


def collect_videos(inputs: list[Path]) -> list[Path]:
    found: list[Path] = []
    for item in inputs:
        if item.is_dir():
            found.extend(path for path in item.iterdir() if path.suffix.lower() in VIDEO_SUFFIXES)
        elif item.is_file() and item.suffix.lower() in VIDEO_SUFFIXES:
            found.append(item)
        else:
            raise FileNotFoundError(item)
    return sorted(found, key=_natural_key)


def _natural_key(path: Path) -> list[int | str]:
    parts = re.split(r"(\d+)", path.name)
    return [int(part) if part.isdigit() else part.lower() for part in parts]
