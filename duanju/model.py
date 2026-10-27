"""镜头表。时间轴上的每一个数都从这里算，渲染器不再另做一套。"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from duanju.probe import MediaInfo, probe


@dataclass(frozen=True)
class Eq:
    brightness: float = 0.0
    contrast: float = 1.0
    saturation: float = 1.0

    def is_identity(self) -> bool:
        return self.brightness == 0.0 and self.contrast == 1.0 and self.saturation == 1.0


@dataclass(frozen=True)
class Shot:
    path: Path
    src_in: float
    src_out: float
    speed: float = 1.0
    anchor_x: float = 0.5
    anchor_y: float = 0.35
    zoom: float = 1.0
    line: str = ""
    transition: str = "fade"
    transition_duration: float = 0.0
    source_audio: float = 0.0
    eq: Eq = field(default_factory=Eq)
    source_fps: float = 30.0


@dataclass(frozen=True)
class AudioCue:
    path: Path
    start: float
    volume: float = 1.0
    role: str = "dialogue"
    duration: float | None = None


@dataclass(frozen=True)
class Bgm:
    path: Path
    volume: float = 0.16
    duck: bool = True
    threshold: float = 0.02
    ratio: float = 12.0
    attack: float = 15.0
    release: float = 280.0
    fade_in: float = 0.25
    fade_out: float = 0.6


@dataclass(frozen=True)
class SubtitleStyle:
    font: str = "Microsoft YaHei"
    size: int = 78
    outline: int = 5
    shadow: int = 0
    margin_v: int = 380
    bold: bool = True
    primary: str = "&H00FFFFFF"
    outline_color: str = "&H00000000"


@dataclass(frozen=True)
class Line:
    start: float
    end: float
    text: str


@dataclass(frozen=True)
class Episode:
    name: str
    source: Path
    width: int
    height: int
    fps: int
    sample_rate: int
    video_bitrate: str
    audio_bitrate: str
    crf: int
    preset: str
    loudnorm: bool
    shots: tuple[Shot, ...]
    audio: tuple[AudioCue, ...]
    bgm: Bgm | None
    subtitles: SubtitleStyle
    lines: tuple[Line, ...] | None


@dataclass(frozen=True)
class Placement:
    index: int
    start: float
    duration: float
    join_after: float
    transition: str


XFADE_NAMES = {
    "fade",
    "wipeleft",
    "wiperight",
    "wipeup",
    "wipedown",
    "slideleft",
    "slideright",
    "slideup",
    "slidedown",
    "smoothleft",
    "smoothright",
    "circlecrop",
    "rectcrop",
    "distance",
    "dissolve",
}


def place(shots: tuple[Shot, ...] | list[Shot], fps: int) -> list[Placement]:
    """把源素材的入出点铺到成片时间轴上。

    硬切时镜头首尾相接。只要有一处转场时长大于 0，整条时间轴改走 xfade：
    没写时长的接点用 1 帧代替，这样偏移量只有一套公式。
    """
    if not shots:
        raise ValueError("镜头表是空的")
    xfade = any(shot.transition_duration > 0 for shot in shots[:-1])
    frame = 1.0 / fps
    placements: list[Placement] = []
    cursor = 0.0
    last = len(shots) - 1
    for index, shot in enumerate(shots):
        duration = (shot.src_out - shot.src_in) / shot.speed
        if index == last or not xfade:
            join = 0.0
            name = "cut"
        else:
            join = shot.transition_duration if shot.transition_duration > 0 else frame
            name = shot.transition
        placements.append(Placement(index, cursor, duration, join, name))
        cursor += duration - join
    return placements


def total_duration(placements: list[Placement]) -> float:
    last = placements[-1]
    return last.start + last.duration


def load_episode(path: Path) -> Episode:
    path = path.resolve()
    raw = json.loads(path.read_text(encoding="utf-8"))
    _reject_unknown(
        raw,
        {
            "name",
            "width",
            "height",
            "fps",
            "sample_rate",
            "video_bitrate",
            "audio_bitrate",
            "crf",
            "preset",
            "loudnorm",
            "shots",
            "audio",
            "bgm",
            "subtitles",
            "lines",
        },
        "成片",
    )
    base = path.parent
    width = int(raw.get("width", 1080))
    height = int(raw.get("height", 1920))
    fps = int(raw.get("fps", 30))
    if width % 2 or height % 2:
        raise ValueError(f"宽高必须是偶数，当前是 {width}x{height}")
    if fps < 1:
        raise ValueError("fps 必须 >= 1")
    shots_raw = raw.get("shots")
    if not isinstance(shots_raw, list) or not shots_raw:
        raise ValueError("shots 至少要有一个镜头")
    cache: dict[Path, MediaInfo] = {}
    shots = tuple(_load_shot(item, base, fps, cache) for item in shots_raw)
    audio_raw = raw.get("audio", [])
    audio = tuple(_load_cue(item, base, cache) for item in audio_raw)
    bgm = _load_bgm(raw.get("bgm"), base, cache) if raw.get("bgm") else None
    lines = _load_lines(raw["lines"]) if "lines" in raw and raw["lines"] is not None else None
    return Episode(
        name=str(raw.get("name") or path.stem),
        source=path,
        width=width,
        height=height,
        fps=fps,
        sample_rate=int(raw.get("sample_rate", 48000)),
        video_bitrate=str(raw.get("video_bitrate", "12M")),
        audio_bitrate=str(raw.get("audio_bitrate", "192k")),
        crf=int(raw.get("crf", 18)),
        preset=str(raw.get("preset", "medium")),
        loudnorm=bool(raw.get("loudnorm", True)),
        shots=shots,
        audio=audio,
        bgm=bgm,
        subtitles=_load_style(raw.get("subtitles") or {}),
        lines=lines,
    )


def _load_shot(raw: object, base: Path, output_fps: int, cache: dict[Path, MediaInfo]) -> Shot:
    if not isinstance(raw, dict):
        raise ValueError("shot 必须是对象")
    _reject_unknown(
        raw,
        {
            "path",
            "src_in",
            "src_out",
            "in_frame",
            "out_frame",
            "speed",
            "anchor_x",
            "anchor_y",
            "zoom",
            "line",
            "transition",
            "transition_duration",
            "source_audio",
            "eq",
        },
        "镜头",
    )
    media_path = _resolve_media(base, raw.get("path"), "镜头")
    info = _cached(cache, media_path)
    if not info.has_video:
        raise ValueError(f"镜头没有视频轨：{media_path}")
    src_fps = info.fps or float(output_fps)
    src_in, src_out = _bounds(raw, info, src_fps)
    speed = float(raw.get("speed", 1.0))
    anchor_x = float(raw.get("anchor_x", 0.5))
    anchor_y = float(raw.get("anchor_y", 0.35))
    zoom = float(raw.get("zoom", 1.0))
    transition = str(raw.get("transition", "fade"))
    transition_duration = float(raw.get("transition_duration", 0.0))
    source_audio = float(raw.get("source_audio", 0.0))
    if speed < 0.25 or speed > 4:
        raise ValueError(f"speed 超出 0.25–4：{media_path}")
    if not 0 <= anchor_x <= 1 or not 0 <= anchor_y <= 1:
        raise ValueError(f"anchor 必须在 0 到 1 之间：{media_path}")
    if not 1 <= zoom <= 3:
        raise ValueError(f"zoom 必须在 1 到 3 之间：{media_path}")
    if transition not in XFADE_NAMES:
        raise ValueError(f"不认识的转场 {transition}")
    if transition_duration < 0:
        raise ValueError("transition_duration 不能为负")
    if source_audio < 0:
        raise ValueError("source_audio 不能为负")
    if source_audio > 0 and not info.has_audio:
        raise ValueError(f"这个镜头没有音轨，不能开 source_audio：{media_path}")
    if src_out - src_in < 1 / src_fps:
        raise ValueError(f"镜头短于 1 帧：{media_path}")
    return Shot(
        path=media_path,
        src_in=src_in,
        src_out=src_out,
        speed=speed,
        anchor_x=anchor_x,
        anchor_y=anchor_y,
        zoom=zoom,
        line=str(raw.get("line") or ""),
        transition=transition,
        transition_duration=transition_duration,
        source_audio=source_audio,
        eq=_load_eq(raw.get("eq") or {}),
        source_fps=src_fps,
    )


def _bounds(raw: dict, info: MediaInfo, src_fps: float) -> tuple[float, float]:
    if "in_frame" in raw:
        src_in = float(raw["in_frame"]) / src_fps
    else:
        src_in = float(raw.get("src_in", 0.0))
    if "out_frame" in raw:
        src_out = float(raw["out_frame"]) / src_fps
    elif "src_out" in raw and raw["src_out"] is not None:
        src_out = float(raw["src_out"])
    else:
        src_out = info.duration
    if src_in < 0:
        raise ValueError(f"入点为负：{info.path}")
    if src_out - info.duration > 0.05:
        raise ValueError(f"出点 {src_out:.3f} 超过片长 {info.duration:.3f}：{info.path}")
    src_out = min(src_out, info.duration)
    if src_out <= src_in:
        raise ValueError(f"出点必须大于入点：{info.path}")
    return src_in, src_out


def _load_cue(raw: object, base: Path, cache: dict[Path, MediaInfo]) -> AudioCue:
    if not isinstance(raw, dict):
        raise ValueError("audio 项必须是对象")
    _reject_unknown(raw, {"path", "start", "volume", "role", "duration"}, "音频")
    media_path = _resolve_media(base, raw.get("path"), "音频")
    info = _cached(cache, media_path)
    if not info.has_audio:
        raise ValueError(f"没有音轨：{media_path}")
    role = str(raw.get("role", "dialogue"))
    if role not in {"dialogue", "sfx"}:
        raise ValueError("role 只能是 dialogue 或 sfx")
    start = float(raw.get("start", 0.0))
    if start < 0:
        raise ValueError("音频 start 不能为负")
    duration = None if raw.get("duration") is None else float(raw["duration"])
    if duration is not None and duration <= 0:
        raise ValueError("音频 duration 必须大于 0")
    return AudioCue(media_path, start, float(raw.get("volume", 1.0)), role, duration)


def _load_bgm(raw: object, base: Path, cache: dict[Path, MediaInfo]) -> Bgm:
    if not isinstance(raw, dict):
        raise ValueError("bgm 必须是对象")
    _reject_unknown(
        raw,
        {"path", "volume", "duck", "threshold", "ratio", "attack", "release", "fade_in", "fade_out"},
        "bgm",
    )
    media_path = _resolve_media(base, raw.get("path"), "bgm")
    info = _cached(cache, media_path)
    if not info.has_audio:
        raise ValueError(f"bgm 没有音轨：{media_path}")
    return Bgm(
        path=media_path,
        volume=float(raw.get("volume", 0.16)),
        duck=bool(raw.get("duck", True)),
        threshold=float(raw.get("threshold", 0.02)),
        ratio=float(raw.get("ratio", 12.0)),
        attack=float(raw.get("attack", 15.0)),
        release=float(raw.get("release", 280.0)),
        fade_in=float(raw.get("fade_in", 0.25)),
        fade_out=float(raw.get("fade_out", 0.6)),
    )


def _load_style(raw: object) -> SubtitleStyle:
    if not isinstance(raw, dict):
        raise ValueError("subtitles 必须是对象")
    _reject_unknown(
        raw,
        {"font", "size", "outline", "shadow", "margin_v", "bold", "primary", "outline_color"},
        "字幕",
    )
    base = SubtitleStyle()
    return SubtitleStyle(
        font=str(raw.get("font", base.font)),
        size=int(raw.get("size", base.size)),
        outline=int(raw.get("outline", base.outline)),
        shadow=int(raw.get("shadow", base.shadow)),
        margin_v=int(raw.get("margin_v", base.margin_v)),
        bold=bool(raw.get("bold", base.bold)),
        primary=str(raw.get("primary", base.primary)),
        outline_color=str(raw.get("outline_color", base.outline_color)),
    )


def _load_eq(raw: object) -> Eq:
    if not isinstance(raw, dict):
        raise ValueError("eq 必须是对象")
    _reject_unknown(raw, {"brightness", "contrast", "saturation"}, "eq")
    eq = Eq(
        brightness=float(raw.get("brightness", 0.0)),
        contrast=float(raw.get("contrast", 1.0)),
        saturation=float(raw.get("saturation", 1.0)),
    )
    if not -1 <= eq.brightness <= 1:
        raise ValueError("brightness 必须在 -1 到 1 之间")
    if not 0 <= eq.contrast <= 3 or not 0 <= eq.saturation <= 3:
        raise ValueError("contrast 和 saturation 必须在 0 到 3 之间")
    return eq


def _load_lines(raw: object) -> tuple[Line, ...]:
    if not isinstance(raw, list):
        raise ValueError("lines 必须是数组")
    lines: list[Line] = []
    for item in raw:
        if not isinstance(item, dict):
            raise ValueError("lines 项必须是对象")
        _reject_unknown(item, {"start", "end", "text"}, "字幕行")
        start = float(item["start"])
        end = float(item["end"])
        text = str(item.get("text") or "").strip()
        if end <= start:
            raise ValueError(f"字幕结束必须晚于开始：{text}")
        if text:
            lines.append(Line(start, end, text))
    return tuple(lines)


def _resolve_media(base: Path, value: object, what: str) -> Path:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{what} 缺少 path")
    path = Path(value)
    if not path.is_absolute():
        path = base / path
    path = path.resolve()
    if not path.is_file():
        raise FileNotFoundError(path)
    return path


def _cached(cache: dict[Path, MediaInfo], path: Path) -> MediaInfo:
    info = cache.get(path)
    if info is None:
        info = probe(path)
        cache[path] = info
    return info


def _reject_unknown(raw: dict, allowed: set[str], what: str) -> None:
    unknown = [key for key in raw if not key.startswith("_") and key not in allowed]
    if unknown:
        raise ValueError(f"{what} 有不认识的字段：{', '.join(unknown)}")
