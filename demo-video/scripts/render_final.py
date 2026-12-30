#!/usr/bin/env python3
"""
Composite Untangle Goa Buildathon '27 all-Light-Mode final pitch video:
  - Burns sleek, readable ASS subtitles matching the exact stitched script
  - Mixes user's Intro.mp3 + ElevenLabs.mp3 stitched VO with softly ducked daylight coastal music
  - Applies exact 2-pass linear loudnorm -> -16.0 LUFS, TP <= -1.2 dBTP, LRA <= 11
  - Encodes H.264 yuv420p 30 fps crf 18, AAC 48kHz stereo 192kbps, +faststart
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

DIR = Path(__file__).resolve().parent.parent
RAW_MP4 = DIR / "untangle_light_raw.mp4"
VO_WAV = DIR / "voiceover_stitched.wav"
AMB_WAV = DIR / "ambient_bed.wav"
TIMINGS = json.loads((DIR / "timings.json").read_text(encoding="utf-8"))
ASS_PATH = DIR / "subtitles.ass"
MIX_WAV = DIR / "_mixed_master.wav"
OUT_MP4 = DIR / "untangle_goa_buildathon_27_light.mp4"


def ass_ts(sec: float) -> str:
    sec = max(0.0, sec)
    cs = int(round(sec * 100))
    h, cs = divmod(cs, 360000)
    m, cs = divmod(cs, 6000)
    s, cs = divmod(cs, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def ass_escape(text: str) -> str:
    # Keep intentional line breaks as \N
    return text.replace("{", r"\{").replace("}", r"\}").replace("\n", r"\N")


def build_ass() -> None:
    # ASS colors are &HAABBGGRR (AA=00 opaque, AA=FF transparent)
    # Dark navy pill #0F172A at ~88% opacity => &H1E2A170F
    # Soft slate-blue hero pill #0C1F38 at ~92% opacity => &H14381F0C
    header = """[Script Info]
Title: Untangle — Goa Buildathon '27 Early Prototype Demo
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Segoe UI,39,&H00FFFFFF,&H00FFFFFF,&H1E2A170F,&H1E2A170F,-1,0,0,0,100,100,0.4,0,3,15,0,2,120,120,94,1
Style: Hero,Segoe UI,44,&H00F8BD38,&H00F8BD38,&H142A170F,&H142A170F,-1,0,0,0,100,100,1.2,0,3,17,0,2,120,120,86,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = [header]
    for cue in TIMINGS["subtitles"]:
        style = "Hero" if cue.get("hero") else "Default"
        txt = ass_escape(cue["text"])
        lines.append(
            f"Dialogue: 0,{ass_ts(cue['start'])},{ass_ts(cue['end'])},{style},,0,0,0,,{{\\fad(140,140)}}{txt}\n"
        )
    ASS_PATH.write_text("".join(lines), encoding="utf-8")
    print(f"Wrote {ASS_PATH} ({len(TIMINGS['subtitles'])} cues)")


def build_ducked_mix() -> dict[str, str]:
    total = float(TIMINGS["total_duration"])
    fade_out_st = max(0.0, total - 1.8)
    # Upbeat G-major coastal-tech groove cleanly audible & gently sidechain-ducked under narration
    fc = (
        f"[1:a]atrim=0:{total:.3f},asetpts=PTS-STARTPTS,"
        f"lowpass=f=6800,volume=0.38,"
        f"afade=t=in:st=0:d=0.45,afade=t=out:st={fade_out_st:.3f}:d=1.8[amb];"
        f"[0:a]asplit=2[vo_main][vo_sc];"
        f"[amb][vo_sc]sidechaincompress=threshold=0.03:ratio=4.2:attack=28:release=250:makeup=1[amb_duck];"
        f"[vo_main][amb_duck]amix=inputs=2:duration=first:dropout_transition=2:normalize=0[mix]"
    )
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "warning",
            "-i", str(VO_WAV),
            "-i", str(AMB_WAV),
            "-filter_complex", fc,
            "-map", "[mix]",
            "-ar", "48000", "-ac", "2", "-c:a", "pcm_s24le",
            str(MIX_WAV),
        ],
        check=True,
    )
    # Pass 1: Measure exact integrated loudness & true peak
    meas = subprocess.run(
        [
            "ffmpeg", "-hide_banner", "-i", str(MIX_WAV),
            "-af", "loudnorm=I=-16:TP=-1.2:LRA=11:print_format=json",
            "-f", "null", "-",
        ],
        capture_output=True, text=True, check=True,
    )
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", meas.stderr, re.S)
    if not m:
        raise RuntimeError(f"Could not parse loudnorm JSON:\n{meas.stderr[-600:]}")
    stats = json.loads(m.group(0))
    print(f"Pre-norm mix: I={stats['input_i']} LUFS, TP={stats['input_tp']} dBTP, LRA={stats['input_lra']}")
    return stats


def render_final(stats: dict[str, str]) -> None:
    # Escape Windows path cleanly for ffmpeg subtitles filter
    ass_escaped = ASS_PATH.as_posix().replace(":", r"\:")
    ln = (
        f"loudnorm=I=-16:TP=-1.2:LRA=11:"
        f"measured_I={stats['input_i']}:measured_TP={stats['input_tp']}:"
        f"measured_LRA={stats['input_lra']}:measured_thresh={stats['input_thresh']}:"
        f"offset={stats['target_offset']}:linear=true"
    )
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "warning",
            "-i", str(RAW_MP4),
            "-i", str(MIX_WAV),
            "-vf", f"scale=in_range=full:out_range=tv,format=yuv420p,subtitles='{ass_escaped}'",
            "-af", ln,
            "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
            "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
            "-r", "30",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            "-shortest",
            "-movflags", "+faststart",
            str(OUT_MP4),
        ],
        check=True,
    )
    size_mb = OUT_MP4.stat().st_size / (1024 * 1024)
    print(f"Rendered final video: {OUT_MP4} ({size_mb:.2f} MB)")


def main() -> None:
    build_ass()
    stats = build_ducked_mix()
    render_final(stats)


if __name__ == "__main__":
    main()
