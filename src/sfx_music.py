"""Procedural 100% royalty-free background groove, cartoon SFX synthesizer, and FFmpeg audio mixer."""
from __future__ import annotations

import subprocess
import tempfile
import wave
from pathlib import Path
from typing import Iterable

import numpy as np

SAMPLE_RATE = 44100


def _write_mono_wav(samples: np.ndarray, out_path: Path, sr: int = SAMPLE_RATE) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    clipped = np.clip(samples, -0.98, 0.98)
    pcm = (clipped * 32767.0).astype(np.int16)
    with wave.open(str(out_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())
    return out_path


def generate_upbeat_bed(output_wav: Path, duration: float, mood: str = "upbeat") -> Path:
    """Synthesize a clean, cheerful background marimba + plucked bass + light shaker groove."""
    sr = SAMPLE_RATE
    total_samples = int(round(duration * sr))
    buf = np.zeros(total_samples, dtype=np.float32)

    bpm = 118.0 if mood == "comedy" else (108.0 if mood == "curious" else 114.0)
    step_dur = 60.0 / bpm / 2.0  # eighth-note steps

    # Pleasant major/pentatonic chord voicings (C - G - Am - F style)
    if mood == "curious":
        chords = [
            (220.00, [440.00, 523.25, 659.25]),  # Am
            (174.61, [349.23, 440.00, 523.25]),  # F
            (130.81, [392.00, 523.25, 659.25]),  # C
            (196.00, [392.00, 493.88, 587.33]),  # G
        ]
    else:
        chords = [
            (130.81, [523.25, 659.25, 783.99]),  # C
            (196.00, [493.88, 587.33, 783.99]),  # G
            (220.00, [440.00, 523.25, 659.25]),  # Am
            (174.61, [440.00, 523.25, 698.46]),  # F
        ]

    rng = np.random.default_rng(42)
    step_idx = 0
    while True:
        t0 = step_idx * step_dur
        if t0 >= duration:
            break
        start_i = int(round(t0 * sr))
        chord_i = (step_idx // 8) % len(chords)
        bass_f, notes = chords[chord_i]

        # Warm plucked bass on beats 0, 3, 4, 6
        if step_idx % 8 in (0, 3, 4, 6):
            ndur = min(0.32, duration - t0)
            n = int(ndur * sr)
            if n > 10:
                t = np.arange(n, dtype=np.float32) / sr
                env = np.exp(-9.0 * t) * np.minimum(1.0, t / 0.006)
                tone = (np.sin(2 * np.pi * bass_f * t) + 0.35 * np.sin(2 * np.pi * bass_f * 2.0 * t)) * env * 0.22
                buf[start_i : start_i + n] += tone

        # Light warm marimba arpeggio notes
        if step_idx % 2 == 0 or step_idx % 8 in (1, 5):
            note_f = notes[(step_idx + (step_idx // 4)) % len(notes)]
            ndur = min(0.24, duration - t0)
            n = int(ndur * sr)
            if n > 10:
                t = np.arange(n, dtype=np.float32) / sr
                env = np.exp(-13.5 * t) * np.minimum(1.0, t / 0.004)
                marimba = (np.sin(2 * np.pi * note_f * t) + 0.18 * np.sin(2 * np.pi * note_f * 4.0 * t) * np.exp(-30.0 * t)) * env * 0.14
                buf[start_i : start_i + n] += marimba

        # Subtle soft off-beat shaker
        if step_idx % 2 == 1:
            ndur = min(0.045, duration - t0)
            n = int(ndur * sr)
            if n > 10:
                t = np.arange(n, dtype=np.float32) / sr
                env = np.exp(-65.0 * t) * np.minimum(1.0, t / 0.003)
                noise = rng.normal(0.0, 1.0, n).astype(np.float32)
                # Gentle high-pass difference for crisp light brush
                hp = np.diff(noise, prepend=0.0)
                buf[start_i : start_i + n] += hp * env * 0.035

        step_idx += 1

    # Smooth fade-in and fade-out
    fade_in = min(int(0.4 * sr), total_samples // 4)
    fade_out = min(int(0.6 * sr), total_samples // 4)
    if fade_in > 0:
        buf[:fade_in] *= np.linspace(0.0, 1.0, fade_in, dtype=np.float32)
    if fade_out > 0:
        buf[-fade_out:] *= np.linspace(1.0, 0.0, fade_out, dtype=np.float32)

    return _write_mono_wav(buf, output_wav, sr)


def generate_sfx(kind: str, output_wav: Path) -> Path:
    """Synthesize clean comic/UI/workshop sound effects ('whoosh', 'pop', 'ding', 'rimshot', 'grinder', 'clank', 'zap', 'stamp', 'msg', 'boing')."""
    sr = SAMPLE_RATE
    rng = np.random.default_rng(7)
    k = (kind or "pop").lower().strip()

    if k == "whoosh":
        n = int(0.28 * sr)
        t = np.arange(n, dtype=np.float32) / sr
        env = np.sin(np.pi * (t / 0.28)) ** 1.6
        noise = rng.normal(0.0, 1.0, n).astype(np.float32)
        sweep = np.sin(2 * np.pi * (180.0 + 950.0 * t) * t) * 0.16 + noise * 0.24
        sig = sweep * env * 0.55
    elif k == "grinder":
        # 2.4s electric angle grinder motor spin-up + metallic steel cutting friction + spark crackles
        n = int(2.4 * sr)
        t = np.arange(n, dtype=np.float32) / sr
        spin = 1.0 - np.exp(-3.2 * t)
        motor_f = 160.0 + 360.0 * spin
        phase = 2.0 * np.pi * np.cumsum(motor_f) / sr
        motor = (
            0.48 * np.sin(phase)
            + 0.28 * np.sin(2.0 * phase)
            + 0.16 * np.sin(3.0 * phase)
            + 0.08 * np.sin(5.0 * phase)
        )
        # Metallic bite ramps up after 0.35s when disc touches steel bar
        bite = np.clip((t - 0.30) / 0.25, 0.0, 1.0)
        white = rng.normal(0.0, 1.0, n).astype(np.float32)
        hiss = np.diff(white, prepend=0.0) * 0.35 + white * 0.14
        ring = np.sin(2.0 * np.pi * 2450.0 * t) * 0.10 + np.sin(2.0 * np.pi * 3680.0 * t) * 0.07
        # Tiny bright spark crackle pops during cutting
        pops = np.zeros(n, dtype=np.float32)
        for p_idx in rng.integers(int(0.35 * sr), n - 200, size=28):
            pt = np.arange(160, dtype=np.float32) / sr
            pops[p_idx : p_idx + 160] += (rng.normal(0.0, 0.45, 160).astype(np.float32)) * np.exp(-55.0 * pt)
        env = np.minimum(1.0, t / 0.08) * np.minimum(1.0, (2.4 - t) / 0.22)
        sig = (motor * 0.42 + (hiss + ring + pops) * bite) * env * 0.24
    elif k == "clank":
        n = int(0.22 * sr)
        t = np.arange(n, dtype=np.float32) / sr
        env = np.exp(-18.0 * t) * np.minimum(1.0, t / 0.002)
        sig = (
            0.55 * np.sin(2.0 * np.pi * 620.0 * t)
            + 0.35 * np.sin(2.0 * np.pi * 1490.0 * t)
            + 0.22 * np.sin(2.0 * np.pi * 2840.0 * t)
            + rng.normal(0.0, 0.25, n).astype(np.float32) * np.exp(-45.0 * t)
        ) * env * 0.48
    elif k == "ding":
        n = int(0.55 * sr)
        t = np.arange(n, dtype=np.float32) / sr
        env = np.exp(-6.5 * t) * np.minimum(1.0, t / 0.003)
        sig = (
            0.65 * np.sin(2 * np.pi * 1046.5 * t)
            + 0.30 * np.sin(2 * np.pi * 1567.98 * t)
            + 0.18 * np.sin(2 * np.pi * 2093.0 * t)
        ) * env * 0.50
    elif k == "rimshot":
        n = int(0.68 * sr)
        sig = np.zeros(n, dtype=np.float32)
        for hit_t, dur, amp, freq in [
            (0.00, 0.10, 0.55, 220.0),
            (0.16, 0.10, 0.60, 260.0),
            (0.32, 0.34, 0.65, 580.0),
        ]:
            i0 = int(hit_t * sr)
            hl = min(int(dur * sr), n - i0)
            t = np.arange(hl, dtype=np.float32) / sr
            env = np.exp((-18.0 if hit_t < 0.3 else -9.0) * t)
            snare = np.sin(2 * np.pi * freq * np.exp(-4.0 * t) * t) * 0.45 + rng.normal(0.0, 0.45, hl)
            sig[i0 : i0 + hl] += snare.astype(np.float32) * env * amp
    elif k == "zap":
        # 0.24s sharp high-voltage crackle + descending electric buzz
        n = int(0.24 * sr)
        t = np.arange(n, dtype=np.float32) / sr
        freq = 950.0 * np.exp(-8.5 * t) + 120.0
        phase = 2.0 * np.pi * np.cumsum(freq) / sr
        buzz = 0.55 * np.sign(np.sin(phase)) + 0.35 * np.sin(2.0 * phase)
        crackle = rng.normal(0.0, 1.0, n).astype(np.float32) * (rng.random(n) > 0.72)
        env = np.exp(-12.0 * t) * np.minimum(1.0, t / 0.002)
        sig = (buzz * 0.45 + crackle * 0.55) * env * 0.55
    elif k == "stamp":
        # 0.26s heavy rubber stamp slam (90->38Hz sub-bass thump + crisp slap transient)
        n = int(0.26 * sr)
        t = np.arange(n, dtype=np.float32) / sr
        sub_f = 38.0 + 52.0 * np.exp(-26.0 * t)
        phase = 2.0 * np.pi * np.cumsum(sub_f) / sr
        thump = np.sin(phase) * np.exp(-11.0 * t)
        slap = rng.normal(0.0, 1.0, n).astype(np.float32) * np.exp(-42.0 * t)
        click = np.sin(2.0 * np.pi * 420.0 * t) * np.exp(-32.0 * t)
        env = np.minimum(1.0, t / 0.0015)
        sig = (thump * 0.72 + slap * 0.48 + click * 0.28) * env * 0.78
    elif k == "msg":
        # 0.16s crisp ascending dual-tone chat notification pop (660Hz -> 990Hz)
        n = int(0.16 * sr)
        t = np.arange(n, dtype=np.float32) / sr
        mid = n // 2
        sig = np.zeros(n, dtype=np.float32)
        t1 = t[:mid]
        sig[:mid] = np.sin(2.0 * np.pi * 660.0 * t1) * np.exp(-22.0 * t1) * np.minimum(1.0, t1 / 0.002)
        t2 = np.arange(n - mid, dtype=np.float32) / sr
        sig[mid:] = np.sin(2.0 * np.pi * 990.0 * t2) * np.exp(-20.0 * t2) * np.minimum(1.0, t2 / 0.002)
        sig *= 0.58
    elif k == "boing":
        # 0.34s playful rubbery pitch-bent spring twang
        n = int(0.34 * sr)
        t = np.arange(n, dtype=np.float32) / sr
        base_f = 190.0 + 185.0 * (1.0 - np.exp(-9.0 * t)) + 48.0 * np.sin(2.0 * np.pi * 16.0 * t) * np.exp(-3.5 * t)
        phase = 2.0 * np.pi * np.cumsum(base_f) / sr
        env = np.exp(-7.5 * t) * np.minimum(1.0, t / 0.003)
        sig = (0.72 * np.sin(phase) + 0.22 * np.sin(2.0 * phase)) * env * 0.58
    else:  # "pop"
        n = int(0.14 * sr)
        t = np.arange(n, dtype=np.float32) / sr
        freq = 320.0 + 780.0 * (t / 0.14)
        env = np.exp(-20.0 * t) * np.minimum(1.0, t / 0.002)
        sig = np.sin(2 * np.pi * freq * t) * env * 0.60

    return _write_mono_wav(sig, output_wav, sr)


def mix_reel_audio(
    voice_wav: Path,
    duration: float,
    sfx_events: Iterable[tuple[float, str]],
    mood: str,
    output_wav: Path,
) -> Path:
    """Mix voiceover track + ducked royalty-free music bed + timed SFX into crisp stereo WAV."""
    output_wav.parent.mkdir(parents=True, exist_ok=True)
    events = [(max(0.05, float(ts)), str(kind)) for ts, kind in sfx_events if kind and kind != "none"]

    with tempfile.TemporaryDirectory(prefix="kalu_mix_") as tmp:
        tmp_dir = Path(tmp)
        bed_wav = tmp_dir / "bed.wav"
        generate_upbeat_bed(bed_wav, duration + 0.5, mood=mood)

        # Build numpy stereo bed + SFX composite directly, then sidechain-duck around voice with ffmpeg
        inputs = ["-i", str(voice_wav), "-i", str(bed_wav)]
        filter_parts = [
            f"[0:a]aresample=44100,apad=whole_dur={duration:.3f},volume=1.35,asplit=2[voice_main][voice_sc]",
            f"[1:a]aresample=44100,atrim=0:{duration:.3f},asetpts=PTS-STARTPTS,volume=0.14[bed_raw]",
            "[bed_raw][voice_sc]sidechaincompress=threshold=0.03:ratio=4:attack=35:release=280[bed_duck]",
        ]

        mix_labels = ["[voice_main]", "[bed_duck]"]
        for idx, (ts, kind) in enumerate(events[:8]):
            sfx_p = tmp_dir / f"sfx_{idx}.wav"
            generate_sfx(kind, sfx_p)
            in_idx = 2 + idx
            inputs.extend(["-i", str(sfx_p)])
            delay_ms = int(round(ts * 1000))
            lbl = f"sfx{idx}"
            filter_parts.append(
                f"[{in_idx}:a]aresample=44100,adelay={delay_ms}|{delay_ms},volume=0.45[{lbl}]"
            )
            mix_labels.append(f"[{lbl}]")

        filter_parts.append(
            f"{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=first:normalize=0,"
            "alimiter=limit=0.92,aformat=sample_fmts=s16:channel_layouts=stereo[outa]"
        )

        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-loglevel",
                "error",
                *inputs,
                "-filter_complex",
                ";".join(filter_parts),
                "-map",
                "[outa]",
                "-t",
                f"{duration:.3f}",
                str(output_wav),
            ],
            check=True,
        )

    return output_wav
