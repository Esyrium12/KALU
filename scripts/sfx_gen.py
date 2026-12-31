"""Generador determinista de SFX de taller y cama musical tensa (0 derechos de autor).

Genera WAVs en remotion/public/sfx/ y remotion/public/music/bed_tense.wav
usando síntesis matemática con numpy + wave (sin dependencias externas pagas).
"""
from __future__ import annotations

import math
import wave
from pathlib import Path

import numpy as np

SR = 44100
ROOT = Path(__file__).resolve().parent.parent
SFX_DIR = ROOT / "remotion" / "public" / "sfx"
MUSIC_DIR = ROOT / "remotion" / "public" / "music"


def _save_wav(path: Path, samples: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    clipped = np.clip(samples, -0.98, 0.98)
    pcm = (clipped * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def gen_whoosh() -> np.ndarray:
    dur = 0.24
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    rng = np.random.default_rng(101)
    noise = rng.normal(0, 1, len(t))
    # Band-limited sweep feel via moving average + sine carrier
    env = np.sin(math.pi * (t / dur)) ** 1.4
    sweep = np.sin(2 * math.pi * (180 + 900 * (t / dur)) * t) * 0.22
    kernel = np.ones(18) / 18.0
    filtered = np.convolve(noise, kernel, mode="same")
    return (filtered * 0.65 + sweep) * env * 0.65


def gen_tic() -> np.ndarray:
    dur = 0.08
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    env = np.exp(-t * 65.0)
    tone = np.sin(2 * math.pi * 1650 * t) * 0.6 + np.sin(2 * math.pi * 3300 * t) * 0.3
    return tone * env * 0.7


def gen_pop() -> np.ndarray:
    dur = 0.10
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    freq = 420 + 480 * np.exp(-t * 35.0)
    phase = 2 * math.pi * np.cumsum(freq) / SR
    env = np.exp(-t * 38.0)
    return np.sin(phase) * env * 0.7


def gen_golpe() -> np.ndarray:
    dur = 0.26
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    freq = 140 * np.exp(-t * 14.0) + 42.0
    phase = 2 * math.pi * np.cumsum(freq) / SR
    thud = np.sin(phase) * np.exp(-t * 13.0)
    rng = np.random.default_rng(202)
    click = rng.normal(0, 1, len(t)) * np.exp(-t * 90.0) * 0.35
    return (thud * 0.85 + click) * 0.85


def gen_siseo() -> np.ndarray:
    dur = 0.45
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    rng = np.random.default_rng(303)
    noise = rng.normal(0, 1, len(t))
    # High-pass feel: difference of samples
    hp = np.diff(noise, prepend=noise[0])
    env = np.sin(math.pi * (t / dur)) ** 0.7 * np.exp(-t * 2.2)
    return hp * env * 0.45


def gen_chispazo() -> np.ndarray:
    dur = 0.22
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    rng = np.random.default_rng(404)
    crackle = (rng.random(len(t)) > 0.96).astype(np.float32) * rng.uniform(-1, 1, len(t))
    buzz = np.sin(2 * math.pi * 2400 * t) * np.exp(-t * 22.0) * 0.35
    env = np.exp(-t * 14.0)
    return (crackle * 0.8 + buzz) * env * 0.75


def gen_music_bed(dur: float = 48.0) -> np.ndarray:
    """Cama electrónica sutil y tensa (pulso bajo + pad limpio), lista para ducking."""
    n = int(SR * dur)
    t = np.linspace(0, dur, n, endpoint=False)
    # Pulso a 112 BPM (~0.5357 s por beat)
    beat_hz = 112.0 / 60.0
    beat_phase = (t * beat_hz) % 1.0
    pulse_env = np.exp(-beat_phase * 7.5)
    bass = np.sin(2 * math.pi * 55.0 * t) * 0.45 * pulse_env
    # Sub-armónico suave en Re menor / La menor (55 Hz + 82.4 Hz + 110 Hz)
    pad = (
        np.sin(2 * math.pi * 110.0 * t) * 0.22
        + np.sin(2 * math.pi * 164.81 * t) * 0.14
        + np.sin(2 * math.pi * 220.0 * t) * 0.08
    )
    # Tick sutil cada corchea
    eighth_phase = (t * beat_hz * 2.0) % 1.0
    hat_env = np.exp(-eighth_phase * 45.0)
    rng = np.random.default_rng(505)
    hat = np.diff(rng.normal(0, 1, n), prepend=0) * hat_env * 0.05
    mix = bass + pad + hat
    # Fade in/out suave
    fade = int(SR * 0.5)
    mix[:fade] *= np.linspace(0, 1, fade)
    mix[-fade:] *= np.linspace(1, 0, fade)
    return mix * 0.55


def main() -> None:
    _save_wav(SFX_DIR / "whoosh.wav", gen_whoosh())
    _save_wav(SFX_DIR / "tic.wav", gen_tic())
    _save_wav(SFX_DIR / "pop.wav", gen_pop())
    _save_wav(SFX_DIR / "golpe.wav", gen_golpe())
    _save_wav(SFX_DIR / "siseo.wav", gen_siseo())
    _save_wav(SFX_DIR / "chispazo.wav", gen_chispazo())
    _save_wav(MUSIC_DIR / "bed_tense.wav", gen_music_bed(48.0))
    print("SFX y cama musical generados en remotion/public/.")


if __name__ == "__main__":
    main()
