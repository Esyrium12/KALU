"""Render a high-polish 2.5D shaded 24fps animated prueba video (Hollow Brick vs Nylon Anchor) to Drive 'prueba'."""
from __future__ import annotations

import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFilter

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "src"))

from drive_sync import get_backend, load_drive_folders
from notifier import post_discord_bot_message
from reel_models import _build_subtitle_chunks, _concat_voice_segments, _draw_styled_outro, _font, _load_mascot_dict
from reel_renderer import FONT_BLACK, FONT_BOLD, VIDEO_H, VIDEO_W, _draw_karaoke_subtitles
from scene_generator import LOGO_REF
from sfx_music import mix_reel_audio
from tts_engine import synthesize_speech

VIDEO_FPS = 24

PRUEBA_SCRIPT: dict[str, Any] = {
    "title": "LADRILLO HUECO VS TARUGO CON TOPE DE NYLON",
    "hook_badge": "DATO CURIOSO · EN TIEMPO REAL",
    "mood": "upbeat",
    "scenes": [
        {
            "narration": "¿Alguna vez ajustaste un tornillo en ladrillo hueco y el tarugo se hundió o empezó a girar sin parar?",
            "headline": "LADRILLO HUECO",
            "sub_badge": "EL ERROR MÁS COMÚN",
            "sfx": "whoosh",
            "transition": "flash",
            "vfx": "motes",
        },
        {
            "narration": "El problema es que un tarugo liso no tiene dónde apoyarse y rompe la fina pared del ladrillo.",
            "headline": "SE ROMPE EL TABIQUE",
            "sub_badge": "AGARRE EN 15%",
            "sfx": "clank",
            "transition": "slide_left",
            "vfx": "impact_glow",
        },
        {
            "narration": "Ahora mirá qué pasa cuando usás un tarugo de nylon con tope antirrotación.",
            "headline": "TOPE ANTIRROTACIÓN",
            "sub_badge": "NYLON DE ALTA DENSIDAD",
            "sfx": "pop",
            "transition": "slide_up",
            "vfx": "motes",
        },
        {
            "narration": "Al entrar el tornillo, el nylon se anuda por detrás del tabique y bloquea las aletas contra el ladrillo.",
            "headline": "SE ANUDA POR DETRÁS",
            "sub_badge": "EXPANSIÓN INTERNA",
            "sfx": "grinder",
            "transition": "flash",
            "vfx": "sparks",
        },
        {
            "narration": "Así soporta ménsulas, estantes y muebles pesados sin aflojarse ni salirse jamás.",
            "headline": "FIJACIÓN FIRME 100%",
            "sub_badge": "SOPORTA CARGA PESADA",
            "sfx": "ding",
            "transition": "slide_left",
            "vfx": "motes",
        },
        {
            "narration": "Elegí siempre mecha y tarugo de la misma medida exacta y tus fijaciones quedan para siempre.",
            "headline": "MEDIDA EXACTA",
            "sub_badge": "CONSEJO DE TALLER",
            "sfx": "rimshot",
            "transition": "slide_up",
            "vfx": "impact_glow",
        },
    ],
}


def _ease_out(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3


def _build_base_bg() -> Image.Image:
    """Pre-render crisp radial workshop background with subtle architectural grid."""
    bg = Image.new("RGB", (VIDEO_W, VIDEO_H), (14, 17, 24))
    draw = ImageDraw.Draw(bg)
    # Soft radial spotlight behind the brick/anchor focal zone
    glow = Image.new("RGBA", (VIDEO_W, VIDEO_H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for r, a in ((560, 14), (420, 18), (280, 22), (160, 24)):
        gd.ellipse([540 - r, 860 - r, 540 + r, 860 + r], fill=(255, 110, 35, a))
    bg = Image.alpha_composite(bg.convert("RGBA"), glow).convert("RGB")
    draw = ImageDraw.Draw(bg)
    for gx in range(0, VIDEO_W, 80):
        draw.line([(gx, 0), (gx, VIDEO_H)], fill=(23, 28, 38), width=1)
    for gy in range(0, VIDEO_H, 80):
        draw.line([(0, gy), (VIDEO_W, gy)], fill=(23, 28, 38), width=1)
    return bg


def _build_hollow_brick_layer() -> Image.Image:
    """Pre-render 2x supersampled hollow ceramic brick cross-section with plaster, bevels & cavities."""
    S = 2
    w, h = 480 * S, 1080 * S
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    wall_x = 430 * S
    outer_t = 78 * S
    # Drop shadow right of plaster wall
    for off, a in ((18, 40), (10, 65), (4, 90)):
        d.rectangle([wall_x, 20 * S, wall_x + off * S, h - 20 * S], fill=(0, 0, 0, a))

    # Terracotta brick body with horizontal shading
    d.rounded_rectangle([0, 20 * S, wall_x - 22 * S, h - 20 * S], radius=10 * S, fill=(176, 84, 52))
    for i in range(0, h, 14 * S):
        col = (188, 92, 58) if (i // (14 * S)) % 2 == 0 else (164, 76, 46)
        d.line([(0, i), (wall_x - 24 * S, i)], fill=col, width=4 * S)

    # Mortar joints between brick rows
    for my in (290 * S, 640 * S, 960 * S):
        d.rectangle([0, my - 10 * S, wall_x - 22 * S, my + 10 * S], fill=(138, 134, 128))

    # Hollow internal cavities with dark inner bevels
    for cy0, cy1 in ((60, 265), (320, 615), (670, 935)):
        y0, y1 = cy0 * S, cy1 * S
        x0, x1 = 56 * S, wall_x - outer_t
        d.rounded_rectangle([x0, y0, x1, y1], radius=22 * S, fill=(18, 20, 28), outline=(125, 56, 34), width=6 * S)
        # Inner bevel highlight on right inner shell
        d.line([(x1 - 4 * S, y0 + 18 * S), (x1 - 4 * S, y1 - 18 * S)], fill=(198, 108, 72), width=4 * S)

    # Plaster layer (revoque) on right face
    d.rectangle([wall_x - 26 * S, 20 * S, wall_x, h - 20 * S], fill=(214, 208, 198))
    d.line([(wall_x - 26 * S, 20 * S), (wall_x - 26 * S, h - 20 * S)], fill=(165, 158, 148), width=3 * S)
    d.line([(wall_x - 2 * S, 20 * S), (wall_x - 2 * S, h - 20 * S)], fill=(238, 234, 226), width=3 * S)

    # Drilled bore hole centered at local y = 445 * S (passes right into middle cavity)
    hy = 445 * S
    d.rectangle([wall_x - outer_t - 4 * S, hy - 32 * S, wall_x + 2 * S, hy + 32 * S], fill=(18, 20, 28))
    d.line([(wall_x - outer_t, hy - 32 * S), (wall_x, hy - 32 * S)], fill=(95, 45, 30), width=3 * S)
    d.line([(wall_x - outer_t, hy + 32 * S), (wall_x, hy + 32 * S)], fill=(210, 120, 85), width=3 * S)

    return im.resize((480, 1080), Image.Resampling.LANCZOS)


def _make_screw_sprite(gold: bool = True, length: int = 270) -> Image.Image:
    """2x supersampled metallic screw with helical threads and chamfered head."""
    S = 2
    w, h = (length + 40) * S, 80 * S
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cy = h // 2
    r = 12 * S

    c_dark = (140, 102, 28) if gold else (105, 114, 128)
    c_mid = (224, 178, 66) if gold else (178, 186, 198)
    c_hi = (255, 236, 155) if gold else (238, 244, 252)

    # Tapered point on left -> shaft -> head on right
    x_tip = 12 * S
    x_head = length * S
    d.polygon([(x_tip, cy), (x_tip + 36 * S, cy - r), (x_head, cy - r), (x_head, cy + r), (x_tip + 36 * S, cy + r)], fill=c_mid)
    d.line([(x_tip + 36 * S, cy - r + 4 * S), (x_head, cy - r + 4 * S)], fill=c_hi, width=5 * S)
    d.line([(x_tip + 36 * S, cy + r - 3 * S), (x_head, cy + r - 3 * S)], fill=c_dark, width=4 * S)

    # Helical screw threads
    for tx in range(x_tip + 26 * S, x_head - 18 * S, 16 * S):
        d.line([(tx, cy - r - 4 * S), (tx + 7 * S, cy + r + 4 * S)], fill=c_dark, width=5 * S)
        d.line([(tx + 4 * S, cy - r - 4 * S), (tx + 11 * S, cy + r + 4 * S)], fill=c_hi, width=2 * S)

    # Chamfered hex/Phillips screw head
    d.polygon(
        [(x_head - 10 * S, cy - r), (x_head + 16 * S, cy - 26 * S), (x_head + 32 * S, cy - 26 * S), (x_head + 32 * S, cy + 26 * S), (x_head + 16 * S, cy + 26 * S), (x_head - 10 * S, cy + r)],
        fill=c_mid,
        outline=c_dark,
    )
    d.rectangle([x_head + 16 * S, cy - 22 * S, x_head + 24 * S, cy - 6 * S], fill=c_hi)
    return im.resize((length + 40, 80), Image.Resampling.LANCZOS)


def _make_nylon_anchor_sprite(knot_amount: float = 0.0) -> Image.Image:
    """2x supersampled ribbed orange nylon anchor with anti-rotation collar, fins, and dynamic knot."""
    S = 2
    w, h = 290 * S, 210 * S
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cy = h // 2
    x0 = 26 * S
    x_collar = 248 * S
    exp = int(max(0.0, min(1.0, knot_amount)) * 62 * S)

    # Knotting/expanding nylon petals behind brick shell
    if exp > 4:
        d.polygon(
            [
                (x_collar - 95 * S, cy - 26 * S),
                (x_collar - 140 * S, cy - 26 * S - exp),
                (x_collar - 185 * S, cy - 20 * S),
                (x_collar - 185 * S, cy + 20 * S),
                (x_collar - 140 * S, cy + 26 * S + exp),
                (x_collar - 95 * S, cy + 26 * S),
            ],
            fill=(255, 97, 0),
            outline=(180, 58, 0),
        )
        # Inner folded highlight
        d.polygon(
            [(x_collar - 105 * S, cy - 18 * S), (x_collar - 140 * S, cy - 18 * S - int(exp * 0.7)), (x_collar - 170 * S, cy - 12 * S)],
            fill=(255, 165, 80),
        )

    # Tapered tip + main body
    d.polygon(
        [(x0, cy - 14 * S), (x0 + 26 * S, cy - 26 * S), (x_collar, cy - 26 * S), (x_collar, cy + 26 * S), (x0 + 26 * S, cy + 26 * S), (x0, cy + 14 * S)],
        fill=(255, 97, 0),
        outline=(180, 58, 0),
    )
    d.line([(x0 + 28 * S, cy - 18 * S), (x_collar - 4 * S, cy - 18 * S)], fill=(255, 170, 95), width=6 * S)

    # Anti-rotation locking fins
    for fx in (x_collar - 65 * S, x_collar - 105 * S):
        d.polygon([(fx, cy - 26 * S), (fx + 22 * S, cy - 42 * S), (fx + 32 * S, cy - 26 * S)], fill=(255, 130, 35))
        d.polygon([(fx, cy + 26 * S), (fx + 22 * S, cy + 42 * S), (fx + 32 * S, cy + 26 * S)], fill=(255, 130, 35))

    # Gold anti-rotation collar
    d.rounded_rectangle([x_collar - 12 * S, cy - 44 * S, x_collar + 10 * S, cy + 44 * S], radius=7 * S, fill=(245, 197, 24), outline=(170, 120, 10), width=3 * S)
    return im.resize((290, 210), Image.Resampling.LANCZOS)


def _make_plain_plug_sprite() -> Image.Image:
    """2x supersampled plain smooth gray plastic wall plug."""
    S = 2
    w, h = 240 * S, 90 * S
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cy = h // 2
    d.polygon([(14 * S, cy - 14 * S), (38 * S, cy - 24 * S), (226 * S, cy - 24 * S), (226 * S, cy + 24 * S), (38 * S, cy + 24 * S), (14 * S, cy + 14 * S)], fill=(148, 156, 170), outline=(85, 92, 105))
    d.line([(40 * S, cy - 15 * S), (222 * S, cy - 15 * S)], fill=(205, 212, 224), width=5 * S)
    return im.resize((240, 90), Image.Resampling.LANCZOS)


def _draw_gauge(draw: ImageDraw.ImageDraw, x0: int, y0: int, label: str, pct: float, col: tuple[int, int, int], status: str) -> None:
    w, h = 420, 62
    draw.text((x0, y0 - 48), label, font=_font(FONT_BLACK, 30), fill=(225, 232, 244))
    draw.rounded_rectangle([x0, y0, x0 + w, y0 + h], radius=18, fill=(22, 26, 36), outline=col, width=4)
    fw = max(24, int((w - 16) * max(0.0, min(1.0, pct))))
    draw.rounded_rectangle([x0 + 8, y0 + 8, x0 + 8 + fw, y0 + h - 8], radius=12, fill=col)
    draw.text((x0, y0 + h + 16), status, font=_font(FONT_BLACK, 34), fill=col)


def _draw_scene_frame(
    scene_idx: int,
    t: float,
    sc_elapsed: float,
    sc_dur: float,
    base_bg: Image.Image,
    brick_layer: Image.Image,
    screw_gold: Image.Image,
    screw_steel: Image.Image,
    plain_plug: Image.Image,
) -> Image.Image:
    p = max(0.0, min(1.0, sc_elapsed / max(0.2, sc_dur)))
    e = _ease_out(p)
    frame = base_bg.copy().convert("RGBA")
    brick_y0 = 400
    wall_x = 430
    hy = brick_y0 + 445

    frame.paste(brick_layer, (0, brick_y0), brick_layer)
    draw = ImageDraw.Draw(frame)

    if scene_idx == 0:
        # Plain plug slips inside hollow cell and wobbles loosely
        px = int(490 - _ease_out(min(1.0, p * 1.35)) * 280)
        drop = int(max(0.0, p - 0.5) * 90)
        wob = int(math.sin(t * 18.0) * 8)
        plug_rot = plain_plug.rotate(wob * 0.9, resample=Image.Resampling.BICUBIC, expand=True)
        frame.paste(plug_rot, (px, hy - plug_rot.height // 2 + drop), plug_rot)
        frame.paste(screw_steel, (px + 85, hy - screw_steel.height // 2 + drop), screw_steel)

    elif scene_idx == 1:
        # Cracked brick shell + plug fallen + gauge dropping to 15%
        for dx, dy in ((-48, -36), (-62, 22), (-40, 44)):
            draw.line([(wall_x - 24, hy + dy // 2), (wall_x - 24 + dx, hy + dy)], fill=(239, 68, 68), width=6)
        plug_rot = plain_plug.rotate(-14, resample=Image.Resampling.BICUBIC, expand=True)
        frame.paste(plug_rot, (195, hy - 10), plug_rot)
        frame.paste(screw_steel, (275, hy - 8), screw_steel)
        pct = max(0.15, 0.62 - e * 0.47)
        _draw_gauge(draw, 560, 560, "AGARRE EN LADRILLO", pct, (239, 68, 68), f"{int(pct * 100)}% — SE ZAFÓ")

    elif scene_idx == 2:
        # Nylon anchor with anti-rotation collar slides cleanly flush into the brick
        adv = _ease_out(min(1.0, p * 1.25))
        ax = int(520 - adv * 320)
        anchor = _make_nylon_anchor_sprite(0.0)
        frame.paste(anchor, (ax, hy - anchor.height // 2), anchor)
        if adv > 0.8:
            draw.rounded_rectangle([530, 520, 1005, 620], radius=22, fill=(18, 32, 48), outline=(56, 189, 248), width=4)
            draw.text((570, 550), "TOPE ANTIRROTACIÓN", font=_font(FONT_BLACK, 32), fill=(56, 189, 248))

    elif scene_idx == 3:
        # Screw drives in smoothly and nylon knots/expands tightly behind the brick shell
        knot = _ease_out(min(1.0, p * 1.2))
        anchor = _make_nylon_anchor_sprite(knot)
        frame.paste(anchor, (196, hy - anchor.height // 2), anchor)
        sx = int(420 - knot * 225)
        frame.paste(screw_gold, (sx, hy - screw_gold.height // 2), screw_gold)

    elif scene_idx == 4:
        # Fully knotted anchor + heavy downward load (+45 KG) + 100% green gauge
        anchor = _make_nylon_anchor_sprite(1.0)
        frame.paste(anchor, (196, hy - anchor.height // 2), anchor)
        frame.paste(screw_gold, (195, hy - screw_gold.height // 2), screw_gold)
        ay = hy + 65 + int(math.sin(t * 7.5) * 9)
        draw.line([(wall_x + 36, hy + 20), (wall_x + 36, ay + 145)], fill=(245, 197, 24), width=12)
        draw.polygon([(wall_x + 36, ay + 180), (wall_x + 2, ay + 128), (wall_x + 70, ay + 128)], fill=(245, 197, 24))
        draw.text((wall_x + 84, ay + 100), "+45 KG", font=_font(FONT_BLACK, 46), fill=(245, 197, 24))
        pct = min(1.0, 0.45 + e * 0.55)
        _draw_gauge(draw, 560, 540, "CAPACIDAD DE CARGA", pct, (22, 163, 74), f"{int(pct * 100)}% FIJACIÓN FIRME")

    else:
        anchor = _make_nylon_anchor_sprite(1.0)
        frame.paste(anchor, (196, hy - anchor.height // 2), anchor)
        frame.paste(screw_gold, (195, hy - screw_gold.height // 2), screw_gold)
        draw.rounded_rectangle([530, 540, 1005, 650], radius=24, fill=(22, 163, 74), outline=(187, 247, 208), width=4)
        draw.text((572, 576), "MECHA 8MM = TARUGO 8MM", font=_font(FONT_BLACK, 28), fill=(255, 255, 255))

    return frame.convert("RGB")


def _draw_vfx_layer(frame: Image.Image, vfx_kind: str, t: float, sc_elapsed: float) -> None:
    kind = (vfx_kind or "motes").strip().lower()
    if kind == "none":
        return
    ov = Image.new("RGBA", (VIDEO_W, VIDEO_H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    if kind == "sparks":
        for i in range(26):
            ang = (i * 0.49 + t * 2.5) % (2 * math.pi)
            dist = (sc_elapsed * (190 + (i % 5) * 80) + i * 27) % 440
            cx = int(430 + math.cos(ang) * dist)
            cy = int(845 + math.sin(ang) * dist)
            od.line([(cx, cy), (cx + int(math.cos(ang) * 16), cy + int(math.sin(ang) * 16))], fill=(255, 195, 75, max(30, int(225 * (1.0 - dist / 440.0)))), width=4)
    elif kind == "impact_glow" and sc_elapsed < 0.7:
        r = int(70 + sc_elapsed * 600)
        od.ellipse([430 - r, 845 - r, 430 + r, 845 + r], outline=(255, 130, 30, max(0, int(165 * (1.0 - sc_elapsed / 0.7)))), width=8)
    else:
        for i in range(20):
            x = int((i * 137 + t * (28 + (i % 4) * 12)) % VIDEO_W)
            y = int((i * 251 - t * (35 + (i % 3) * 18)) % VIDEO_H)
            r = 3 + (i % 4)
            od.ellipse([x - r, y - r, x + r, y + r], fill=(255, 195, 110, 95))
    frame.paste(Image.alpha_composite(frame.convert("RGBA"), ov).convert("RGB"))


def _slide_compose(prev_img: Image.Image, cur_img: Image.Image, prog: float, mode: str) -> Image.Image:
    ease = _ease_out(prog)
    if mode == "flash":
        base = prev_img if prog < 0.45 else cur_img
        return Image.blend(base, Image.new("RGB", (VIDEO_W, VIDEO_H), (255, 240, 220)), math.sin(prog * math.pi) * 0.48)
    if mode == "slide_up":
        out = prev_img.copy()
        out.paste(cur_img, (0, int(round((1.0 - ease) * VIDEO_H))))
        return out
    out = prev_img.copy()
    out.paste(cur_img, (int(round((1.0 - ease) * VIDEO_W)), 0))
    return out


def _draw_story_hud(frame: Image.Image, scene: dict[str, Any], t: float, total_dur: float, sc_elapsed: float, logo: Image.Image | None) -> None:
    ov = Image.new("RGBA", (VIDEO_W, VIDEO_H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    for y in range(0, 290):
        od.line([(0, y), (VIDEO_W, y)], fill=(10, 12, 18, int(185 * (1.0 - y / 290.0))))
    for y in range(1380, VIDEO_H):
        od.line([(0, y), (VIDEO_W, y)], fill=(10, 12, 18, int(215 * ((y - 1380) / float(VIDEO_H - 1380)))))
    frame.paste(Image.alpha_composite(frame.convert("RGBA"), ov).convert("RGB"))

    draw = ImageDraw.Draw(frame)
    bar_w = VIDEO_W - 88
    draw.rounded_rectangle([44, 28, 44 + bar_w, 38], radius=5, fill=(75, 82, 98))
    draw.rounded_rectangle([44, 28, 44 + max(12, int(bar_w * min(1.0, t / max(0.1, total_dur)))), 38], radius=5, fill=(255, 97, 0))

    x_off = int(round((1.0 - _ease_out(min(1.0, sc_elapsed / 0.22))) * -40))
    badge_txt = str(scene.get("sub_badge") or "").upper()
    f_badge = _font(FONT_BOLD, 24)
    bb = draw.textbbox((0, 0), badge_txt, font=f_badge)
    draw.rounded_rectangle([44 + x_off, 64, 84 + x_off + (bb[2] - bb[0]), 112], radius=16, fill=(255, 97, 0))
    draw.text((64 + x_off, 73), badge_txt, font=f_badge, fill=(255, 255, 255))

    head_txt = str(scene.get("headline") or "").upper()
    f_head = _font(FONT_BLACK, 50)
    draw.text((46 + x_off, 128), head_txt, font=f_head, fill=(0, 0, 0))
    draw.text((44 + x_off, 125), head_txt, font=f_head, fill=(255, 255, 255))

    if logo is not None:
        sm = logo.copy()
        sm.thumbnail((84, 84), Image.Resampling.LANCZOS)
        draw.ellipse([VIDEO_W - 140, 60, VIDEO_W - 44, 156], fill=(255, 255, 255), outline=(255, 97, 0), width=4)
        frame.paste(sm, (VIDEO_W - 92 - sm.width // 2, 108 - sm.height // 2), sm)


def render_immersive_prueba(output_mp4: Path, platform: str = "instagram") -> dict[str, Any]:
    scenes = PRUEBA_SCRIPT["scenes"]
    logo = Image.open(LOGO_REF).convert("RGBA") if LOGO_REF.exists() else None
    logo_large = logo.copy() if logo is not None else None
    if logo_large is not None:
        logo_large.thumbnail((140, 140), Image.Resampling.LANCZOS)
    mascots = _load_mascot_dict()

    base_bg = _build_base_bg()
    brick_layer = _build_hollow_brick_layer()
    screw_gold = _make_screw_sprite(gold=True, length=265)
    screw_steel = _make_screw_sprite(gold=False, length=245)
    plain_plug = _make_plain_plug_sprite()

    with tempfile.TemporaryDirectory(prefix="kalu_prueba_") as tmp:
        tmp_dir = Path(tmp)
        scene_wavs: list[Path] = []
        scene_synth: list[dict[str, Any]] = []
        tts_providers: set[str] = set()

        for idx, sc in enumerate(scenes):
            w_out = tmp_dir / f"scene_{idx}.wav"
            res = synthesize_speech(sc["narration"], w_out, speaker="kalu")
            scene_wavs.append(res["wav_path"])
            scene_synth.append(res)
            tts_providers.add(str(res.get("provider", "edge_tts")))

        if platform == "youtube_shorts":
            closing_spoken = "¡Suscribite, dale like, compartí y seguinos para más consejos!"
        else:
            closing_spoken = (
                "Seguinos para conocer más datos como este, y conocé todos nuestros productos "
                "consultando por WhatsApp o mirando nuestra página web."
            )
        closing_res = synthesize_speech(closing_spoken, tmp_dir / "closing.wav", speaker="kalu")
        tts_providers.add(str(closing_res.get("provider", "edge_tts")))

        intro_silence = 0.2
        inter_gaps = [0.12] * (len(scenes) - 1) + [0.45]
        tail = 1.1
        voice_merged = tmp_dir / "voice_merged.wav"
        total_dur = _concat_voice_segments([*scene_wavs, closing_res["wav_path"]], intro_silence, inter_gaps, tail, voice_merged)

        timeline: list[dict[str, Any]] = []
        sfx_events: list[tuple[float, str]] = []
        cursor = intro_silence
        for idx, (sc, res) in enumerate(zip(scenes, scene_synth)):
            sc_start = cursor
            sc_end = cursor + float(res["duration"])
            sfx = str(sc.get("sfx") or "none")
            if sfx != "none":
                sfx_events.append((sc_start + 0.04, sfx))
            shifted = [{"word": w["word"], "start": sc_start + float(w["start"]), "end": sc_start + float(w["end"])} for w in res["words"]]
            chunks = _build_subtitle_chunks(shifted, max_words=4)
            gap = inter_gaps[idx]
            timeline.append({**sc, "start": sc_start, "end": sc_end + gap, "dur": (sc_end + gap) - sc_start, "chunks": chunks})
            cursor = sc_end + gap

        outro_start = cursor
        outro_card = _draw_styled_outro("workshop_action", mascots.get("cta"), logo_large, show_closing=True, platform=platform)

        final_audio = tmp_dir / "final_audio.wav"
        mix_reel_audio(voice_merged, total_dur, sfx_events, mood="upbeat", output_wav=final_audio)

        raw_video = tmp_dir / "raw_video.mp4"
        n_frames = max(1, int(math.ceil(total_dur * VIDEO_FPS)))
        proc = subprocess.Popen(
            [
                "ffmpeg", "-y", "-loglevel", "error",
                "-f", "rawvideo", "-vcodec", "rawvideo",
                "-s", f"{VIDEO_W}x{VIDEO_H}", "-pix_fmt", "rgb24",
                "-r", str(VIDEO_FPS), "-i", "-",
                "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
                str(raw_video),
            ],
            stdin=subprocess.PIPE,
        )
        assert proc.stdin is not None

        prev_frame: Image.Image | None = None
        for fi in range(n_frames):
            t = fi / float(VIDEO_FPS)
            if t >= outro_start:
                frame = outro_card
            else:
                active_idx = len(timeline) - 1
                for idx, item in enumerate(timeline):
                    if t < item["end"]:
                        active_idx = idx
                        break
                sc = timeline[active_idx]
                sc_elapsed = max(0.0, t - sc["start"])
                cur_bg = _draw_scene_frame(active_idx, t, sc_elapsed, sc["dur"], base_bg, brick_layer, screw_gold, screw_steel, plain_plug)
                if active_idx > 0 and sc_elapsed < 0.22 and prev_frame is not None:
                    cur_bg = _slide_compose(prev_frame, cur_bg, sc_elapsed / 0.22, str(sc.get("transition", "slide_left")))
                prev_frame = cur_bg.copy()
                _draw_vfx_layer(cur_bg, str(sc.get("vfx", "motes")), t, sc_elapsed)
                _draw_story_hud(cur_bg, sc, t, total_dur, sc_elapsed, logo)
                active_chunk = next((c for c in sc["chunks"] if c["start"] <= t <= c["end"]), None)
                if active_chunk is not None:
                    _draw_karaoke_subtitles(cur_bg, active_chunk, t, _font(FONT_BLACK, 52))
                frame = cur_bg
            proc.stdin.write(frame.tobytes())

        proc.stdin.close()
        proc.wait()
        if proc.returncode != 0:
            raise RuntimeError("FFmpeg falló al codificar el video de prueba.")

        output_mp4.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [
                "ffmpeg", "-y", "-loglevel", "error",
                "-i", str(raw_video), "-i", str(final_audio),
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
                "-movflags", "+faststart", str(output_mp4),
            ],
            check=True,
        )

    return {"duration_sec": round(total_dur, 2), "tts_providers": sorted(tts_providers)}


def main() -> None:
    out_mp4 = ROOT_DIR / "out_prueba" / "prueba_tarugo_ladrillo_hueco_v2.mp4"
    res = render_immersive_prueba(out_mp4, platform="instagram")
    print(f"RENDER_OK: {out_mp4} ({res})")

    folders = load_drive_folders()
    root_id = folders["root"]["id"]
    backend = get_backend("api")
    prueba_fid = backend.ensure_subfolder(root_id, "prueba")
    file_id = backend.upload_file(out_mp4, prueba_fid)
    folder_url = backend.get_web_url(prueba_fid)
    file_url = f"https://drive.google.com/file/d/{file_id}/view"
    print(f"UPLOADED_TO_PRUEBA: {folder_url} | {file_url}")

    tok = os.environ.get("DISCORD_BOT_TOKEN", "").strip()
    ch = os.environ.get("DISCORD_CHANNEL_ID", "").strip()
    if tok and ch:
        post_discord_bot_message(
            ch,
            {
                "title": "🎬 Muestra v2 (formas 2.5D suavizadas, sin gastar ElevenLabs) en `prueba`",
                "url": folder_url,
                "color": 0xFF6100,
                "description": (
                    f"**Tema:** {PRUEBA_SCRIPT['title']}\n"
                    f"**Duración:** {res['duration_sec']}s | **Voz borrador:** {', '.join(res['tts_providers'])}\n\n"
                    f"[▶️ Ver video v2 en Drive]({file_url}) · [📂 Abrir carpeta `prueba`]({folder_url})"
                ),
            },
            bot_token=tok,
        )


if __name__ == "__main__":
    main()
