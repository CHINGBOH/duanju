"""命令行。三条线：city 查答伦，kb 查影视资料，render 把镜头表做成竖屏成片。"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from duanju.analyze import write_skeleton
from duanju.compile import compile_episode, self_check
from duanju.model import load_episode, place
from duanju.probe import tool

ROOT = Path(__file__).resolve().parents[1]


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="duanju",
        description="答伦城、影视知识库、镜头表出片。三条线分开：城不进知识库，出片不读城。",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    city = commands.add_parser("city", help="查答伦纪元 1 年的席位、房间、年景和商队", add_help=False)
    city.add_argument("city_args", nargs=argparse.REMAINDER)
    city.set_defaults(func=cmd_city)

    kb = commands.add_parser("kb", help="查 docs/ 和 books/ 的影视知识库，不含答伦城", add_help=False)
    kb.add_argument("kb_args", nargs=argparse.REMAINDER)
    kb.set_defaults(func=cmd_kb)

    check = commands.add_parser("check", help="核对时间轴公式，不读素材")
    check.set_defaults(func=cmd_check)

    analyze = commands.add_parser("analyze", help="探测黑场和静帧，写出镜头表")
    analyze.add_argument("inputs", nargs="+", type=Path)
    analyze.add_argument("-o", "--output", required=True, type=Path)
    analyze.add_argument("--name", default=None)
    analyze.set_defaults(func=cmd_analyze)

    render = commands.add_parser("render", help="按镜头表渲染竖屏成片")
    render.add_argument("episode", type=Path)
    render.add_argument("-o", "--output", required=True, type=Path)
    render.add_argument("--dry-run", action="store_true", help="只写滤镜图和时间轴，不编码")
    render.set_defaults(func=cmd_render)

    demo = commands.add_parser("demo", help="生成横屏假素材，探测后渲染一条竖屏样片")
    demo.add_argument("--dir", type=Path, default=ROOT / "demo")
    demo.set_defaults(func=cmd_demo)

    inspect = commands.add_parser("inspect", help="检测切点、景别、对白、音乐和节奏")
    inspect.add_argument("video", type=Path)
    inspect.add_argument("-o", "--output", type=Path)
    inspect.set_defaults(func=cmd_inspect)

    args = parser.parse_args(argv)
    try:
        args.func(args)
    except (FileNotFoundError, ValueError, RuntimeError) as exc:
        print(exc, file=sys.stderr)
        raise SystemExit(1) from exc


def cmd_city(args: argparse.Namespace) -> None:
    from duanju.city import main as city_main

    rest = list(args.city_args)
    if rest[:1] == ["--"]:
        rest = rest[1:]
    city_main(rest)


def cmd_kb(args: argparse.Namespace) -> None:
    import importlib.util

    rest = list(args.kb_args)
    if rest[:1] == ["--"]:
        rest = rest[1:]
    if not rest:
        rest = ["-h"]
    script = ROOT / "scripts" / "kb.py"
    spec = importlib.util.spec_from_file_location("duanju_kb", script)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"找不到 {script}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    sys.argv = ["kb", *rest]
    module.main()


def cmd_check(_args: argparse.Namespace) -> None:
    self_check()
    print("时间轴公式通过")


def cmd_analyze(args: argparse.Namespace) -> None:
    analyses = write_skeleton(args.inputs, args.output, args.name)
    print(f"写了 {len(analyses)} 个镜头 → {args.output}")
    for analysis in analyses:
        info = analysis.info
        print(
            f"  {info.path.name}  {info.width}x{info.height}  {info.duration:.2f}s"
            f"  用 {analysis.suggested_in:.2f}-{analysis.suggested_out:.2f}s"
            f"  x{analysis.suggested_speed:.2f}"
            f"  静帧 {len(analysis.freezes)}  黑场 {len(analysis.blacks)}"
        )


def cmd_inspect(args: argparse.Namespace) -> None:
    _use_sense_venv()
    from duanju.sense import inspect_file, report_text

    data = inspect_file(args.video)
    print(report_text(data), end="")
    output = args.output or args.video.with_suffix(".sense.json")
    output.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"报告 {output}")


def _use_sense_venv() -> None:
    venv = Path(__file__).resolve().parents[1] / ".venv" / "Scripts" / "python.exe"
    if not venv.is_file():
        raise RuntimeError("检测环境还没装好。在仓库根目录创建 .venv，并装上 sense 依赖。见 README。")
    if Path(sys.executable).resolve() == venv.resolve():
        return
    raise SystemExit(subprocess.call([str(venv), "-m", "duanju", *sys.argv[1:]]))


def cmd_render(args: argparse.Namespace) -> None:
    render(args.episode, args.output, args.dry_run)


def render(episode_path: Path, output: Path, dry_run: bool) -> None:
    episode = load_episode(episode_path)
    ass_path = output.with_suffix(".ass")
    compiled = compile_episode(episode, ass_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    ass_path.write_text(compiled.ass, encoding="utf-8-sig")
    output.with_suffix(".filter").write_text(compiled.graph, encoding="utf-8")
    output.with_suffix(".timeline.txt").write_text(compiled.trace, encoding="utf-8")
    print(compiled.trace, end="")
    if dry_run:
        print(f"滤镜图 {output.with_suffix('.filter')}")
        return
    bufsize = _bufsize(episode.video_bitrate)
    command = [
        tool("ffmpeg"),
        "-y",
        "-hide_banner",
        *compiled.inputs,
        "-filter_complex_script",
        str(output.with_suffix(".filter")),
        "-map",
        "[vout]",
        "-map",
        "[aout]",
        "-t",
        f"{compiled.duration:.6f}",
        "-r",
        str(episode.fps),
        "-c:v",
        "libx264",
        "-preset",
        episode.preset,
        "-crf",
        str(episode.crf),
        "-maxrate",
        episode.video_bitrate,
        "-bufsize",
        bufsize,
        "-pix_fmt",
        "yuv420p",
        "-colorspace",
        "bt709",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-c:a",
        "aac",
        "-ar",
        str(episode.sample_rate),
        "-b:a",
        episode.audio_bitrate,
        "-movflags",
        "+faststart",
        str(output),
    ]
    graph = output.with_suffix(".filter").read_text(encoding="utf-8")
    script_at = command.index("-filter_complex_script")
    command[script_at : script_at + 2] = ["-filter_complex", graph]
    output.with_suffix(".command.txt").write_text(subprocess.list2cmdline(command), encoding="utf-8")
    proc = subprocess.run(command, capture_output=True, stdin=subprocess.DEVNULL)
    output.with_suffix(".ffmpeg.log").write_bytes(proc.stderr)
    if proc.returncode != 0:
        tail = proc.stderr.decode("utf-8", errors="replace")[-5000:]
        raise RuntimeError(f"ffmpeg 失败，日志在 {output.with_suffix('.ffmpeg.log')}\n{tail}")
    print(f"成片 {output}")


def cmd_demo(args: argparse.Namespace) -> None:
    self_check()
    root = args.dir.resolve()
    media = root / "media"
    media.mkdir(parents=True, exist_ok=True)
    boxes = (40, 1480, 750)
    for index, box in enumerate(boxes, start=1):
        _make_clip(media / f"s{index:02d}.mp4", box)
    _make_bgm(media / "bgm.wav")
    texts = ["你以为我还会求你？", "离开我，你什么都不是。", "那你看着。"]
    for index, text in enumerate(texts, start=1):
        _speak(text, media / f"vo{index}.wav")

    episode_path = root / "episode.json"
    write_skeleton([media], episode_path, "demo")
    document = json.loads(episode_path.read_text(encoding="utf-8"))
    anchors = ((0.0, 0.35, 1.0), (1.0, 0.35, 1.0), (0.5, 0.28, 1.12))
    for shot, text, anchor in zip(document["shots"], texts, anchors):
        shot["line"] = text
        shot["anchor_x"], shot["anchor_y"], shot["zoom"] = anchor
    document["shots"][1]["transition"] = "fade"
    document["shots"][1]["transition_duration"] = 0.12
    document["shots"][0]["eq"] = {"brightness": 0.0, "contrast": 1.06, "saturation": 0.9}
    episode_path.write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    draft = load_episode(episode_path)
    placements = place(draft.shots, draft.fps)
    document = json.loads(episode_path.read_text(encoding="utf-8"))
    document["audio"] = []
    for index, placement in enumerate(placements):
        document["audio"].append(
            {
                "path": f"media/vo{index + 1}.wav",
                "start": round(placement.start + 0.08, 3),
                "volume": 1.0,
                "role": "dialogue",
                "duration": round(max(0.5, placement.duration - 0.2), 3),
            }
        )
    document["bgm"] = {
        "path": "media/bgm.wav",
        "volume": 0.2,
        "duck": True,
        "threshold": 0.02,
        "ratio": 12,
        "attack": 15,
        "release": 280,
    }
    episode_path.write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    render(episode_path, root / "demo.mp4", dry_run=False)


def _make_clip(path: Path, box_x: int) -> None:
    if path.exists() and path.stat().st_size > 0:
        return
    _ffmpeg(
        [
            "-f",
            "lavfi",
            "-i",
            "testsrc2=size=1920x1080:rate=30:duration=2.6",
            "-vf",
            f"drawbox=x={box_x}:y=280:w=420:h=520:color=white:t=fill,tpad=start_duration=0.8:start_mode=add:color=black",
            "-an",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-r",
            "30",
            str(path),
        ]
    )


def _make_bgm(path: Path) -> None:
    if path.exists() and path.stat().st_size > 0:
        return
    _ffmpeg(
        [
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=196:duration=20",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=247:duration=20",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=294:duration=20",
            "-filter_complex",
            "amix=inputs=3:duration=first:dropout_transition=0:normalize=0,volume=0.4",
            "-c:a",
            "pcm_s16le",
            str(path),
        ]
    )


def _speak(text: str, wav: Path) -> None:
    if wav.exists() and wav.stat().st_size > 1000:
        return
    script = wav.with_suffix(".ps1")
    safe = text.replace("'", "''")
    script.write_text(
        "\n".join(
            [
                "Add-Type -AssemblyName System.Speech",
                "$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer",
                "$pick = $synth.GetInstalledVoices() | Where-Object { $_.VoiceInfo.Culture.Name -like 'zh*' } | Select-Object -First 1",
                "if ($pick) { $synth.SelectVoice($pick.VoiceInfo.Name) }",
                f"$synth.SetOutputToWaveFile('{wav}')",
                f"$synth.Speak('{safe}')",
                "$synth.Dispose()",
            ]
        ),
        encoding="utf-8-sig",
    )
    proc = subprocess.run(
        ["powershell", "-NoProfile", "-File", str(script)],
        capture_output=True,
        stdin=subprocess.DEVNULL,
    )
    if proc.returncode != 0 or not wav.exists() or wav.stat().st_size < 1000:
        _ffmpeg(
            [
                "-f",
                "lavfi",
                "-i",
                "sine=frequency=523:duration=0.9",
                "-c:a",
                "pcm_s16le",
                str(wav),
            ]
        )


def _ffmpeg(args: list[str]) -> None:
    proc = subprocess.run(
        [tool("ffmpeg"), "-y", "-hide_banner", *args],
        capture_output=True,
        stdin=subprocess.DEVNULL,
    )
    if proc.returncode != 0:
        tail = proc.stderr.decode("utf-8", errors="replace")[-3000:]
        raise RuntimeError(tail)


def _bufsize(rate: str) -> str:
    import re

    match = re.fullmatch(r"(\d+(?:\.\d+)?)([kKmM])", rate)
    if not match:
        return "24M"
    number = float(match.group(1)) * 2
    text = str(int(number)) if number.is_integer() else str(number)
    return f"{text}{match.group(2)}"
