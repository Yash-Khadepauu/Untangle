#!/usr/bin/env python3
"""
Untangle v2 Audio Engine:
  1. Speeds up Intro.mp3 & ElevenLabs.mp3 cleanly with FFmpeg rubberband (pitch + formant preserved!)
     - Main narration: 1.18x (energetic, natural pitch pace)
     - "Meet Untangle.": 1.10x (slightly steadier for hero impact!)
     - Clean dramatic beat before (0.65s) and after (0.55s) "Meet Untangle."
  2. Composes an original, warm, upbeat 112 BPM coastal indie-tech BGM in G major
     (Gmaj7 -> Dadd9/F# -> Em7 -> Cmaj9):
     - Karplus-Strong plucked acoustic/kalimba arpeggios
     - Warm FM/additive felt electric-piano chords
     - Tight plucked sub-bass + soft pillowy kick + airy brushed shaker
     - Story-arc arrangement: tense atmospheric hook -> clean silence drop -> Gmaj9 bloom on
       "Meet Untangle." -> uplifting groove through live demo -> wide sparkling resolve on Outro
     - Real stereo FFT convolution room reverb on keys/plucks
  3. Outputs voiceover_stitched.wav, ambient_bed.wav, timings.json, plus short MP3 previews
     (bgm_preview.mp3, vo_preview.mp3) so we can listen & verify before rendering video.
"""
from __future__ import annotations

import json
import math
import subprocess
import wave
from pathlib import Path
import numpy as np

OUT = Path(__file__).resolve().parent.parent
SEG = OUT / "_segs"
SEG.mkdir(parents=True, exist_ok=True)

INTRO = OUT / "audio" / "Intro.mp3"
ELEVEN = OUT / "audio" / "ElevenLabs.mp3"
SR = 48000

# Punchy yet natural pitch pacing
TEMPO_MAIN = 1.18
TEMPO_MEET = 1.10

# Tighter editorial pauses matching the faster pacing
LEAD_IN = 0.28
BEAT_BEFORE_MEET = 0.65
MEET_SPLIT_S = 1.43       # clean silence gap inside raw ElevenLabs.mp3 after "Meet Untangle."
BEAT_AFTER_MEET = 0.52
TAIL_OUT = 1.65


def run_ff(*args: str) -> None:
    subprocess.run(["ffmpeg", "-y", "-v", "error", *args], check=True)


def dur_of(p: Path) -> float:
    return float(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", str(p)],
            text=True,
        ).strip()
    )


def make_silence(name: str, sec: float) -> Path:
    p = SEG / name
    run_ff("-f", "lavfi", "-i", f"anullsrc=r={SR}:cl=stereo", "-t", f"{sec:.3f}", "-c:a", "pcm_s16le", str(p))
    return p


def hz(midi: float) -> float:
    return 440.0 * (2.0 ** ((midi - 69.0) / 12.0))


def karplus_pluck(freq: float, dur: float, damp: float = 0.994, bright: float = 0.55, rng: np.random.Generator | None = None) -> np.ndarray:
    """Warm, woody kalimba/nylon-pluck Karplus-Strong synthesis (48 kHz)."""
    if rng is None:
        rng = np.random.default_rng(1)
    n = int(dur * SR)
    period = max(8, int(round(SR / freq)))
    # Softly lowpassed burst excitation so it sounds warm, never harsh/buzzy
    noise = rng.normal(0.0, 1.0, period)
    k = max(2, int(round(1.0 + (1.0 - bright) * 6.0)))
    buf = np.convolve(noise, np.ones(k) / k, mode="same")
    # Blend a gentle sine attack for clear musical pitch on low notes
    t_b = np.arange(period) / SR
    buf = 0.62 * buf + 0.38 * np.sin(2 * np.pi * freq * t_b)
    buf = buf / (np.max(np.abs(buf)) + 1e-9)

    out = np.zeros(n, dtype=np.float64)
    # Vectorized block recursion over periods for speed
    pos = 0
    while pos < n:
        take = min(period, n - pos)
        out[pos:pos + take] = buf[:take]
        # Simple 2-point averaging lowpass + damping
        nxt = damp * 0.5 * (buf + np.roll(buf, -1))
        nxt[-1] = damp * 0.5 * (buf[-1] + nxt[0])
        buf = nxt
        pos += period

    # Tiny smooth attack & end fade
    atk = min(int(0.004 * SR), n)
    out[:atk] *= np.linspace(0.0, 1.0, atk)
    rel = min(int(0.06 * SR), n)
    out[-rel:] *= np.linspace(1.0, 0.0, rel)
    return out


def felt_piano_note(freq: float, dur: float, vel: float = 1.0) -> np.ndarray:
    """Warm, intimate Rhodes/felt-piano key tone with soft bell attack."""
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    # Quick soft hammer attack + natural warm decay
    env = (1.0 - np.exp(-t / 0.009)) * np.exp(-t / (dur * 0.62))
    bell_env = (1.0 - np.exp(-t / 0.003)) * np.exp(-t / 0.14)
    sig = (
        0.72 * np.sin(2 * np.pi * freq * t)
        + 0.22 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.9)
        + 0.06 * np.sin(2 * np.pi * freq * 3.0 * t) * np.exp(-t / 0.35)
        + 0.09 * np.sin(2 * np.pi * freq * 4.0 * t) * bell_env
    )
    # Soft end release to prevent clicks
    rel = min(int(0.08 * SR), n)
    env[-rel:] *= np.linspace(1.0, 0.0, rel)
    return sig * env * vel


def warm_bass_note(freq: float, dur: float, vel: float = 1.0) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    env = (1.0 - np.exp(-t / 0.012)) * np.exp(-t / (dur * 0.80))
    sig = np.sin(2 * np.pi * freq * t) + 0.24 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.22)
    rel = min(int(0.04 * SR), n)
    env[-rel:] *= np.linspace(1.0, 0.0, rel)
    return np.tanh(sig * 1.15) * env * vel


def soft_kick(dur: float = 0.26) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    # Smooth warm pitch sweep 128 Hz -> 48 Hz
    f = 48.0 + 80.0 * np.exp(-t / 0.032)
    phase = 2 * np.pi * np.cumsum(f) / SR
    env = (1.0 - np.exp(-t / 0.004)) * np.exp(-t / 0.095)
    return np.sin(phase) * env


def brushed_shaker(dur: float = 0.075, rng: np.random.Generator | None = None) -> np.ndarray:
    if rng is None:
        rng = np.random.default_rng(9)
    n = int(dur * SR)
    noise = rng.normal(0.0, 1.0, n)
    # Highpass via simple difference (airy, silky, never metallic)
    hp = np.diff(noise, prepend=0.0)
    hp = np.diff(hp, prepend=0.0)
    # Smooth tail
    env = np.sin(np.pi * np.clip(np.arange(n) / n, 0, 1)) ** 1.4
    hp = hp / (np.max(np.abs(hp)) + 1e-9)
    return hp * env


def soft_rim(dur: float = 0.055, rng: np.random.Generator | None = None) -> np.ndarray:
    if rng is None:
        rng = np.random.default_rng(11)
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    body = np.sin(2 * np.pi * 880.0 * t) * np.exp(-t / 0.011)
    snap = np.diff(rng.normal(0.0, 1.0, n), prepend=0.0) * np.exp(-t / 0.006)
    snap /= np.max(np.abs(snap)) + 1e-9
    return (0.45 * body + 0.35 * snap)


def add_stereo(buf_l: np.ndarray, buf_r: np.ndarray, sig: np.ndarray, start_s: float, gain: float = 1.0, pan: float = 0.0) -> None:
    """Equal-power pan (-1 left .. +1 right)."""
    i0 = int(round(start_s * SR))
    if i0 >= len(buf_l):
        return
    i1 = min(len(buf_l), i0 + len(sig))
    if i1 <= i0:
        return
    ang = (pan + 1.0) * (np.pi / 4.0)
    seg = sig[:i1 - i0] * gain
    buf_l[i0:i1] += seg * math.cos(ang)
    buf_r[i0:i1] += seg * math.sin(ang)


def fft_convolve_1d(x: np.ndarray, h: np.ndarray) -> np.ndarray:
    size = 1 << int(math.ceil(math.log2(len(x) + len(h) - 1)))
    y = np.fft.irfft(np.fft.rfft(x, size) * np.fft.rfft(h, size), size)
    return y[:len(x)]


def make_room_ir(sec: float = 1.45, seed: int = 42) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    n = int(sec * SR)
    t = np.arange(n, dtype=np.float64) / SR
    # Smooth exponential decay with gentle damping
    env = np.exp(-t / 0.42) * (1.0 - np.exp(-t / 0.015))
    ir_l = rng.normal(0.0, 1.0, n) * env
    ir_r = rng.normal(0.0, 1.0, n) * env
    # Lowpass IR gently so reverb tail sounds warm and plush (not hissy)
    win = np.ones(16) / 16.0
    ir_l = np.convolve(ir_l, win, mode="same")
    ir_r = np.convolve(ir_r, win, mode="same")
    # Pre-delay 18 ms for crystal clarity
    pd = int(0.018 * SR)
    ir_l[:pd] = 0.0
    ir_r[:pd] = 0.0
    ir_l /= np.sqrt(np.sum(ir_l ** 2)) + 1e-9
    ir_r /= np.sqrt(np.sum(ir_r ** 2)) + 1e-9
    return ir_l, ir_r


def compose_bgm(total: float, t_meet0: float, t_proto0: float, t_trace0: float, t_delay0: float, t_outro0: float) -> Path:
    rng = np.random.default_rng(2027)
    n = int(math.ceil(total + 1.0) * SR)
    # Wet bus (keys + plucks -> lush stereo room reverb) and Dry bus (kick + bass + shaker)
    wl = np.zeros(n, dtype=np.float64)
    wr = np.zeros(n, dtype=np.float64)
    dl = np.zeros(n, dtype=np.float64)
    dr = np.zeros(n, dtype=np.float64)

    bpm = 112.0
    beat = 60.0 / bpm       # 0.5357s
    bar = beat * 4.0        # 2.1429s
    eighth = beat * 0.5

    # Sunny, modern coastal indie-tech chord progression (G major)
    # (bass_midi, [chord_midis], [arp_midis])
    prog_main = [
        (43, [55, 59, 62, 66, 69], [67, 71, 74, 78, 74, 71, 76, 74]),  # Gmaj9
        (42, [54, 57, 62, 64, 69], [66, 69, 74, 76, 74, 69, 71, 69]),  # Dadd9/F#
        (40, [55, 59, 62, 64, 67], [64, 67, 71, 74, 71, 67, 71, 69]),  # Em7
        (48, [55, 59, 62, 64, 67], [67, 71, 72, 74, 76, 74, 71, 67]),  # Cmaj9
    ]
    # Hook intrigue chords (warm atmospheric Em9 -> Cmaj9)
    prog_hook = [
        (40, [52, 55, 59, 62, 66], [71, 74, 67, 74]),
        (36, [55, 59, 62, 64, 67], [71, 72, 67, 71]),
    ]

    kick_wav = soft_kick()
    rim_wav = soft_rim(rng=rng)

    # --- ACT 1: Atmospheric Hook (0 -> clean breath before "Meet Untangle.") ---
    hook_end = max(0.5, t_meet0 - 0.50)
    bar_idx = 0
    pos = 0.0
    while pos < hook_end:
        bass_m, ch, arp = prog_hook[bar_idx % len(prog_hook)]
        seg_d = min(bar * 1.1, hook_end - pos + 0.35)
        add_stereo(dl, dr, warm_bass_note(hz(bass_m), seg_d), pos, gain=0.22, pan=0.0)
        for k, m in enumerate(ch):
            add_stereo(wl, wr, felt_piano_note(hz(m), seg_d + 0.5, vel=0.55), pos + k * 0.028, gain=0.11, pan=-0.38 + 0.19 * k)
        for j, m in enumerate(arp):
            tp = pos + j * beat
            if tp < hook_end - 0.15:
                pl = karplus_pluck(hz(m), 1.0, damp=0.994, bright=0.45, rng=rng)
                add_stereo(wl, wr, pl, tp, gain=0.16, pan=(-0.35 if j % 2 == 0 else 0.35))
        pos += bar
        bar_idx += 1

    # --- Subtle reverse-swell chime leading straight INTO "Meet Untangle." ---
    swell_dur = 0.85
    swell_t0 = max(0.0, t_meet0 - swell_dur)
    sn = int(swell_dur * SR)
    st = np.linspace(0.0, 1.0, sn)
    swell = (np.sin(2 * np.pi * hz(67) * np.arange(sn) / SR)
             + 0.6 * np.sin(2 * np.pi * hz(74) * np.arange(sn) / SR)
             + 0.4 * np.sin(2 * np.pi * hz(79) * np.arange(sn) / SR)) * (st ** 2.6) * 0.09
    swell[-int(0.05 * SR):] *= np.linspace(1.0, 0.0, int(0.05 * SR))
    add_stereo(wl, wr, swell, swell_t0, gain=0.55, pan=0.0)

    # --- HERO REVEAL: Warm Gmaj9 glass-piano bloom right on "Meet Untangle." ---
    hero_ch = [55, 62, 66, 69, 71, 74]
    for k, m in enumerate(hero_ch):
        add_stereo(wl, wr, felt_piano_note(hz(m), 2.4, vel=0.90), t_meet0 + k * 0.024, gain=0.13, pan=-0.45 + 0.18 * k)
    add_stereo(dl, dr, warm_bass_note(hz(43), 2.0), t_meet0, gain=0.25, pan=0.0)
    add_stereo(wl, wr, karplus_pluck(hz(79), 1.4, damp=0.996, bright=0.65, rng=rng), t_meet0 + 0.06, gain=0.16, pan=0.28)

    # --- ACT 2 & 3: Uplifting 112 BPM Coastal-Tech Groove (t_proto0 -> tail) ---
    groove_end = t_outro0 + (total - t_outro0) * 0.68  # drop rhythm gently right before final "This is Untangle."
    g_bar = 0
    pos = t_proto0
    while pos < groove_end:
        bass_m, ch, arp = prog_main[g_bar % len(prog_main)]
        is_roadmap = pos >= t_outro0
        is_delay = t_delay0 <= pos < t_outro0 - 2.0
        is_trace = t_trace0 <= pos < t_delay0

        # Felt-piano comping (beat 1 + subtle warm syncopated push on beat 2.5)
        comp_vel = 0.78 if is_roadmap else (0.64 if is_trace else 0.70)
        for k, m in enumerate(ch):
            add_stereo(wl, wr, felt_piano_note(hz(m), bar * 0.85, vel=comp_vel), pos + k * 0.015, gain=0.115, pan=-0.42 + 0.21 * k)
        for k, m in enumerate(ch[1:]):
            tp = pos + beat * 2.5 + k * 0.012
            if tp < groove_end:
                add_stereo(wl, wr, felt_piano_note(hz(m), beat * 1.4, vel=comp_vel * 0.55), tp, gain=0.09, pan=-0.30 + 0.20 * k)

        # Warm mellow Karplus-Strong 8th-note pluck pattern (sits softly under keys & voice)
        arp_gain = 0.115 if is_roadmap else (0.098 if is_delay else 0.084)
        bright = 0.48 if (is_roadmap or is_delay) else 0.36
        for j, m in enumerate(arp):
            tp = pos + j * eighth + (0.003 if j % 2 == 1 else -0.002)
            if tp < groove_end:
                vel = 1.0 if j in (0, 3, 6) else 0.68
                pl = karplus_pluck(hz(m), 0.75, damp=0.992, bright=bright, rng=rng)
                add_stereo(wl, wr, pl, tp, gain=arp_gain * vel, pan=math.sin(j * 0.9) * 0.52)

        # Tight warm bassline (root on 1, playful octave/fifth bounce on 3.5)
        add_stereo(dl, dr, warm_bass_note(hz(bass_m), beat * 1.9), pos, gain=0.28, pan=0.0)
        if pos + beat * 2.5 < groove_end:
            add_stereo(dl, dr, warm_bass_note(hz(bass_m + 7), beat * 0.9), pos + beat * 2.5, gain=0.17, pan=0.0)
        if pos + beat * 3.5 < groove_end:
            add_stereo(dl, dr, warm_bass_note(hz(bass_m), beat * 0.45), pos + beat * 3.5, gain=0.19, pan=0.0)

        # Soft pillowy kick (1 & 3) + light rim (2 & 4) + airy brushed shaker on 8ths
        if pos + 0.01 < groove_end:
            add_stereo(dl, dr, kick_wav, pos, gain=(0.24 if is_roadmap else 0.20), pan=0.0)
            if pos + beat * 2.0 < groove_end:
                add_stereo(dl, dr, kick_wav, pos + beat * 2.0, gain=0.17, pan=0.0)
            # Soft offbeat kick push on the final bar feel
            if not is_trace and pos + beat * 3.5 < groove_end and (g_bar % 2 == 1):
                add_stereo(dl, dr, kick_wav, pos + beat * 3.5, gain=0.12, pan=0.0)

        for rb in (1.0, 3.0):
            tp = pos + beat * rb
            if tp < groove_end:
                add_stereo(dl, dr, rim_wav, tp, gain=0.075, pan=(0.12 if rb == 1.0 else -0.12))

        for j in range(8):
            tp = pos + j * eighth
            if tp < groove_end:
                sh_gain = 0.045 if j % 2 == 1 else 0.022
                if is_roadmap:
                    sh_gain *= 1.25
                add_stereo(dl, dr, brushed_shaker(rng=rng), tp, gain=sh_gain, pan=0.22 if j % 2 == 0 else -0.22)

        pos += bar
        g_bar += 1

    # --- FINAL RESOLVE: Lush glowing Gmaj9 landing right on "This is Untangle." ---
    fin_t = groove_end + 0.05
    fin_dur = max(2.2, total - fin_t + 0.6)
    add_stereo(dl, dr, warm_bass_note(hz(43), fin_dur), fin_t, gain=0.26, pan=0.0)
    for k, m in enumerate([55, 59, 62, 66, 69, 71, 74]):
        add_stereo(wl, wr, felt_piano_note(hz(m), fin_dur, vel=0.82), fin_t + k * 0.045, gain=0.12, pan=-0.50 + 0.16 * k)
    for k, m in enumerate([79, 74, 71, 67]):
        add_stereo(wl, wr, karplus_pluck(hz(m), 1.8, damp=0.996, bright=0.62, rng=rng), fin_t + 0.45 + k * 0.24, gain=0.14, pan=0.38 - 0.25 * k)

    # Apply lush warm stereo room reverb to wet bus only (keeps bass & kick crisp & punchy!)
    ir_l, ir_r = make_room_ir(1.40)
    rv_l = fft_convolve_1d(wl, ir_l)
    rv_r = fft_convolve_1d(wr, ir_r)

    L = dl + wl * 0.72 + rv_l * 0.34
    R = dr + wr * 0.72 + rv_r * 0.34

    # Trim to total length, gentle musical warmth soft-clip, normalize cleanly
    n_out = int(round(total * SR))
    L = L[:n_out]
    R = R[:n_out]
    stereo = np.stack([L, R], axis=1)
    peak = np.max(np.abs(stereo)) or 1.0
    stereo = np.tanh((stereo / peak) * 1.12) / math.tanh(1.12) * 0.85

    raw_amb = SEG / "_bgm_raw.wav"
    with wave.open(str(raw_amb), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes((stereo * 32767.0).astype(np.int16).tobytes())

    # Gentle studio EQ carve: keep sub clean (>38Hz) & shave tiny mud at 320Hz + airy top cap (9.5kHz)
    amb_path = OUT / "ambient_bed.wav"
    run_ff(
        "-i", str(raw_amb),
        "-af", "highpass=f=38,equalizer=f=320:t=q:w=1.2:g=-2.5,lowpass=f=9500",
        "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le",
        str(amb_path),
    )
    return amb_path


def main() -> None:
    # 1. Pitch- & formant-preserved speed-up via FFmpeg rubberband!
    intro_wav = SEG / "intro.wav"
    run_ff(
        "-i", str(INTRO),
        "-af", f"atrim=0:10.02,asetpts=PTS-STARTPTS,rubberband=tempo={TEMPO_MAIN}:pitch=1.0:formant=preserved,highpass=f=75,afade=t=out:st={10.02/TEMPO_MAIN - 0.14:.3f}:d=0.14",
        "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(intro_wav),
    )

    meet_wav = SEG / "meet.wav"
    d_meet_raw = MEET_SPLIT_S
    run_ff(
        "-i", str(ELEVEN),
        "-af", f"atrim=0:{d_meet_raw},asetpts=PTS-STARTPTS,rubberband=tempo={TEMPO_MEET}:pitch=1.0:formant=preserved,highpass=f=75,afade=t=out:st={d_meet_raw/TEMPO_MEET - 0.08:.3f}:d=0.08",
        "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(meet_wav),
    )

    body_wav = SEG / "body.wav"
    run_ff(
        "-i", str(ELEVEN),
        "-af", f"atrim=start={MEET_SPLIT_S},asetpts=PTS-STARTPTS,rubberband=tempo={TEMPO_MAIN}:pitch=1.0:formant=preserved,highpass=f=75,afade=t=in:st=0:d=0.05",
        "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(body_wav),
    )

    lead = make_silence("lead.wav", LEAD_IN)
    beat1 = make_silence("beat1.wav", BEAT_BEFORE_MEET)
    beat2 = make_silence("beat2.wav", BEAT_AFTER_MEET)
    tail = make_silence("tail.wav", TAIL_OUT)

    parts = [lead, intro_wav, beat1, meet_wav, beat2, body_wav, tail]
    concat_file = SEG / "concat.txt"
    concat_file.write_text("\n".join(f"file '{p.as_posix()}'" for p in parts), encoding="utf-8")

    vo_path = OUT / "voiceover_stitched.wav"
    run_ff("-f", "concat", "-safe", "0", "-i", str(concat_file), "-c:a", "pcm_s16le", str(vo_path))

    d_intro = dur_of(intro_wav)
    d_meet = dur_of(meet_wav)
    d_body = dur_of(body_wav)
    total = dur_of(vo_path)

    # Exact timestamp mappers accounting for TEMPO_MAIN!
    t_intro0 = LEAD_IN
    t_meet0 = t_intro0 + d_intro + BEAT_BEFORE_MEET
    t_body0 = t_meet0 + d_meet + BEAT_AFTER_MEET

    def ri(raw_s: float) -> float:
        return round(t_intro0 + (raw_s / TEMPO_MAIN), 3)

    def el(raw_s: float) -> float:
        return round(t_body0 + ((raw_s - MEET_SPLIT_S) / TEMPO_MAIN), 3)

    subtitles = [
        {"start": ri(0.00),  "end": ri(6.30),  "text": "Since 2024, 15.8 tonnes of ghost nets\nhave been pulled out of Goa's waters."},
        {"start": ri(6.55),  "end": ri(9.95),  "text": "An estimated 5 tonnes or more\nare still out there."},
        {"start": round(t_meet0, 3), "end": round(t_meet0 + d_meet + 0.22, 3), "text": "Meet Untangle.", "hero": True},
        {"start": el(1.62),  "end": el(6.50),  "text": "This is an early prototype — one small slice\nof the data and workflow."},
        {"start": el(6.75),  "end": el(11.35), "text": "It uses live ocean and wildlife data\nto flag areas worth checking."},
        {"start": el(11.68), "end": el(14.95), "text": "These are leads,\nand they aren't confirmed sightings."},
        {"start": el(15.25), "end": el(18.28), "text": "We start the real build in 36 hours."},
        {"start": el(18.50), "end": el(20.15), "text": "Let's head out from Cutbona."},
        {"start": el(20.40), "end": el(26.10), "text": "Live currents, wind, and waves update your\ndistance, travel time, and fuel estimate."},
        {"start": el(26.40), "end": el(29.85), "text": "One tap copies the crew brief,\nready for WhatsApp."},
        {"start": el(30.18), "end": el(34.25), "text": "Along Velsao, Varca, and Mobor,\nwe see a cluster:"},
        {"start": el(34.35), "end": el(40.90), "text": "61.2% of Goa's surveyed marine mammal strandings,\nwith multiple threats involved."},
        {"start": el(41.15), "end": el(46.28), "text": "So we rewind 5 days of currents to estimate\nwhere a net might have broken loose."},
        {"start": el(46.60), "end": el(50.08), "text": "Time matters. Slide from one day to thirty."},
        {"start": el(50.58), "end": el(53.50), "text": "The net sinks, it gets harder to recover,"},
        {"start": el(53.62), "end": el(58.30), "text": "and recovery cost can overtake\nwhat clean nylon would sell for."},
        {"start": el(58.70), "end": el(64.45), "text": "Spotted one? Report an 80-kilo PA6 gillnet,\nanonymously."},
        {"start": el(64.90), "end": el(71.35), "text": "Log what you recover, check the CSR funding gap,\nand export it all as a CSV."},
        {"start": el(71.60), "end": el(75.35), "text": "You can even compare Mormugao tide readings\nagainst our model."},
        {"start": el(75.65), "end": el(80.80), "text": "This is just the start.\nIn 36 hours, we build the core."},
        {"start": el(81.12), "end": el(88.82), "text": "Next come WhatsApp bots, Sentinel-1 radar tracking,\nQR tags for nets, and recycling hubs across Goa."},
        {"start": el(89.08), "end": el(90.75), "text": "This is Untangle.", "hero": True},
        {"start": el(90.95), "end": el(93.85), "text": "See you at Goa Buildathon '27."},
    ]

    scenes = {
        "hook_start": 0.0,
        "meet_start": round(t_meet0 - 0.14, 3),
        "proto_start": el(1.55),
        "wildlife_on": el(7.40),
        "wildlife_off": el(18.20),
        "dispatch_start": el(18.45),
        "cutbona_switch": el(19.10),
        "wa_toast": el(26.55),
        "wa_hide": el(29.80),
        "trace_start": el(30.10),
        "trace_complete": el(45.50),
        "delay_start": el(46.50),
        "delay_end": el(58.40),
        "report_open": el(58.65),
        "report_submit": el(63.40),
        "log_open": el(65.00),
        "data_open": el(71.60),
        "outro_start": el(75.60),
        "roadmap_start": el(81.10),
        "tile1": el(81.40),
        "tile2": el(83.10),
        "tile3": el(85.05),
        "tile4": el(86.70),
        "closing_start": el(89.05),
        "total": round(total, 3),
    }

    meta = {"total_duration": round(total, 3), "tempo_main": TEMPO_MAIN, "scenes": scenes, "subtitles": subtitles}
    (OUT / "timings.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

    # 2. Compose warm, bright 112 BPM coastal-tech BGM
    amb_path = compose_bgm(
        total=total,
        t_meet0=t_meet0,
        t_proto0=scenes["proto_start"],
        t_trace0=scenes["trace_start"],
        t_delay0=scenes["delay_start"],
        t_outro0=scenes["outro_start"],
    )

    # Short previews so we can listen & QA before committing to the full video render
    run_ff("-i", str(amb_path), "-ss", "0", "-t", "24", "-b:a", "128k", str(SEG / "bgm_preview.mp3"))
    run_ff("-i", str(vo_path), "-ss", "0", "-t", "20", "-b:a", "128k", str(SEG / "vo_preview.mp3"))

    print(f"Stitched v2 VO: {total:.2f}s (was 107.68s) | tempo={TEMPO_MAIN}x | meet@{t_meet0:.2f}s | body@{t_body0:.2f}s")
    print(f"Scenes: proto={scenes['proto_start']}, dispatch={scenes['dispatch_start']}, trace={scenes['trace_start']}, delay={scenes['delay_start']}, report={scenes['report_open']}, log={scenes['log_open']}, data={scenes['data_open']}, outro={scenes['outro_start']}, closing={scenes['closing_start']}")
    print(f"BGM written: {amb_path}")


if __name__ == "__main__":
    main()
