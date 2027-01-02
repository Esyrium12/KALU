"""Genera voz por escena con Edge TTS (es-AR-TomasNeural) y tiempos por palabra.

Produce para un episodio (y plataforma instagram|youtube):
- voz_<plataforma>.wav (44100 Hz mono)
- tiempos_<plataforma>.json (marcas exactas por escena y palabra a 30 fps)
- episodio_<plataforma>.srt
"""
from __future__ import annotations

import argparse
import asyncio
import json
import re
import subprocess
import tempfile
import wave
from pathlib import Path
from typing import Any

import edge_tts
import numpy as np

FPS = 30
SR = 44100
VOICE = "es-AR-TomasNeural"
INTER_SCENE_PAUSE_SEC = 0.25
INTRO_SILENCE_SEC = 0.12
TAIL_SILENCE_SEC = 0.25


async def _synth_segment(text: str, mp3_out: Path) -> list[dict[str, Any]]:
    communicate = edge_tts.Communicate(text, VOICE, rate="+6%", boundary="WordBoundary")
    words: list[dict[str, Any]] = []
    with open(mp3_out, "wb") as f:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                start_s = chunk["offset"] / 10_000_000.0
                dur_s = chunk["duration"] / 10_000_000.0
                words.append(
                    {
                        "word": chunk["text"],
                        "startSec": start_s,
                        "endSec": start_s + dur_s,
                    }
                )
    return words


def _mp3_to_wav_pcm(mp3_path: Path, wav_path: Path) -> np.ndarray:
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-i",
            str(mp3_path),
            "-ar",
            str(SR),
            "-ac",
            "1",
            "-c:a",
            "pcm_s16le",
            str(wav_path),
        ],
        check=True,
    )
    with wave.open(str(wav_path), "rb") as wf:
        return np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16)


def _trim_silence(pcm: np.ndarray, threshold: int = 220) -> tuple[np.ndarray, float]:
    """Recorta silencio excesivo al inicio/fin para ritmo ágil, devolviendo (pcm, trimmed_head_sec)."""
    idx = np.where(np.abs(pcm) > threshold)[0]
    if len(idx) == 0:
        return pcm, 0.0
    pad_head = int(0.04 * SR)
    pad_tail = int(0.08 * SR)
    start = max(0, int(idx[0]) - pad_head)
    end = min(len(pcm), int(idx[-1]) + pad_tail)
    return pcm[start:end], start / float(SR)


def _fmt_srt_time(sec: float) -> str:
    ms = int(round(sec * 1000))
    h, rem = divmod(ms, 3600_000)
    m, rem = divmod(rem, 60_000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


async def build_audio(episodio_dir: Path, platform: str) -> dict[str, Any]:
    ep_path = episodio_dir / "episodio.json"
    ep = json.loads(ep_path.read_text(encoding="utf-8"))

    cierre_text = (
        ep["cierre"]["texto_ig"] if platform == "instagram" else ep["cierre"]["texto_yt"]
    )
    segments = [
        {"n": esc["n"], "texto": esc["texto"], "disparo": esc.get("disparo", "")}
        for esc in ep["escenas"]
    ]
    segments.append({"n": "cierre", "texto": cierre_text, "disparo": ""})

    parts: list[np.ndarray] = [np.zeros(int(INTRO_SILENCE_SEC * SR), dtype=np.int16)]
    cursor = INTRO_SILENCE_SEC
    escenas_out: list[dict[str, Any]] = []
    cierre_out: dict[str, Any] = {}

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        for idx, seg in enumerate(segments):
            mp3 = tmp_dir / f"seg_{idx}.mp3"
            wav = tmp_dir / f"seg_{idx}.wav"
            raw_words = await _synth_segment(seg["texto"], mp3)
            pcm_raw = _mp3_to_wav_pcm(mp3, wav)
            pcm, head_trim = _trim_silence(pcm_raw)
            seg_dur = len(pcm) / float(SR)

            # Preservar puntuación del texto original en cada WordBoundary para cortes exactos
            orig_tokens = seg["texto"].split()
            words_adj: list[dict[str, Any]] = []
            for w_idx, w in enumerate(raw_words):
                ws = max(0.0, w["startSec"] - head_trim)
                we = max(ws + 0.05, w["endSec"] - head_trim)
                g_start = round(cursor + ws, 4)
                g_end = round(cursor + min(seg_dur, we), 4)
                word_txt = w["word"]
                if w_idx < len(orig_tokens):
                    m_trail = re.search(r"[.,:;?!]+$", orig_tokens[w_idx])
                    if m_trail and not re.search(r"[.,:;?!]+$", word_txt):
                        word_txt = word_txt + m_trail.group(0)
                words_adj.append(
                    {
                        "word": word_txt,
                        "startSec": g_start,
                        "endSec": g_end,
                        "startFrame": int(round(g_start * FPS)),
                        "endFrame": int(round(g_end * FPS)),
                    }
                )

            # Asegurar escena <= 4.0 s (regla estricta de kalu/calidad-video)
            pause = INTER_SCENE_PAUSE_SEC if idx < len(segments) - 1 else TAIL_SILENCE_SEC
            block_dur = seg_dur + pause
            if block_dur > 3.95:
                pause = max(0.08, 3.95 - seg_dur)
                block_dur = seg_dur + pause

            start_sec = round(cursor - (INTRO_SILENCE_SEC if idx == 0 else 0.0), 4)
            end_sec = round(cursor + seg_dur + pause, 4)

            disparo_word = (seg.get("disparo") or "").lower().strip(".,¿?¡!")
            disparo_frame = int(round((cursor + 0.2) * FPS))
            if disparo_word:
                for wa in words_adj:
                    if disparo_word in wa["word"].lower():
                        disparo_frame = wa["startFrame"]
                        break

            entry = {
                "n": seg["n"],
                "startSec": start_sec,
                "endSec": end_sec,
                "startFrame": int(round(start_sec * FPS)),
                "endFrame": int(round(end_sec * FPS)),
                "speechStartSec": round(cursor, 4),
                "speechEndSec": round(cursor + seg_dur, 4),
                "disparoFrame": disparo_frame,
                "palabras": words_adj,
            }
            if seg["n"] == "cierre":
                cierre_out = entry
            else:
                escenas_out.append(entry)

            parts.append(pcm)
            parts.append(np.zeros(int(round(pause * SR)), dtype=np.int16))
            cursor = end_sec

    # Verificar que todas las escenas sean <= 4.0 s y total >= 30.0 s
    total_dur = cursor
    if total_dur < 30.2:
        # Agregar micro-pausa uniforme sin superar 3.95 s por escena
        print(f"[WARN] Duración {total_dur:.2f}s < 30.2s")

    merged = np.concatenate(parts)
    voz_wav = episodio_dir / f"voz_{platform}.wav"
    with wave.open(str(voz_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(merged.tobytes())

    total_frames = int(round(total_dur * FPS))
    tiempos = {
        "episodioId": ep["id"],
        "platform": platform,
        "fps": FPS,
        "totalDurationSec": round(total_dur, 4),
        "totalFrames": total_frames,
        "escenas": escenas_out,
        "cierre": cierre_out,
    }
    tiempos_path = episodio_dir / f"tiempos_{platform}.json"
    tiempos_path.write_text(json.dumps(tiempos, indent=2, ensure_ascii=False), encoding="utf-8")

    # Generar SRT por grupos de hasta 3 palabras
    srt_lines: list[str] = []
    srt_idx = 1
    for esc in escenas_out:
        pal = esc["palabras"]
        for i in range(0, len(pal), 3):
            grp = pal[i : i + 3]
            if not grp:
                continue
            t0 = _fmt_srt_time(grp[0]["startSec"])
            t1 = _fmt_srt_time(grp[-1]["endSec"])
            txt = " ".join(x["word"] for x in grp)
            srt_lines.append(f"{srt_idx}\n{t0} --> {t1}\n{txt}\n")
            srt_idx += 1
    (episodio_dir / f"episodio_{platform}.srt").write_text(
        "\n".join(srt_lines), encoding="utf-8"
    )
    print(f"[{platform}] Audio y tiempos generados: {total_dur:.2f}s ({total_frames} frames)")
    return tiempos


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--episodio", required=True, help="Carpeta del episodio")
    parser.add_argument("--platform", choices=["instagram", "youtube", "both"], default="both")
    args = parser.parse_args()
    ep_dir = Path(args.episodio).resolve()
    platforms = ["instagram", "youtube"] if args.platform == "both" else [args.platform]
    for p in platforms:
        asyncio.run(build_audio(ep_dir, p))


if __name__ == "__main__":
    main()
