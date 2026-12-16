"""ElevenLabs (primary with timestamps) + free Argentine Edge TTS fallback voice engine."""
from __future__ import annotations

import asyncio
import base64
import json
import os
import re
import subprocess
from pathlib import Path
from typing import Any

import requests

ELEVENLABS_BASE = "https://api.elevenlabs.io/v1"
DEFAULT_ELEVEN_VOICE_ID = "kIyh6OkdYnM02DNUILKo"
DEFAULT_EDGE_VOICE = "es-AR-TomasNeural"

SPEAKER_EDGE_PROFILES: dict[str, dict[str, str]] = {
    "kalu": {"voice": "es-AR-TomasNeural", "rate": "+12%", "pitch": "+2Hz"},
    "narrador": {"voice": "es-AR-TomasNeural", "rate": "+13%", "pitch": "+0Hz"},
    "cliente": {"voice": "es-UY-MateoNeural", "rate": "+10%", "pitch": "-3Hz"},
    "clienta": {"voice": "es-AR-ElenaNeural", "rate": "+10%", "pitch": "+1Hz"},
}

KALU_PHONE_RE = re.compile(r"\b3[\s\-]?7[\s\-]?5[\s\-]?1[\s\-]?3[\s\-]?4[\s\-]?5[\s\-]?9[\s\-]?0[\s\-]?9\b")
KALU_PHONE_SPOKEN = "tres, siete, cinco, uno; treinta y cuatro, cincuenta y nueve, cero nueve"
_PHONE_SEQ_NORM = ("tres", "siete", "cinco", "uno", "treinta", "y", "cuatro", "cincuenta", "y", "nueve", "cero", "nueve")


_INCH_FRACTIONS = {
    "1/2": "media pulgada",
    "3/4": "tres cuartos de pulgada",
    "1/4": "un cuarto de pulgada",
    "1/8": "un octavo de pulgada",
    "3/8": "tres octavos de pulgada",
    "5/8": "cinco octavos de pulgada",
    "7/8": "siete octavos de pulgada",
    "5/16": "cinco dieciseisavos de pulgada",
    "3/16": "tres dieciseisavos de pulgada",
}

_MIXED_INCH_RE = re.compile(
    r"\b(\d+)[\s\-]+(1/2|1/4|3/4|1/8|3/8|5/8|7/8)\s*(?:[\"”″]|pulgadas?|pulg\.?)",
    re.IGNORECASE,
)
_FRAC_INCH_RE = re.compile(
    r"\b(1/2|3/4|1/4|1/8|3/8|5/8|7/8|5/16|3/16)\s*(?:[\"”″]|pulgadas?|pulg\.?)",
    re.IGNORECASE,
)
_WHOLE_INCH_RE = re.compile(r"\b(\d+)\s*[\"”″]")
_MM_RE = re.compile(r"\b(\d+(?:[.,]\d+)?)\s*mm\b", re.IGNORECASE)


def format_measurements_for_tts(text: str) -> str:
    """Convert inch symbols/fractions (1/2\", 3/4\", etc.) and mm to natural Spanish speech."""
    def _mixed_repl(m: re.Match[str]) -> str:
        whole = int(m.group(1))
        frac = m.group(2)
        whole_word = "una pulgada" if whole == 1 else f"{whole} pulgadas"
        frac_tail = {
            "1/2": "y media",
            "1/4": "y cuarto",
            "3/4": "y tres cuartos",
            "1/8": "y un octavo",
            "3/8": "y tres octavos",
            "5/8": "y cinco octavos",
            "7/8": "y siete octavos",
        }.get(frac, f"y {frac}")
        return f"{whole_word} {frac_tail}"

    out = _MIXED_INCH_RE.sub(_mixed_repl, text)
    out = _FRAC_INCH_RE.sub(lambda m: _INCH_FRACTIONS.get(m.group(1), m.group(0)), out)
    out = _WHOLE_INCH_RE.sub(
        lambda m: "una pulgada" if m.group(1) == "1" else f"{m.group(1)} pulgadas",
        out,
    )
    out = _MM_RE.sub(r"\1 milímetros", out)
    return out


def format_phone_for_tts(text: str) -> str:
    """Format 3751-345909 so TTS reads 3-7-5-1 digit-by-digit and 34 59 09 in pairs."""
    return KALU_PHONE_RE.sub(KALU_PHONE_SPOKEN, text)


def format_text_for_tts(text: str) -> str:
    """Format phone numbers and inch/mm measurements for natural Argentine TTS pronunciation."""
    return format_measurements_for_tts(format_phone_for_tts(text))


def collapse_spoken_phone_words(words: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Collapse spoken 12-word phone sequence back into synced '3-7-5-1' + '34 59 09' subtitle tokens."""
    def _norm(tok: Any) -> str:
        return re.sub(r"[^\wáéíóúñ]+", "", str(tok or "").lower())

    out: list[dict[str, Any]] = []
    i = 0
    n = len(words)
    seq_len = len(_PHONE_SEQ_NORM)
    while i < n:
        if _norm(words[i].get("word")) == _PHONE_SEQ_NORM[0]:
            pos = i
            matched: list[int] = []
            while pos < n and len(matched) < seq_len:
                nw = _norm(words[pos].get("word"))
                if not nw:
                    pos += 1
                    continue
                if nw == _PHONE_SEQ_NORM[len(matched)]:
                    matched.append(pos)
                    pos += 1
                else:
                    break
            if len(matched) == seq_len:
                first_i = matched[0]
                uno_i = matched[3]
                treinta_i = matched[4]
                last_i = matched[11]
                last_raw = str(words[last_i].get("word", ""))
                m_trail = re.search(r"[.,;:!?]+$", last_raw)
                trail = m_trail.group(0) if m_trail else ""
                if not trail and pos < n and re.fullmatch(r"[.,;:!?]+", str(words[pos].get("word", "")).strip()):
                    trail = str(words[pos].get("word", "")).strip()
                    pos += 1
                out.append(
                    {
                        "word": "3-7-5-1",
                        "start": float(words[first_i]["start"]),
                        "end": float(words[uno_i]["end"]),
                    }
                )
                out.append(
                    {
                        "word": f"34 59 09{trail}",
                        "start": float(words[treinta_i]["start"]),
                        "end": float(words[last_i]["end"]),
                    }
                )
                i = pos
                continue
        out.append(words[i])
        i += 1
    return out


def _probe_wav_duration(wav_path: Path) -> float:
    import wave

    with wave.open(str(wav_path), "rb") as w:
        return w.getnframes() / float(w.getframerate())


def _mp3_to_wav(mp3_path: Path, wav_path: Path) -> Path:
    wav_path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-i",
            str(mp3_path),
            "-ar",
            "44100",
            "-ac",
            "1",
            "-sample_fmt",
            "s16",
            str(wav_path),
        ],
        check=True,
    )
    return wav_path


def _alignment_to_words(alignment: dict[str, Any]) -> list[dict[str, Any]]:
    chars = alignment.get("characters") or []
    starts = alignment.get("character_start_times_seconds") or []
    ends = alignment.get("character_end_times_seconds") or []
    words: list[dict[str, Any]] = []
    cur_chars: list[str] = []
    cur_start: float | None = None
    cur_end: float = 0.0

    for ch, st, en in zip(chars, starts, ends):
        if str(ch).isspace():
            if cur_chars and cur_start is not None:
                words.append(
                    {
                        "word": "".join(cur_chars),
                        "start": float(cur_start),
                        "end": max(float(cur_start) + 0.04, float(cur_end)),
                    }
                )
                cur_chars = []
                cur_start = None
        else:
            if cur_start is None:
                cur_start = float(st)
            cur_chars.append(str(ch))
            cur_end = float(en)

    if cur_chars and cur_start is not None:
        words.append(
            {
                "word": "".join(cur_chars),
                "start": float(cur_start),
                "end": max(float(cur_start) + 0.04, float(cur_end)),
            }
        )
    return words


def _interpolate_words(text: str, total_dur: float) -> list[dict[str, Any]]:
    tokens = [t for t in re.split(r"\s+", text.strip()) if t]
    if not tokens:
        return []
    weights = [max(1, len(re.sub(r"[^\wáéíóúñÁÉÍÓÚÑ]", "", t))) for t in tokens]
    total_w = float(sum(weights))
    cursor = 0.0
    words: list[dict[str, Any]] = []
    usable = max(0.2, total_dur - 0.06)
    for tok, w in zip(tokens, weights):
        dur = usable * (w / total_w)
        words.append({"word": tok, "start": round(cursor, 3), "end": round(cursor + dur, 3)})
        cursor += dur
    return words


def _find_elevenlabs_male_voice(api_key: str) -> str | None:
    try:
        resp = requests.get(
            f"{ELEVENLABS_BASE}/voices",
            headers={"xi-api-key": api_key},
            timeout=20,
        )
        if resp.status_code != 200:
            return None
        voices = resp.json().get("voices", [])
        for v in voices:
            labels = v.get("labels") or {}
            if str(labels.get("gender", "")).lower() == "male":
                return str(v["voice_id"])
        if voices:
            return str(voices[0]["voice_id"])
    except Exception:
        pass
    return None


def _synthesize_elevenlabs(text: str, out_wav: Path, api_key: str, voice_id: str) -> dict[str, Any]:
    url = f"{ELEVENLABS_BASE}/text-to-speech/{voice_id}/with-timestamps"
    headers = {"xi-api-key": api_key, "Content-Type": "application/json"}
    payload = {
        "text": text,
        "model_id": "eleven_multilingual_v2",
        "voice_settings": {
            "stability": 0.45,
            "similarity_boost": 0.78,
            "style": 0.35,
            "use_speaker_boost": True,
        },
    }
    resp = requests.post(url, headers=headers, json=payload, timeout=60)
    if resp.status_code == 404:
        print(f"Aviso ElevenLabs: voz {voice_id} devolvió HTTP 404; buscando voz masculina alternativa en tu cuenta...")
        alt_voice = _find_elevenlabs_male_voice(api_key)
        if alt_voice and alt_voice != voice_id:
            resp = requests.post(
                f"{ELEVENLABS_BASE}/text-to-speech/{alt_voice}/with-timestamps",
                headers=headers,
                json=payload,
                timeout=60,
            )

    if resp.status_code != 200:
        raise RuntimeError(f"ElevenLabs HTTP {resp.status_code}: {resp.text[:220]}")

    data = resp.json()
    audio_b64 = data.get("audio_base64")
    if not audio_b64:
        raise RuntimeError("ElevenLabs no devolvió audio_base64.")

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    mp3_tmp = out_wav.with_suffix(".eleven.mp3")
    mp3_tmp.write_bytes(base64.b64decode(audio_b64))
    _mp3_to_wav(mp3_tmp, out_wav)
    mp3_tmp.unlink(missing_ok=True)

    duration = _probe_wav_duration(out_wav)
    alignment = data.get("alignment") or data.get("normalized_alignment") or {}
    words = _alignment_to_words(alignment)
    if not words:
        words = _interpolate_words(text, duration)
    words = collapse_spoken_phone_words(words)

    return {
        "wav_path": out_wav,
        "duration": duration,
        "words": words,
        "provider": "elevenlabs",
    }


async def _edge_tts_stream(text: str, mp3_path: Path, voice: str, rate: str, pitch: str) -> list[dict[str, Any]]:
    import edge_tts

    try:
        comm = edge_tts.Communicate(text, voice=voice, rate=rate, pitch=pitch, boundary="WordBoundary")
    except TypeError:
        comm = edge_tts.Communicate(text, voice=voice, rate=rate, pitch=pitch)

    word_events: list[dict[str, Any]] = []
    mp3_path.parent.mkdir(parents=True, exist_ok=True)
    with open(mp3_path, "wb") as f:
        async for chunk in comm.stream():
            ctype = chunk.get("type")
            if ctype == "audio":
                f.write(chunk["data"])
            elif ctype == "WordBoundary":
                start_s = float(chunk.get("offset", 0)) / 10_000_000.0
                dur_s = max(0.05, float(chunk.get("duration", 1_500_000)) / 10_000_000.0)
                wtxt = str(chunk.get("text", "")).strip()
                if wtxt:
                    word_events.append(
                        {
                            "word": wtxt,
                            "start": round(start_s, 3),
                            "end": round(start_s + dur_s, 3),
                        }
                    )
    return word_events


def _synthesize_edge_tts(
    text: str,
    out_wav: Path,
    voice: str = DEFAULT_EDGE_VOICE,
    rate: str = "+9%",
    pitch: str = "+2Hz",
) -> dict[str, Any]:
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    mp3_tmp = out_wav.with_suffix(".edge.mp3")
    words = asyncio.run(_edge_tts_stream(text, mp3_tmp, voice=voice, rate=rate, pitch=pitch))
    _mp3_to_wav(mp3_tmp, out_wav)
    mp3_tmp.unlink(missing_ok=True)

    duration = _probe_wav_duration(out_wav)
    if not words:
        words = _interpolate_words(text, duration)
    else:
        # Clamp word ends within actual audio duration
        for w in words:
            w["start"] = min(w["start"], max(0.0, duration - 0.05))
            w["end"] = min(max(w["end"], w["start"] + 0.05), duration)
    words = collapse_spoken_phone_words(words)

    return {
        "wav_path": out_wav,
        "duration": duration,
        "words": words,
        "provider": "edge_tts",
    }


def synthesize_speech(
    text: str,
    out_wav: Path | str,
    voice_id: str | None = None,
    speaker: str = "kalu",
) -> dict[str, Any]:
    """Synthesize Argentine/Rioplatense speech with ElevenLabs (if configured) or Edge TTS speaker profiles."""
    clean_text = re.sub(r"\s+", " ", text).strip()
    spoken_text = format_text_for_tts(clean_text)
    out_path = Path(out_wav)
    speaker_key = (speaker or "kalu").strip().lower()
    prof = SPEAKER_EDGE_PROFILES.get(speaker_key, SPEAKER_EDGE_PROFILES["kalu"])

    force_free = os.environ.get("TTS_FORCE_FREE", "").strip().lower() in ("1", "true", "yes")
    eleven_key = "" if force_free else os.environ.get("ELEVENLABS_API_KEY", "").strip()
    eleven_voice = (voice_id or os.environ.get("ELEVENLABS_VOICE_ID", "").strip() or DEFAULT_ELEVEN_VOICE_ID)

    if eleven_key and speaker_key in ("kalu", "narrador"):
        try:
            return _synthesize_elevenlabs(spoken_text, out_path, eleven_key, eleven_voice)
        except Exception as exc:
            print(f"Aviso ElevenLabs ({exc}); usando fallback gratuito es-AR-TomasNeural...")

    try:
        res = _synthesize_edge_tts(
            spoken_text,
            out_path,
            voice=prof["voice"],
            rate=prof["rate"],
            pitch=prof["pitch"],
        )
        res["speaker"] = speaker_key
        res["voice_name"] = prof["voice"]
        return res
    except Exception as exc:
        if prof["voice"] != DEFAULT_EDGE_VOICE:
            print(f"Aviso voz {prof['voice']} ({exc}); usando fallback {DEFAULT_EDGE_VOICE} grave...")
            res = _synthesize_edge_tts(
                spoken_text,
                out_path,
                voice=DEFAULT_EDGE_VOICE,
                rate="+7%",
                pitch="-7Hz",
            )
            res["speaker"] = speaker_key
            res["voice_name"] = DEFAULT_EDGE_VOICE
            return res
        raise
