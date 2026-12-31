"""Mezcla voz Edge TTS + SFX por evento + cama musical con ducking a -14 LUFS (pico <= -1 dBTP)."""
from __future__ import annotations

import argparse
import json
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np

SR = 44100
ROOT = Path(__file__).resolve().parent.parent
SFX_DIR = ROOT / "remotion" / "public" / "sfx"
MUSIC_PATH = ROOT / "remotion" / "public" / "music" / "bed_tense.wav"


def _load_wav(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as wf:
        pcm = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16)
    return pcm.astype(np.float32) / 32768.0


def _overlay(buf: np.ndarray, sfx: np.ndarray, start_sec: float, gain: float = 0.45) -> None:
    idx0 = int(round(start_sec * SR))
    if idx0 < 0 or idx0 >= len(buf):
        return
    n = min(len(sfx), len(buf) - idx0)
    buf[idx0 : idx0 + n] += sfx[:n] * gain


def mix_for_platform(ep_dir: Path, platform: str) -> Path:
    ep = json.loads((ep_dir / "episodio.json").read_text(encoding="utf-8"))
    tiempos = json.loads((ep_dir / f"tiempos_{platform}.json").read_text(encoding="utf-8"))

    voz = _load_wav(ep_dir / f"voz_{platform}.wav")
    total_len = len(voz)

    # Cama musical loop/recorte + ducking suave cuando habla la voz (-16 dB debajo de voz)
    bed_raw = _load_wav(MUSIC_PATH)
    if len(bed_raw) < total_len:
        reps = (total_len // len(bed_raw)) + 1
        bed = np.tile(bed_raw, reps)[:total_len]
    else:
        bed = bed_raw[:total_len].copy()

    # Envolvente de voz para ducking (-16 dB aprox = 0.15 cuando hay voz, 0.28 en pausas)
    win = int(0.08 * SR)
    abs_v = np.abs(voz)
    env = np.convolve(abs_v, np.ones(win) / win, mode="same")
    speaking = np.clip(env * 12.0, 0.0, 1.0)
    duck_gain = 0.24 - 0.11 * speaking
    bed *= duck_gain

    # Pista de SFX sincronizados
    sfx_buf = np.zeros(total_len, dtype=np.float32)
    whoosh = _load_wav(SFX_DIR / "whoosh.wav")
    tic = _load_wav(SFX_DIR / "tic.wav")
    pop = _load_wav(SFX_DIR / "pop.wav")
    golpe = _load_wav(SFX_DIR / "golpe.wav")

    for idx, esc_t in enumerate(tiempos["escenas"]):
        esc_spec = ep["escenas"][idx]
        if idx > 0:
            _overlay(sfx_buf, whoosh, esc_t["startSec"], gain=0.40)
        disp_sec = esc_t["disparoFrame"] / float(tiempos["fps"])
        if esc_spec.get("badge"):
            _overlay(sfx_buf, tic, disp_sec, gain=0.45)
        efectos_ids = {e["id"] for e in esc_spec.get("efectos", [])}
        if "check" in efectos_ids:
            _overlay(sfx_buf, pop, disp_sec, gain=0.50)
        if "cruz" in efectos_ids:
            _overlay(sfx_buf, golpe, disp_sec, gain=0.48)

    # Whoosh al entrar el cierre
    _overlay(sfx_buf, whoosh, tiempos["cierre"]["startSec"], gain=0.38)

    mixed = voz * 0.95 + bed + sfx_buf
    mixed = np.clip(mixed, -0.98, 0.98)

    out_m4a = ep_dir / f"audio_final_{platform}.m4a"
    with tempfile.TemporaryDirectory() as tmp:
        raw_wav = Path(tmp) / "raw_mix.wav"
        pcm = (mixed * 32767.0).astype(np.int16)
        with wave.open(str(raw_wav), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(SR)
            wf.writeframes(pcm.tobytes())

        # Normalización exacta EBU R128: -14 LUFS, pico <= -1.5 dBTP
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-v",
                "error",
                "-i",
                str(raw_wav),
                "-af",
                "loudnorm=I=-14:TP=-1.5:LRA=7",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-ar",
                str(SR),
                str(out_m4a),
            ],
            check=True,
        )

    print(f"[{platform}] Audio mezclado y normalizado: {out_m4a.name}")
    return out_m4a


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--episodio", required=True)
    parser.add_argument("--platform", choices=["instagram", "youtube", "both"], default="both")
    args = parser.parse_args()
    ep_dir = Path(args.episodio).resolve()
    platforms = ["instagram", "youtube"] if args.platform == "both" else [args.platform]
    for p in platforms:
        mix_for_platform(ep_dir, p)


if __name__ == "__main__":
    main()
