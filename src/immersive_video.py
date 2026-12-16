"""Real-time 24fps immersive action-simulation video engine for Ferretería KALU (Reels, Shorts & TikTok)."""
from __future__ import annotations

import math
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from reel_models import (
    _build_subtitle_chunks,
    _concat_voice_segments,
    _draw_styled_outro,
    _font,
    _load_mascot_poses,
)
from reel_renderer import FONT_BLACK, FONT_BOLD, VIDEO_H, VIDEO_W, _draw_karaoke_subtitles
from scene_generator import LOGO_REF
from sfx_music import mix_reel_audio
from tts_engine import synthesize_speech

VIDEO_FPS = 24


def _pick_simulation_family(script: dict[str, Any], product: dict[str, Any] | None) -> str:
    text = " ".join(
        [
            str(script.get("title") or ""),
            str(script.get("theme_id") or ""),
            str((product or {}).get("title") or ""),
            " ".join(str(s.get("narration") or "") for s in (script.get("scenes") or [])),
        ]
    ).lower()
    if any(k in text for k in ("disyuntor", "diferencial", "led", "lámpara", "lampara", "sensor", "eléctric", "electric", "volt", "cable", "detector")):
        return "electrical_circuit"
    if any(k in text for k in ("disco", "amoladora", "corte", "mecha", "taladro", "cobalto", "acero", "flap", "sierra")):
        return "cutting_action"
    if any(k in text for k in ("tornillo", "tarugo", "remache", "tirafondo", "fijaci", "pared", "drywall", "madera", "ladrillo")):
        return "fastener_torque"
    if any(k in text for k in ("mejor", "vs", "compar", "diferencia", "mito")):
        return "tool_comparison"
    return "repair_step_by_step"


def _draw_bg_grid(draw: ImageDraw.ImageDraw) -> None:
    for gx in range(0, VIDEO_W, 90):
        draw.line([(gx, 0), (gx, VIDEO_H)], fill=(24, 29, 40), width=1)
    for gy in range(0, VIDEO_H, 90):
        draw.line([(0, gy), (VIDEO_W, gy)], fill=(24, 29, 40), width=1)


def _draw_cutting_scene(draw: ImageDraw.ImageDraw, scene_idx: int, t: float, p: float) -> None:
    plate_y = 1140
    draw.rectangle([0, plate_y, VIDEO_W, VIDEO_H], fill=(42, 48, 58))
    draw.rectangle([0, plate_y, VIDEO_W, plate_y + 12], fill=(140, 152, 168))
    for i in range(14):
        yy = plate_y + 24 + i * 32
        if yy < VIDEO_H:
            sh = 52 if i % 2 == 0 else 36
            draw.line([(0, yy), (VIDEO_W, yy)], fill=(sh, sh + 6, sh + 14), width=2)

    cx = VIDEO_W // 2
    r = 44
    cobalt = scene_idx >= 3
    body_col = (214, 164, 62) if cobalt else (175, 184, 196)
    flute_col = (145, 102, 28) if cobalt else (98, 108, 122)

    depth = 0.0
    wobble = 0
    red_hot = 0.0
    if scene_idx == 0:
        tip_y = int(760 + min(1.0, p * 1.2) * (plate_y - 760))
    elif scene_idx == 1:
        tip_y = plate_y + 12
        red_hot = min(1.0, 0.35 + p * 0.65)
        tx0, ty0, tx1, ty1 = 890, 420, 945, 980
        draw.rounded_rectangle([tx0, ty0, tx1, ty1], radius=24, fill=(28, 34, 46), outline=(120, 130, 148), width=4)
        fh = int((ty1 - ty0 - 24) * min(1.0, 0.2 + p * 0.8))
        draw.rounded_rectangle([tx0 + 10, ty1 - 12 - fh, tx1 - 10, ty1 - 12], radius=16, fill=(239, 68, 68))
        draw.text((845, 365), f"{int(120 + p * 500)}°C", font=_font(FONT_BLACK, 42), fill=(255, 110, 60))
    elif scene_idx == 2:
        wobble = int(math.sin(t * 22.0) * 32)
        tip_y = plate_y + 6
        red_hot = 0.25
        rr = 115 + int(math.sin(t * 10) * 14)
        draw.ellipse([cx - rr, plate_y - rr // 2, cx + rr, plate_y + rr // 2], outline=(239, 68, 68), width=6)
    elif scene_idx == 3:
        tip_y = int(780 + min(1.0, p * 1.15) * (plate_y + 20 - 780))
        depth = max(0.0, (p - 0.7) * 0.4)
    elif scene_idx == 4:
        depth = min(0.92, 0.15 + p * 0.82)
        tip_y = plate_y + int(depth * 240)
        for side in (-1, 1):
            pts = [
                (
                    cx + side * (55 + k * 14) + int(math.cos(k * 0.55 + t * 8.0 * side) * 18),
                    plate_y - k * 24 + int(math.sin(k * 0.55 + t * 8.0 * side) * 14),
                )
                for k in range(16)
            ]
            draw.line(pts, fill=(195, 225, 255), width=9)
    else:
        depth = 1.0
        tip_y = plate_y - 70
        wobble = 220
        draw.rounded_rectangle([120, 460, VIDEO_W - 120, 560], radius=24, fill=(22, 163, 74))
        draw.text((220, 490), "CORTE PROLIJO Y SEGURO", font=_font(FONT_BLACK, 38), fill=(255, 255, 255))

    if depth > 0.01:
        dp = int(depth * 250)
        draw.polygon([(cx - r, plate_y), (cx + r, plate_y), (cx + r - 8, plate_y + dp), (cx, plate_y + dp + 24), (cx - r + 8, plate_y + dp)], fill=(16, 18, 24), outline=(110, 122, 138))

    bx = cx + wobble
    top_y = tip_y - 680
    draw.rectangle([bx - r, top_y, bx + r, tip_y - 36], fill=body_col, outline=(30, 34, 42), width=3)
    phase = (t * 260.0) % 90.0
    for fy in range(int(top_y - 90 + phase), int(tip_y - 30), 90):
        y0, y1 = max(top_y, fy), min(tip_y - 36, fy + 44)
        if y1 > y0:
            draw.polygon([(bx - r + 4, y0), (bx + r - 4, y0 + 28), (bx + r - 4, y1 + 28), (bx - r + 4, y1)], fill=flute_col)
    tip_col = (min(255, int(body_col[0] + (255 - body_col[0]) * red_hot)), max(40, int(body_col[1] * (1.0 - red_hot * 0.65))), max(20, int(body_col[2] * (1.0 - red_hot * 0.85))))
    draw.polygon([(bx - r, tip_y - 36), (bx + r, tip_y - 36), (bx, tip_y)], fill=tip_col, outline=(30, 34, 42))


def _draw_fastener_scene(draw: ImageDraw.ImageDraw, scene_idx: int, t: float, p: float) -> None:
    # Wall / wood cross-section on left/bottom
    wall_x = 340
    draw.rectangle([0, 420, wall_x, 1480], fill=(78, 58, 44) if scene_idx >= 3 else (96, 62, 54))
    draw.rectangle([wall_x - 16, 420, wall_x, 1480], fill=(165, 135, 110))
    for gy in range(460, 1450, 70):
        draw.line([(20, gy), (wall_x - 20, gy)], fill=(60, 42, 32), width=3)

    cy = 940
    if scene_idx in (0, 1, 2):
        # Standard fastener slipping / cracking wall
        pull = int(math.sin(t * 12) * 18) if scene_idx == 2 else 0
        sx = wall_x + 280 - int(min(1.0, p * 1.1) * 260) + pull
        draw.rectangle([sx - 240, cy - 22, sx, cy + 22], fill=(170, 178, 190), outline=(40, 44, 52), width=3)
        draw.rectangle([sx, cy - 42, sx + 32, cy + 42], fill=(140, 148, 160))
        if scene_idx >= 1:
            # Cracks radiating in wall
            for ang in (-0.5, 0.0, 0.5):
                draw.line([(wall_x - 8, cy), (wall_x - 140, cy + int(math.sin(ang) * 140))], fill=(239, 68, 68), width=6)
    else:
        # Proper anchor / screw expanding cleanly and holding heavy load
        pen = min(1.0, p * 1.2)
        sx = wall_x + 300 - int(pen * 340)
        # Nylon sleeve / expansion wings
        exp = max(0, int((pen - 0.5) * 70))
        draw.polygon([(wall_x - 20, cy - 28), (sx - 20, cy - 28 - exp), (sx - 20, cy + 28 + exp), (wall_x - 20, cy + 28)], fill=(255, 97, 0))
        draw.rectangle([sx - 260, cy - 18, sx + 120, cy + 18], fill=(230, 185, 70), outline=(40, 44, 52), width=3)
        if scene_idx == 5:
            draw.rounded_rectangle([420, 520, 980, 620], radius=24, fill=(22, 163, 74))
            draw.text((485, 550), "FIJACIÓN FIRME 100%", font=_font(FONT_BLACK, 38), fill=(255, 255, 255))


def _draw_electrical_scene(draw: ImageDraw.ImageDraw, scene_idx: int, t: float, p: float) -> None:
    cx = VIDEO_W // 2
    # Glowing circuit lines
    fault = scene_idx in (1, 2)
    tripped = scene_idx >= 3
    wire_col = (239, 68, 68) if fault else ((22, 163, 74) if tripped else (56, 189, 248))
    draw.line([(160, 940), (cx - 130, 940)], fill=wire_col, width=10)
    draw.line([(cx + 130, 940), (VIDEO_W - 160, 940)], fill=wire_col if not tripped else (80, 90, 108), width=10)

    # Animated energy pulses along wire
    for i in range(5):
        px = int(160 + ((t * 420 + i * 160) % (VIDEO_W - 320)))
        if not (tripped and px > cx):
            draw.ellipse([px - 14, 926, px + 14, 954], fill=(250, 204, 21))

    # Central breaker / sensor / LED housing
    draw.rounded_rectangle([cx - 130, 740, cx + 130, 1140], radius=28, fill=(32, 38, 52), outline=wire_col, width=6)
    sw_y = 960 if tripped else 860
    draw.rounded_rectangle([cx - 55, sw_y, cx + 55, sw_y + 70], radius=14, fill=(255, 97, 0) if not fault else (239, 68, 68))
    status_txt = "PROTEGIDO · 30mA" if tripped else ("SOBRECARGA" if fault else "FLUJO ACTIVO")
    draw.text((cx - 160, 1185), status_txt, font=_font(FONT_BLACK, 36), fill=wire_col)


def _draw_comparison_scene(draw: ImageDraw.ImageDraw, scene_idx: int, t: float, p: float) -> None:
    # Split screen A vs B live meter race
    draw.line([(VIDEO_W // 2, 420), (VIDEO_W // 2, 1340)], fill=(70, 80, 100), width=4)
    draw.rounded_rectangle([70, 440, 490, 1280], radius=28, fill=(28, 32, 44), outline=(239, 68, 68), width=4)
    draw.rounded_rectangle([590, 440, 1010, 1280], radius=28, fill=(28, 36, 48), outline=(22, 163, 74), width=4)
    draw.text((175, 480), "OPCIÓN A", font=_font(FONT_BLACK, 40), fill=(239, 68, 68))
    draw.text((695, 480), "OPCIÓN B", font=_font(FONT_BLACK, 40), fill=(22, 163, 74))

    prog_a = min(0.45, 0.15 + p * 0.3)
    prog_b = min(0.95, 0.2 + p * 0.75) if scene_idx >= 2 else min(0.6, 0.15 + p * 0.45)
    for x0, prog, col in ((120, prog_a, (239, 68, 68)), (640, prog_b, (22, 163, 74))):
        draw.rounded_rectangle([x0, 1080, x0 + 320, 1150], radius=16, fill=(18, 22, 30))
        draw.rounded_rectangle([x0 + 6, 1086, x0 + 6 + int(308 * prog), 1144], radius=12, fill=col)
        draw.text((x0 + 95, 1015), f"{int(prog * 100)}%", font=_font(FONT_BLACK, 44), fill=col)

    if scene_idx >= 4:
        draw.rounded_rectangle([620, 680, 980, 780], radius=22, fill=(22, 163, 74))
        draw.text((675, 710), "RECOMENDADA", font=_font(FONT_BLACK, 36), fill=(255, 255, 255))


def _draw_repair_scene(draw: ImageDraw.ImageDraw, scene_idx: int, t: float, p: float) -> None:
    cx, cy = VIDEO_W // 2, 920
    # Pipe / joint cross section
    draw.rectangle([120, cy - 70, VIDEO_W - 120, cy + 70], fill=(70, 82, 98), outline=(140, 152, 170), width=4)
    if scene_idx <= 1:
        # Dripping leak animation
        for i in range(4):
            dy = cy + 70 + int(((t * 320 + i * 95) % 340))
            draw.ellipse([cx - 14, dy, cx + 14, dy + 34], fill=(56, 189, 248))
    elif scene_idx in (2, 3):
        # Sealing sleeve sliding into place
        offset = int((1.0 - min(1.0, p * 1.3)) * 220)
        draw.rounded_rectangle([cx - 120, cy - 95 - offset, cx + 120, cy + 95 - offset], radius=24, fill=(255, 97, 0), outline=(255, 255, 255), width=4)
    else:
        draw.rounded_rectangle([cx - 120, cy - 95, cx + 120, cy + 95], radius=24, fill=(22, 163, 74), outline=(255, 255, 255), width=4)
        draw.rounded_rectangle([240, 520, 840, 620], radius=24, fill=(22, 163, 74))
        draw.text((310, 550), "SELLADO DEFINITIVO", font=_font(FONT_BLACK, 40), fill=(255, 255, 255))


def _render_family_frame(family: str, scene_idx: int, t: float, sc_elapsed: float, sc_dur: float, product_cutout: Image.Image | None) -> Image.Image:
    p = max(0.0, min(1.0, sc_elapsed / max(0.2, sc_dur)))
    bg = Image.new("RGB", (VIDEO_W, VIDEO_H), (16, 20, 28))
    draw = ImageDraw.Draw(bg)
    _draw_bg_grid(draw)

    if family == "cutting_action":
        _draw_cutting_scene(draw, scene_idx, t, p)
    elif family == "fastener_torque":
        _draw_fastener_scene(draw, scene_idx, t, p)
    elif family == "electrical_circuit":
        _draw_electrical_scene(draw, scene_idx, t, p)
    elif family == "tool_comparison":
        _draw_comparison_scene(draw, scene_idx, t, p)
    else:
        _draw_repair_scene(draw, scene_idx, t, p)

    # Floating real product card in corner when available on scenes 3..5
    if product_cutout is not None and scene_idx in (3, 4, 5):
        card_x, card_y = 70, 520
        draw.rounded_rectangle([card_x, card_y, card_x + 250, card_y + 250], radius=28, fill=(255, 255, 255), outline=(255, 97, 0), width=5)
        fit = product_cutout.copy()
        fit.thumbnail((200, 200), Image.Resampling.LANCZOS)
        bg.paste(fit, (card_x + 125 - fit.width // 2, card_y + 125 - fit.height // 2), fit)

    return bg


def _draw_vfx_layer(frame: Image.Image, vfx_kind: str, t: float, sc_elapsed: float) -> None:
    kind = (vfx_kind or "motes").strip().lower()
    if kind == "none":
        return
    ov = Image.new("RGBA", (VIDEO_W, VIDEO_H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    if kind == "sparks":
        for i in range(28):
            ang = (i * 0.47 + t * 2.4) % (2 * math.pi)
            spd = 180 + (i % 5) * 90
            dist = (sc_elapsed * spd + i * 29) % 520
            cx = int(VIDEO_W // 2 + math.cos(ang) * dist)
            cy = int(1120 + math.sin(ang) * dist * 0.9 + (dist * dist) * 0.0005)
            alpha = max(30, int(230 * (1.0 - dist / 520.0)))
            od.line([(cx, cy), (cx + int(math.cos(ang) * 18), cy + int(math.sin(ang) * 18))], fill=(255, 190, 70, alpha), width=4)
    elif kind == "impact_glow" and sc_elapsed < 0.7:
        r = int(80 + sc_elapsed * 680)
        alpha = max(0, int(170 * (1.0 - sc_elapsed / 0.7)))
        od.ellipse([VIDEO_W // 2 - r, 1120 - r, VIDEO_W // 2 + r, 1120 + r], outline=(255, 130, 30, alpha), width=8)
    else:
        for i in range(18):
            x = int((i * 137 + t * (28 + (i % 4) * 12)) % VIDEO_W)
            y = int((i * 251 - t * (35 + (i % 3) * 18)) % VIDEO_H)
            r = 3 + (i % 4)
            od.ellipse([x - r, y - r, x + r, y + r], fill=(255, 195, 110, 95))
    frame.paste(Image.alpha_composite(frame.convert("RGBA"), ov).convert("RGB"))


def _slide_compose(prev_img: Image.Image, cur_img: Image.Image, prog: float, mode: str) -> Image.Image:
    p = max(0.0, min(1.0, prog))
    ease = 1.0 - (1.0 - p) ** 3
    if mode == "flash":
        base = prev_img if p < 0.45 else cur_img
        white = Image.new("RGB", (VIDEO_W, VIDEO_H), (255, 240, 220))
        return Image.blend(base, white, math.sin(p * math.pi) * 0.55)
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

    x_off = int(round((1.0 - min(1.0, sc_elapsed / 0.22)) * -40))
    badge_txt = str(scene.get("sub_badge") or "").upper()[:36]
    f_badge = _font(FONT_BOLD, 24)
    bb = draw.textbbox((0, 0), badge_txt, font=f_badge)
    draw.rounded_rectangle([44 + x_off, 64, 84 + x_off + (bb[2] - bb[0]), 112], radius=16, fill=(255, 97, 0))
    draw.text((64 + x_off, 73), badge_txt, font=f_badge, fill=(255, 255, 255))

    head_txt = str(scene.get("headline") or "").upper()[:30]
    f_head = _font(FONT_BLACK, 50)
    draw.text((46 + x_off, 128), head_txt, font=f_head, fill=(0, 0, 0))
    draw.text((44 + x_off, 125), head_txt, font=f_head, fill=(255, 255, 255))

    if logo is not None:
        sm = logo.copy()
        sm.thumbnail((84, 84), Image.Resampling.LANCZOS)
        draw.ellipse([VIDEO_W - 140, 60, VIDEO_W - 44, 156], fill=(255, 255, 255), outline=(255, 97, 0), width=4)
        frame.paste(sm, (VIDEO_W - 92 - sm.width // 2, 108 - sm.height // 2), sm)


def render_immersive_video(
    script: dict[str, Any],
    product: dict[str, Any] | None,
    output_mp4: Path,
    cover_jpg: Path | None = None,
) -> dict[str, Any]:
    """Render any KALU Reel or YouTube Short using the 24fps real-time action-simulation style."""
    scenes = list(script.get("scenes") or [])
    if not scenes:
        raise ValueError("El guion no tiene escenas.")
    platform = str(script.get("platform") or "instagram").strip().lower()
    family = _pick_simulation_family(script, product)

    logo = Image.open(LOGO_REF).convert("RGBA") if LOGO_REF.exists() else None
    logo_large = logo.copy() if logo is not None else None
    if logo_large is not None:
        logo_large.thumbnail((140, 140), Image.Resampling.LANCZOS)
    mascots = _load_mascot_poses()

    product_cutout: Image.Image | None = None
    cut_rel = (product or {}).get("cutout_path")
    if cut_rel:
        cp = Path(__file__).resolve().parent.parent / str(cut_rel)
        if cp.exists():
            product_cutout = Image.open(cp).convert("RGBA")

    output_mp4 = Path(output_mp4)
    output_mp4.parent.mkdir(parents=True, exist_ok=True)
    if cover_jpg is None:
        cover_jpg = output_mp4.with_name(output_mp4.stem + "_portada.jpg")

    with tempfile.TemporaryDirectory(prefix="kalu_imm_") as tmp:
        tmp_dir = Path(tmp)
        scene_wavs: list[Path] = []
        scene_synth: list[dict[str, Any]] = []
        tts_providers: set[str] = set()

        for idx, sc in enumerate(scenes):
            w_out = tmp_dir / f"scene_{idx}.wav"
            res = synthesize_speech(sc["narration"], w_out, speaker=str(sc.get("speaker") or "kalu"))
            scene_wavs.append(res["wav_path"])
            scene_synth.append(res)
            tts_providers.add(str(res.get("provider", "edge_tts")))

        intro_silence = 0.2
        base_inter = [0.14 for _ in range(max(0, len(scenes) - 1))]
        if platform == "youtube_shorts":
            closing_spoken = "¡Suscribite, dale like, compartí y seguinos para más consejos!"
        else:
            closing_spoken = (
                "Seguinos para conocer más datos como este, y conocé todos nuestros productos "
                "consultando por WhatsApp o mirando nuestra página web."
            )
        closing_res = synthesize_speech(closing_spoken, tmp_dir / "closing.wav", speaker="kalu")
        tts_providers.add(str(closing_res.get("provider", "edge_tts")))
        voice_segs = [*scene_wavs, closing_res["wav_path"]]
        closing_pause = 0.45
        tail = 1.2
        spoken_sum = sum(float(r["duration"]) for r in scene_synth) + float(closing_res["duration"])
        raw_total = intro_silence + spoken_sum + sum(base_inter) + closing_pause + tail
        if raw_total < 31.2:
            deficit = 31.2 - raw_total
            tail += min(1.2, deficit * 0.45)
            rem = 31.2 - (intro_silence + spoken_sum + sum(base_inter) + closing_pause + tail)
            if rem > 0 and base_inter:
                add_g = rem / float(len(base_inter))
                base_inter = [g + add_g for g in base_inter]
        inter_gaps = [*base_inter, closing_pause]

        voice_merged = tmp_dir / "voice_merged.wav"
        total_dur = _concat_voice_segments(voice_segs, intro_silence, inter_gaps, tail, voice_merged)

        timeline: list[dict[str, Any]] = []
        sfx_events: list[tuple[float, str]] = []
        cursor = intro_silence
        for idx, (sc, res) in enumerate(zip(scenes, scene_synth)):
            sc_start = cursor
            sc_end = cursor + float(res["duration"])
            sfx = str(sc.get("sfx") or "whoosh")
            if sfx != "none":
                sfx_events.append((sc_start + 0.04, sfx))
            shifted = [{"word": w["word"], "start": sc_start + float(w["start"]), "end": sc_start + float(w["end"])} for w in res["words"]]
            chunks = _build_subtitle_chunks(shifted, max_words=4)
            gap = inter_gaps[idx] if idx < len(inter_gaps) else 0.0
            timeline.append({**sc, "start": sc_start, "end": sc_end + gap, "dur": (sc_end + gap) - sc_start, "chunks": chunks})
            cursor = sc_end + gap

        outro_start = cursor
        outro_card = _draw_styled_outro("workshop_action", mascots.get("cta"), logo_large, show_closing=True, platform=platform)

        final_audio = tmp_dir / "final_audio.wav"
        mix_reel_audio(voice_merged, total_dur, sfx_events, mood=str(script.get("mood", "upbeat")), output_wav=final_audio)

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
        cover_saved = False
        transitions = ("flash", "slide_left", "slide_up")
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
                cur_bg = _render_family_frame(family, active_idx, t, sc_elapsed, sc["dur"], product_cutout)
                if active_idx > 0 and sc_elapsed < 0.22 and prev_frame is not None:
                    cur_bg = _slide_compose(prev_frame, cur_bg, sc_elapsed / 0.22, transitions[active_idx % len(transitions)])
                prev_frame = cur_bg.copy()
                _draw_vfx_layer(cur_bg, str(sc.get("vfx", "sparks" if active_idx in (1, 4) else "motes")), t, sc_elapsed)
                _draw_story_hud(cur_bg, sc, t, total_dur, sc_elapsed, logo)
                active_chunk = next((c for c in sc["chunks"] if c["start"] <= t <= c["end"]), None)
                if active_chunk is not None:
                    _draw_karaoke_subtitles(cur_bg, active_chunk, t, _font(FONT_BLACK, 52))
                frame = cur_bg
                if not cover_saved and active_idx == 0 and sc_elapsed >= 0.4:
                    frame.save(cover_jpg, format="JPEG", quality=92)
                    cover_saved = True
            proc.stdin.write(frame.tobytes())

        if not cover_saved:
            outro_card.save(cover_jpg, format="JPEG", quality=92)

        proc.stdin.close()
        proc.wait()
        if proc.returncode != 0:
            raise RuntimeError("FFmpeg falló al codificar video inmersivo.")

        subprocess.run(
            [
                "ffmpeg", "-y", "-loglevel", "error",
                "-i", str(raw_video), "-i", str(final_audio),
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
                "-movflags", "+faststart", str(output_mp4),
            ],
            check=True,
        )

    return {
        "mp4_path": output_mp4,
        "cover_path": cover_jpg,
        "duration_sec": round(total_dur, 2),
        "size_bytes": output_mp4.stat().st_size,
        "tts_providers": sorted(tts_providers),
        "visual_model": f"immersive_{family}",
    }
