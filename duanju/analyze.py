"""从素材目录生成镜头表。入点、出点和倍速是探测结果，台词留空。"""

from __future__ import annotations

import json
from pathlib import Path

from duanju.probe import Analysis, analyze_media, collect_videos


def write_skeleton(inputs: list[Path], output: Path, name: str | None = None) -> list[Analysis]:
    videos = collect_videos(inputs)
    if not videos:
        raise FileNotFoundError("没有找到 mp4/mov/mkv/webm")
    analyses = [analyze_media(path) for path in videos]
    output.parent.mkdir(parents=True, exist_ok=True)
    base = output.parent.resolve()
    shots = []
    for analysis in analyses:
        info = analysis.info
        try:
            rel = info.path.resolve().relative_to(base).as_posix()
        except ValueError:
            rel = info.path.resolve().as_posix()
        shots.append(
            {
                "path": rel,
                "src_in": round(analysis.suggested_in, 3),
                "src_out": round(analysis.suggested_out, 3),
                "speed": analysis.suggested_speed,
                "anchor_x": 0.5,
                "anchor_y": 0.35,
                "zoom": 1.0,
                "line": "",
                "_size": f"{info.width}x{info.height}",
                "_duration": round(info.duration, 3),
                "_fps": None if info.fps is None else round(info.fps, 3),
                "_freeze": [[round(span.start, 3), round(span.end, 3)] for span in analysis.freezes],
                "_black": [[round(span.start, 3), round(span.end, 3)] for span in analysis.blacks],
            }
        )
    document = {
        "name": name or output.stem,
        "width": 1080,
        "height": 1920,
        "fps": 30,
        "video_bitrate": "12M",
        "shots": shots,
        "audio": [],
        "_note": "src_in/src_out 已去掉片头片尾的黑场和静帧。speed 把镜头压到大约 2.2 秒。填 line，再按成片时间把配音写进 audio。",
    }
    output.write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return analyses
