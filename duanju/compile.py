"""把镜头表编译成一条 ffmpeg filter_complex。

画面、对白、音效、背景音乐和字幕在这一步才合成同一条时间轴。
滤镜图写到成片旁边，方便直接改数字再跑。
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from duanju.model import AudioCue, Episode, Line, Placement, Shot, place, total_duration


@dataclass(frozen=True)
class Compiled:
    graph: str
    inputs: tuple[str, ...]
    duration: float
    placements: tuple[Placement, ...]
    ass: str
    trace: str


def compile_episode(episode: Episode, ass_path: Path) -> Compiled:
    placements = place(episode.shots, episode.fps)
    duration = total_duration(placements)
    if duration <= 0:
        raise ValueError("成片时长是 0")
    lines = _subtitle_lines(episode, placements)
    ass = _ass(episode, lines)
    graph = _graph(episode, placements, duration, ass_path)
    trace = _trace(episode, placements, duration, lines)
    inputs = _inputs(episode)
    return Compiled(graph, inputs, duration, tuple(placements), ass, trace)


def _inputs(episode: Episode) -> tuple[str, ...]:
    args: list[str] = []
    for shot in episode.shots:
        args += ["-i", str(shot.path)]
    for cue in episode.audio:
        args += ["-i", str(cue.path)]
    if episode.bgm is not None:
        args += ["-stream_loop", "-1", "-i", str(episode.bgm.path)]
    return tuple(args)


def _graph(episode: Episode, placements: list[Placement], duration: float, ass_path: Path) -> str:
    chains: list[str] = []
    labels = []
    for placement in placements:
        shot = episode.shots[placement.index]
        label = f"v{placement.index}"
        chains.append(f"[{placement.index}:v]{_video_chain(episode, shot)}[{label}]")
        labels.append(label)
    joined, video_label = _join_video(labels, placements)
    chains.extend(joined)
    ass_arg = _filter_path(ass_path)
    fonts = _filter_path(_font_dir())
    chains.append(f"[{video_label}]ass='{ass_arg}':fontsdir='{fonts}'[vout]")
    chains.extend(_audio_chains(episode, placements, duration))
    return ";\n".join(chains) + "\n"


def _video_chain(episode: Episode, shot: Shot) -> str:
    width = _even(round(episode.width * shot.zoom))
    height = _even(round(episode.height * shot.zoom))
    filters = [
        f"trim=start={shot.src_in:.6f}:end={shot.src_out:.6f}",
        f"setpts=(PTS-STARTPTS)/{shot.speed:.8f}",
        f"fps={episode.fps}",
        f"scale={width}:{height}:force_original_aspect_ratio=increase:force_divisible_by=2",
        f"crop={episode.width}:{episode.height}:(iw-{episode.width})*{shot.anchor_x:.6f}:(ih-{episode.height})*{shot.anchor_y:.6f}",
        "setsar=1",
        "format=yuv420p",
    ]
    if not shot.eq.is_identity():
        eq = shot.eq
        filters.append(f"eq=brightness={eq.brightness:.4f}:contrast={eq.contrast:.4f}:saturation={eq.saturation:.4f}")
    return ",".join(filters)


def _join_video(labels: list[str], placements: list[Placement]) -> tuple[list[str], str]:
    xfade = any(item.join_after > 0 for item in placements)
    if not xfade:
        inside = "".join(f"[{label}]" for label in labels)
        return [f"{inside}concat=n={len(labels)}:v=1:a=0[vcat]"], "vcat"
    chains: list[str] = []
    current = labels[0]
    for index in range(1, len(labels)):
        previous = placements[index - 1]
        offset = previous.start + previous.duration - previous.join_after
        out = f"vx{index}"
        chains.append(
            f"[{current}][{labels[index]}]xfade=transition={previous.transition}:duration={previous.join_after:.6f}:offset={offset:.6f}[{out}]"
        )
        current = out
    return chains, current


def _audio_chains(episode: Episode, placements: list[Placement], duration: float) -> list[str]:
    chains: list[str] = []
    dialogue: list[str] = []
    sfx: list[str] = []
    shot_count = len(episode.shots)
    for index, cue in enumerate(episode.audio):
        label = f"cue{index}"
        chains.append(f"[{shot_count + index}:a]{_cue_chain(episode, cue)}[{label}]")
        (dialogue if cue.role == "dialogue" else sfx).append(label)
    for placement in placements:
        shot = episode.shots[placement.index]
        if shot.source_audio <= 0:
            continue
        label = f"srca{placement.index}"
        delay = int(round(placement.start * 1000))
        chains.append(
            f"[{placement.index}:a]atrim=start={shot.src_in:.6f}:end={shot.src_out:.6f},"
            f"asetpts=PTS-STARTPTS,{_atempo(shot.speed)},"
            f"{_stereo(episode.sample_rate)},volume={shot.source_audio:.6f},"
            f"adelay={delay}|{delay}[{label}]"
        )
        sfx.append(label)

    dialogue_label = _mix_into(chains, dialogue, "dlg")
    if episode.bgm is not None and dialogue_label is not None and episode.bgm.duck:
        chains.append(f"[{dialogue_label}]asplit=2[dlgmix][dlgkey]")
        dialogue_label = "dlgmix"
        key = "dlgkey"
    else:
        key = None

    music_label = None
    if episode.bgm is not None:
        bgm_index = shot_count + len(episode.audio)
        music_label = "bgm0"
        chains.append(f"[{bgm_index}:a]{_bgm_chain(episode, duration)}[{music_label}]")
        if key is not None:
            bgm = episode.bgm
            chains.append(
                f"[{music_label}][{key}]sidechaincompress=threshold={bgm.threshold:.5f}:ratio={bgm.ratio:.3f}:"
                f"attack={bgm.attack:.2f}:release={bgm.release:.2f}:level_in=1:level_sc=1[bgmd]"
            )
            music_label = "bgmd"

    mix_labels = [label for label in (dialogue_label, music_label) if label is not None]
    mix_labels.extend(sfx)
    if not mix_labels:
        chains.append(
            f"anullsrc=channel_layout=stereo:sample_rate={episode.sample_rate},"
            f"atrim=0:{duration:.6f},asetpts=PTS-STARTPTS[bed]"
        )
        current = "bed"
    else:
        current = _mix_into(chains, mix_labels, "amixed")
        if current is None:
            raise RuntimeError("音频混合失败")
    loud = ",loudnorm=I=-14:TP=-1.5:LRA=11" if episode.loudnorm else ""
    chains.append(
        f"[{current}]apad=whole_dur={duration:.6f},atrim=0:{duration:.6f}{loud},"
        f"aresample=sample_rate={episode.sample_rate}:ochl=stereo[aout]"
    )
    return chains


def _cue_chain(episode: Episode, cue: AudioCue) -> str:
    filters = [_stereo(episode.sample_rate)]
    if cue.duration is not None:
        filters += [f"atrim=0:{cue.duration:.6f}", "asetpts=PTS-STARTPTS"]
    delay = int(round(cue.start * 1000))
    filters += [f"volume={cue.volume:.6f}", f"adelay={delay}|{delay}"]
    return ",".join(filters)


def _bgm_chain(episode: Episode, duration: float) -> str:
    assert episode.bgm is not None
    bgm = episode.bgm
    fade_out = min(bgm.fade_out, duration / 3)
    fade_in = min(bgm.fade_in, duration / 3)
    out_start = max(0.0, duration - fade_out)
    return (
        f"{_stereo(episode.sample_rate)},"
        f"atrim=0:{duration:.6f},asetpts=PTS-STARTPTS,"
        f"volume={bgm.volume:.6f},"
        f"afade=t=in:st=0:d={fade_in:.6f},"
        f"afade=t=out:st={out_start:.6f}:d={fade_out:.6f}"
    )


def _mix_into(chains: list[str], labels: list[str], out: str) -> str | None:
    if not labels:
        return None
    if len(labels) == 1:
        return labels[0]
    inside = "".join(f"[{label}]" for label in labels)
    chains.append(f"{inside}amix=inputs={len(labels)}:duration=longest:dropout_transition=0:normalize=0[{out}]")
    return out


def _stereo(sample_rate: int) -> str:
    return f"aresample=sample_rate={sample_rate}:ochl=stereo:osf=fltp"


def _font_dir() -> Path:
    directory = Path(__file__).resolve().parents[1] / "fonts"
    if not directory.is_dir():
        raise FileNotFoundError(f"缺少字体目录：{directory}")
    return directory


def _atempo(speed: float) -> str:
    filters: list[str] = []
    remaining = speed
    while remaining > 2.0 + 1e-9:
        filters.append("atempo=2.0")
        remaining /= 2.0
    while remaining < 0.5 - 1e-9:
        filters.append("atempo=0.5")
        remaining /= 0.5
    filters.append(f"atempo={remaining:.8f}")
    return ",".join(filters)


def _subtitle_lines(episode: Episode, placements: list[Placement]) -> list[Line]:
    if episode.lines is not None:
        return list(episode.lines)
    lines: list[Line] = []
    for placement in placements:
        text = episode.shots[placement.index].line.strip()
        if not text:
            continue
        # 字幕在转场开始前让位，避免两句叠在同一帧上。
        end = placement.start + placement.duration - placement.join_after - 0.04
        lines.append(Line(placement.start, max(placement.start + 0.2, end), text))
    return lines


def _ass(episode: Episode, lines: list[Line]) -> str:
    style = episode.subtitles
    bold = -1 if style.bold else 0
    events = []
    for line in lines:
        events.append(
            f"Dialogue: 0,{_ass_time(line.start)},{_ass_time(line.end)},Default,,0,0,0,,{_ass_text(line.text)}"
        )
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {episode.width}
PlayResY: {episode.height}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{style.font},{style.size},{style.primary},&H000000FF,{style.outline_color},&H80000000,{bold},0,0,0,100,100,0,0,1,{style.outline},{style.shadow},2,80,80,{style.margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    return header + "\n".join(events) + ("\n" if events else "")


def _ass_time(seconds: float) -> str:
    if seconds < 0:
        seconds = 0.0
    centiseconds = int(round(seconds * 100))
    second, centisecond = divmod(centiseconds, 100)
    minute, second = divmod(second, 60)
    hour, minute = divmod(minute, 60)
    return f"{hour}:{minute:02d}:{second:02d}.{centisecond:02d}"


def _ass_text(text: str) -> str:
    return text.replace("\\", "\\\\").replace("{", "\\{").replace("}", "\\}").replace("\n", "\\N")


def _trace(episode: Episode, placements: list[Placement], duration: float, lines: list[Line]) -> str:
    rows = [
        f"成片 {episode.name}  {episode.width}x{episode.height}  {episode.fps}fps  {duration:.3f}s",
        "",
        "镜头  成片时间          倍速   源入点-出点          帧              字幕",
    ]
    for placement in placements:
        shot = episode.shots[placement.index]
        in_frame = round(shot.src_in * shot.source_fps)
        out_frame = round(shot.src_out * shot.source_fps)
        join = "硬切" if placement.join_after == 0 else f"{placement.transition} {placement.join_after:.3f}s"
        rows.append(
            f"{placement.index:02d}    {_clock(placement.start)}-{_clock(placement.start + placement.duration)}"
            f"  {shot.speed:5.3f}  {shot.src_in:7.3f}-{shot.src_out:7.3f}"
            f"  {in_frame:>5}-{out_frame:<5}  {shot.line}"
        )
        if placement.index < len(placements) - 1:
            rows.append(f"      接点 {join}")
    if lines:
        rows += ["", "字幕"]
        for line in lines:
            rows.append(f"  {_clock(line.start)}-{_clock(line.end)}  {line.text}")
    if episode.audio:
        rows += ["", "音频"]
        for cue in episode.audio:
            extra = "" if cue.duration is None else f"  截断 {cue.duration:.3f}s"
            rows.append(f"  {_clock(cue.start)}  {cue.role:8}  x{cue.volume:.2f}  {cue.path.name}{extra}")
    if episode.bgm is not None:
        duck = "有侧链" if episode.bgm.duck else "不侧链"
        rows += ["", f"音乐 {episode.bgm.path.name}  音量 {episode.bgm.volume:.2f}  {duck}"]
    return "\n".join(rows) + "\n"


def _clock(seconds: float) -> str:
    whole = int(seconds)
    frac = int(round((seconds - whole) * 1000))
    if frac == 1000:
        whole += 1
        frac = 0
    minute, second = divmod(whole, 60)
    return f"{minute:02d}:{second:02d}.{frac:03d}"


def _filter_path(path: Path) -> str:
    return path.resolve().as_posix().replace(":", "\\:")


def _even(value: int) -> int:
    return max(2, value - value % 2)


def self_check() -> None:
    """不碰素材，只核对时间轴公式。"""
    from duanju.model import Eq, Shot

    def fake(src_out: float, speed: float = 1.0, fade: float = 0.0) -> Shot:
        return Shot(
            path=Path("x.mp4"),
            src_in=0.0,
            src_out=src_out,
            speed=speed,
            transition_duration=fade,
            eq=Eq(),
        )

    hard = place((fake(2), fake(2), fake(2)), 30)
    assert [round(item.start, 3) for item in hard] == [0.0, 2.0, 4.0]
    assert round(total_duration(hard), 3) == 6.0

    faded = place((fake(2, fade=0.5), fake(2, fade=0.5), fake(2)), 30)
    assert round(faded[1].start, 3) == 1.5
    assert round(faded[2].start, 3) == 3.0
    assert round(total_duration(faded), 3) == 5.0

    sped = place((fake(2.3, speed=1.15),), 30)
    assert abs(sped[0].duration - (2.3 / 1.15)) < 1e-9
    assert _atempo(1.15) == "atempo=1.15000000"
    assert _atempo(2.5) == "atempo=2.0,atempo=1.25000000"
    assert _atempo(0.4) == "atempo=0.5,atempo=0.80000000"
    assert _ass_time(65.2) == "0:01:05.20"
    assert _ass_text("a{b}\n") == "a\\{b\\}\\N"
