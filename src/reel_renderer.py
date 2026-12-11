"""High-speed 1080x1920 animated Instagram Reels renderer for Ferretería KALU.

Composites real store interior backgrounds, the comical KALU mascot (6 poses with
voice-reactive comic bounce), transparent product cutouts, word-by-word kinetic
subtitles synced to ElevenLabs / Edge TTS audio, SFX, music bed, and a KALU CTA outro.
"""
from __future__ import annotations

import math
import os
import subprocess
import tempfile
import wave
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

from sfx_music import mix_reel_audio
from tts_engine import synthesize_speech

ROOT_DIR = Path(__file__).resolve().parent.parent
MASCOT_DIR = ROOT_DIR / "assets" / "mascot"
BACKGROUNDS_DIR = ROOT_DIR / "assets" / "backgrounds"
SCENES_DIR = ROOT_DIR / "assets" / "scenes"
LOGO_PATH = ROOT_DIR / "brand" / "logo_kalu.png"

FONT_EXTRABOLD = ROOT_DIR / "brand" / "fonts" / "Montserrat-ExtraBold.ttf"
FONT_BLACK = ROOT_DIR / "brand" / "fonts" / "Montserrat-Black.ttf"
FONT_BOLD = ROOT_DIR / "brand" / "fonts" / "Montserrat-Bold.ttf"
FONT_SEMIBOLD = ROOT_DIR / "brand" / "fonts" / "Montserrat-SemiBold.ttf"

VIDEO_W = 1080
VIDEO_H = 1920
FPS = 24
MIN_DURATION_SEC = 31.0
CLOSING_PAUSE_SEC = 1.0
CLOSING_OUTRO_SPOKEN = "¡Te esperamos!"
CLOSING_OUTRO_DISPLAY = "¡¡TE ESPERAMOS!!"
SCENE_OVERSCAN = 1.16
DEFAULT_SPARK_ORIGIN = (424.0, 1261.0)


def _font(path: Path, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    try:
        if path.exists():
            return ImageFont.truetype(str(path), size=size)
    except Exception:
        pass
    return ImageFont.load_default()


def _probe_media_duration(path: Path) -> float:
    proc = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return float(proc.stdout.strip())


def _concat_voice_segments(
    scene_wavs: list[Path],
    intro_silence: float,
    inter_pauses: list[float],
    tail_silence: float,
    out_wav: Path,
) -> float:
    sr = 44100
    parts: list[np.ndarray] = [np.zeros(int(round(intro_silence * sr)), dtype=np.int16)]
    for idx, wpath in enumerate(scene_wavs):
        with wave.open(str(wpath), "rb") as wf:
            frames = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16)
        parts.append(frames)
        if idx < len(inter_pauses):
            parts.append(np.zeros(int(round(inter_pauses[idx] * sr)), dtype=np.int16))
    parts.append(np.zeros(int(round(tail_silence * sr)), dtype=np.int16))

    merged = np.concatenate(parts)
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(merged.tobytes())
    return len(merged) / float(sr)


def _compute_rms_envelope(wav_path: Path, fps: int, total_frames: int) -> np.ndarray:
    with wave.open(str(wav_path), "rb") as wf:
        sr = wf.getframerate()
        pcm = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    env = np.zeros(total_frames, dtype=np.float32)
    step = sr / float(fps)
    for fi in range(total_frames):
        i0 = int(fi * step)
        i1 = min(len(pcm), int((fi + 1) * step))
        if i1 > i0:
            rms = float(np.sqrt(np.mean(pcm[i0:i1] ** 2)))
            env[fi] = min(1.0, rms * 4.5)
    return env


def _fit_cover(img: Image.Image, target_w: int, target_h: int) -> Image.Image:
    src = ImageOps.exif_transpose(img).convert("RGB")
    scale = max(target_w / src.width, target_h / src.height)
    nw, nh = int(round(src.width * scale)), int(round(src.height * scale))
    resized = src.resize((nw, nh), Image.Resampling.LANCZOS)
    left = (nw - target_w) // 2
    top = (nh - target_h) // 2
    return resized.crop((left, top, left + target_w, top + target_h))


def _pick_background(preferred_path: Path | None, seed: int, bg_mode: str | None = None) -> Image.Image:
    mode = (bg_mode or os.environ.get("REEL_BG_MODE", "studio")).strip().lower()
    studio_bgs: list[Path] = []
    store_bgs: list[Path] = []
    if BACKGROUNDS_DIR.exists():
        imgs = sorted(p for p in BACKGROUNDS_DIR.glob("*") if p.suffix.lower() in (".jpg", ".jpeg", ".png"))
        studio_bgs = [p for p in imgs if p.name.startswith("studio_")] + [p for p in imgs if p.name.startswith("default_")]
        store_bgs = [p for p in imgs if not p.name.startswith(("studio_", "default_"))]

    if mode == "store_photos":
        candidates = store_bgs or studio_bgs
    else:
        candidates = studio_bgs or store_bgs

    chosen = preferred_path if (preferred_path and preferred_path.exists()) else (candidates[seed % len(candidates)] if candidates else None)
    if chosen is not None:
        with Image.open(chosen) as bg_im:
            base = _fit_cover(bg_im, VIDEO_W, VIDEO_H)
            is_raw_store = mode == "store_photos" or chosen.name.startswith("store_")
            base = base.filter(ImageFilter.GaussianBlur(radius=2.6 if is_raw_store else 1.2))
    else:
        base = Image.new("RGB", (VIDEO_W, VIDEO_H), (30, 34, 44))

    # Gentle atmospheric contrast + bottom vignette so subtitles and character read effortlessly
    base = ImageEnhance.Brightness(base).enhance(0.90 if mode != "store_photos" else 0.84)
    overlay = Image.new("RGBA", (VIDEO_W, VIDEO_H), (0, 0, 0, 0))
    odraw = ImageDraw.Draw(overlay)
    # Top shadow for IG safe header
    for y in range(430):
        alpha = int(165 * (1.0 - y / 430.0))
        odraw.line([(0, y), (VIDEO_W, y)], fill=(14, 16, 22, alpha))
    # Subtle bottom shadow starting at y=1260 so lower stage reads cleanly without masking workshop action
    for y in range(1260, VIDEO_H):
        t = (y - 1260) / float(VIDEO_H - 1260)
        alpha = int(210 * (t ** 0.85))
        odraw.line([(0, y), (VIDEO_W, y)], fill=(12, 14, 20, alpha))

    combined = Image.alpha_composite(base.convert("RGBA"), overlay)
    return combined.convert("RGB")


def _load_mascot_poses() -> dict[str, Image.Image]:
    poses: dict[str, Image.Image] = {}
    for name in ("saludo", "explicando", "sorprendido", "risa", "mostrando", "cta"):
        p = MASCOT_DIR / f"{name}.png"
        if p.exists():
            with Image.open(p) as im:
                rgba = im.convert("RGBA")
                target_h = 800
                target_w = int(round(rgba.width * (target_h / rgba.height)))
                poses[name] = rgba.resize((target_w, target_h), Image.Resampling.LANCZOS)
    return poses


def _load_product_cutout(path: Path | None) -> tuple[Image.Image | None, Image.Image | None]:
    if not path or not path.exists():
        return None, None
    with Image.open(path) as im:
        rgba = im.convert("RGBA")
    rgba.thumbnail((470, 490), Image.Resampling.LANCZOS)

    # Radial glow spotlight behind product for crisp separation against store shelves
    gw, gh = 600, 600
    yy, xx = np.mgrid[0:gh, 0:gw]
    dist = np.sqrt(((xx - gw / 2.0) / (gw / 2.2)) ** 2 + ((yy - gh / 2.0) / (gh / 2.2)) ** 2)
    alpha_glow = np.clip(1.0 - dist, 0.0, 1.0) ** 2.1 * 185.0
    glow_arr = np.zeros((gh, gw, 4), dtype=np.uint8)
    glow_arr[:, :, 0] = 255
    glow_arr[:, :, 1] = 248
    glow_arr[:, :, 2] = 240
    glow_arr[:, :, 3] = alpha_glow.astype(np.uint8)
    glow = Image.fromarray(glow_arr, "RGBA")
    return rgba, glow


def _build_lower_stage_overlay() -> Image.Image:
    """Precompute grounded KALU dark lower-third stage + orange divider at y=1352 (pasted at y=1280)."""
    stage = Image.new("RGBA", (VIDEO_W, 640), (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(stage)
    # y=1280..1920 maps to local y=0..640 (gradient 1280..1365, orange divider y=1352, solid 1365..1920)
    for ly in range(0, 85):
        alpha = int(224 * (ly / 85.0))
        sdraw.line([(0, ly), (VIDEO_W, ly)], fill=(20, 23, 30, alpha))
    sdraw.rectangle([0, 85, VIDEO_W, 640], fill=(20, 23, 30, 232))
    sdraw.rounded_rectangle([70, 72, VIDEO_W - 70, 77], radius=2, fill=(255, 97, 0, 255))
    return stage


def _draw_centered_wrapped_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: Any,
    cx: int,
    y_top: int,
    max_w: int,
    fill: tuple[int, int, int],
    stroke_fill: tuple[int, int, int] = (12, 14, 20),
    stroke_width: int = 4,
    line_gap: int = 8,
) -> int:
    words = text.split()
    lines: list[str] = []
    cur = ""
    for w in words:
        cand = f"{cur} {w}".strip()
        bbox = draw.textbbox((0, 0), cand, font=font, stroke_width=stroke_width)
        if bbox[2] - bbox[0] <= max_w or not cur:
            cur = cand
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)

    y = y_top
    for ln in lines[:2]:
        bbox = draw.textbbox((0, 0), ln, font=font, stroke_width=stroke_width)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        draw.text(
            (cx - tw // 2, y),
            ln,
            font=font,
            fill=fill,
            stroke_width=stroke_width,
            stroke_fill=stroke_fill,
        )
        y += th + line_gap
    return y


def _build_subtitle_chunks(words: list[dict[str, Any]], max_words: int = 4) -> list[dict[str, Any]]:
    chunks: list[dict[str, Any]] = []
    for i in range(0, len(words), max_words):
        grp = words[i : i + max_words]
        chunks.append(
            {
                "words": grp,
                "start": float(grp[0]["start"]),
                "end": float(grp[-1]["end"]),
            }
        )
    return chunks


def _draw_karaoke_subtitles(
    img: Image.Image,
    chunk: dict[str, Any],
    t: float,
    font_sub: Any,
) -> None:
    """Draw bold mobile-readable subtitles with bright orange highlight pill on current spoken word."""
    words = chunk["words"]
    if not words:
        return
    draw = ImageDraw.Draw(img)

    gap = 18
    stroke_w = 5
    boxes = []
    total_w = 0
    max_h = 0
    for idx, w in enumerate(words):
        txt = str(w["word"]).upper()
        b = draw.textbbox((0, 0), txt, font=font_sub, stroke_width=stroke_w)
        tw, th = b[2] - b[0], b[3] - b[1]
        boxes.append((w, txt, tw, th, b[1]))
        total_w += tw + (gap if idx < len(words) - 1 else 0)
        max_h = max(max_h, th)

    # Wrap into 2 lines if wider than 900px safe zone
    if total_w > 880 and len(boxes) >= 3:
        split_at = (len(boxes) + 1) // 2
        lines = [boxes[:split_at], boxes[split_at:]]
    else:
        lines = [boxes]

    base_y = 1380
    line_step = max_h + 26
    for row_idx, row in enumerate(lines):
        row_w = sum(item[2] for item in row) + gap * max(0, len(row) - 1)
        x = (VIDEO_W - row_w) // 2
        y = base_y + row_idx * line_step
        for w, txt, tw, th, y_off in row:
            active = float(w["start"]) <= t <= float(w["end"]) + 0.08
            if active:
                draw.rounded_rectangle(
                    [x - 12, y - 6, x + tw + 12, y + th + 12],
                    radius=14,
                    fill=(255, 97, 0),
                )
                txt_fill = (255, 255, 255)
            else:
                txt_fill = (255, 255, 255)
            draw.text(
                (x, y - y_off + 2),
                txt,
                font=font_sub,
                fill=txt_fill,
                stroke_width=stroke_w,
                stroke_fill=(14, 16, 22),
            )
            x += tw + gap


def _draw_outro_card(
    mascot_cta: Image.Image | None,
    logo_large: Image.Image | None,
    progress_t: float,
    show_closing: bool = True,
) -> Image.Image:
    card = Image.new("RGB", (VIDEO_W, VIDEO_H), (24, 27, 34))
    draw = ImageDraw.Draw(card)
    # Orange accent stripes matching Ferretería KALU brand
    draw.rectangle([0, 0, VIDEO_W, 18], fill=(255, 97, 0))
    draw.rectangle([0, VIDEO_H - 18, VIDEO_W, VIDEO_H], fill=(255, 97, 0))

    f_big = _font(FONT_BLACK, 62)
    f_closing = _font(FONT_BLACK, 50)
    f_wa = _font(FONT_BLACK, 50)
    f_sm = _font(FONT_BOLD, 30)

    # High-contrast cream/orange emblem badge behind KALU logo
    draw.ellipse(
        [VIDEO_W // 2 - 96, 128, VIDEO_W // 2 + 96, 320],
        fill=(248, 246, 242),
        outline=(255, 97, 0),
        width=5,
    )
    if logo_large is not None:
        lg = logo_large.copy()
        lg.thumbnail((148, 148), Image.Resampling.LANCZOS)
        card.paste(lg, ((VIDEO_W - lg.width) // 2, 128 + (192 - lg.height) // 2), lg)

    if mascot_cta is not None:
        sc = min(1.0, 0.78 + 0.22 * min(1.0, progress_t * 3.0))
        mc = mascot_cta.resize((int(mascot_cta.width * 0.80 * sc), int(mascot_cta.height * 0.80 * sc)), Image.Resampling.LANCZOS)
        my_cta = 395
        card.paste(mc, ((VIDEO_W - mc.width) // 2, my_cta), mc)
        # Smoothly feather bottom 95px of mascot into card background (24, 27, 34)
        bottom_y = my_cta + mc.height
        fade_h = 95
        fade = Image.new("RGBA", (VIDEO_W, fade_h + 10), (0, 0, 0, 0))
        fdraw = ImageDraw.Draw(fade)
        for fy in range(fade_h):
            alpha = int(255 * (fy / float(fade_h)))
            fdraw.line([(0, fy), (VIDEO_W, fy)], fill=(24, 27, 34, alpha))
        fdraw.rectangle([0, fade_h, VIDEO_W, fade_h + 10], fill=(24, 27, 34, 255))
        card = Image.alpha_composite(card.convert("RGBA"), Image.new("RGBA", (VIDEO_W, VIDEO_H), (0, 0, 0, 0))).convert("RGB")
        card.paste(fade, (0, max(0, bottom_y - fade_h)), fade)
        draw = ImageDraw.Draw(card)

    _draw_centered_wrapped_text(
        draw,
        "CONSEGUILO EN FERRETERÍA KALU",
        f_big,
        VIDEO_W // 2,
        1115,
        920,
        fill=(255, 255, 255),
        stroke_width=0,
        line_gap=24,
    )

    # Orange WhatsApp pill (pure typography, zero emoji glyphs)
    draw.rounded_rectangle([140, 1345, VIDEO_W - 140, 1465], radius=28, fill=(255, 97, 0))
    wa_txt = "WHATSAPP  3751-345909"
    wb = draw.textbbox((0, 0), wa_txt, font=f_wa)
    draw.text(((VIDEO_W - (wb[2] - wb[0])) // 2, 1372), wa_txt, font=f_wa, fill=(255, 255, 255))

    if show_closing:
        sub_txt = CLOSING_OUTRO_DISPLAY
        sb = draw.textbbox((0, 0), sub_txt, font=f_closing)
        draw.text(((VIDEO_W - (sb[2] - sb[0])) // 2, 1496), sub_txt, font=f_closing, fill=(245, 197, 24))

    loc_txt = "Eldorado, Misiones · Seguinos para más tips y humor"
    lb = draw.textbbox((0, 0), loc_txt, font=f_sm)
    draw.text(((VIDEO_W - (lb[2] - lb[0])) // 2, 1575), loc_txt, font=f_sm, fill=(205, 212, 224))
    return card


def _resolve_scene_image(sc: dict[str, Any], idx: int, product: dict[str, Any] | None) -> Path | None:
    raw_scene = str(sc.get("scene_image") or "").strip()
    if raw_scene:
        cand = Path(raw_scene)
        if not cand.is_absolute():
            cand = ROOT_DIR / cand
        if cand.exists():
            return cand
    if product and product.get("id"):
        prod_id = str(product["id"]).strip()
        cand = SCENES_DIR / prod_id / f"scene_{idx + 1:02d}.jpg"
        if cand.exists():
            return cand
    return None


def _load_overscan_scene(path: Path) -> Image.Image:
    ow = int(round(VIDEO_W * SCENE_OVERSCAN))
    oh = int(round(VIDEO_H * SCENE_OVERSCAN))
    with Image.open(path) as im:
        overscan = _fit_cover(im, ow, oh)
    # Gentle top-edge darkening gradient so brand header & headlines pop without dimming workshop center
    grad_h = int(round(410 * SCENE_OVERSCAN))
    overlay = Image.new("RGBA", (ow, oh), (0, 0, 0, 0))
    odraw = ImageDraw.Draw(overlay)
    for y in range(grad_h):
        alpha = int(140 * (1.0 - y / float(grad_h)))
        odraw.line([(0, y), (ow, y)], fill=(14, 16, 22, alpha))
    return Image.alpha_composite(overscan.convert("RGBA"), overlay).convert("RGB")


def _render_scene_camera_frame(
    overscan_im: Image.Image,
    camera: str,
    sc_prog: float,
    t: float,
) -> tuple[Image.Image, tuple[int, int, int, int]]:
    ow, oh = overscan_im.size
    p = min(1.0, max(0.0, sc_prog))
    ease = 0.5 - 0.5 * math.cos(math.pi * p)

    cam = (camera or "push_in").strip().lower()
    if cam == "push_in":
        z = 1.03 + 0.11 * ease
        dx, dy = 0, int(round(-14 * ease))
    elif cam == "pull_back":
        z = 1.14 - 0.10 * ease
        dx, dy = 0, 0
    elif cam == "pan_right":
        z = 1.10
        dx, dy = int(round(-44 + 88 * ease)), -8
    elif cam == "pan_left":
        z = 1.10
        dx, dy = int(round(44 - 88 * ease)), -8
    elif cam == "action_shake":
        z = 1.08 + 0.05 * p
        dx = int(round(math.sin(t * 47.0) * 6.0 + math.cos(t * 73.0) * 3.0))
        dy = int(round(math.cos(t * 53.0) * 5.0)) + 74
    else:
        z = 1.05 + 0.07 * ease
        dx, dy = 0, 0

    cw = int(round(ow / z))
    ch = int(round(oh / z))
    x0 = max(0, min(ow - cw, (ow - cw) // 2 + dx))
    y0 = max(0, min(oh - ch, (oh - ch) // 2 + dy))
    cropped = overscan_im.crop((x0, y0, x0 + cw, y0 + ch)).resize((VIDEO_W, VIDEO_H), Image.Resampling.BILINEAR)
    return cropped, (x0, y0, cw, ch)


def _map_scene_point(pt_xy: tuple[float, float], crop_box: tuple[int, int, int, int]) -> tuple[float, float]:
    sx, sy = pt_xy
    x0, y0, cw, ch = crop_box
    mx = (sx * SCENE_OVERSCAN - x0) * (VIDEO_W / float(cw))
    my = (sy * SCENE_OVERSCAN - y0) * (VIDEO_H / float(ch))
    return mx, my


def _draw_motes(od: ImageDraw.ImageDraw, t: float, count: int = 18) -> None:
    for i in range(count):
        bx = 90 + ((i * 197 + 43) % (VIDEO_W - 180))
        phase = (t * (0.28 + (i % 5) * 0.06) + i * 0.17) % 1.0
        px = bx + math.sin(t * 1.4 + i) * 24.0
        py = 1230.0 - phase * 920.0
        r = 2.0 + (i % 3) * 1.1
        alpha = int(85 * math.sin(phase * math.pi))
        if alpha > 6:
            od.ellipse([px - r, py - r, px + r, py + r], fill=(255, 232, 185, alpha))


def _apply_live_vfx(
    frame: Image.Image,
    vfx_kind: str,
    t: float,
    sc_elapsed: float,
    origin_xy: tuple[float, float],
) -> Image.Image:
    kind = (vfx_kind or "none").strip().lower()
    if kind == "none":
        return frame

    overlay = Image.new("RGBA", (VIDEO_W, VIDEO_H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)

    if kind == "sparks":
        ox, oy = origin_xy
        pulse = 0.74 + 0.26 * math.sin(t * 38.0)
        r_out = int(round(88 * pulse))
        r_mid = int(round(48 * pulse))
        r_core = int(round(20 * pulse))
        od.ellipse([ox - r_out, oy - r_out, ox + r_out, oy + r_out], fill=(255, 112, 18, 46))
        od.ellipse([ox - r_mid, oy - r_mid, ox + r_mid, oy + r_mid], fill=(255, 188, 48, 92))
        od.ellipse([ox - r_core, oy - r_core, ox + r_core, oy + r_core], fill=(255, 250, 215, 175))

        grav = 760.0
        for i in range(55):
            life = 0.44 + (i % 7) * 0.08
            age = (sc_elapsed + i * 0.031) % life
            u = age / life
            age_prev = max(0.0, age - 0.034)
            if i % 6 == 0:
                angle = math.radians(128.0 + ((i * 29) % 34))
            else:
                angle = math.radians(160.0 + ((i * 137.508) % 58.0))
            speed = 420.0 + ((i * 97) % 540)
            px = ox + math.cos(angle) * speed * age
            py = oy + math.sin(angle) * speed * age + 0.5 * grav * age * age
            tx = ox + math.cos(angle) * speed * age_prev
            ty = oy + math.sin(angle) * speed * age_prev + 0.5 * grav * age_prev * age_prev
            fade = max(0.0, 1.0 - (u ** 1.35))
            if fade <= 0.04:
                continue
            if u < 0.28:
                col = (255, 252, 228, int(240 * fade))
            elif u < 0.65:
                col = (255, 192, 62, int(225 * fade))
            else:
                col = (255, 108, 18, int(185 * fade))
            od.line([(tx, ty), (px, py)], fill=col, width=3 if u < 0.5 else 2)
            if u < 0.45:
                rh = 2.0
                od.ellipse([px - rh, py - rh, px + rh, py + rh], fill=(255, 252, 228, int(215 * fade)))
        _draw_motes(od, t, count=12)
    elif kind == "impact_glow":
        if sc_elapsed < 0.90:
            fade = max(0.0, 1.0 - sc_elapsed / 0.90)
            cx, cy = int(VIDEO_W * 0.52), int(VIDEO_H * 0.54)
            r1 = int(round(120 + sc_elapsed * 220))
            r2 = int(round(65 + sc_elapsed * 120))
            od.ellipse([cx - r1, cy - r1, cx + r1, cy + r1], fill=(255, 210, 90, int(68 * fade)))
            od.ellipse([cx - r2, cy - r2, cx + r2, cy + r2], fill=(255, 246, 195, int(105 * fade)))
        _draw_motes(od, t, count=16)
    elif kind == "motes":
        _draw_motes(od, t, count=18)

    out = frame.copy()
    out.paste(overlay, (0, 0), overlay)
    return out


def render_animated_reel(
    script: dict[str, Any],
    product: dict[str, Any] | None,
    output_mp4: Path,
    cover_jpg: Path | None = None,
    background_path: Path | None = None,
    seed: int = 0,
) -> dict[str, Any]:
    """Render a >=30s 1080x1920 H.264 animated Reel MP4 with ElevenLabs/EdgeTTS voice, music, SFX & subtitles."""
    from reel_models import MODEL_RENDERERS, render_styled_reel

    vmodel = str(script.get("visual_model") or "").strip().lower()
    if vmodel in MODEL_RENDERERS:
        return render_styled_reel(
            script=script,
            product=product,
            output_mp4=output_mp4,
            cover_jpg=cover_jpg,
        )

    scenes = list(script.get("scenes") or [])
    if not scenes:
        raise ValueError("El guion no tiene escenas.")

    output_mp4 = Path(output_mp4)
    output_mp4.parent.mkdir(parents=True, exist_ok=True)
    if cover_jpg is None:
        cover_jpg = output_mp4.with_name(output_mp4.stem + "_portada.jpg")

    with tempfile.TemporaryDirectory(prefix="kalu_reel_build_") as tmp:
        tmp_dir = Path(tmp)

        # 1. Synthesize each scene's voiceover + exact word timings + final closing CTA after 1s pause
        scene_wavs: list[Path] = []
        scene_synth: list[dict[str, Any]] = []
        tts_providers: set[str] = set()
        for idx, sc in enumerate(scenes):
            w_out = tmp_dir / f"scene_{idx}.wav"
            res = synthesize_speech(sc["narration"], w_out)
            scene_wavs.append(res["wav_path"])
            scene_synth.append(res)
            tts_providers.add(str(res.get("provider", "edge_tts")))

        closing_res = synthesize_speech(CLOSING_OUTRO_SPOKEN, tmp_dir / "closing_outro.wav", speaker="kalu")
        tts_providers.add(str(closing_res.get("provider", "edge_tts")))

        intro_silence = 0.45
        base_inter = [0.22 for _ in range(max(0, len(scenes) - 1))]
        closing_pause = CLOSING_PAUSE_SEC
        closing_tail = 1.1

        spoken_sum = sum(r["duration"] for r in scene_synth) + float(closing_res["duration"])
        raw_total = intro_silence + spoken_sum + sum(base_inter) + closing_pause + closing_tail
        # Guarantee strictly >= 31.0 seconds (safe buffer over user's >=30s minimum) without altering closing_pause
        if raw_total < MIN_DURATION_SEC:
            deficit = MIN_DURATION_SEC - raw_total
            closing_tail += min(1.2, deficit * 0.4)
            rem = MIN_DURATION_SEC - (intro_silence + spoken_sum + sum(base_inter) + closing_pause + closing_tail)
            if rem > 0 and base_inter:
                add_per_gap = rem / float(len(base_inter))
                base_inter = [g + add_per_gap for g in base_inter]

        voice_merged = tmp_dir / "voice_merged.wav"
        total_dur = _concat_voice_segments(
            [*scene_wavs, closing_res["wav_path"]],
            intro_silence,
            [*base_inter, closing_pause],
            closing_tail,
            voice_merged,
        )

        # Map exact scene start/end times and shifted global word timestamps
        timeline_scenes: list[dict[str, Any]] = []
        sfx_events: list[tuple[float, str]] = []
        cursor = intro_silence
        for idx, (sc, res) in enumerate(zip(scenes, scene_synth)):
            sc_start = cursor
            sc_end = cursor + float(res["duration"])
            if sc.get("sfx") and sc["sfx"] != "none":
                sfx_ts = sc_start + (0.04 if sc["sfx"] != "rimshot" else max(0.25, float(res["duration"]) * 0.65))
                sfx_events.append((sfx_ts, str(sc["sfx"])))
            shifted_words = [
                {
                    "word": w["word"],
                    "start": sc_start + float(w["start"]),
                    "end": sc_start + float(w["end"]),
                }
                for w in res["words"]
            ]
            chunks = _build_subtitle_chunks(shifted_words, max_words=4)
            gap_after = base_inter[idx] if idx < len(base_inter) else 0.0
            scene_img_path = _resolve_scene_image(sc, idx, product)
            timeline_scenes.append(
                {
                    **sc,
                    "start": sc_start,
                    "end": sc_end + gap_after,
                    "chunks": chunks,
                    "scene_img_path": scene_img_path,
                    "overscan_im": None,
                }
            )
            cursor = sc_end + gap_after
        outro_start = cursor
        closing_start = outro_start + closing_pause

        # 2. Mix voice + royalty-free music bed + comic SFX
        final_audio = tmp_dir / "final_audio.wav"
        mix_reel_audio(
            voice_merged,
            total_dur,
            sfx_events,
            mood=str(script.get("mood", "upbeat")),
            output_wav=final_audio,
        )

        # 3. Preload visual assets once in RAM
        needs_fallback_bg = any(sc_item["scene_img_path"] is None for sc_item in timeline_scenes)
        bg_base = _pick_background(background_path, seed=seed)
        bg_zoomed = bg_base.resize((int(VIDEO_W * 1.07), int(VIDEO_H * 1.07)), Image.Resampling.LANCZOS)

        overscan_cache: dict[Path, Image.Image] = {}
        for sc_item in timeline_scenes:
            spath = sc_item["scene_img_path"]
            if spath is not None:
                if spath not in overscan_cache:
                    overscan_cache[spath] = _load_overscan_scene(spath)
                sc_item["overscan_im"] = overscan_cache[spath]

        mascot_poses = _load_mascot_poses()
        cutout_path = ROOT_DIR / product["cutout_path"] if (needs_fallback_bg and product and product.get("cutout_path")) else None
        prod_rgba, prod_glow = _load_product_cutout(cutout_path) if needs_fallback_bg else (None, None)

        logo_small = None
        logo_large = None
        if LOGO_PATH.exists():
            with Image.open(LOGO_PATH) as lg:
                base_lg = lg.convert("RGBA")
                logo_small = base_lg.copy()
                logo_small.thumbnail((68, 68), Image.Resampling.LANCZOS)
                logo_large = base_lg.copy()
                logo_large.thumbnail((156, 156), Image.Resampling.LANCZOS)

        stage_overlay = _build_lower_stage_overlay()
        f_badge = _font(FONT_EXTRABOLD, 26)
        f_headline = _font(FONT_BLACK, 46)
        f_sub_badge = _font(FONT_BOLD, 28)
        f_subtitle = _font(FONT_BLACK, 58)
        f_brand_top = _font(FONT_EXTRABOLD, 26)
        f_brand_sub = _font(FONT_SEMIBOLD, 20)

        total_frames = int(math.ceil(total_dur * FPS))
        rms_env = _compute_rms_envelope(voice_merged, FPS, total_frames)
        hook_badge = str(script.get("hook_badge", "FERRETERÍA KALU")).upper()
        cover_saved = False

        def _compose_scene_visual(sc_data: dict[str, Any], t_val: float, fi_idx: int) -> Image.Image:
            sc_el = max(0.0, t_val - sc_data["start"])
            sc_dur = max(0.5, sc_data["end"] - sc_data["start"])
            sc_p = min(1.0, sc_el / sc_dur)
            sp = min(1.0, sc_el / 0.28)
            eo = 1.0 - (1.0 - sp) ** 3

            overscan_im = sc_data.get("overscan_im")
            if overscan_im is not None:
                vis, crop_box = _render_scene_camera_frame(
                    overscan_im,
                    str(sc_data.get("camera", "push_in")),
                    sc_p,
                    t_val,
                )
                raw_origin = sc_data.get("spark_origin") or DEFAULT_SPARK_ORIGIN
                mapped_origin = _map_scene_point((float(raw_origin[0]), float(raw_origin[1])), crop_box)
                return _apply_live_vfx(vis, str(sc_data.get("vfx", "motes")), t_val, sc_el, mapped_origin)

            # Fallback composition (stylized studio background + KALU mascot + floating product cutout)
            prog = min(1.0, t_val / max(1.0, outro_start))
            z_w = int(round(VIDEO_W * (1.0 + 0.07 * (1.0 - prog))))
            z_h = int(round(VIDEO_H * (1.0 + 0.07 * (1.0 - prog))))
            crop_bg = ((bg_zoomed.width - z_w) // 2, (bg_zoomed.height - z_h) // 2)
            vis = bg_zoomed.crop((crop_bg[0], crop_bg[1], crop_bg[0] + z_w, crop_bg[1] + z_h)).resize(
                (VIDEO_W, VIDEO_H),
                Image.Resampling.BILINEAR,
            )

            show_prod = bool(sc_data.get("show_product")) and prod_rgba is not None
            if show_prod and prod_rgba is not None:
                p_scale = 0.78 + 0.22 * eo
                float_dy = int(round(math.sin(t_val * 2.8) * 14))
                if prod_glow is not None:
                    gx = 515 + (500 - prod_glow.width) // 2
                    gy = 495 + (510 - prod_glow.height) // 2 + float_dy
                    vis.paste(prod_glow, (gx, gy), prod_glow)

                pw = max(20, int(round(prod_rgba.width * p_scale)))
                ph = max(20, int(round(prod_rgba.height * p_scale)))
                p_res = prod_rgba.resize((pw, ph), Image.Resampling.BILINEAR)
                px = 515 + (500 - pw) // 2
                py = 505 + (510 - ph) // 2 + float_dy
                vis.paste(p_res, (px, py), p_res)

            pose_key = str(sc_data.get("pose", "saludo"))
            mascot_im = mascot_poses.get(pose_key) or mascot_poses.get("saludo")
            if mascot_im is not None:
                voice_amp = float(rms_env[min(fi_idx, len(rms_env) - 1)])
                pop_scale = 0.90 + 0.10 * eo + 0.03 * voice_amp
                mw = max(40, int(round(mascot_im.width * pop_scale)))
                mh = max(40, int(round(mascot_im.height * pop_scale)))
                m_cur = mascot_im.resize((mw, mh), Image.Resampling.BILINEAR)
                if voice_amp > 0.08:
                    tilt = math.sin(t_val * 14.0) * (1.8 * voice_amp)
                    m_cur = m_cur.rotate(tilt, resample=Image.Resampling.BILINEAR, expand=True)

                bounce_y = int(round(voice_amp * 20.0 + abs(math.sin(t_val * 3.0)) * 5.0))
                mx = 10 if show_prod else (VIDEO_W - m_cur.width) // 2
                my = (1395 - m_cur.height) - bounce_y + int((1.0 - eo) * 50)
                vis.paste(m_cur, (mx, my), m_cur)

            return _apply_live_vfx(vis, str(sc_data.get("vfx", "motes")), t_val, sc_el, (VIDEO_W * 0.5, VIDEO_H * 0.62))

        # 4. Stream RGB24 frames directly into FFmpeg H.264 encoder
        ff_cmd = [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-f",
            "rawvideo",
            "-vcodec",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            f"{VIDEO_W}x{VIDEO_H}",
            "-r",
            str(FPS),
            "-i",
            "-",
            "-i",
            str(final_audio),
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "21",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "128k",
            "-shortest",
            "-movflags",
            "+faststart",
            str(output_mp4),
        ]
        proc = subprocess.Popen(ff_cmd, stdin=subprocess.PIPE)
        assert proc.stdin is not None

        try:
            for fi in range(total_frames):
                t = fi / float(FPS)

                if t >= outro_start:
                    outro_p = min(1.0, (t - outro_start) / max(0.4, total_dur - outro_start))
                    frame = _draw_outro_card(
                        mascot_poses.get("cta"),
                        logo_large,
                        outro_p,
                        show_closing=(t >= closing_start),
                    )
                    proc.stdin.write(frame.tobytes())
                    continue

                # Pick active scene index
                active_idx = 0
                for s_idx, sc in enumerate(timeline_scenes):
                    if sc["start"] <= t <= sc["end"]:
                        active_idx = s_idx
                        break
                    if t < sc["start"]:
                        break
                    active_idx = s_idx
                active_sc = timeline_scenes[active_idx]

                sc_elapsed = max(0.0, t - active_sc["start"])
                spring = min(1.0, sc_elapsed / 0.28)
                ease_out = 1.0 - (1.0 - spring) ** 3

                frame = _compose_scene_visual(active_sc, t, fi)
                fade_dur = 0.35
                if active_idx > 0 and sc_elapsed < fade_dur:
                    prev_sc = timeline_scenes[active_idx - 1]
                    prev_frame = _compose_scene_visual(prev_sc, min(t, prev_sc["end"]), fi)
                    frame = Image.blend(prev_frame, frame, sc_elapsed / fade_dur)

                draw = ImageDraw.Draw(frame)

                # Progress bar at top
                draw.rectangle([0, 0, VIDEO_W, 10], fill=(34, 38, 48))
                draw.rectangle([0, 0, int(VIDEO_W * min(1.0, t / total_dur)), 10], fill=(255, 97, 0))

                # Top Brand Header Pill (inside Reels safe zone y >= 135) + bright logo emblem
                draw.rounded_rectangle([54, 138, 434, 232], radius=24, fill=(24, 27, 34), outline=(255, 97, 0), width=3)
                draw.ellipse([68, 146, 148, 226], fill=(248, 246, 242))
                if logo_small is not None:
                    frame.paste(
                        logo_small,
                        (68 + (80 - logo_small.width) // 2, 146 + (80 - logo_small.height) // 2),
                        logo_small,
                    )
                draw.text((164, 155), "FERRETERÍA", font=f_brand_top, fill=(255, 255, 255))
                draw.text((164, 186), "KALU · ELDORADO", font=f_brand_sub, fill=(245, 197, 24))

                # Hook Badge Pill on top-right (inside x <= 970 safe margin)
                hb = draw.textbbox((0, 0), hook_badge, font=f_badge)
                hb_w = min(490, (hb[2] - hb[0]) + 44)
                hx0 = VIDEO_W - 54 - hb_w
                draw.rounded_rectangle([hx0, 146, VIDEO_W - 54, 224], radius=24, fill=(255, 97, 0))
                draw.text((hx0 + 22, 168), hook_badge, font=f_badge, fill=(255, 255, 255))

                # Dynamic Scene Headline + Sub-badge Banner (y=260..420)
                slide_y = int(264 + (1.0 - ease_out) * 26)
                end_y = _draw_centered_wrapped_text(
                    draw,
                    active_sc["headline"],
                    f_headline,
                    VIDEO_W // 2,
                    slide_y,
                    920,
                    fill=(255, 255, 255),
                    stroke_width=4,
                )
                if active_sc.get("sub_badge"):
                    sb_txt = active_sc["sub_badge"]
                    sbb = draw.textbbox((0, 0), sb_txt, font=f_sub_badge)
                    sbw = min(840, (sbb[2] - sbb[0]) + 44)
                    sx0 = (VIDEO_W - sbw) // 2
                    draw.rounded_rectangle([sx0, end_y + 4, sx0 + sbw, end_y + 52], radius=16, fill=(245, 197, 24))
                    draw.text((sx0 + 22, end_y + 11), sb_txt, font=f_sub_badge, fill=(24, 27, 34))

                # Grounded KALU lower-third stage behind subtitles (y=1280..1920, divider at y=1352)
                frame.paste(stage_overlay, (0, 1280), stage_overlay)

                # Kinetic Karaoke Subtitles (y=1380+, continuously holding last chunk across micro-pauses)
                active_chunk = None
                for ch in active_sc["chunks"]:
                    if ch["start"] - 0.05 <= t <= ch["end"] + 0.22:
                        active_chunk = ch
                        break
                if active_chunk is None and active_sc["chunks"]:
                    past = [ch for ch in active_sc["chunks"] if ch["start"] - 0.05 <= t]
                    active_chunk = past[-1] if past else active_sc["chunks"][0]
                if active_chunk:
                    _draw_karaoke_subtitles(frame, active_chunk, t, f_subtitle)

                if not cover_saved and ((sc_elapsed >= 0.55 and t >= 1.2) or t >= 2.2):
                    cover_jpg.parent.mkdir(parents=True, exist_ok=True)
                    frame.save(cover_jpg, format="JPEG", quality=92, optimize=True)
                    cover_saved = True

                proc.stdin.write(frame.tobytes())
        finally:
            if proc.stdin:
                proc.stdin.close()
            ret = proc.wait()
            if ret != 0:
                raise RuntimeError(f"FFmpeg falló renderizando {output_mp4} (exit={ret})")

        if not cover_saved:
            bg_base.save(cover_jpg, format="JPEG", quality=90)

        final_dur = _probe_media_duration(output_mp4)
        return {
            "mp4_path": str(output_mp4),
            "cover_path": str(cover_jpg),
            "duration_sec": round(final_dur, 2),
            "size_bytes": output_mp4.stat().st_size,
            "tts_providers": sorted(tts_providers),
            "closing_pause_sec": closing_pause,
            "closing_start_sec": round(closing_start, 2),
        }
