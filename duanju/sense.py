"""对一条成片做常规检测：切点、景别、对白、音乐和三种节奏。"""

from __future__ import annotations

import json
import os
import re
import tempfile
from pathlib import Path

from duanju.probe import _run, probe

MODELS = Path(__file__).resolve().parents[1] / "models"
HARD_CUT = 0.30
SOFT_CUT = 0.12
BEAT_WINDOW = 0.12


def inspect_file(path: Path) -> dict:
    path = path.resolve()
    info = probe(path)
    if not info.has_video:
        raise RuntimeError(f"没有视频轨：{path}")
    MODELS.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("HF_HUB_CACHE", str(MODELS / "hf"))
    cuts = _scene_cuts(path, info.duration)
    framing = _framing(path, info.duration, info.fps or 24.0)
    speech = _speech(path) if info.has_audio else {"segments": [], "words": [], "device": "none"}
    music = _music(path) if info.has_audio else {"tempo_bpm": None, "beats": [], "onsets": [], "device": "none"}
    rhythm = _rhythm(info.duration, cuts, framing["segments"], speech, music)
    return {
        "file": str(path),
        "width": info.width,
        "height": info.height,
        "fps": info.fps,
        "duration": round(info.duration, 3),
        "cuts": cuts,
        "framing": framing,
        "speech": speech,
        "music": music,
        "rhythm": rhythm,
    }


def report_text(data: dict) -> str:
    lines = [
        f"{Path(data['file']).name}  {data['width']}x{data['height']}  {data['fps']:.3f}fps  {data['duration']:.2f}s",
        "",
        f"转场  硬切 {len(data['cuts']['hard'])}  缓转 {len(data['cuts']['soft'])}",
    ]
    for cut in data["cuts"]["hard"]:
        lines.append(f"  硬切 {cut['time']:.2f}s  分数 {cut['score']:.2f}")
    for cut in data["cuts"]["soft"]:
        lines.append(f"  缓转 {cut['time']:.2f}s  分数 {cut['score']:.2f}")
    if not data["cuts"]["hard"] and not data["cuts"]["soft"]:
        lines.append("  整段没有检测到切点")
    lines += ["", f"景别  模型 {data['framing']['device']}  抽样 {data['framing']['samples']} 帧"]
    for segment in data["framing"]["segments"]:
        lines.append(f"  {segment['start']:.2f}-{segment['end']:.2f}s  {segment['label']}  人高占比 {segment['height_ratio']:.2f}")
    speech = data["speech"]
    lines += ["", f"对白  {speech.get('device', 'none')}  {len(speech['segments'])} 句"]
    for segment in speech["segments"]:
        lines.append(f"  {segment['start']:.2f}-{segment['end']:.2f}s  {segment['text']}")
    music = data["music"]
    tempo = music.get("tempo_bpm")
    tempo_text = "没有稳定节拍" if tempo is None else f"{tempo:.1f} BPM"
    lines += ["", f"音乐  {tempo_text}  鼓点 {len(music['beats'])}  音符起点 {len(music['onsets'])}"]
    rhythm = data["rhythm"]
    lines += [
        "",
        f"画面节奏  切点间隔中位数 {_seconds(rhythm['cut_interval_median'])}  每秒切点 {rhythm['cuts_per_second']:.2f}  景别变化 {rhythm['framing_changes']} 次",
        f"音乐节奏  切在拍点上的比例 {_pct(rhythm['cuts_on_beat'])}",
        f"语言节奏  每秒汉字 {_number(rhythm['chars_per_second'])}  停顿 {len(rhythm['pauses'])} 处",
        f"切在语句边界上的比例 { _pct(rhythm['cuts_on_speech']) }",
    ]
    for pause in rhythm["pauses"]:
        lines.append(f"  停顿 {pause['start']:.2f}-{pause['end']:.2f}s  {pause['gap']:.2f}s")
    return "\n".join(lines) + "\n"


def _scene_cuts(path: Path, duration: float) -> dict:
    proc = _run(
        "ffmpeg",
        ["-i", str(path), "-vf", "select='gte(scene\\,0)',metadata=print", "-an", "-f", "null", "-"],
    )
    scores = _parse_scene_scores(proc.stderr)
    hard = []
    soft = []
    for time, score in scores:
        if time < 0.08 or time > duration - 0.08:
            continue
        item = {"time": round(time, 3), "score": round(score, 3)}
        if score >= HARD_CUT:
            hard.append(item)
        elif score >= SOFT_CUT:
            soft.append(item)
    return {"hard": _dedupe_cuts(hard), "soft": _dedupe_cuts(soft)}


def _parse_scene_scores(log: str) -> list[tuple[float, float]]:
    current_time: float | None = None
    found: list[tuple[float, float]] = []
    for line in log.splitlines():
        time_match = re.search(r"pts_time:([0-9.]+)", line)
        if time_match:
            current_time = float(time_match.group(1))
        score_match = re.search(r"lavfi\.scene_score=([0-9.]+)", line)
        if score_match and current_time is not None:
            found.append((current_time, float(score_match.group(1))))
            current_time = None
    return found


def _dedupe_cuts(items: list[dict]) -> list[dict]:
    kept: list[dict] = []
    for item in items:
        if kept and item["time"] - kept[-1]["time"] < 0.2:
            if item["score"] > kept[-1]["score"]:
                kept[-1] = item
            continue
        kept.append(item)
    return kept


def _framing(path: Path, duration: float, fps: float) -> dict:
    import cv2
    from ultralytics import YOLO

    device = _torch_device()
    weights = MODELS / "yolo11n.pt"
    model = YOLO(str(weights if weights.exists() else "yolo11n.pt"))
    capture = cv2.VideoCapture(str(path))
    if not capture.isOpened():
        raise RuntimeError(f"打不开视频：{path}")
    step = max(1, int(round(fps / 2)))
    samples = []
    index = 0
    try:
        while True:
            ok, frame = capture.read()
            if not ok:
                break
            if index % step == 0:
                time = index / fps
                samples.append(_classify_frame(model, frame, time, device))
            index += 1
    finally:
        capture.release()
    return {"device": device, "samples": len(samples), "segments": _collapse_framing(samples, duration)}


def _classify_frame(model, frame, time: float, device: str) -> dict:
    height, width = frame.shape[:2]
    result = model.predict(frame, classes=[0], verbose=False, device=device, imgsz=640)[0]
    best_height = 0.0
    best_width = 0.0
    best_area = 0.0
    center_x = None
    if result.boxes is not None and len(result.boxes):
        for box in result.boxes:
            x1, y1, x2, y2 = (float(value) for value in box.xyxy[0])
            box_h = max(0.0, y2 - y1) / height
            box_w = max(0.0, x2 - x1) / width
            area = box_h * box_w
            if area > best_area:
                best_area = area
                best_height = box_h
                best_width = box_w
                center_x = ((x1 + x2) / 2) / width
    # 竖屏里全身人会顶满高度，景别同时看人和画面的宽度。
    if best_height <= 0:
        label = "无人"
    elif best_area >= 0.55 or (best_height >= 0.75 and best_width >= 0.55):
        label = "特写"
    elif best_area >= 0.30 or best_width >= 0.45:
        label = "中景"
    elif best_height >= 0.40:
        label = "全景"
    else:
        label = "远景"
    return {
        "time": round(time, 3),
        "label": label,
        "height_ratio": round(best_height, 3),
        "area_ratio": round(best_area, 3),
        "center_x": None if center_x is None else round(center_x, 3),
    }


def _collapse_framing(samples: list[dict], duration: float) -> list[dict]:
    if not samples:
        return []
    segments = []
    current = dict(samples[0])
    current["start"] = samples[0]["time"]
    for sample in samples[1:]:
        if sample["label"] == current["label"]:
            current["height_ratio"] = max(current["height_ratio"], sample["height_ratio"])
            continue
        current["end"] = sample["time"]
        segments.append(_segment_view(current))
        current = dict(sample)
        current["start"] = sample["time"]
    current["end"] = round(duration, 3)
    segments.append(_segment_view(current))
    return segments


def _segment_view(sample: dict) -> dict:
    return {
        "start": round(sample["start"], 3),
        "end": round(sample["end"], 3),
        "label": sample["label"],
        "height_ratio": sample["height_ratio"],
    }


def _speech(path: Path) -> dict:
    device, compute = _whisper_runtime()
    try:
        return _transcribe(path, device, compute)
    except Exception:
        if device == "cpu":
            raise
        return _transcribe(path, "cpu", "int8")


def _transcribe(path: Path, device: str, compute: str) -> dict:
    from faster_whisper import WhisperModel

    model = WhisperModel("small", device=device, compute_type=compute, download_root=str(MODELS / "whisper"))
    segments, _info = model.transcribe(
        str(path),
        vad_filter=True,
        word_timestamps=True,
        condition_on_previous_text=False,
        no_speech_threshold=0.6,
    )
    spoken = []
    words = []
    for segment in segments:
        text = segment.text.strip()
        if not text or segment.no_speech_prob > 0.7:
            continue
        spoken.append(
            {
                "start": round(segment.start, 3),
                "end": round(segment.end, 3),
                "text": text,
            }
        )
        for word in segment.words or []:
            token = word.word.strip()
            if token:
                words.append({"start": round(word.start, 3), "end": round(word.end, 3), "text": token})
    return {"device": f"{device}/{compute}", "segments": spoken, "words": words}


def _music(path: Path) -> dict:
    import librosa
    import numpy as np

    with tempfile.TemporaryDirectory() as folder:
        wav = Path(folder) / "audio.wav"
        proc = _run("ffmpeg", ["-y", "-i", str(path), "-vn", "-ac", "1", "-ar", "22050", str(wav)])
        if proc.returncode != 0 or not wav.exists():
            raise RuntimeError(proc.stderr[-1500:])
        samples, rate = librosa.load(str(wav), sr=22050, mono=True)
    if samples.size == 0:
        return {"tempo_bpm": None, "beats": [], "onsets": []}
    tempo, beat_frames = librosa.beat.beat_track(y=samples, sr=rate)
    tempo_value = float(np.atleast_1d(tempo)[0])
    beats = [round(float(item), 3) for item in librosa.frames_to_time(beat_frames, sr=rate)]
    onsets = [round(float(item), 3) for item in librosa.onset.onset_detect(y=samples, sr=rate, units="time")]
    harmonic = librosa.effects.harmonic(samples)
    harm_rms = float(np.sqrt(np.mean(np.square(harmonic))))
    full_rms = float(np.sqrt(np.mean(np.square(samples)))) + 1e-9
    if tempo_value < 40 or tempo_value > 200 or harm_rms / full_rms < 0.15:
        tempo_value = None
    return {"tempo_bpm": None if tempo_value is None else round(tempo_value, 1), "beats": beats, "onsets": onsets}


def _rhythm(duration: float, cuts: dict, framing: list[dict], speech: dict, music: dict) -> dict:
    cut_times = [item["time"] for item in cuts["hard"]]
    intervals = [right - left for left, right in zip(cut_times, cut_times[1:])]
    if cut_times:
        edges = [0.0, *cut_times, duration]
        intervals = [right - left for left, right in zip(edges, edges[1:])]
    chars = sum(len(re.findall(r"[\u4e00-\u9fff]", item["text"])) for item in speech["segments"])
    voiced = sum(max(0.0, item["end"] - item["start"]) for item in speech["segments"])
    pauses = []
    words = speech["words"]
    for previous, current in zip(words, words[1:]):
        gap = current["start"] - previous["end"]
        if gap >= 0.28:
            pauses.append(
                {
                    "start": previous["end"],
                    "end": current["start"],
                    "gap": round(gap, 3),
                }
            )
    speech_edges = []
    for item in speech["segments"]:
        speech_edges.extend((item["start"], item["end"]))
    return {
        "cut_interval_median": None if not intervals else round(sorted(intervals)[len(intervals) // 2], 3),
        "cuts_per_second": round(len(cut_times) / duration, 3) if duration else 0.0,
        "cuts_on_beat": _hit_ratio(cut_times, music["beats"]),
        "cuts_on_speech": _hit_ratio(cut_times, speech_edges),
        "chars_per_second": None if voiced <= 0 else round(chars / voiced, 2),
        "pauses": pauses,
        "framing_changes": max(0, len(framing) - 1),
    }


def _hit_ratio(events: list[float], targets: list[float]) -> float | None:
    if not events or not targets:
        return None
    hits = 0
    for event in events:
        if min(abs(event - target) for target in targets) <= BEAT_WINDOW:
            hits += 1
    return round(hits / len(events), 3)


def _torch_device() -> str:
    import torch

    if not torch.cuda.is_available():
        return "cpu"
    try:
        torch.zeros(1, device="cuda")
        return "cuda"
    except Exception:
        return "cpu"


def _whisper_runtime() -> tuple[str, str]:
    try:
        import ctranslate2

        if ctranslate2.get_cuda_device_count() > 0:
            # 1050 Ti 这一代没有可用的 FP16，int8_float16 和 float16 都会被拒绝。
            return "cuda", "int8"
    except Exception:
        pass
    return "cpu", "int8"


def _seconds(value) -> str:
    return "无" if value is None else f"{value:.2f}s"


def _number(value) -> str:
    return "无" if value is None else str(value)


def _pct(value) -> str:
    return "无" if value is None else f"{value * 100:.0f}%"
