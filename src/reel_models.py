"""Five distinct 24fps animated Instagram Reels models for Ferretería KALU.

Provides modular motion-graphics templates tailored per Reel format:
- blueprint_curioso : Technical blueprint HUD, ticking ms race & live circuit leak demo
- tutorial_cards    : Warm editorial cards, persistent step bar, protractor angle & wall demo
- sketch_chat       : Dual-voice scrolling WhatsApp/counter chat with blurred photo & equalizer
- comic_strip       : Rotating Pop-Art comic panels, speed-lines, double voice & !JAJA! burst
- mito_realidad     : Split Myth vs Reality, slamming MITO FALSO stamp, radar sensor & savings bars
"""
from __future__ import annotations

import functools
import math
import re
import subprocess
import tempfile
import wave
from pathlib import Path
from typing import Any, Callable

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

from reel_renderer import CLOSING_OUTRO_DISPLAY, CLOSING_OUTRO_SPOKEN, CLOSING_PAUSE_SEC
from sfx_music import mix_reel_audio
from tts_engine import synthesize_speech

ROOT_DIR = Path(__file__).resolve().parent.parent
MASCOT_DIR = ROOT_DIR / "assets" / "mascot"
LOGO_PATH = ROOT_DIR / "brand" / "logo_kalu.png"

FONT_BLACK = ROOT_DIR / "brand" / "fonts" / "Montserrat-Black.ttf"
FONT_EXTRABOLD = ROOT_DIR / "brand" / "fonts" / "Montserrat-ExtraBold.ttf"
FONT_BOLD = ROOT_DIR / "brand" / "fonts" / "Montserrat-Bold.ttf"
FONT_SEMIBOLD = ROOT_DIR / "brand" / "fonts" / "Montserrat-SemiBold.ttf"

VIDEO_W = 1080
VIDEO_H = 1920
FPS = 24
MIN_DURATION_SEC = 31.0

MODEL_RENDERERS: set[str] = {
    "blueprint_curioso",
    "tutorial_cards",
    "sketch_chat",
    "comic_strip",
    "mito_realidad",
}

_PILLOW_EMOJI_RE = re.compile(r"[\U00010000-\U0010ffff\u2600-\u27bf\ufe0f]+")


def _safe_text(text: Any) -> str:
    return re.sub(r"\s{2,}", " ", _PILLOW_EMOJI_RE.sub("", str(text or ""))).strip()


@functools.lru_cache(maxsize=64)
def _font(path: Path, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    try:
        if path.exists():
            return ImageFont.truetype(str(path), size=size)
    except Exception:
        pass
    return ImageFont.load_default()


def _clamp01(x: float) -> float:
    return 0.0 if x <= 0.0 else (1.0 if x >= 1.0 else x)


def _ease_out_cubic(x: float) -> float:
    p = _clamp01(x)
    return 1.0 - (1.0 - p) ** 3


def _ease_in_out(x: float) -> float:
    p = _clamp01(x)
    return 0.5 - 0.5 * math.cos(math.pi * p)


def _ease_out_back(x: float, s: float = 1.70158) -> float:
    p = _clamp01(x)
    t = p - 1.0
    return 1.0 + t * t * ((s + 1.0) * t + s)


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


def _build_subtitle_chunks(words: list[dict[str, Any]], max_words: int = 4) -> list[dict[str, Any]]:
    chunks: list[dict[str, Any]] = []
    for i in range(0, len(words), max_words):
        grp = words[i : i + max_words]
        chunks.append({"words": grp, "start": float(grp[0]["start"]), "end": float(grp[-1]["end"])})
    return chunks


def _wrap_lines(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: Any,
    max_w: int,
    max_lines: int = 3,
    stroke_width: int = 0,
) -> list[str]:
    clean = _safe_text(text)
    if not clean:
        return []
    words = clean.split()
    lines: list[str] = []
    cur = ""
    for w in words:
        cand = f"{cur} {w}".strip()
        bbox = draw.textbbox((0, 0), cand, font=font, stroke_width=stroke_width)
        if (bbox[2] - bbox[0]) <= max_w or not cur:
            cur = cand
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines[:max_lines]


def _draw_centered_wrapped(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: Any,
    cx: int,
    y_top: int,
    max_w: int,
    fill: tuple[int, int, int],
    stroke_fill: tuple[int, int, int] = (12, 14, 20),
    stroke_width: int = 0,
    line_gap: int = 8,
    max_lines: int = 2,
) -> int:
    lines = _wrap_lines(draw, text, font, max_w, max_lines=max_lines, stroke_width=stroke_width)
    y = y_top
    for ln in lines:
        b = draw.textbbox((0, 0), ln, font=font, stroke_width=stroke_width)
        tw = b[2] - b[0]
        th = b[3] - b[1]
        draw.text(
            (cx - tw // 2, y - b[1]),
            ln,
            font=font,
            fill=fill,
            stroke_width=stroke_width,
            stroke_fill=stroke_fill if stroke_width > 0 else None,
        )
        y += th + line_gap
    return y


# ---------------------------------------------------------------------------
# Crisp Custom Vector Icons (zero Unicode emojis in PIL text)
# ---------------------------------------------------------------------------
def _draw_icon_check(draw: ImageDraw.ImageDraw, cx: int, cy: int, r: int, bg=(22, 163, 74), fg=(255, 255, 255)) -> None:
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=bg)
    p1 = (cx - int(r * 0.44), cy + int(r * 0.04))
    p2 = (cx - int(r * 0.12), cy + int(r * 0.36))
    p3 = (cx + int(r * 0.46), cy - int(r * 0.32))
    draw.line([p1, p2, p3], fill=fg, width=max(3, int(r * 0.24)), joint="curve")


def _draw_icon_cross(draw: ImageDraw.ImageDraw, cx: int, cy: int, r: int, bg=(220, 38, 38), fg=(255, 255, 255)) -> None:
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=bg)
    d = int(r * 0.40)
    w = max(3, int(r * 0.22))
    draw.line([(cx - d, cy - d), (cx + d, cy + d)], fill=fg, width=w)
    draw.line([(cx - d, cy + d), (cx + d, cy - d)], fill=fg, width=w)


def _draw_icon_bolt(draw: ImageDraw.ImageDraw, cx: int, cy: int, size: int, fill=(250, 204, 21), outline=None) -> None:
    s = size
    pts = [
        (cx + int(s * 0.10), cy - s),
        (cx - int(s * 0.58), cy + int(s * 0.12)),
        (cx - int(s * 0.05), cy + int(s * 0.12)),
        (cx - int(s * 0.18), cy + s),
        (cx + int(s * 0.58), cy - int(s * 0.10)),
        (cx + int(s * 0.06), cy - int(s * 0.10)),
    ]
    draw.polygon(pts, fill=fill, outline=outline)


def _draw_icon_sparkle(draw: ImageDraw.ImageDraw, cx: int, cy: int, r: int, fill=(250, 204, 21)) -> None:
    ir = max(3, int(r * 0.30))
    pts = [
        (cx, cy - r),
        (cx + ir, cy - ir),
        (cx + r, cy),
        (cx + ir, cy + ir),
        (cx, cy + r),
        (cx - ir, cy + ir),
        (cx - r, cy),
        (cx - ir, cy - ir),
    ]
    draw.polygon(pts, fill=fill)


def _draw_icon_clock(draw: ImageDraw.ImageDraw, cx: int, cy: int, r: int, col=(56, 189, 248), t_angle: float = 0.0) -> None:
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=col, width=max(3, r // 6))
    hx = cx + math.cos(-math.pi / 2 + t_angle * 0.3) * (r * 0.48)
    hy = cy + math.sin(-math.pi / 2 + t_angle * 0.3) * (r * 0.48)
    mx = cx + math.cos(-math.pi / 2 + t_angle * 1.8) * (r * 0.72)
    my = cy + math.sin(-math.pi / 2 + t_angle * 1.8) * (r * 0.72)
    draw.line([(cx, cy), (hx, hy)], fill=col, width=max(2, r // 7))
    draw.line([(cx, cy), (mx, my)], fill=col, width=max(2, r // 9))


# ---------------------------------------------------------------------------
# Pre-baked Fast Shadow / Glow / Cutout Assets
# ---------------------------------------------------------------------------
def _bake_shadow_card(
    w: int,
    h: int,
    radius: int = 28,
    fill: tuple[int, int, int, int] = (255, 255, 255, 255),
    outline: tuple[int, int, int, int] | None = None,
    outline_w: int = 0,
    shadow_offset: tuple[int, int] = (0, 12),
    shadow_blur: int = 14,
    shadow_alpha: int = 75,
) -> Image.Image:
    pad = shadow_blur * 2 + max(abs(shadow_offset[0]), abs(shadow_offset[1])) + 4
    cw, ch = w + pad * 2, h + pad * 2
    sh = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sx0 = pad + shadow_offset[0]
    sy0 = pad + shadow_offset[1]
    sd.rounded_rectangle([sx0, sy0, sx0 + w, sy0 + h], radius=radius, fill=(10, 12, 18, shadow_alpha))
    if shadow_blur > 0:
        sh = sh.filter(ImageFilter.GaussianBlur(radius=shadow_blur))
    cd = ImageDraw.Draw(sh)
    cd.rounded_rectangle(
        [pad, pad, pad + w, pad + h],
        radius=radius,
        fill=fill,
        outline=outline,
        width=outline_w,
    )
    return sh


def _bake_radial_glow(size: int, rgb: tuple[int, int, int], max_alpha: int = 165) -> Image.Image:
    yy, xx = np.mgrid[0:size, 0:size]
    c = size / 2.0
    dist = np.sqrt(((xx - c) / (size / 2.0)) ** 2 + ((yy - c) / (size / 2.0)) ** 2)
    alpha = (np.clip(1.0 - dist, 0.0, 1.0) ** 2.0) * float(max_alpha)
    arr = np.zeros((size, size, 4), dtype=np.uint8)
    arr[:, :, 0] = rgb[0]
    arr[:, :, 1] = rgb[1]
    arr[:, :, 2] = rgb[2]
    arr[:, :, 3] = alpha.astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def _load_logo(max_size: int = 62) -> Image.Image | None:
    if not LOGO_PATH.exists():
        return None
    with Image.open(LOGO_PATH) as im:
        rgba = im.convert("RGBA")
        rgba.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
        return rgba


def _load_cutout(product: dict[str, Any] | None, max_wh: tuple[int, int] = (460, 460)) -> Image.Image | None:
    if not product or not product.get("cutout_path"):
        return None
    p = Path(str(product["cutout_path"]))
    if not p.is_absolute():
        p = ROOT_DIR / p
    if not p.exists():
        return None
    with Image.open(p) as im:
        rgba = im.convert("RGBA")
        rgba.thumbnail(max_wh, Image.Resampling.LANCZOS)
        return rgba


def _load_mascot_dict() -> dict[str, Image.Image]:
    out: dict[str, Image.Image] = {}
    for pose in ("saludo", "explicando", "sorprendido", "risa", "mostrando", "cta"):
        p = MASCOT_DIR / f"{pose}.png"
        if p.exists():
            with Image.open(p) as im:
                out[pose] = im.convert("RGBA")
    return out


def _paste_centered_scaled(frame: Image.Image, rgba: Image.Image, cx: int, cy: int, scale: float) -> None:
    if scale <= 0.02:
        return
    nw = max(8, int(round(rgba.width * scale)))
    nh = max(8, int(round(rgba.height * scale)))
    resized = rgba if (nw == rgba.width and nh == rgba.height) else rgba.resize((nw, nh), Image.Resampling.BILINEAR)
    frame.paste(resized, (cx - nw // 2, cy - nh // 2), resized)


def _draw_mascot_circle_avatar(
    frame: Image.Image,
    draw: ImageDraw.ImageDraw,
    mascot_rgba: Image.Image | None,
    cx: int,
    cy: int,
    radius: int,
    bg_fill: tuple[int, int, int] = (30, 36, 48),
    border_fill: tuple[int, int, int] = (255, 97, 0),
    border_w: int = 5,
) -> None:
    draw.ellipse([cx - radius, cy - radius, cx + radius, cy + radius], fill=bg_fill, outline=border_fill, width=border_w)
    if mascot_rgba is None:
        return
    inner_r = max(12, radius - border_w)
    # Focus head & upper torso cleanly inside circle
    crop_w = int(mascot_rgba.width * 0.80)
    crop_x = (mascot_rgba.width - crop_w) // 2
    crop_h = min(mascot_rgba.height, int(crop_w * 1.0))
    head = mascot_rgba.crop((crop_x, 0, crop_x + crop_w, crop_h)).resize((inner_r * 2, inner_r * 2), Image.Resampling.BILINEAR)
    mask = Image.new("L", (inner_r * 2, inner_r * 2), 0)
    md = ImageDraw.Draw(mask)
    md.ellipse([0, 0, inner_r * 2 - 1, inner_r * 2 - 1], fill=255)
    head_alpha = Image.composite(head.getchannel("A"), Image.new("L", (inner_r * 2, inner_r * 2), 0), mask)
    frame.paste(head, (cx - inner_r, cy - inner_r), head_alpha)


# ---------------------------------------------------------------------------
# Common HUD & Subtitles (strictly inside safe zone y=115..1630, x=54..985)
# ---------------------------------------------------------------------------
def _draw_hud_header(
    frame: Image.Image,
    draw: ImageDraw.ImageDraw,
    logo_small: Image.Image | None,
    hook_badge: str,
    t: float,
    total_dur: float,
    accent: tuple[int, int, int],
    light_mode: bool = False,
    platform: str = "instagram",
) -> None:
    track_col = (224, 214, 198) if light_mode else (32, 38, 52)
    draw.rectangle([0, 0, VIDEO_W, 10], fill=track_col)
    draw.rectangle([0, 0, int(VIDEO_W * _clamp01(t / max(0.5, total_dur))), 10], fill=accent)

    # Top-left KALU identity pill (x=54..432, y=118..204)
    pill_bg = (255, 255, 255) if light_mode else (19, 25, 38)
    title_col = (24, 27, 34) if light_mode else (255, 255, 255)
    sub_col = (210, 74, 0) if light_mode else (250, 204, 21)
    draw.rounded_rectangle([54, 118, 434, 204], radius=22, fill=pill_bg, outline=accent, width=3)
    draw.ellipse([66, 126, 138, 198], fill=(248, 246, 242), outline=accent if light_mode else None, width=2 if light_mode else 0)
    if logo_small is not None:
        frame.paste(logo_small, (66 + (72 - logo_small.width) // 2, 126 + (72 - logo_small.height) // 2), logo_small)
    draw.text((152, 132), "FERRETERÍA", font=_font(FONT_EXTRABOLD, 23), fill=title_col)
    sub_txt = "CONSEJOS DE FERRETERÍA" if platform == "youtube_shorts" else "KALU · ELDORADO"
    draw.text((152, 161), sub_txt, font=_font(FONT_SEMIBOLD, 16 if platform == "youtube_shorts" else 18), fill=sub_col)

    # Top-right hook badge pill (safely <= x=980)
    badge = _safe_text(hook_badge).upper()[:24]
    f_b = _font(FONT_EXTRABOLD, 23)
    bb = draw.textbbox((0, 0), badge, font=f_b)
    bw = min(460, (bb[2] - bb[0]) + 42)
    bx0 = 982 - bw
    draw.rounded_rectangle([bx0, 124, 982, 198], radius=22, fill=accent)
    draw.text((bx0 + (bw - (bb[2] - bb[0])) // 2, 146), badge, font=f_b, fill=(255, 255, 255))


def _draw_model_subtitles(
    frame: Image.Image,
    chunk: dict[str, Any] | None,
    t: float,
    pill_fill: tuple[int, int, int] = (255, 97, 0),
    speaker: str = "kalu",
    light_mode: bool = False,
) -> None:
    if not chunk or not chunk.get("words"):
        return
    draw = ImageDraw.Draw(frame)
    font_sub = _font(FONT_BLACK, 48)
    words = chunk["words"]
    gap = 15
    stroke_w = 5

    boxes = []
    total_w = 0
    max_h = 0
    for idx, w in enumerate(words):
        txt = _safe_text(w["word"]).upper()
        if not txt:
            continue
        b = draw.textbbox((0, 0), txt, font=font_sub, stroke_width=stroke_w)
        tw, th = b[2] - b[0], b[3] - b[1]
        boxes.append((w, txt, tw, th, b[1]))
        total_w += tw + (gap if idx < len(words) - 1 else 0)
        max_h = max(max_h, th)

    if not boxes:
        return

    if total_w > 860 and len(boxes) >= 3:
        split_at = (len(boxes) + 1) // 2
        lines = [boxes[:split_at], boxes[split_at:]]
    else:
        lines = [boxes]

    # Subtle speaker tag just above subtitles when multi-speaker comedy active
    base_y = 1445
    if speaker in ("cliente", "clienta"):
        lbl = "CLIENTE"
        f_tag = _font(FONT_EXTRABOLD, 20)
        tb = draw.textbbox((0, 0), lbl, font=f_tag)
        tw_tag = (tb[2] - tb[0]) + 28
        tx0 = 510 - tw_tag // 2
        draw.rounded_rectangle([tx0, base_y - 42, tx0 + tw_tag, base_y - 12], radius=10, fill=(56, 189, 248))
        draw.text((tx0 + 14, base_y - 38), lbl, font=f_tag, fill=(14, 20, 30))

    line_step = max_h + 22
    # Clean readable backdrop bar in light_mode so white stroke subs always pop
    if light_mode:
        block_h = len(lines) * line_step + 22
        draw.rounded_rectangle([54, base_y - 16, 986, base_y - 16 + block_h], radius=24, fill=(28, 32, 42))

    for r_idx, row in enumerate(lines):
        row_w = sum(it[2] for it in row) + gap * max(0, len(row) - 1)
        x = 520 - row_w // 2
        y = base_y + r_idx * line_step
        for w, txt, tw, th, y_off in row:
            active = float(w["start"]) <= t <= float(w["end"]) + 0.08
            if active:
                draw.rounded_rectangle([x - 10, y - 5, x + tw + 10, y + th + 10], radius=12, fill=pill_fill)
            draw.text(
                (x, y - y_off + 1),
                txt,
                font=font_sub,
                fill=(255, 255, 255),
                stroke_width=stroke_w,
                stroke_fill=(12, 14, 20),
            )
            x += tw + gap


def _draw_cta_banner_box(
    frame: Image.Image,
    draw: ImageDraw.ImageDraw,
    cutout: Image.Image | None,
    mascot_cta: Image.Image | None,
    sc_elapsed: float,
    headline: str,
    subtext: str,
    dark_mode: bool = True,
    accent: tuple[int, int, int] = (255, 97, 0),
    t: float = 0.0,
    platform: str = "instagram",
) -> None:
    p = _ease_out_back(sc_elapsed / 0.45)
    card_fill = (21, 31, 52) if dark_mode else (255, 255, 255)
    title_col = (255, 255, 255) if dark_mode else (24, 27, 34)
    sub_col = (250, 204, 21) if dark_mode else (210, 74, 0)
    card_outline = accent if dark_mode else (225, 214, 198)

    cy_shift = int(round((1.0 - p) * 60))
    draw.rounded_rectangle([72, 390 + cy_shift, 968, 1305 + cy_shift], radius=34, fill=card_fill, outline=card_outline, width=4)

    if cutout is not None:
        float_y = int(round(math.sin(t * 2.8) * 10))
        c_scale = 0.64 * (0.85 + 0.15 * min(1.0, p))
        _paste_centered_scaled(frame, cutout, 360, 645 + cy_shift + float_y, c_scale)
        _draw_mascot_circle_avatar(frame, draw, mascot_cta, 715, 645 + cy_shift, 140, bg_fill=(28, 36, 54), border_fill=accent, border_w=7)
    else:
        _draw_mascot_circle_avatar(frame, draw, mascot_cta, 520, 635 + cy_shift, 165, bg_fill=(28, 36, 54), border_fill=accent, border_w=8)

    y_after_hl = _draw_centered_wrapped(
        draw,
        _safe_text(headline),
        _font(FONT_BLACK, 42),
        520,
        835 + cy_shift,
        820,
        fill=title_col,
        line_gap=10,
        max_lines=2,
    )
    y_after_sub = _draw_centered_wrapped(
        draw,
        _safe_text(subtext),
        _font(FONT_BOLD, 28),
        520,
        y_after_hl + 14,
        820,
        fill=sub_col,
        line_gap=8,
        max_lines=2,
    )

    pulse = 1.0 + 0.03 * math.sin(t * 6.0)
    bw = int(round(720 * min(1.05, pulse)))
    bx0 = 520 - bw // 2
    by0 = max(1055 + cy_shift, y_after_sub + 30)
    pill_bg = (220, 38, 38) if platform == "youtube_shorts" else (255, 97, 0)
    draw.rounded_rectangle([bx0, by0, bx0 + bw, by0 + 108], radius=28, fill=pill_bg)
    f_wa = _font(FONT_BLACK, 38 if platform == "youtube_shorts" else 42)
    wa_txt = "SUSCRIBITE · DALE LIKE" if platform == "youtube_shorts" else "WHATSAPP  3751-345909"
    wb = draw.textbbox((0, 0), wa_txt, font=f_wa)
    draw.text((520 - (wb[2] - wb[0]) // 2, by0 + 32), wa_txt, font=f_wa, fill=(255, 255, 255))

    foot_txt = "COMPARTÍ Y SEGUINOS PARA MÁS" if platform == "youtube_shorts" else "FERRETERIAKALU.COM.AR · ELDORADO, MISIONES"
    _draw_centered_wrapped(
        draw,
        foot_txt,
        _font(FONT_SEMIBOLD, 23 if platform != "youtube_shorts" else 24),
        520,
        by0 + 132,
        840,
        fill=(185, 198, 218) if dark_mode else (95, 102, 118),
    )


# ---------------------------------------------------------------------------
# Background Cache Builders (baked once per model)
# ---------------------------------------------------------------------------
def _build_bg_blueprint() -> Image.Image:
    bg = Image.new("RGB", (VIDEO_W, VIDEO_H), (11, 21, 40))
    d = ImageDraw.Draw(bg)
    for x in range(0, VIDEO_W, 36):
        col = (24, 48, 86) if x % 144 == 0 else (16, 33, 62)
        d.line([(x, 0), (x, VIDEO_H)], fill=col, width=2 if x % 144 == 0 else 1)
    for y in range(0, VIDEO_H, 36):
        col = (24, 48, 86) if y % 144 == 0 else (16, 33, 62)
        d.line([(0, y), (VIDEO_W, y)], fill=col, width=2 if y % 144 == 0 else 1)
    # Technical framing brackets & lower subtitle bar
    d.line([(54, 1388), (982, 1388)], fill=(56, 189, 248), width=3)
    d.rounded_rectangle([54, 1404, 982, 1618], radius=24, fill=(14, 28, 52), outline=(30, 64, 112), width=2)
    return bg


def _build_bg_tutorial() -> Image.Image:
    bg = Image.new("RGB", (VIDEO_W, VIDEO_H), (245, 239, 230))
    d = ImageDraw.Draw(bg)
    for x in range(54, VIDEO_W, 96):
        d.line([(x, 0), (x, VIDEO_H)], fill=(234, 224, 210), width=1)
    # Warm subtle top & corner geometric paper accents
    d.ellipse([-140, -140, 260, 260], fill=(238, 226, 210))
    d.ellipse([840, 1480, 1240, 1880], fill=(238, 226, 210))
    return bg


def _build_bg_chat() -> Image.Image:
    bg = Image.new("RGB", (VIDEO_W, VIDEO_H), (13, 21, 27))
    d = ImageDraw.Draw(bg)
    # Faint WhatsApp-style geometric dot & diamond pattern
    for y in range(220, 1680, 72):
        offset = 36 if (y // 72) % 2 else 0
        for x in range(40 + offset, VIDEO_W - 40, 72):
            d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(24, 36, 46))
    d.rounded_rectangle([54, 1400, 982, 1618], radius=24, fill=(17, 27, 33), outline=(35, 50, 62), width=2)
    return bg


def _build_bg_comic_frame(t: float) -> Image.Image:
    bg = Image.new("RGB", (VIDEO_W, VIDEO_H), (250, 204, 21))
    d = ImageDraw.Draw(bg)
    cx, cy = 520, 820
    num_rays = 24
    ang_off = t * 0.14  # Gentle continuous sunburst rotation
    radius = 1550
    for i in range(0, num_rays, 2):
        a0 = ang_off + (2 * math.pi * i) / num_rays
        a1 = ang_off + (2 * math.pi * (i + 1)) / num_rays
        pts = [
            (cx, cy),
            (cx + int(math.cos(a0) * radius), cy + int(math.sin(a0) * radius)),
            (cx + int(math.cos(a1) * radius), cy + int(math.sin(a1) * radius)),
        ]
        d.polygon(pts, fill=(249, 148, 28))
    # Subtle halftone band & comic frame border
    d.rectangle([0, 0, VIDEO_W - 1, VIDEO_H - 1], outline=(16, 18, 24), width=12)
    d.rounded_rectangle([54, 1402, 982, 1618], radius=22, fill=(18, 20, 28), outline=(16, 18, 24), width=5)
    return bg


def _build_bg_mito() -> Image.Image:
    bg = Image.new("RGB", (VIDEO_W, VIDEO_H), (17, 19, 26))
    d = ImageDraw.Draw(bg)
    for y in range(0, VIDEO_H, 48):
        d.line([(0, y), (VIDEO_W, y)], fill=(24, 27, 36), width=1)
    d.rounded_rectangle([54, 1404, 982, 1618], radius=24, fill=(22, 25, 34), outline=(45, 52, 68), width=2)
    return bg


# ---------------------------------------------------------------------------
# Per-Model Dynamic Frame Renderers
# ---------------------------------------------------------------------------
def _draw_scene_title_block(
    draw: ImageDraw.ImageDraw,
    headline: str,
    sub_badge: str,
    sc_elapsed: float,
    y_top: int = 225,
    title_col: tuple[int, int, int] = (255, 255, 255),
    stroke_col: tuple[int, int, int] = (10, 15, 28),
    stroke_w: int = 4,
    pill_bg: tuple[int, int, int] = (250, 204, 21),
    pill_fg: tuple[int, int, int] = (16, 20, 30),
) -> int:
    eo = _ease_out_cubic(sc_elapsed / 0.30)
    slide = int(round((1.0 - eo) * 24))
    y_end = _draw_centered_wrapped(
        draw,
        _safe_text(headline).upper(),
        _font(FONT_BLACK, 44),
        520,
        y_top + slide,
        890,
        fill=title_col,
        stroke_fill=stroke_col,
        stroke_width=stroke_w,
        line_gap=6,
    )
    sb = _safe_text(sub_badge).upper()
    if sb:
        f_sb = _font(FONT_BOLD, 25)
        sbb = draw.textbbox((0, 0), sb, font=f_sb)
        sbw = min(840, (sbb[2] - sbb[0]) + 40)
        sx0 = 520 - sbw // 2
        sy0 = y_end + 4
        draw.rounded_rectangle([sx0, sy0, sx0 + sbw, sy0 + 44], radius=14, fill=pill_bg)
        draw.text((520 - (sbb[2] - sbb[0]) // 2, sy0 + 9), sb, font=f_sb, fill=pill_fg)
        return sy0 + 52
    return y_end + 8


def _product_info(ctx: dict[str, Any]) -> dict[str, Any]:
    prod = dict(ctx.get("product") or {})
    pid = str(prod.get("id") or "").strip().lower()
    brand = _safe_text(prod.get("brand") or "KALU").upper()
    title = _safe_text(prod.get("title") or "HERRAMIENTA DE CALIDAD").upper()
    subtitle = _safe_text(prod.get("subtitle") or "CALIDAD Y RESPALDO EN FERRETERÍA KALU").upper()
    bullets_raw = list(prod.get("bullets") or [])
    bullets: list[tuple[str, str]] = []
    for b in bullets_raw:
        if isinstance(b, dict):
            h = _safe_text(b.get("head") or "").upper()
            d = _safe_text(b.get("desc") or "").upper()
            if h or d:
                bullets.append((h or brand, d or subtitle))
    full_title = title if (not brand or brand in title) else f"{title} {brand}"
    return {
        "id": pid,
        "brand": brand,
        "title": title,
        "full_title": full_title[:44],
        "subtitle": subtitle[:48],
        "bullets": bullets,
    }


def _product_bullets(info: dict[str, Any], count: int = 3) -> list[tuple[str, str]]:
    items = list(info.get("bullets") or [])
    fallbacks = [
        (f"MARCA {info['brand']}", info["subtitle"]),
        ("USO PROFESIONAL", "IDEAL PARA HOGAR, OBRA Y TALLER"),
        ("STOCK EN KALU", "ELDORADO, MISIONES · ASESORAMIENTO REAL"),
    ]
    idx = 0
    while len(items) < count:
        items.append(fallbacks[idx % len(fallbacks)])
        idx += 1
    return items[:count]


def _render_blueprint_frame(ctx: dict[str, Any], active_sc: dict[str, Any], active_idx: int, t: float, sc_elapsed: float, sc_dur: float) -> Image.Image:
    frame = ctx["bg"].copy()
    draw = ImageDraw.Draw(frame)
    sc_prog = _clamp01(sc_elapsed / max(0.5, sc_dur))
    cue = str(active_sc.get("visual_cue") or "wave_hook")
    cutout = ctx["cutout"]
    mascot_cta = ctx["mascots"].get("cta")
    info = _product_info(ctx)
    bullets = _product_bullets(info, 3)
    is_disyuntor = ("disyuntor" in info["id"]) or ("disyuntor" in info["title"].lower())
    cyan = (56, 189, 248)
    orange = (255, 97, 0)
    green = (34, 197, 94)
    amber = (245, 158, 11)

    _draw_hud_header(frame, draw, ctx["logo"], ctx["hook_badge"], t, ctx["total_dur"], cyan, light_mode=False, platform=str(ctx.get("platform") or "instagram"))

    if cue == "cta_badge":
        _draw_scene_title_block(draw, active_sc["headline"], active_sc.get("sub_badge", ""), sc_elapsed, pill_bg=cyan, pill_fg=(10, 18, 32))
        _draw_cta_banner_box(frame, draw, cutout, mascot_cta, sc_elapsed, info["full_title"], info["subtitle"], dark_mode=True, accent=cyan, t=t, platform=str(ctx.get("platform") or "instagram"))
        return frame

    y_after = _draw_scene_title_block(draw, active_sc["headline"], active_sc.get("sub_badge", ""), sc_elapsed, pill_bg=cyan, pill_fg=(10, 18, 32))
    stage_top = max(365, y_after + 14)

    if cue == "wave_hook":
        cy_wave = 720
        pts_a = []
        pts_b = []
        for x in range(74, 968, 12):
            nx = (x - 74) / 894.0
            env = math.sin(nx * math.pi)
            ya = cy_wave + int(round(math.sin(nx * 16.0 - t * 9.5) * 95 * env))
            yb = cy_wave + int(round(math.cos(nx * 12.0 - t * 6.5) * 55 * env))
            pts_a.append((x, ya))
            pts_b.append((x, yb))
        draw.line(pts_b, fill=(30, 88, 148), width=4)
        draw.line(pts_a, fill=cyan, width=7)

        for k in range(3):
            r = 120 + k * 70 + int(round(math.sin(t * 4.0 + k) * 14))
            draw.ellipse([520 - r, cy_wave - r, 520 + r, cy_wave + r], outline=(34, 110, 175), width=3)

        eo = _ease_out_back(sc_elapsed / 0.45)
        draw.rounded_rectangle([130, 930, 910, 1210], radius=28, fill=(16, 32, 60), outline=cyan, width=3)
        if cutout is not None:
            _paste_centered_scaled(frame, cutout, 250, 1070, 0.42 * min(1.05, eo))
        if is_disyuntor:
            _draw_icon_bolt(draw, 825, 1020, 42, fill=(250, 204, 21))
            draw.text((390, 975), "< 30 ms", font=_font(FONT_BLACK, 84), fill=green)
            draw.text((390, 1085), "CORTE AUTOMÁTICO REAL", font=_font(FONT_EXTRABOLD, 27), fill=(224, 242, 254))
            draw.text((390, 1128), "ANTES DE QUE LO SIENTAS", font=_font(FONT_BOLD, 24), fill=cyan)
        else:
            _draw_icon_sparkle(draw, 845, 985, 28, fill=(250, 204, 21))
            draw.text((385, 965), info["brand"][:18], font=_font(FONT_BLACK, 44), fill=green)
            _draw_centered_wrapped(draw, info["title"][:44], _font(FONT_EXTRABOLD, 27), 625, 1030, 460, fill=(224, 242, 254), max_lines=2)
            _draw_centered_wrapped(draw, _safe_text(active_sc.get("sub_badge") or info["subtitle"])[:44], _font(FONT_BOLD, 22), 625, 1122, 460, fill=cyan, max_lines=2)

    elif cue == "race_bars":
        draw.rounded_rectangle([68, stage_top + 10, 972, 1270], radius=30, fill=(14, 27, 50), outline=(42, 86, 145), width=3)
        if is_disyuntor:
            _draw_centered_wrapped(draw, "CARRERA EN MILISEGUNDOS", _font(FONT_EXTRABOLD, 34), 520, stage_top + 48, 820, fill=(224, 242, 254))
            bar_p_hum = _clamp01(sc_prog / 0.85)
            hum_ms = int(round(300 * bar_p_hum))
            y1 = stage_top + 150
            draw.text((112, y1), "PARPADEO HUMANO", font=_font(FONT_EXTRABOLD, 28), fill=amber)
            draw.text((735, y1 - 6), f"{hum_ms:03d} ms", font=_font(FONT_BLACK, 38), fill=amber)
            draw.rounded_rectangle([112, y1 + 48, 928, y1 + 116], radius=20, fill=(22, 40, 72), outline=(65, 92, 130), width=2)
            fw1 = max(28, int(round(816 * bar_p_hum)))
            draw.rounded_rectangle([112, y1 + 48, 112 + fw1, y1 + 116], radius=20, fill=amber)

            lock_p = _clamp01(sc_prog / 0.28)
            sica_ms = int(round(30 * _ease_out_cubic(lock_p)))
            y2 = y1 + 215
            draw.text((112, y2), "DISYUNTOR SICA", font=_font(FONT_EXTRABOLD, 28), fill=green)
            draw.text((735, y2 - 6), f"{sica_ms:03d} ms", font=_font(FONT_BLACK, 38), fill=green)
            draw.rounded_rectangle([112, y2 + 48, 928, y2 + 116], radius=20, fill=(22, 40, 72), outline=green, width=3)
            fw2 = max(32, int(round(125 * _ease_out_cubic(lock_p))))
            draw.rounded_rectangle([112, y2 + 48, 112 + fw2, y2 + 116], radius=20, fill=green)
            if lock_p >= 0.95:
                pop = _ease_out_back((sc_prog - 0.28) / 0.14)
                badge_x = 112 + fw2 + 24
                _draw_icon_check(draw, badge_x + 24, y2 + 82, int(round(24 * min(1.1, pop))), bg=green)
                draw.rounded_rectangle([badge_x + 62, y2 + 54, 898, y2 + 110], radius=16, fill=(20, 83, 45), outline=green, width=2)
                draw.text((badge_x + 84, y2 + 67), "10X MÁS RÁPIDO · CORTA YA", font=_font(FONT_EXTRABOLD, 25), fill=(255, 255, 255))

            draw.rounded_rectangle([112, y2 + 190, 928, 1215], radius=24, fill=(19, 38, 68), outline=cyan, width=2)
            if cutout is not None:
                _paste_centered_scaled(frame, cutout, 260, y2 + 325, 0.46)
            draw.text((405, y2 + 235), "30 ms", font=_font(FONT_BLACK, 92), fill=(255, 255, 255))
            draw.text((405, y2 + 345), "ANTES DE QUE LLEGUE", font=_font(FONT_EXTRABOLD, 28), fill=cyan)
            draw.text((405, y2 + 383), "AL CORAZÓN", font=_font(FONT_EXTRABOLD, 28), fill=(250, 204, 21))
        else:
            hdr = _safe_text(active_sc.get("sub_badge") or "RENDIMIENTO COMPARADO")[:38]
            _draw_centered_wrapped(draw, hdr, _font(FONT_EXTRABOLD, 34), 520, stage_top + 48, 820, fill=(224, 242, 254))
            p1 = _ease_out_cubic(sc_prog / 0.70)
            y1 = stage_top + 150
            draw.text((112, y1), "OPCIÓN GENÉRICA", font=_font(FONT_EXTRABOLD, 28), fill=amber)
            draw.text((755, y1 - 6), f"{int(round(45 * p1))}%", font=_font(FONT_BLACK, 38), fill=amber)
            draw.rounded_rectangle([112, y1 + 48, 928, y1 + 116], radius=20, fill=(22, 40, 72), outline=(65, 92, 130), width=2)
            draw.rounded_rectangle([112, y1 + 48, 112 + max(28, int(round(370 * p1))), y1 + 116], radius=20, fill=amber)

            p2 = _ease_out_cubic(sc_prog / 0.55)
            y2 = y1 + 215
            draw.text((112, y2), f"{info['brand']} · KALU"[:28], font=_font(FONT_EXTRABOLD, 28), fill=green)
            draw.text((735, y2 - 6), f"{int(round(100 * p2))}%", font=_font(FONT_BLACK, 38), fill=green)
            draw.rounded_rectangle([112, y2 + 48, 928, y2 + 116], radius=20, fill=(22, 40, 72), outline=green, width=3)
            draw.rounded_rectangle([112, y2 + 48, 112 + max(32, int(round(816 * p2))), y2 + 116], radius=20, fill=green)
            if p2 >= 0.88:
                draw.rounded_rectangle([320, y2 + 56, 905, y2 + 108], radius=16, fill=(20, 83, 45), outline=green, width=2)
                draw.text((352, y2 + 69), "PRECISIÓN Y DURABILIDAD REAL", font=_font(FONT_EXTRABOLD, 24), fill=(255, 255, 255))

            draw.rounded_rectangle([112, y2 + 190, 928, 1215], radius=24, fill=(19, 38, 68), outline=cyan, width=2)
            if cutout is not None:
                _paste_centered_scaled(frame, cutout, 250, y2 + 325, 0.45)
            _draw_centered_wrapped(draw, bullets[0][0][:28], _font(FONT_BLACK, 36), 635, y2 + 235, 450, fill=(255, 255, 255), max_lines=2)
            _draw_centered_wrapped(draw, bullets[0][1][:58], _font(FONT_BOLD, 25), 635, y2 + 325, 450, fill=cyan, max_lines=3)

    elif cue == "circuit_leak":
        draw.rounded_rectangle([68, stage_top + 10, 972, 1270], radius=30, fill=(14, 27, 50), outline=(42, 86, 145), width=3)
        if is_disyuntor:
            _draw_centered_wrapped(draw, "CORRIENTE DE FASE Y NEUTRO", _font(FONT_EXTRABOLD, 32), 520, stage_top + 46, 820, fill=(224, 242, 254))
            y_fase = stage_top + 190
            y_neut = stage_top + 430
            tripped = sc_prog >= 0.44
            draw.line([(120, y_fase), (680, y_fase)], fill=orange, width=10)
            draw.line([(120, y_neut), (680, y_neut)], fill=cyan, width=10)
            draw.text((120, y_fase - 44), "FASE (ENTRA)", font=_font(FONT_BOLD, 24), fill=orange)
            draw.text((120, y_neut + 22), "NEUTRO (VUELVE)", font=_font(FONT_BOLD, 24), fill=cyan)

            flow_t = t if not tripped else (sc_dur * 0.44)
            for k in range(5):
                px_f = 140 + ((int(flow_t * 220) + k * 110) % 520)
                draw.ellipse([px_f - 9, y_fase - 9, px_f + 9, y_fase + 9], fill=(255, 235, 180))
                px_n = 660 - ((int(flow_t * 220) + k * 110) % 520)
                draw.ellipse([px_n - 9, y_neut - 9, px_n + 9, y_neut + 9], fill=(224, 242, 254))

            leak_col = (239, 68, 68)
            draw.line([(430, y_fase), (430, y_fase + 150)], fill=leak_col, width=7)
            draw.polygon([(412, y_fase + 145), (448, y_fase + 145), (430, y_fase + 175)], fill=leak_col)
            draw.rounded_rectangle([305, y_fase + 62, 555, y_fase + 112], radius=12, fill=(127, 29, 29), outline=leak_col, width=2)
            draw.text((332, y_fase + 74), "FUGA 30 mA", font=_font(FONT_EXTRABOLD, 25), fill=(255, 255, 255))

            bx0, by0 = 700, stage_top + 145
            box_col = (20, 83, 45) if not tripped else (127, 29, 29)
            bdr_col = green if not tripped else leak_col
            draw.rounded_rectangle([bx0, by0, bx0 + 230, by0 + 340], radius=24, fill=box_col, outline=bdr_col, width=4)
            draw.text((bx0 + 35, by0 + 26), "DISYUNTOR", font=_font(FONT_EXTRABOLD, 26), fill=(255, 255, 255))
            sw_y = by0 + 135 if not tripped else by0 + 205
            draw.rounded_rectangle([bx0 + 55, by0 + 110, bx0 + 175, by0 + 250], radius=18, fill=(15, 23, 42))
            draw.rounded_rectangle([bx0 + 65, sw_y - 24, bx0 + 165, sw_y + 24], radius=12, fill=green if not tripped else leak_col)
            status_txt = "ON" if not tripped else "CORTE!"
            draw.text((bx0 + (88 if not tripped else 56), by0 + 280), status_txt, font=_font(FONT_BLACK, 32), fill=(255, 255, 255))

            footer_msg = "MIDE LA DIFERENCIA AL INSTANTE Y CORTA EL CIRCUITO" if tripped else "DETECTA SI FALTA CORRIENTE AL VOLVER..."
            draw.rounded_rectangle([108, stage_top + 575, 932, 1215], radius=22, fill=(19, 38, 68), outline=cyan, width=2)
            _draw_centered_wrapped(draw, footer_msg, _font(FONT_EXTRABOLD, 29), 520, stage_top + 615, 760, fill=(250, 204, 21) if tripped else (224, 242, 254))
        else:
            _draw_centered_wrapped(draw, f"INGENIERÍA {info['brand']}"[:32], _font(FONT_EXTRABOLD, 34), 520, stage_top + 46, 820, fill=(224, 242, 254))
            cx_p, cy_p = 520, stage_top + 335
            for k in range(3):
                rr = 140 + k * 58 + int(round(math.sin(t * 3.5 + k) * 10))
                draw.ellipse([cx_p - rr, cy_p - rr, cx_p + rr, cy_p + rr], outline=cyan if k == 0 else (34, 96, 160), width=3)
            if cutout is not None:
                _paste_centered_scaled(frame, cutout, cx_p, cy_p, 0.84)
            draw.rounded_rectangle([108, stage_top + 575, 932, 1215], radius=22, fill=(19, 38, 68), outline=cyan, width=2)
            _draw_centered_wrapped(draw, bullets[1][0][:34], _font(FONT_BLACK, 32), 520, stage_top + 605, 760, fill=(250, 204, 21), max_lines=1)
            _draw_centered_wrapped(draw, bullets[1][1][:66], _font(FONT_EXTRABOLD, 27), 520, stage_top + 658, 760, fill=(224, 242, 254), max_lines=2)

    elif cue == "callout_pin":
        draw.rounded_rectangle([68, stage_top + 10, 972, 1270], radius=30, fill=(14, 27, 50), outline=(42, 86, 145), width=3)
        glow_r = 210 + int(round(math.sin(t * 4.5) * 16))
        draw.ellipse([340 - glow_r, 820 - glow_r, 340 + glow_r, 820 + glow_r], fill=(18, 42, 78), outline=cyan, width=3)
        if cutout is not None:
            _paste_centered_scaled(frame, cutout, 340, 820, 0.96)
        pr = int(round(28 + 10 * math.sin(t * 7.0)))
        tx_pin, ty_pin = 378, 805
        draw.ellipse([tx_pin - pr, ty_pin - pr, tx_pin + pr, ty_pin + pr], outline=orange, width=5)
        draw.ellipse([tx_pin - 10, ty_pin - 10, tx_pin + 10, ty_pin + 10], fill=orange)
        draw.line([(tx_pin + pr, ty_pin), (560, 620), (610, 620)], fill=orange, width=5)

        eo = _ease_out_back(sc_elapsed / 0.45)
        bx0 = 590 + int(round((1.0 - eo) * 140))
        draw.rounded_rectangle([bx0, 515, min(950, bx0 + 345), 755], radius=24, fill=orange)
        pin_title = "BOTÓN TEST" if is_disyuntor else (_safe_text(active_sc.get("sub_badge") or bullets[1][0])[:22])
        pin_desc = "APRETALO 1 VEZ AL MES PARA PROBAR EL RESORTE" if is_disyuntor else (bullets[1][1][:54] or info["subtitle"])
        pin_foot = "SI CORTA AL TOQUE, ESTÁ 10 PUNTOS" if is_disyuntor else f"{info['title'][:34]} · EN KALU"
        _draw_centered_wrapped(draw, pin_title, _font(FONT_BLACK, 34), min(775, bx0 + 172), 545, 310, fill=(255, 255, 255), max_lines=2)
        _draw_centered_wrapped(draw, pin_desc, _font(FONT_BOLD, 23), min(775, bx0 + 172), 622, 310, fill=(255, 245, 220), max_lines=3)
        _draw_centered_wrapped(draw, pin_foot, _font(FONT_EXTRABOLD, 28), 520, 1140, 820, fill=green)

    else:  # spec_cards
        draw.rounded_rectangle([68, stage_top + 10, 972, 1270], radius=30, fill=(14, 27, 50), outline=(42, 86, 145), width=3)
        if cutout is not None:
            float_dy = int(round(math.sin(t * 3.0) * 10))
            draw.ellipse([95, 580, 445, 930], fill=(20, 45, 82), outline=cyan, width=3)
            _paste_centered_scaled(frame, cutout, 270, 755 + float_dy, 0.85)
        if is_disyuntor:
            specs = [
                ("CORTE < 30 MS", "ACTÚA EN FRACCIÓN DE SEGUNDO", cyan),
                ("BIPOLAR REAL", "CORTA FASE Y NEUTRO A LA VEZ", green),
                ("NORMA SICA", "IDEAL PARA CASA Y OBRA", (250, 204, 21)),
            ]
        else:
            acc_list = [cyan, green, (250, 204, 21)]
            specs = [(bullets[i][0][:24], bullets[i][1][:48], acc_list[i]) for i in range(3)]
        for idx, (h_txt, s_txt, accent_c) in enumerate(specs):
            delay = idx * 0.25
            ep = _ease_out_back((sc_elapsed - delay) / 0.42)
            slide_x = int(round((1.0 - min(1.0, ep)) * 220))
            y0 = 490 + idx * 240
            x0 = 480 + slide_x
            draw.rounded_rectangle([x0, y0, min(945, x0 + 455), y0 + 195], radius=24, fill=(19, 38, 68), outline=accent_c, width=3)
            _draw_icon_check(draw, x0 + 44, y0 + 96, 24, bg=accent_c, fg=(14, 20, 32))
            draw.text((x0 + 84, y0 + 46), h_txt, font=_font(FONT_BLACK, 28), fill=(255, 255, 255))
            _draw_centered_wrapped(draw, s_txt, _font(FONT_BOLD, 22), x0 + 265, y0 + 98, 345, fill=(205, 222, 245), max_lines=2)

    return frame


def _render_tutorial_frame(ctx: dict[str, Any], active_sc: dict[str, Any], active_idx: int, t: float, sc_elapsed: float, sc_dur: float) -> Image.Image:
    frame = ctx["bg"].copy()
    draw = ImageDraw.Draw(frame)
    sc_prog = _clamp01(sc_elapsed / max(0.5, sc_dur))
    cue = str(active_sc.get("visual_cue") or "intro_product")
    cutout = ctx["cutout"]
    mascot_cta = ctx["mascots"].get("cta")
    info = _product_info(ctx)
    bullets = _product_bullets(info, 3)
    is_espatula = ("espatula" in info["id"]) or ("espátula" in info["title"].lower()) or ("espatula" in info["title"].lower())
    orange = (255, 97, 0)
    charcoal = (28, 32, 42)
    green = (22, 163, 74)

    _draw_hud_header(frame, draw, ctx["logo"], ctx["hook_badge"], t, ctx["total_dur"], orange, light_mode=True, platform=str(ctx.get("platform") or "instagram"))

    # Persistent Top Step Progress Tracker (y=222..292)
    active_step = {
        "intro_product": 0,
        "angle_gauge": 1,
        "wall_pass": 2,
        "checklist_3": 3,
        "product_chips": 3,
        "cta_editorial": 3,
    }.get(cue, 1)

    bar_x0, bar_x1, bar_y = 140, 900, 258
    draw.rounded_rectangle([bar_x0, bar_y - 6, bar_x1, bar_y + 6], radius=6, fill=(224, 214, 198))
    fill_frac = min(1.0, max(0.0, (active_step - 1 + sc_prog * 0.6) / 2.0)) if active_step >= 1 else 0.0
    if fill_frac > 0:
        draw.rounded_rectangle([bar_x0, bar_y - 6, bar_x0 + int((bar_x1 - bar_x0) * fill_frac), bar_y + 6], radius=6, fill=orange)

    step_xs = [bar_x0, (bar_x0 + bar_x1) // 2, bar_x1]
    step_lbls = ["1 · ÁNGULO", "2 · PASADA", "3 · TERMINADO"] if is_espatula else ["1 · PREPARÁ", "2 · APLICÁ", "3 · RESULTADO"]
    for idx_s, (sx, slbl) in enumerate(zip(step_xs, step_lbls), start=1):
        done = idx_s < active_step
        cur = idx_s == active_step
        bg_c = green if done else (orange if cur else (255, 255, 255))
        fg_c = (255, 255, 255) if (done or cur) else (120, 125, 138)
        bdr_c = green if done else (orange if cur else (210, 200, 185))
        draw.ellipse([sx - 24, bar_y - 24, sx + 24, bar_y + 24], fill=bg_c, outline=bdr_c, width=4)
        draw.text((sx - 7, bar_y - 15), str(idx_s), font=_font(FONT_BLACK, 26), fill=fg_c)
        draw.text((sx - 56, bar_y + 30), slbl, font=_font(FONT_BOLD, 18), fill=charcoal if (done or cur) else (130, 132, 140))

    if cue == "cta_editorial":
        _draw_scene_title_block(draw, active_sc["headline"], "", sc_elapsed, y_top=314, title_col=charcoal, stroke_w=0, pill_bg=orange, pill_fg=(255, 255, 255))
        _draw_cta_banner_box(frame, draw, cutout, mascot_cta, sc_elapsed, info["full_title"], info["subtitle"], dark_mode=False, accent=orange, t=t, platform=str(ctx.get("platform") or "instagram"))
        return frame

    y_after = _draw_scene_title_block(draw, active_sc["headline"], active_sc.get("sub_badge", ""), sc_elapsed, y_top=322, title_col=charcoal, stroke_w=0, pill_bg=orange, pill_fg=(255, 255, 255))
    cy_card = max(440, y_after + 12)
    draw.rounded_rectangle([68, cy_card + 10, 976, 1358], radius=34, fill=(224, 214, 200))
    draw.rounded_rectangle([64, cy_card, 970, 1348], radius=34, fill=(255, 255, 255), outline=(232, 224, 212), width=3)

    if cue == "intro_product":
        draw.ellipse([260, cy_card + 95, 780, cy_card + 615], fill=(255, 244, 232))
        eo = _ease_out_back(sc_elapsed / 0.45)
        float_y = int(round(math.sin(t * 2.8) * 12))
        if cutout is not None:
            _paste_centered_scaled(frame, cutout, 520, cy_card + 355 + float_y, 0.96 * min(1.06, eo))
        draw.rounded_rectangle([180, cy_card + 655, 860, cy_card + 745], radius=22, fill=charcoal)
        intro_pill = "3 PASOS PARA ENDUIR SIN RAYAS" if is_espatula else (_safe_text(active_sc.get("sub_badge") or f"GUÍA PRÁCTICA · {info['brand']}")[:38])
        _draw_centered_wrapped(draw, intro_pill, _font(FONT_EXTRABOLD, 30), 520, cy_card + 682, 650, fill=(255, 255, 255))

    elif cue == "angle_gauge":
        if is_espatula:
            _draw_centered_wrapped(draw, "INCLINACIÓN DE LA HOJA", _font(FONT_EXTRABOLD, 32), 520, cy_card + 44, 780, fill=charcoal)
            px, py, pr = 520, cy_card + 505, 290
            draw.pieslice([px - pr, py - pr, px + pr, py + pr], start=180, end=360, fill=(248, 245, 240), outline=(215, 208, 198), width=3)
            draw.pieslice([px - pr, py - pr, px + pr, py + pr], start=255, end=285, fill=(254, 202, 202))
            draw.pieslice([px - pr, py - pr, px + pr, py + pr], start=310, end=330, fill=(187, 247, 208), outline=green, width=4)
            draw.rounded_rectangle([170, py, 870, py + 24], radius=8, fill=charcoal)

            rot_p = _ease_in_out(_clamp01(sc_prog / 0.65))
            deg = 78.0 - 38.0 * rot_p
            rad = math.radians(-deg)
            bx2 = px + int(round(math.cos(rad) * 265))
            by2 = py + int(round(math.sin(rad) * 265))
            hx2 = px + int(round(math.cos(rad) * 410))
            hy2 = py + int(round(math.sin(rad) * 410))
            draw.line([(px, py), (bx2, by2)], fill=(148, 163, 184), width=22)
            draw.line([(bx2, by2), (hx2, hy2)], fill=(180, 105, 48), width=32)
            draw.ellipse([px - 14, py - 14, px + 14, py + 14], fill=orange)

            in_zone = deg <= 46.0
            deg_col = green if in_zone else (220, 38, 38)
            draw.rounded_rectangle([200, py + 72, 840, py + 230], radius=24, fill=(240, 253, 244) if in_zone else (254, 242, 242), outline=deg_col, width=3)
            draw.text((250, py + 102), f"{int(round(deg))}°", font=_font(FONT_BLACK, 82), fill=deg_col)
            draw.text((430, py + 114), "ÁNGULO IDEAL" if in_zone else "MUY PARADA", font=_font(FONT_BLACK, 34), fill=charcoal)
            draw.text((430, py + 162), "CARGA Y BARRE PAREJO" if in_zone else "RAYA EL ENDUIDO...", font=_font(FONT_BOLD, 24), fill=(90, 96, 110))
        else:
            _draw_centered_wrapped(draw, f"PASO 1 · {bullets[0][0]}"[:34], _font(FONT_EXTRABOLD, 32), 520, cy_card + 44, 780, fill=charcoal)
            draw.ellipse([280, cy_card + 115, 760, cy_card + 595], fill=(255, 244, 232), outline=orange, width=4)
            if cutout is not None:
                _paste_centered_scaled(frame, cutout, 520, cy_card + 355, 0.88)
            draw.rounded_rectangle([135, cy_card + 630, 905, cy_card + 790], radius=24, fill=(240, 253, 244), outline=green, width=3)
            _draw_icon_check(draw, 195, cy_card + 710, 28, bg=green)
            _draw_centered_wrapped(draw, bullets[0][1][:64], _font(FONT_EXTRABOLD, 27), 565, cy_card + 675, 630, fill=charcoal, max_lines=2)

    elif cue == "wall_pass":
        if is_espatula:
            _draw_centered_wrapped(draw, "PASADA LARGA Y CONTINUA", _font(FONT_EXTRABOLD, 32), 520, cy_card + 44, 780, fill=charcoal)
            wx0, wy0, wx1, wy1 = 135, cy_card + 135, 905, cy_card + 640
            sweep_p = _ease_in_out((sc_prog % 0.60) / 0.60) if sc_prog < 0.60 else 1.0
            sweep_x = int(round(wx0 + 70 + (wx1 - wx0 - 140) * sweep_p))

            draw.rounded_rectangle([wx0, wy0, wx1, wy1], radius=22, fill=(226, 222, 214), outline=(195, 188, 176), width=3)
            for bx in range(sweep_x, wx1 - 24, 34):
                for by in range(wy0 + 30, wy1 - 30, 56):
                    draw.arc([bx, by, bx + 28, by + 22], start=0, end=180, fill=(175, 168, 158), width=4)
            draw.rounded_rectangle([wx0, wy0, sweep_x, wy1], radius=22, fill=(255, 250, 244))
            draw.rectangle([max(wx0 + 20, sweep_x - 24), wy0, sweep_x, wy1], fill=(255, 250, 244))

            tilt_x = 55
            draw.polygon(
                [(sweep_x - 10, wy0 + 40), (sweep_x + 12, wy0 + 40), (sweep_x + tilt_x + 16, wy1 - 120), (sweep_x + tilt_x - 12, wy1 - 120)],
                fill=(148, 163, 184),
                outline=charcoal,
            )
            draw.rounded_rectangle([sweep_x + tilt_x - 18, wy1 - 125, sweep_x + tilt_x + 26, wy1 - 18], radius=12, fill=(180, 105, 48), outline=charcoal, width=3)
            if sc_prog > 0.35:
                _draw_icon_sparkle(draw, sweep_x - 75, wy0 + 130, 22, fill=orange)
                _draw_icon_sparkle(draw, sweep_x - 135, wy0 + 270, 16, fill=(250, 204, 21))

            draw.rounded_rectangle([135, wy1 + 36, 905, wy1 + 146], radius=20, fill=(255, 244, 232), outline=orange, width=2)
            _draw_centered_wrapped(draw, "CAPAS FINAS · CERO REBABAS AL LIJAR", _font(FONT_EXTRABOLD, 28), 520, wy1 + 74, 720, fill=charcoal)
        else:
            _draw_centered_wrapped(draw, f"PASO 2 · {bullets[1][0]}"[:34], _font(FONT_EXTRABOLD, 32), 520, cy_card + 44, 780, fill=charcoal)
            draw.rounded_rectangle([135, cy_card + 125, 905, cy_card + 595], radius=26, fill=(255, 247, 238), outline=(232, 224, 212), width=3)
            if cutout is not None:
                float_y = int(round(math.sin(t * 3.0) * 10))
                _paste_centered_scaled(frame, cutout, 520, cy_card + 360 + float_y, 0.86)
            bar_p = _ease_out_cubic(sc_prog / 0.70)
            draw.rounded_rectangle([165, cy_card + 625, 875, cy_card + 660], radius=16, fill=(235, 228, 216))
            draw.rounded_rectangle([165, cy_card + 625, 165 + max(36, int(round(710 * bar_p))), cy_card + 660], radius=16, fill=orange)
            draw.rounded_rectangle([135, cy_card + 688, 905, cy_card + 810], radius=20, fill=(255, 244, 232), outline=orange, width=2)
            _draw_centered_wrapped(draw, bullets[1][1][:64], _font(FONT_EXTRABOLD, 27), 520, cy_card + 718, 720, fill=charcoal, max_lines=2)

    elif cue == "checklist_3":
        _draw_centered_wrapped(draw, "3 CLAVES QUE MARCAN LA DIFERENCIA", _font(FONT_EXTRABOLD, 30), 520, cy_card + 44, 800, fill=charcoal)
        if is_espatula:
            items = [
                ("LIMPIÁ LA HOJA", "CADA 2 O 3 PASADAS", 0.0),
                ("CAPAS FINITAS", "MEJOR 2 FINAS QUE 1 GRUESA", 0.32),
                ("SECA ANTES DE LIJAR", "TERMINACIÓN DE PINTOR PRO", 0.64),
            ]
        else:
            items = [(bullets[i][0][:24], bullets[i][1][:44], i * 0.32) for i in range(3)]
        for idx, (t1, t2, delay) in enumerate(items):
            ep = _ease_out_back((sc_elapsed - delay) / 0.42)
            slide_x = int(round((1.0 - min(1.0, ep)) * 180))
            ry = cy_card + 135 + idx * 230
            rx = 112 + slide_x
            draw.rounded_rectangle([rx, ry, min(924, rx + 812), ry + 185], radius=24, fill=(248, 244, 238), outline=(228, 216, 200), width=3)
            _draw_icon_check(draw, rx + 58, ry + 92, 30, bg=green)
            draw.text((rx + 112, ry + 42), t1, font=_font(FONT_BLACK, 30), fill=charcoal)
            draw.text((rx + 112, ry + 96), t2, font=_font(FONT_BOLD, 23), fill=(95, 102, 118))

    else:  # product_chips
        if cutout is not None:
            float_y = int(round(math.sin(t * 2.8) * 10))
            draw.ellipse([96, cy_card + 180, 446, cy_card + 530], fill=(255, 244, 232))
            _paste_centered_scaled(frame, cutout, 270, cy_card + 355 + float_y, 0.85)
        if is_espatula:
            chips = [
                ("ACERO TEMPLADO", "FLEXIÓN JUSTA Y PRECISA", orange),
                ("MANGO DE MADERA", "AGARRE CÓMODO TODO EL DÍA", charcoal),
                ("MARCA BREMEN", "CALIDAD DE TALLER EN KALU", green),
            ]
        else:
            chips = [
                (bullets[0][0][:22], bullets[0][1][:44], orange),
                (bullets[1][0][:22], bullets[1][1][:44], charcoal),
                (f"MARCA {info['brand']}"[:22], "CALIDAD DE TALLER EN KALU", green),
            ]
        for idx, (c1, c2, acc) in enumerate(chips):
            ep = _ease_out_back((sc_elapsed - idx * 0.25) / 0.42)
            slide_x = int(round((1.0 - min(1.0, ep)) * 180))
            ry = cy_card + 115 + idx * 225
            rx = 468 + slide_x
            draw.rounded_rectangle([rx, ry, min(932, rx + 464), ry + 180], radius=22, fill=acc)
            draw.text((rx + 28, ry + 38), c1, font=_font(FONT_BLACK, 28), fill=(255, 255, 255))
            _draw_centered_wrapped(draw, c2, _font(FONT_BOLD, 22), rx + 232, ry + 92, 410, fill=(255, 248, 240))

    return frame


def _render_sketch_chat_frame(ctx: dict[str, Any], active_sc: dict[str, Any], active_idx: int, t: float, sc_elapsed: float, sc_dur: float) -> Image.Image:
    frame = ctx["bg"].copy()
    draw = ImageDraw.Draw(frame)
    orange = (255, 97, 0)
    teal_bar = (31, 44, 52)
    cust_bg = (32, 44, 54)
    kalu_bg = (214, 72, 8)
    cyan = (56, 189, 248)
    green = (34, 197, 94)
    cutout = ctx["cutout"]
    mascot_cta = ctx["mascots"].get("risa") or ctx["mascots"].get("cta")

    # Progress bar + WhatsApp-inspired top contact bar (y=115..215)
    draw.rectangle([0, 0, VIDEO_W, 10], fill=(24, 34, 42))
    draw.rectangle([0, 0, int(VIDEO_W * _clamp01(t / max(0.5, ctx["total_dur"]))), 10], fill=orange)

    draw.rounded_rectangle([54, 114, 982, 214], radius=24, fill=teal_bar, outline=(48, 66, 78), width=2)
    draw.ellipse([72, 128, 146, 202], fill=(248, 246, 242))
    if ctx["logo"] is not None:
        frame.paste(ctx["logo"], (72 + (74 - ctx["logo"].width) // 2, 128 + (74 - ctx["logo"].height) // 2), ctx["logo"])
    # Online green dot
    draw.ellipse([128, 182, 146, 200], fill=green, outline=teal_bar, width=3)
    draw.text((166, 130), "Ferretería KALU · Mostrador", font=_font(FONT_BLACK, 28), fill=(255, 255, 255))

    active_speaker = str(active_sc.get("speaker") or "kalu").lower()
    is_typing = active_speaker == "kalu" and sc_elapsed < 0.45 and str(active_sc.get("visual_cue")) in ("kalu_reply", "kalu_hint")
    status_str = "escribiendo..." if is_typing else "en línea · Eldorado, Misiones"
    draw.text((166, 168), status_str, font=_font(FONT_SEMIBOLD, 20), fill=green if is_typing else (134, 239, 172))

    # Right pill shows episode tag
    f_ep = _font(FONT_EXTRABOLD, 20)
    draw.rounded_rectangle([760, 140, 962, 188], radius=16, fill=orange)
    draw.text((782, 152), "COSAS DEL DÍA", font=f_ep, fill=(255, 255, 255))

    cue = str(active_sc.get("visual_cue") or "clock_intro")
    if cue == "cta_chat":
        _draw_cta_banner_box(frame, draw, cutout, mascot_cta, sc_elapsed, "LLAVE AJUSTABLE BIASSONI 8 PULG.", "MANDANOS FOTO REAL DEL TUYO", dark_mode=True, accent=orange, t=t)
        return frame

    # Accumulating scrolling chat thread (shows previous 2 bubbles neatly above + newest hero bubble below!)
    history = ctx["scenes"][max(0, active_idx - 2) : active_idx + 1]
    y_cursor = 240

    if cue == "clock_intro" and active_idx == 0:
        draw.rounded_rectangle([240, y_cursor, 800, y_cursor + 58], radius=22, fill=(25, 38, 48), outline=(52, 74, 92), width=2)
        _draw_icon_clock(draw, 282, y_cursor + 29, 18, col=cyan, t_angle=t)
        draw.text((316, y_cursor + 16), "LUNES 08:05 AM · MOSTRADOR KALU", font=_font(FONT_EXTRABOLD, 22), fill=(210, 228, 242))
        y_cursor += 84

    for h_i, sc_item in enumerate(history):
        is_latest = h_i == len(history) - 1
        spk = str(sc_item.get("speaker") or "kalu").lower()
        is_cust = spk in ("cliente", "clienta")
        msg_txt = _safe_text(sc_item.get("headline") or sc_item.get("narration") or "")
        sub_txt = _safe_text(sc_item.get("sub_badge") or "")
        f_msg = _font(FONT_BLACK, 32 if is_latest else 26)
        f_sub = _font(FONT_BOLD, 22 if is_latest else 19)

        max_bubble_w = 760 if is_latest else 680
        lines = _wrap_lines(draw, msg_txt, f_msg, max_bubble_w - 56, max_lines=3)
        sub_lines = _wrap_lines(draw, sub_txt, f_sub, max_bubble_w - 56, max_lines=2) if sub_txt else []

        bubble_h = 56 + len(lines) * (42 if is_latest else 34) + len(sub_lines) * (28 if is_latest else 22)
        # Add room inside latest bubble for special embedded payloads
        extra_h = 0
        if is_latest and cue in ("blur_photo", "clac_shake", "solved_product"):
            extra_h = 265 if cue != "clac_shake" else 135
        total_h = bubble_h + extra_h

        ep = _ease_out_back(sc_elapsed / 0.36) if is_latest else 1.0
        slide_y = int(round((1.0 - min(1.0, ep)) * 45))
        bx0 = 64 if is_cust else (980 - max_bubble_w)
        bx1 = bx0 + max_bubble_w
        by0 = y_cursor + slide_y
        by1 = by0 + total_h
        if by1 > 1365:
            # Keep compact if stacked high
            shift = by1 - 1365
            by0 -= shift
            by1 -= shift

        fill_c = cust_bg if is_cust else kalu_bg
        bdr_c = cyan if (is_latest and is_cust) else ((255, 160, 70) if (is_latest and not is_cust) else (44, 58, 70))
        draw.rounded_rectangle([bx0, by0, bx1, by1], radius=26, fill=fill_c, outline=bdr_c, width=3 if is_latest else 2)

        # Typing indicator dots cleanly shown during first 0.40s on KALU reply
        if is_latest and is_typing:
            for d_i in range(3):
                dy_dot = int(round(math.sin(t * 14.0 - d_i * 1.1) * 7))
                dx_dot = bx0 + 52 + d_i * 34
                draw.ellipse([dx_dot - 8, by0 + 46 + dy_dot, dx_dot + 8, by0 + 62 + dy_dot], fill=(255, 255, 255))
            y_cursor = by1 + 20
            continue

        # Sender tiny label + timestamp
        sender_lbl = "CLIENTE APURADO" if is_cust else "FERRETERÍA KALU"
        lbl_col = cyan if is_cust else (255, 232, 180)
        draw.text((bx0 + 26, by0 + 14), sender_lbl, font=_font(FONT_EXTRABOLD, 19), fill=lbl_col)

        ty = by0 + 44
        for ln in lines:
            draw.text((bx0 + 26, ty), ln, font=f_msg, fill=(255, 255, 255) if is_latest else (210, 220, 230))
            ty += 42 if is_latest else 34
        for sln in sub_lines:
            draw.text((bx0 + 26, ty + 2), sln, font=f_sub, fill=(180, 198, 214) if is_cust else (255, 236, 200))
            ty += 28 if is_latest else 22

        # Special embedded payloads inside latest bubble!
        if is_latest and cue == "blur_photo":
            px0, py0, px1, py1 = bx0 + 26, ty + 14, bx1 - 26, by1 - 22
            draw.rounded_rectangle([px0, py0, px1, py1], radius=18, fill=(20, 28, 36), outline=(72, 92, 110), width=2)
            # Blurred mystery wrench silhouette shaking slightly!
            shake_x = int(round(math.sin(t * 14.0) * 6))
            if cutout is not None:
                tiny = cutout.copy()
                tiny.thumbnail((220, 190), Image.Resampling.BILINEAR)
                tiny_blur = tiny.filter(ImageFilter.GaussianBlur(radius=11))
                frame.paste(tiny_blur, ((px0 + px1) // 2 - tiny_blur.width // 2 + shake_x, (py0 + py1) // 2 - tiny_blur.height // 2), tiny_blur)
            draw.rounded_rectangle([px0 + 18, py0 + 14, px0 + 260, py0 + 54], radius=10, fill=(220, 38, 38))
            draw.text((px0 + 32, py0 + 22), "FOTO BORROSA · 0 DATA", font=_font(FONT_EXTRABOLD, 19), fill=(255, 255, 255))

        elif is_latest and cue == "clac_shake":
            px0, py0, px1, py1 = bx0 + 26, ty + 14, bx1 - 26, by1 - 18
            draw.rounded_rectangle([px0, py0, px1, py1], radius=18, fill=(22, 32, 42), outline=cyan, width=2)
            # Animated play triangle + pulsing equalizer bars for "clac-clac"
            draw.polygon([(px0 + 28, py0 + 26), (px0 + 28, py0 + 70), (px0 + 62, py0 + 48)], fill=cyan)
            for b_i in range(22):
                bh = int(round(12 + 34 * abs(math.sin(t * 18.0 + b_i * 0.7))))
                bx_b = px0 + 82 + b_i * 25
                cy_b = (py0 + py1) // 2
                draw.rounded_rectangle([bx_b, cy_b - bh // 2, bx_b + 12, cy_b + bh // 2], radius=5, fill=cyan if b_i < 15 else (90, 115, 135))

        elif is_latest and cue == "solved_product":
            px0, py0, px1, py1 = bx0 + 26, ty + 14, bx1 - 26, by1 - 20
            draw.rounded_rectangle([px0, py0, px1, py1], radius=20, fill=(255, 255, 255))
            if cutout is not None:
                _paste_centered_scaled(frame, cutout, px0 + 120, (py0 + py1) // 2, 0.44)
            _draw_icon_check(draw, px1 - 44, py0 + 40, 20, bg=green)
            draw.text((px0 + 235, py0 + 34), "DESCIFRADO AL TOQUE", font=_font(FONT_EXTRABOLD, 20), fill=green)
            draw.text((px0 + 235, py0 + 72), "BIASSONI 8\"", font=_font(FONT_BLACK, 34), fill=(24, 27, 34))
            draw.text((px0 + 235, py0 + 122), "CON GRIP ANTIDESLIZANTE", font=_font(FONT_BOLD, 21), fill=(95, 102, 118))

        # Subtle chat timestamp bottom-right inside bubble
        if not is_cust:
            # Tiny double-tick vector checkmark
            draw.line([(bx1 - 46, by1 - 18), (bx1 - 40, by1 - 12), (bx1 - 30, by1 - 24)], fill=(186, 230, 253), width=3)
            draw.line([(bx1 - 37, by1 - 18), (bx1 - 31, by1 - 12), (bx1 - 21, by1 - 24)], fill=(186, 230, 253), width=3)

        y_cursor = by1 + 20

    return frame


def _draw_comic_panel_box(draw: ImageDraw.ImageDraw, x0: int, y0: int, x1: int, y1: int, bg_fill: tuple[int, int, int]) -> None:
    ink = (16, 18, 24)
    draw.rounded_rectangle([x0 + 12, y0 + 12, x1 + 12, y1 + 12], radius=24, fill=ink)
    draw.rounded_rectangle([x0, y0, x1, y1], radius=24, fill=bg_fill, outline=ink, width=8)


def _draw_speech_balloon(
    draw: ImageDraw.ImageDraw,
    x0: int,
    y0: int,
    x1: int,
    y1: int,
    tail_xy: tuple[int, int],
    text: str,
    fill: tuple[int, int, int] = (255, 255, 255),
    txt_fill: tuple[int, int, int] = (16, 18, 24),
    font_size: int = 34,
) -> None:
    ink = (16, 18, 24)
    cx = (x0 + x1) // 2
    draw.polygon([(cx - 24, y1 - 8), (cx + 24, y1 - 8), tail_xy], fill=ink)
    draw.rounded_rectangle([x0 + 6, y0 + 6, x1 + 6, y1 + 6], radius=28, fill=ink)
    draw.rounded_rectangle([x0, y0, x1, y1], radius=28, fill=fill, outline=ink, width=6)
    draw.polygon([(cx - 18, y1 - 4), (cx + 18, y1 - 4), tail_xy], fill=fill, outline=ink)
    draw.line([(cx - 20, y1), (cx + 20, y1)], fill=fill, width=8)
    f_b = _font(FONT_BLACK, font_size)
    lines = _wrap_lines(draw, _safe_text(text).upper(), f_b, (x1 - x0) - 52, max_lines=3)
    block_h = len(lines) * (font_size + 10)
    y_start = y0 + max(22, ((y1 - y0) - block_h) // 2)
    _draw_centered_wrapped(draw, _safe_text(text).upper(), f_b, cx, y_start, (x1 - x0) - 52, fill=txt_fill, max_lines=3, line_gap=10)


def _draw_comic_customer_bust(draw: ImageDraw.ImageDraw, cx: int, cy: int, scale: float = 1.0, mad: bool = False) -> None:
    ink = (16, 18, 24)
    s = scale
    # Shoulders & collared polo shirt (teal/navy combo distinct from KALU's orange)
    draw.chord([cx - int(130 * s), cy + int(56 * s), cx + int(130 * s), cy + int(235 * s)], start=180, end=360, fill=(13, 148, 136), outline=ink, width=6)
    draw.polygon([(cx - int(40 * s), cy + int(62 * s)), (cx, cy + int(98 * s)), (cx + int(40 * s), cy + int(62 * s))], fill=(255, 255, 255), outline=ink)
    # Ears
    draw.ellipse([cx - int(84 * s), cy - int(16 * s), cx - int(58 * s), cy + int(22 * s)], fill=(238, 192, 156), outline=ink, width=5)
    draw.ellipse([cx + int(58 * s), cy - int(16 * s), cx + int(84 * s), cy + int(22 * s)], fill=(238, 192, 156), outline=ink, width=5)
    # Face
    draw.ellipse([cx - int(74 * s), cy - int(80 * s), cx + int(74 * s), cy + int(72 * s)], fill=(246, 206, 174), outline=ink, width=6)
    # Backwards-brim dark denim cap seated neatly on top of forehead (zero awkward floating visor)
    draw.chord([cx - int(76 * s), cy - int(104 * s), cx + int(76 * s), cy - int(18 * s)], start=180, end=360, fill=(30, 58, 138), outline=ink, width=6)
    draw.rounded_rectangle([cx - int(78 * s), cy - int(58 * s), cx + int(78 * s), cy - int(38 * s)], radius=10, fill=(29, 78, 216), outline=ink, width=5)
    # Eyes + catchlights
    for ex in (-24, 24):
        draw.ellipse([cx + int((ex - 14) * s), cy - int(22 * s), cx + int((ex + 14) * s), cy + int(6 * s)], fill=(255, 255, 255), outline=ink, width=4)
        draw.ellipse([cx + int((ex - 5) * s), cy - int(12 * s), cx + int((ex + 7) * s), cy], fill=ink)
    if mad:
        draw.line([(cx - int(42 * s), cy - int(34 * s)), (cx - int(8 * s), cy - int(22 * s))], fill=ink, width=6)
        draw.line([(cx + int(42 * s), cy - int(34 * s)), (cx + int(8 * s), cy - int(22 * s))], fill=ink, width=6)
        # Expressive cartoon mustache + grumpy frown
        draw.chord([cx - int(28 * s), cy + int(10 * s), cx, cy + int(28 * s)], start=180, end=360, fill=(92, 64, 51), outline=ink, width=3)
        draw.chord([cx, cy + int(10 * s), cx + int(28 * s), cy + int(28 * s)], start=180, end=360, fill=(92, 64, 51), outline=ink, width=3)
        draw.arc([cx - int(20 * s), cy + int(32 * s), cx + int(20 * s), cy + int(52 * s)], start=190, end=350, fill=ink, width=5)
    else:
        draw.arc([cx - int(24 * s), cy + int(12 * s), cx + int(24 * s), cy + int(44 * s)], start=10, end=170, fill=ink, width=5)


def _render_comic_frame(ctx: dict[str, Any], active_sc: dict[str, Any], active_idx: int, t: float, sc_elapsed: float, sc_dur: float) -> Image.Image:
    frame = _build_bg_comic_frame(t)
    draw = ImageDraw.Draw(frame)
    cue = str(active_sc.get("visual_cue") or "comic_cover")
    cutout = ctx["cutout"]
    mascots = ctx["mascots"]
    ink = (16, 18, 24)
    orange = (255, 97, 0)

    _draw_hud_header(frame, draw, ctx["logo"], ctx["hook_badge"], t, ctx["total_dur"], ink, light_mode=True)

    eo = _ease_out_back(sc_elapsed / 0.36)
    pop_dy = int(round((1.0 - min(1.0, eo)) * 35))

    if cue == "comic_cover":
        _draw_comic_panel_box(draw, 72, 232 + pop_dy, 962, 1318 + pop_dy, (254, 240, 138))
        draw.rounded_rectangle([120, 260 + pop_dy, 910, 355 + pop_dy], radius=16, fill=(220, 38, 38), outline=ink, width=6)
        _draw_centered_wrapped(draw, active_sc["headline"], _font(FONT_BLACK, 44), 515, 282 + pop_dy, 740, fill=(255, 255, 255), stroke_fill=ink, stroke_width=4)
        m_sal = mascots.get("saludo")
        if m_sal is not None:
            _paste_centered_scaled(frame, m_sal, 410, 875 + pop_dy, 0.92)
        if cutout is not None:
            _paste_centered_scaled(frame, cutout, 745, 760 + pop_dy, 0.72)
        draw.rounded_rectangle([130, 1175 + pop_dy, 900, 1275 + pop_dy], radius=18, fill=(255, 255, 255), outline=ink, width=5)
        _draw_centered_wrapped(draw, active_sc.get("sub_badge") or "EDICIÓN ELDORADO", _font(FONT_BLACK, 32), 515, 1205 + pop_dy, 720, fill=ink)

    elif cue == "panel_cliente":
        _draw_comic_panel_box(draw, 72, 238 + pop_dy, 962, 1318 + pop_dy, (186, 230, 253))
        draw.rounded_rectangle([110, 265 + pop_dy, 520, 322 + pop_dy], radius=10, fill=(250, 204, 21), outline=ink, width=4)
        draw.text((132, 279 + pop_dy), "ENTRA UN CLIENTE...", font=_font(FONT_BLACK, 24), fill=ink)
        _draw_speech_balloon(draw, 108, 355 + pop_dy, 926, 610 + pop_dy, (390, 685 + pop_dy), active_sc["headline"], font_size=36)
        _draw_comic_customer_bust(draw, 370, 935 + pop_dy, scale=1.55, mad=True)
        if cutout is not None:
            _paste_centered_scaled(frame, cutout, 735, 925 + pop_dy, 0.76)

    elif cue == "panel_kalu_tool":
        _draw_comic_panel_box(draw, 72, 238 + pop_dy, 962, 1318 + pop_dy, (254, 215, 170))
        _draw_speech_balloon(draw, 108, 280 + pop_dy, 926, 520 + pop_dy, (340, 595 + pop_dy), active_sc["headline"], fill=(255, 255, 255), font_size=34)
        m_exp = mascots.get("explicando") or mascots.get("saludo")
        if m_exp is not None:
            _paste_centered_scaled(frame, m_exp, 340, 915 + pop_dy, 0.88)
        if cutout is not None:
            pts = []
            for i in range(16):
                a = i * math.pi / 8.0 + t * 0.5
                r_sp = 235 if i % 2 == 0 else 170
                pts.append((725 + int(math.cos(a) * r_sp), 905 + pop_dy + int(math.sin(a) * r_sp)))
            draw.polygon(pts, fill=(255, 255, 255), outline=ink)
            _paste_centered_scaled(frame, cutout, 725, 905 + pop_dy, 0.78)

    elif cue == "panel_tension":
        jx = int(round(math.sin(t * 42.0) * 5))
        jy = int(round(math.cos(t * 50.0) * 5))
        _draw_comic_panel_box(draw, 72 + jx, 238 + jy, 962 + jx, 1318 + jy, (239, 68, 68))
        for i in range(28):
            a = (2 * math.pi * i) / 28.0
            draw.line(
                [(520 + int(math.cos(a) * 180), 920 + int(math.sin(a) * 180)), (520 + int(math.cos(a) * 430), 920 + int(math.sin(a) * 380))],
                fill=(254, 202, 202),
                width=5,
            )
        _draw_speech_balloon(draw, 108 + jx, 285 + jy, 926 + jx, 560 + jy, (500 + jx, 635 + jy), active_sc["headline"], fill=(254, 240, 138), font_size=36)
        _draw_comic_customer_bust(draw, 520 + jx, 965 + jy, scale=1.75, mad=True)

    elif cue == "panel_jaja":
        slam = _clamp01(sc_elapsed / 0.25)
        shake = int(round(math.sin(t * 55.0) * (10.0 * (1.0 - min(1.0, sc_elapsed / 0.55)))))
        _draw_comic_panel_box(draw, 72 + shake, 238, 962 + shake, 1318, (254, 249, 195))
        m_risa = mascots.get("risa") or mascots.get("saludo")
        if m_risa is not None:
            _paste_centered_scaled(frame, m_risa, 315 + shake, 945, 0.88)
        if cutout is not None:
            _paste_centered_scaled(frame, cutout, 765 + shake, 1015, 0.68)

        bx, by = 710 + shake, 445
        sp_scale = _ease_out_back(slam)
        pts = []
        for i in range(20):
            a = i * math.pi / 10.0
            r_sp = int(round((205 if i % 2 == 0 else 142) * sp_scale))
            pts.append((bx + int(math.cos(a) * r_sp), by + int(math.sin(a) * r_sp)))
        draw.polygon(pts, fill=(220, 38, 38), outline=ink)
        f_jj = _font(FONT_BLACK, max(24, int(round(72 * min(1.05, sp_scale)))))
        jb = draw.textbbox((0, 0), "¡JAJA!", font=f_jj, stroke_width=5)
        draw.text((bx - (jb[2] - jb[0]) // 2, by - (jb[3] - jb[1]) // 2 - jb[1]), "¡JAJA!", font=f_jj, fill=(250, 204, 21), stroke_width=5, stroke_fill=ink)
        draw.rounded_rectangle([108, 260, 480, 325], radius=12, fill=(255, 255, 255), outline=ink, width=4)
        draw.text((130, 278), active_sc.get("sub_badge") or "¡CLÁSICO!", font=_font(FONT_BLACK, 24), fill=ink)

    else:  # panel_cta
        _draw_cta_banner_box(frame, draw, cutout, mascots.get("cta"), sc_elapsed, "PINZAS BIASSONI EN KALU", "COMPARTILO CON UN AMIGO FERRETERO", dark_mode=False, accent=orange, t=t)

    return frame


def _render_mito_frame(ctx: dict[str, Any], active_sc: dict[str, Any], active_idx: int, t: float, sc_elapsed: float, sc_dur: float) -> Image.Image:
    frame = ctx["bg"].copy()
    draw = ImageDraw.Draw(frame)
    sc_prog = _clamp01(sc_elapsed / max(0.5, sc_dur))
    cue = str(active_sc.get("visual_cue") or "split_hook")
    cutout = ctx["cutout"]
    mascot_cta = ctx["mascots"].get("cta")
    info = _product_info(ctx)
    bullets = _product_bullets(info, 3)
    is_led = ("led" in info["id"]) or ("lampara" in info["id"]) or ("lámpara" in info["title"].lower()) or ("candela" in info["brand"].lower())
    crimson = (220, 38, 38)
    emerald = (22, 163, 74)
    gold = (250, 204, 21)
    orange = (255, 97, 0)

    head_acc = crimson if cue in ("split_hook", "myth_stamp") else emerald
    _draw_hud_header(frame, draw, ctx["logo"], ctx["hook_badge"], t, ctx["total_dur"], head_acc, light_mode=False, platform=str(ctx.get("platform") or "instagram"))

    if cue == "cta_myth":
        _draw_scene_title_block(draw, active_sc["headline"], active_sc.get("sub_badge", ""), sc_elapsed, pill_bg=emerald, pill_fg=(255, 255, 255))
        _draw_cta_banner_box(frame, draw, cutout, mascot_cta, sc_elapsed, info["full_title"], info["subtitle"], dark_mode=True, accent=emerald, t=t, platform=str(ctx.get("platform") or "instagram"))
        return frame

    y_after = _draw_scene_title_block(draw, active_sc["headline"], active_sc.get("sub_badge", ""), sc_elapsed, pill_bg=head_acc, pill_fg=(255, 255, 255))
    stage_top = max(365, y_after + 14)

    if cue == "split_hook":
        eo = _ease_out_cubic(sc_elapsed / 0.35)
        off_l = int(round((1.0 - eo) * -280))
        off_r = int(round((1.0 - eo) * 280))
        myth_txt = "GASTA ENERGÍA TODO EL DÍA" if is_led else (_safe_text(active_sc.get("sub_badge") or f"MITO COMÚN EN EL TALLER")[:44])
        real_txt = "SOLO PRENDE CUANDO DETECTA MOVIMIENTO" if is_led else (bullets[0][1][:54] or info["subtitle"])
        draw.rounded_rectangle([72 + off_l, stage_top + 10, 968 + off_l, stage_top + 410], radius=28, fill=(127, 29, 29), outline=crimson, width=4)
        draw.text((120 + off_l, stage_top + 60), "MITO", font=_font(FONT_BLACK, 82), fill=(254, 202, 202))
        _draw_centered_wrapped(draw, myth_txt, _font(FONT_EXTRABOLD, 34), 520 + off_l, stage_top + 195, 760, fill=(255, 255, 255))

        draw.rounded_rectangle([72 + off_r, stage_top + 460, 968 + off_r, 1280], radius=28, fill=(20, 83, 45), outline=emerald, width=4)
        draw.text((120 + off_r, stage_top + 510), "REALIDAD", font=_font(FONT_BLACK, 72), fill=(187, 247, 208))
        _draw_centered_wrapped(draw, real_txt, _font(FONT_EXTRABOLD, 32), 520 + off_r, stage_top + 635, 760, fill=(255, 255, 255))

        if cutout is not None:
            draw.ellipse([660, stage_top + 280, 950, stage_top + 570], fill=(24, 28, 38), outline=gold, width=4)
            _paste_centered_scaled(frame, cutout, 805, stage_top + 425, 0.56)
        _draw_icon_bolt(draw, 520, stage_top + 435, 54, fill=gold)

    elif cue == "myth_stamp":
        stamped = sc_elapsed >= 0.70
        shake = int(round(math.sin(t * 60.0) * (10.0 * (1.0 - min(1.0, max(0.0, sc_elapsed - 0.70) / 0.35))))) if stamped else 0
        draw.rounded_rectangle([72 + shake, stage_top + 10, 968 + shake, 1275], radius=30, fill=(56, 18, 24), outline=crimson, width=4)
        stamp_hdr = "EL MEDIDOR NO GIRA SOLO POR EL SENSOR" if is_led else (_safe_text(active_sc.get("sub_badge") or f"DESMITIFICANDO: {info['title'][:28]}")[:46])
        _draw_centered_wrapped(draw, stamp_hdr, _font(FONT_EXTRABOLD, 32), 520 + shake, stage_top + 60, 780, fill=(254, 202, 202))

        mcx, mcy = 520 + shake, stage_top + 445
        if is_led:
            draw.ellipse([mcx - 190, mcy - 190, mcx + 190, mcy + 190], fill=(28, 18, 24), outline=(185, 28, 28), width=6)
            ang = t * 4.5 if not stamped else 3.1
            draw.line([(mcx, mcy), (mcx + int(math.cos(ang) * 145), mcy + int(math.sin(ang) * 145))], fill=gold, width=10)
            draw.ellipse([mcx - 18, mcy - 18, mcx + 18, mcy + 18], fill=(255, 255, 255))
        else:
            draw.ellipse([mcx - 210, mcy - 210, mcx + 210, mcy + 210], fill=(34, 20, 26), outline=(185, 28, 28), width=5)
            if cutout is not None:
                _paste_centered_scaled(frame, cutout, mcx, mcy, 0.78)

        if stamped:
            sp = _ease_out_back((sc_elapsed - 0.70) / 0.25)
            bw, bh = int(round(620 * sp)), int(round(165 * sp))
            bx0, by0 = 520 - bw // 2 + shake, mcy - bh // 2
            draw.rounded_rectangle([bx0, by0, bx0 + bw, by0 + bh], radius=22, fill=(255, 255, 255), outline=crimson, width=12)
            _draw_icon_cross(draw, bx0 + int(bw * 0.16), by0 + bh // 2, max(16, int(34 * min(1.0, sp))), bg=crimson)
            f_st = _font(FONT_BLACK, max(20, int(round(62 * min(1.0, sp)))))
            draw.text((bx0 + int(bw * 0.28), by0 + int(bh * 0.28)), "MITO FALSO", font=f_st, fill=crimson)

    elif cue == "radar_wipe":
        wipe_p = _ease_out_cubic(sc_elapsed / 0.28)
        draw.rounded_rectangle([72, stage_top + 10, 968, 1275], radius=30, fill=(14, 46, 30), outline=emerald, width=4)
        if wipe_p < 1.0:
            x_wipe = int(round(72 + 896 * wipe_p))
            draw.rectangle([x_wipe, stage_top + 10, 968, 1275], fill=(56, 18, 24))

        bcx, bcy = 520, stage_top + 380
        for k in range(3):
            rp = ((t * 0.85 + k * 0.33) % 1.0)
            rr = int(round(115 + rp * 205))
            c_val = int(round(160 * (1.0 - rp)))
            draw.ellipse([bcx - rr, bcy - rr, bcx + rr, bcy + rr], outline=(34, min(255, 110 + c_val), 94), width=4)

        detected = sc_prog >= 0.36
        if detected:
            _paste_centered_scaled(frame, ctx["gold_glow"], bcx, bcy - 40, 1.35 + 0.12 * math.sin(t * 6.0))
        if cutout is not None:
            _paste_centered_scaled(frame, cutout, bcx, bcy, 0.84)

        if is_led:
            dot_x = int(round(145 + 750 * sc_prog))
            dot_y = stage_top + 690
            draw.line([(135, dot_y), (905, dot_y)], fill=(30, 80, 52), width=6)
            draw.rounded_rectangle([320, dot_y - 36, 720, dot_y + 36], radius=16, fill=(20, 83, 45), outline=emerald, width=2)
            draw.ellipse([dot_x - 20, dot_y - 20, dot_x + 20, dot_y + 20], fill=gold if detected else (220, 226, 236))

            st_col = gold if detected else (148, 163, 184)
            st_txt = "MOVIMIENTO DETECTADO · ON" if detected else "ESPERANDO MOVIMIENTO · MODO AHORRO"
            draw.rounded_rectangle([140, dot_y + 66, 900, 1225], radius=20, fill=(20, 74, 42) if detected else (22, 34, 40), outline=st_col, width=3)
            _draw_centered_wrapped(draw, st_txt, _font(FONT_BLACK, 30), 520, dot_y + 92, 710, fill=st_col)
        else:
            box_y = stage_top + 650
            draw.rounded_rectangle([130, box_y, 910, 1225], radius=22, fill=(20, 74, 42), outline=gold, width=3)
            _draw_centered_wrapped(draw, f"LA VERDAD: {bullets[0][0]}"[:34], _font(FONT_BLACK, 30), 520, box_y + 28, 720, fill=gold, max_lines=1)
            _draw_centered_wrapped(draw, bullets[0][1][:64], _font(FONT_BOLD, 25), 520, box_y + 78, 720, fill=(255, 255, 255), max_lines=2)

    elif cue == "savings_bars":
        draw.rounded_rectangle([72, stage_top + 10, 968, 1275], radius=30, fill=(22, 26, 36), outline=emerald, width=3)
        if is_led:
            _draw_centered_wrapped(draw, "CONSUMO COMPARADO EN PASILLO", _font(FONT_EXTRABOLD, 32), 520, stage_top + 48, 820, fill=(255, 255, 255))

            p1 = _ease_out_cubic(sc_prog / 0.65)
            y1 = stage_top + 165
            draw.text((116, y1), "FOCO COMÚN (TODA LA NOCHE)", font=_font(FONT_EXTRABOLD, 26), fill=(254, 202, 202))
            draw.rounded_rectangle([116, y1 + 48, 924, y1 + 116], radius=18, fill=(38, 42, 54))
            draw.rounded_rectangle([116, y1 + 48, 116 + max(24, int(round(808 * p1))), y1 + 116], radius=18, fill=crimson)
            draw.text((775, y1), f"{int(round(100 * p1))}%", font=_font(FONT_BLACK, 34), fill=crimson)

            p2 = _ease_out_cubic(sc_prog / 0.50)
            y2 = y1 + 210
            draw.text((116, y2), "LED SENSOR CANDELA", font=_font(FONT_EXTRABOLD, 26), fill=(187, 247, 208))
            draw.rounded_rectangle([116, y2 + 48, 924, y2 + 116], radius=18, fill=(38, 42, 54), outline=emerald, width=2)
            draw.rounded_rectangle([116, y2 + 48, 116 + max(24, int(round(165 * p2))), y2 + 116], radius=18, fill=emerald)
            draw.text((775, y2), f"{int(round(20 * p2))}%", font=_font(FONT_BLACK, 34), fill=emerald)
            if p2 >= 0.9:
                draw.rounded_rectangle([305, y2 + 58, 905, y2 + 106], radius=14, fill=(20, 83, 45))
                draw.text((330, y2 + 69), "PRENDE SOLO CUANDO PASÁS", font=_font(FONT_EXTRABOLD, 23), fill=(255, 255, 255))

            draw.rounded_rectangle([116, y2 + 185, 924, 1215], radius=24, fill=(20, 83, 45), outline=emerald, width=2)
            if cutout is not None:
                _paste_centered_scaled(frame, cutout, 255, y2 + 305, 0.45)
            draw.text((400, y2 + 230), "CUIDA TU BOLETA", font=_font(FONT_BLACK, 36), fill=gold)
            draw.text((400, y2 + 282), "Y DURA MUCHÍSIMO MÁS", font=_font(FONT_BOLD, 26), fill=(255, 255, 255))
        else:
            _draw_centered_wrapped(draw, "COMPARATIVA REAL EN EL TALLER", _font(FONT_EXTRABOLD, 32), 520, stage_top + 48, 820, fill=(255, 255, 255))

            p1 = _ease_out_cubic(sc_prog / 0.65)
            y1 = stage_top + 165
            draw.text((116, y1), "MITO / USO INCORRECTO", font=_font(FONT_EXTRABOLD, 26), fill=(254, 202, 202))
            draw.rounded_rectangle([116, y1 + 48, 924, y1 + 116], radius=18, fill=(38, 42, 54))
            draw.rounded_rectangle([116, y1 + 48, 116 + max(24, int(round(360 * p1))), y1 + 116], radius=18, fill=crimson)
            draw.text((775, y1), f"{int(round(45 * p1))}%", font=_font(FONT_BLACK, 34), fill=crimson)

            p2 = _ease_out_cubic(sc_prog / 0.50)
            y2 = y1 + 210
            draw.text((116, y2), f"{info['brand']} · USO CORRECTO"[:28], font=_font(FONT_EXTRABOLD, 26), fill=(187, 247, 208))
            draw.rounded_rectangle([116, y2 + 48, 924, y2 + 116], radius=18, fill=(38, 42, 54), outline=emerald, width=2)
            draw.rounded_rectangle([116, y2 + 48, 116 + max(24, int(round(808 * p2))), y2 + 116], radius=18, fill=emerald)
            draw.text((755, y2), f"{int(round(100 * p2))}%", font=_font(FONT_BLACK, 34), fill=emerald)
            if p2 >= 0.9:
                draw.rounded_rectangle([320, y2 + 58, 905, y2 + 106], radius=14, fill=(20, 83, 45))
                draw.text((345, y2 + 69), "RENDIMIENTO Y VIDA ÚTIL REAL", font=_font(FONT_EXTRABOLD, 23), fill=(255, 255, 255))

            draw.rounded_rectangle([116, y2 + 185, 924, 1215], radius=24, fill=(20, 83, 45), outline=emerald, width=2)
            if cutout is not None:
                _paste_centered_scaled(frame, cutout, 255, y2 + 305, 0.45)
            _draw_centered_wrapped(draw, bullets[1][0][:28], _font(FONT_BLACK, 34), 635, y2 + 225, 450, fill=gold, max_lines=2)
            _draw_centered_wrapped(draw, bullets[1][1][:54], _font(FONT_BOLD, 25), 635, y2 + 295, 450, fill=(255, 255, 255), max_lines=2)

    else:  # bulb_spotlight
        draw.rounded_rectangle([72, stage_top + 10, 968, 1275], radius=30, fill=(20, 26, 36), outline=emerald, width=3)
        if cutout is not None:
            float_dy = int(round(math.sin(t * 2.8) * 10))
            _paste_centered_scaled(frame, ctx["gold_glow"], 275, 760 + float_dy, 1.05)
            _paste_centered_scaled(frame, cutout, 275, 760 + float_dy, 0.85)
        if is_led:
            chips = [
                ("ROSCA E27 COMÚN", "ENROSCÁS COMO CUALQUIER FOCO", emerald),
                ("SENSOR INTEGRADO", "SE ACTIVA SOLO AL PASO", orange),
                ("CERO CABLEADO", "INSTALACIÓN EN SEGUNDOS", (56, 189, 248)),
            ]
        else:
            acc_list = [emerald, orange, (56, 189, 248)]
            chips = [(bullets[i][0][:24], bullets[i][1][:48], acc_list[i]) for i in range(3)]
        for idx, (c1, c2, acc) in enumerate(chips):
            ep = _ease_out_back((sc_elapsed - idx * 0.24) / 0.40)
            slide_x = int(round((1.0 - min(1.0, ep)) * 200))
            ry = stage_top + 95 + idx * 230
            rx = 475 + slide_x
            draw.rounded_rectangle([rx, ry, min(945, rx + 465), ry + 185], radius=22, fill=(28, 36, 48), outline=acc, width=3)
            _draw_icon_check(draw, rx + 42, ry + 92, 22, bg=acc, fg=(16, 20, 28))
            draw.text((rx + 80, ry + 42), c1, font=_font(FONT_BLACK, 28), fill=(255, 255, 255))
            _draw_centered_wrapped(draw, c2, _font(FONT_BOLD, 21), rx + 265, ry + 94, 345, fill=(205, 222, 238))

    return frame


_FRAME_FNS: dict[str, Callable[..., Image.Image]] = {
    "blueprint_curioso": _render_blueprint_frame,
    "tutorial_cards": _render_tutorial_frame,
    "sketch_chat": _render_sketch_chat_frame,
    "comic_strip": _render_comic_frame,
    "mito_realidad": _render_mito_frame,
}


def render_model_frame(
    visual_model: str,
    script: dict[str, Any],
    product: dict[str, Any] | None,
    t: float = 1.5,
    total_dur: float = 34.0,
) -> Image.Image:
    """Render a single 1080x1920 RGB frame for the requested visual model (great for smoke tests)."""
    model_key = (visual_model or "").strip().lower()
    if model_key not in _FRAME_FNS:
        raise ValueError(f"Modelo visual desconocido: {visual_model}")

    scenes = list(script.get("scenes") or [])
    if not scenes:
        raise ValueError("El guion no tiene escenas.")

    bg_map = {
        "blueprint_curioso": _build_bg_blueprint,
        "tutorial_cards": _build_bg_tutorial,
        "sketch_chat": _build_bg_chat,
        "mito_realidad": _build_bg_mito,
    }
    bg = bg_map[model_key]() if model_key in bg_map else None

    ctx = {
        "bg": bg,
        "logo": _load_logo(60),
        "cutout": _load_cutout(product, (460, 460)),
        "product": dict(product or {}),
        "platform": str(script.get("platform") or "instagram").strip().lower(),
        "mascots": _load_mascot_dict(),
        "gold_glow": _bake_radial_glow(420, (250, 204, 21), max_alpha=155),
        "hook_badge": str(script.get("hook_badge") or "FERRETERÍA KALU"),
        "scenes": scenes,
        "total_dur": total_dur,
    }

    seg_d = total_dur / float(len(scenes))
    active_idx = min(len(scenes) - 1, max(0, int(t / seg_d)))
    active_sc = scenes[active_idx]
    sc_elapsed = max(0.0, t - active_idx * seg_d)
    return _FRAME_FNS[model_key](ctx, active_sc, active_idx, t, sc_elapsed, seg_d)


YT_CLOSING_SPOKEN = "¡Suscribite, dale like, compartí y seguinos para más consejos!"


def _draw_styled_outro(
    model_key: str,
    mascot_cta: Image.Image | None,
    logo_large: Image.Image | None,
    show_closing: bool = True,
    platform: str = "instagram",
) -> Image.Image:
    is_light = model_key == "tutorial_cards"
    is_yt = platform == "youtube_shorts"
    bg_c = (244, 239, 231) if is_light else (16, 18, 24)
    panel_c = (255, 255, 255) if is_light else (26, 30, 42)
    panel_border = (224, 216, 204) if is_light else (52, 60, 82)
    txt_c = (24, 27, 34) if is_light else (255, 255, 255)
    sub_c = (95, 102, 118) if is_light else (196, 206, 224)
    acc = (220, 38, 38) if is_yt else {"blueprint_curioso": (56, 189, 248), "mito_realidad": (22, 163, 74)}.get(model_key, (255, 97, 0))

    card = Image.new("RGB", (VIDEO_W, VIDEO_H), bg_c)
    draw = ImageDraw.Draw(card)

    # Subtle top header band + accent bars for depth
    header_c = (234, 226, 214) if is_light else (24, 27, 38)
    draw.rectangle([0, 0, VIDEO_W, 330], fill=header_c)
    draw.rectangle([0, 0, VIDEO_W, 18], fill=acc)
    draw.rectangle([0, 326, VIDEO_W, 332], fill=(255, 97, 0))
    draw.rectangle([0, VIDEO_H - 18, VIDEO_W, VIDEO_H], fill=(255, 97, 0))

    # Top logo badge (y: 112..288)
    draw.ellipse([VIDEO_W // 2 - 88, 112, VIDEO_W // 2 + 88, 288], fill=(255, 255, 255), outline=acc, width=6)
    if logo_large is not None:
        logo_fit = logo_large.copy()
        logo_fit.thumbnail((132, 132), Image.Resampling.LANCZOS)
        card.paste(logo_fit, (VIDEO_W // 2 - logo_fit.width // 2, 200 - logo_fit.height // 2), logo_fit)

    # Soft spotlight circle behind mascot (y: 365..945) so mascot never touches logo or bottom card
    halo_c = (255, 255, 255) if is_light else (28, 34, 48)
    draw.ellipse([VIDEO_W // 2 - 275, 380, VIDEO_W // 2 + 275, 930], fill=halo_c, outline=panel_border, width=4)
    if mascot_cta is not None:
        _paste_centered_scaled(card, mascot_cta, VIDEO_W // 2, 660, 0.68)

    # Clean elevated CTA card below mascot (y: 970..1635) so text never overlaps mascot
    draw.rounded_rectangle([76, 970, VIDEO_W - 76, 1635], radius=38, fill=panel_c, outline=panel_border, width=4)
    draw.rounded_rectangle([76, 970, VIDEO_W - 76, 986], radius=8, fill=acc)

    if is_yt:
        _draw_centered_wrapped(draw, "¡GRACIAS POR MIRAR!", _font(FONT_BLACK, 54), VIDEO_W // 2, 1045, 860, fill=txt_c, line_gap=14)
        draw.rounded_rectangle([VIDEO_W // 2 - 120, 1140, VIDEO_W // 2 + 120, 1147], radius=4, fill=(255, 97, 0))

        draw.rounded_rectangle([130, 1190, VIDEO_W - 130, 1308], radius=28, fill=(220, 38, 38))
        f_web = _font(FONT_BLACK, 44)
        web_txt = "SUSCRIBITE · DALE LIKE"
        wb = draw.textbbox((0, 0), web_txt, font=f_web)
        draw.text(((VIDEO_W - (wb[2] - wb[0])) // 2, 1223), web_txt, font=f_web, fill=(255, 255, 255))

        if show_closing:
            draw.rounded_rectangle([180, 1345, VIDEO_W - 180, 1445], radius=24, fill=(255, 97, 0))
            _draw_centered_wrapped(draw, "COMPARTÍ Y SEGUINOS", _font(FONT_BLACK, 38), VIDEO_W // 2, 1372, 700, fill=(255, 255, 255))

        _draw_centered_wrapped(draw, "Nuevo consejo de ferretería cada día", _font(FONT_BOLD, 27), VIDEO_W // 2, 1515, 840, fill=sub_c)
        return card

    _draw_centered_wrapped(draw, "CONSEGUILO EN FERRETERÍA KALU", _font(FONT_BLACK, 48), VIDEO_W // 2, 1025, 860, fill=txt_c, line_gap=12)
    draw.rounded_rectangle([VIDEO_W // 2 - 120, 1165, VIDEO_W // 2 + 120, 1172], radius=4, fill=(255, 97, 0))

    draw.rounded_rectangle([130, 1210, VIDEO_W - 130, 1326], radius=28, fill=(255, 97, 0))
    f_wa = _font(FONT_BLACK, 46)
    wa_txt = "WHATSAPP  3751-345909"
    wb = draw.textbbox((0, 0), wa_txt, font=f_wa)
    draw.text(((VIDEO_W - (wb[2] - wb[0])) // 2, 1242), wa_txt, font=f_wa, fill=(255, 255, 255))

    _draw_centered_wrapped(draw, "ferreteriakalu.com.ar · Eldorado, Misiones", _font(FONT_BOLD, 27), VIDEO_W // 2, 1430, 840, fill=sub_c)
    return card


def render_styled_reel(
    script: dict[str, Any],
    product: dict[str, Any] | None,
    output_mp4: Path,
    cover_jpg: Path | None = None,
) -> dict[str, Any]:
    """Render a full 24fps 1080x1920 MP4 using one of the 5 distinct visual Reel models."""
    model_key = str(script.get("visual_model") or "").strip().lower()
    if model_key not in _FRAME_FNS:
        raise ValueError(f"Modelo visual no soportado en render_styled_reel: {model_key}")
    scenes = list(script.get("scenes") or [])
    if not scenes:
        raise ValueError("El guion no tiene escenas.")
    platform = str(script.get("platform") or "instagram").strip().lower()

    output_mp4 = Path(output_mp4)
    output_mp4.parent.mkdir(parents=True, exist_ok=True)
    if cover_jpg is None:
        cover_jpg = output_mp4.with_name(output_mp4.stem + "_portada.jpg")

    with tempfile.TemporaryDirectory(prefix=f"kalu_{model_key}_") as tmp:
        tmp_dir = Path(tmp)

        # 1. Synthesize voiceover per scene with speaker awareness + final closing CTA after 1s pause
        scene_wavs: list[Path] = []
        scene_synth: list[dict[str, Any]] = []
        tts_providers: set[str] = set()
        for idx, sc in enumerate(scenes):
            w_out = tmp_dir / f"scene_{idx}.wav"
            res = synthesize_speech(sc["narration"], w_out, speaker=str(sc.get("speaker") or "kalu"))
            scene_wavs.append(res["wav_path"])
            scene_synth.append(res)
            tts_providers.add(str(res.get("provider", "edge_tts")))

        intro_silence = 0.25
        base_inter = [0.16 for _ in range(max(0, len(scenes) - 1))]
        if platform == "youtube_shorts":
            closing_res = synthesize_speech(YT_CLOSING_SPOKEN, tmp_dir / "closing_outro.wav", speaker="kalu")
            tts_providers.add(str(closing_res.get("provider", "edge_tts")))
            closing_pause = 0.7
            closing_tail = 1.1
            spoken_sum = sum(r["duration"] for r in scene_synth) + float(closing_res["duration"])
            voice_segs = [*scene_wavs, closing_res["wav_path"]]
            inter_gaps = [*base_inter, closing_pause]
        else:
            # Instagram Reels end cleanly after Scene 6 without "¡Te esperamos!"
            closing_pause = 0.0
            closing_tail = 1.8
            spoken_sum = sum(r["duration"] for r in scene_synth)
            voice_segs = list(scene_wavs)
            inter_gaps = list(base_inter)

        raw_total = intro_silence + spoken_sum + sum(base_inter) + closing_pause + closing_tail
        if raw_total < MIN_DURATION_SEC:
            deficit = MIN_DURATION_SEC - raw_total
            closing_tail += min(1.0, deficit * 0.4)
            rem = MIN_DURATION_SEC - (intro_silence + spoken_sum + sum(base_inter) + closing_pause + closing_tail)
            if rem > 0 and base_inter:
                add_g = rem / float(len(base_inter))
                base_inter = [g + add_g for g in base_inter]
                inter_gaps = [*base_inter, closing_pause] if platform == "youtube_shorts" else list(base_inter)

        voice_merged = tmp_dir / "voice_merged.wav"
        total_dur = _concat_voice_segments(
            voice_segs,
            intro_silence,
            inter_gaps,
            closing_tail,
            voice_merged,
        )

        # 2. Build timeline & SFX events
        timeline_scenes: list[dict[str, Any]] = []
        sfx_events: list[tuple[float, str]] = []
        cursor = intro_silence
        for idx, (sc, res) in enumerate(zip(scenes, scene_synth)):
            sc_start = cursor
            sc_end = cursor + float(res["duration"])
            sfx_kind = str(sc.get("sfx") or "none").strip().lower()
            if sfx_kind and sfx_kind != "none":
                if sfx_kind == "rimshot":
                    sfx_ts = sc_start + max(0.20, float(res["duration"]) * 0.55)
                elif sfx_kind == "stamp":
                    sfx_ts = sc_start + 0.70
                else:
                    sfx_ts = sc_start + 0.03
                sfx_events.append((sfx_ts, sfx_kind))

            shifted_words = [
                {"word": w["word"], "start": sc_start + float(w["start"]), "end": sc_start + float(w["end"])}
                for w in res["words"]
            ]
            chunks = _build_subtitle_chunks(shifted_words, max_words=4)
            gap_after = base_inter[idx] if idx < len(base_inter) else 0.0
            timeline_scenes.append({**sc, "start": sc_start, "end": sc_end + gap_after, "chunks": chunks})
            cursor = sc_end + gap_after
        outro_start = cursor
        closing_start = outro_start + closing_pause

        # 3. Mix audio bed + voice + SFX
        final_audio = tmp_dir / "final_audio.wav"
        mix_reel_audio(
            voice_merged,
            total_dur,
            sfx_events,
            mood=str(script.get("mood", "upbeat")),
            output_wav=final_audio,
        )

        # 4. Preload backgrounds, cutouts, mascots ONCE in RAM
        bg_builders = {
            "blueprint_curioso": _build_bg_blueprint,
            "tutorial_cards": _build_bg_tutorial,
            "sketch_chat": _build_bg_chat,
            "mito_realidad": _build_bg_mito,
        }
        bg = bg_builders[model_key]() if model_key in bg_builders else None
        mascots = _load_mascot_dict()
        logo_small = _load_logo(60)
        logo_large = _load_logo(152)
        outro_card_wait = _draw_styled_outro(model_key, mascots.get("cta"), logo_large, show_closing=False, platform=platform)
        outro_card_final = _draw_styled_outro(model_key, mascots.get("cta"), logo_large, show_closing=True, platform=platform)

        ctx = {
            "bg": bg,
            "logo": logo_small,
            "cutout": _load_cutout(product, (460, 460)),
            "product": dict(product or {}),
            "platform": platform,
            "mascots": mascots,
            "gold_glow": _bake_radial_glow(420, (250, 204, 21), max_alpha=155),
            "hook_badge": str(script.get("hook_badge") or "FERRETERÍA KALU"),
            "scenes": timeline_scenes,
            "total_dur": total_dur,
        }

        frame_fn = _FRAME_FNS[model_key]
        pill_colors = {
            "blueprint_curioso": (56, 189, 248),
            "tutorial_cards": (255, 97, 0),
            "sketch_chat": (255, 97, 0),
            "comic_strip": (220, 38, 38),
            "mito_realidad": (22, 163, 74),
        }
        sub_pill = pill_colors.get(model_key, (255, 97, 0))
        is_light_sub = model_key == "tutorial_cards"

        total_frames = int(math.ceil(total_dur * FPS))
        cover_saved = False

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
                    card_out = outro_card_final if t >= closing_start else outro_card_wait
                    proc.stdin.write(card_out.tobytes())
                    continue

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
                sc_dur = max(0.5, active_sc["end"] - active_sc["start"])
                frame = frame_fn(ctx, active_sc, active_idx, t, sc_elapsed, sc_dur)

                # Smooth 0.22s wipe/dissolve transition between beats (skipped inside accumulating chat)
                fade_dur = 0.22
                if active_idx > 0 and sc_elapsed < fade_dur and model_key != "sketch_chat":
                    prev_sc = timeline_scenes[active_idx - 1]
                    prev_dur = max(0.5, prev_sc["end"] - prev_sc["start"])
                    prev_frame = frame_fn(ctx, prev_sc, active_idx - 1, min(t, prev_sc["end"]), prev_dur, prev_dur)
                    frame = Image.blend(prev_frame, frame, sc_elapsed / fade_dur)

                # Draw active karaoke subtitles inside safe zone y=1445..1605
                active_chunk = None
                for ch in active_sc["chunks"]:
                    if ch["start"] - 0.05 <= t <= ch["end"] + 0.22:
                        active_chunk = ch
                        break
                if active_chunk is None and active_sc["chunks"]:
                    past = [ch for ch in active_sc["chunks"] if ch["start"] - 0.05 <= t]
                    active_chunk = past[-1] if past else active_sc["chunks"][0]
                if active_chunk:
                    _draw_model_subtitles(
                        frame,
                        active_chunk,
                        t,
                        pill_fill=sub_pill,
                        speaker=str(active_sc.get("speaker") or "kalu"),
                        light_mode=is_light_sub,
                    )

                if not cover_saved and sc_elapsed >= 0.48 and t >= 0.9:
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
            outro_card_final.save(cover_jpg, format="JPEG", quality=90)

        final_dur = _probe_media_duration(output_mp4)
        return {
            "mp4_path": str(output_mp4),
            "cover_path": str(cover_jpg),
            "duration_sec": round(final_dur, 2),
            "size_bytes": output_mp4.stat().st_size,
            "tts_providers": sorted(tts_providers),
            "visual_model": model_key,
            "closing_pause_sec": closing_pause,
            "closing_start_sec": round(closing_start, 2),
        }
