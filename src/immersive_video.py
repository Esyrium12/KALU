"""2.5D shaded 24fps real-time animated video engine for Ferretería KALU (Reels, Shorts & TikTok)."""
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
    _load_mascot_dict,
)
from reel_renderer import FONT_BLACK, FONT_BOLD, VIDEO_H, VIDEO_W, _draw_karaoke_subtitles
from scene_generator import LOGO_REF
from sfx_music import mix_reel_audio
from tts_engine import synthesize_speech

VIDEO_FPS = 24


def _ease_out(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3


def _pick_simulation_family(script: dict[str, Any], product: dict[str, Any] | None) -> str:
    from scene_animations import SCENE_RENDERERS

    explicit = str(script.get("animation_family") or "").strip()
    if explicit == "hollow_brick_anchor" or explicit in SCENE_RENDERERS:
        return explicit

    text = " ".join(
        [
            str(script.get("title") or ""),
            str((product or {}).get("title") or ""),
            " ".join(str(s.get("narration") or "") for s in (script.get("scenes") or [])),
        ]
    ).lower()
    if any(k in text for k in ("tanza", "bordeadora", "carretel", "ojales")):
        return "trimmer_line_spool"
    if any(k in text for k in ("flap", "soldadura", "desbaste")):
        return "flap_disc_grinding"
    if any(k in text for k in ("sensor", "movimiento", "detector")):
        return "sensor_lamp_comparison"
    if any(k in text for k in ("receptaculo", "receptáculo", "portalámpara", "portalampara", "borne")):
        return "receptacle_wiring"
    if any(k in text for k in ("tipo 17", "punta aguja", "viga", "madera")):
        return "wood_type17_screw"
    if any(k in text for k in ("cabeza tanque", "chapa", "porton", "portón", "punta mecha")):
        return "tank_screw_sheet_metal"
    if any(k in text for k in ("ladrillo", "tarugo", "nylon", "antirrot")):
        return "hollow_brick_anchor"
    if any(k in text for k in ("cerámico", "ceramico", "porcelanato", "cuña", "cuna", "nivel")):
        return "tile_leveling"
    if any(k in text for k in ("disyuntor", "diferencial", "térmica", "termica", "eléctric", "electric", "30ma")):
        return "electrical_circuit"
    if any(k in text for k in ("mecha", "cobalto", "taladro", "acero")):
        return "cutting_action"
    return "wood_type17_screw"


def _build_base_bg() -> Image.Image:
    bg = Image.new("RGB", (VIDEO_W, VIDEO_H), (14, 17, 24))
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


def _draw_gauge(draw: ImageDraw.ImageDraw, x0: int, y0: int, label: str, pct: float, col: tuple[int, int, int], status: str) -> None:
    w, h = 420, 62
    draw.text((x0, y0 - 48), label, font=_font(FONT_BLACK, 30), fill=(225, 232, 244))
    draw.rounded_rectangle([x0, y0, x0 + w, y0 + h], radius=18, fill=(22, 26, 36), outline=col, width=4)
    fw = max(24, int((w - 16) * max(0.0, min(1.0, pct))))
    draw.rounded_rectangle([x0 + 8, y0 + 8, x0 + 8 + fw, y0 + h - 8], radius=12, fill=col)
    draw.text((x0, y0 + h + 16), status, font=_font(FONT_BLACK, 32), fill=col)


# --- Cached 2x supersampled sprites ---
_SPRITE_CACHE: dict[str, Image.Image] = {}


def _get_brick_layer() -> Image.Image:
    if "brick" not in _SPRITE_CACHE:
        from render_prueba_video import _build_hollow_brick_layer

        _SPRITE_CACHE["brick"] = _build_hollow_brick_layer()
    return _SPRITE_CACHE["brick"]


def _get_screw(gold: bool) -> Image.Image:
    key = "screw_gold" if gold else "screw_steel"
    if key not in _SPRITE_CACHE:
        from render_prueba_video import _make_screw_sprite

        _SPRITE_CACHE[key] = _make_screw_sprite(gold=gold, length=265 if gold else 245)
    return _SPRITE_CACHE[key]


def _get_plain_plug() -> Image.Image:
    if "plain_plug" not in _SPRITE_CACHE:
        from render_prueba_video import _make_plain_plug_sprite

        _SPRITE_CACHE["plain_plug"] = _make_plain_plug_sprite()
    return _SPRITE_CACHE["plain_plug"]


def _render_tile_leveling(frame: Image.Image, scene_idx: int, t: float, p: float) -> None:
    draw = ImageDraw.Draw(frame)
    e = _ease_out(p)
    # Mortar bed base
    draw.rectangle([70, 1080, VIDEO_W - 70, 1220], fill=(78, 82, 92), outline=(110, 116, 128), width=3)
    cx = VIDEO_W // 2
    # Left tile (fixed) and Right tile (starts uneven / drops, then lifted flush by wedge!)
    draw.rounded_rectangle([80, 960, cx - 10, 1080], radius=12, fill=(215, 210, 202), outline=(150, 145, 138), width=4)
    if scene_idx <= 1:
        drop_y = int(e * 38) if scene_idx == 1 else 28
        draw.rounded_rectangle([cx + 10, 960 + drop_y, VIDEO_W - 80, 1080 + drop_y], radius=12, fill=(205, 198, 190), outline=(239, 68, 68), width=4)
        draw.text((cx + 55, 885 + drop_y), "DESNIVEL / DIENTE", font=_font(FONT_BLACK, 32), fill=(239, 68, 68))
    else:
        lift = 28 - int(e * 28) if scene_idx == 2 else 0
        draw.rounded_rectangle([cx + 10, 960 + lift, VIDEO_W - 80, 1080 + lift], radius=12, fill=(220, 216, 208), outline=(22, 163, 74) if scene_idx >= 4 else (255, 97, 0), width=4)
        # Leveling arch clip + orange wedge sliding in
        draw.rounded_rectangle([cx - 26, 820, cx + 26, 980], radius=10, fill=(245, 245, 248), outline=(120, 126, 138), width=3)
        wx = cx + 240 - int((e if scene_idx == 2 else 1.0) * 230)
        draw.polygon([(wx, 920), (wx + 190, 860), (wx + 190, 920)], fill=(255, 97, 0), outline=(180, 60, 0))
        if scene_idx >= 4:
            _draw_gauge(draw, 330, 560, "NIVELACIÓN PORCELANATO", min(1.0, 0.5 + e * 0.5), (22, 163, 74), "100% CERO DIENTES")


def _render_wood_vs_drywall(frame: Image.Image, scene_idx: int, t: float, p: float) -> None:
    draw = ImageDraw.Draw(frame)
    e = _ease_out(p)
    # Hardwood block on bottom
    draw.rounded_rectangle([120, 1040, VIDEO_W - 120, 1320], radius=18, fill=(138, 86, 48), outline=(92, 54, 28), width=5)
    for yy in range(1070, 1300, 42):
        draw.line([(140, yy), (VIDEO_W - 140, yy)], fill=(112, 68, 36), width=3)

    screw_steel = _get_screw(gold=False).rotate(90, expand=True)
    screw_gold = _get_screw(gold=True).rotate(90, expand=True)
    cx = VIDEO_W // 2
    if scene_idx <= 1:
        # Black/steel drywall screw snaps in hardwood
        sy = 720 + int(min(1.0, e * 1.2) * 140)
        frame.paste(screw_steel, (cx - screw_steel.width // 2, sy), screw_steel)
        if scene_idx == 1:
            draw.line([(cx - 40, 1040), (cx + 40, 1060)], fill=(239, 68, 68), width=8)
            _draw_gauge(draw, 540, 540, "TORQUE EN MADERA", max(0.2, 0.7 - e * 0.5), (239, 68, 68), "SE QUIEBRA LA CABEZA")
    else:
        sy = 700 + int((e if scene_idx == 2 else 1.0) * 165)
        frame.paste(screw_gold, (cx - screw_gold.width // 2, sy), screw_gold)
        if scene_idx >= 4:
            _draw_gauge(draw, 540, 540, "TORQUE TORNILLO FIX", min(1.0, 0.45 + e * 0.55), (22, 163, 74), "100% AGARRE EN MADERA")


def _render_electrical(frame: Image.Image, scene_idx: int, t: float, p: float) -> None:
    draw = ImageDraw.Draw(frame)
    e = _ease_out(p)
    cx = VIDEO_W // 2
    fault = scene_idx in (1, 2)
    tripped = scene_idx >= 3
    col = (239, 68, 68) if fault else ((22, 163, 74) if tripped else (56, 189, 248))
    draw.line([(120, 920), (cx - 140, 920)], fill=col, width=12)
    draw.line([(cx + 140, 920), (VIDEO_W - 120, 920)], fill=col if not tripped else (75, 84, 100), width=12)
    for i in range(6):
        px = int(120 + ((t * 440 + i * 150) % (VIDEO_W - 240)))
        if not (tripped and px > cx):
            draw.ellipse([px - 15, 905, px + 15, 935], fill=(250, 204, 21))
    draw.rounded_rectangle([cx - 140, 700, cx + 140, 1140], radius=32, fill=(28, 34, 48), outline=col, width=6)
    sw_y = 955 if tripped else 835
    draw.rounded_rectangle([cx - 62, sw_y, cx + 62, sw_y + 78], radius=16, fill=(255, 97, 0) if not fault else (239, 68, 68))
    _draw_gauge(draw, 330, 520, "RESPUESTA ELÉCTRICA", 1.0 if tripped else (0.3 + e * 0.4), col, "CORTE EN 0.03s · PROTEGIDO" if tripped else ("FUGA DETECTADA" if fault else "CORRIENTE ESTABLE"))


def _render_cutting(frame: Image.Image, scene_idx: int, t: float, p: float) -> None:
    """2.5D steel plate & HSS/cobalt drill bit macro animation."""
    from render_prueba_video import _draw_vfx_layer, VIDEO_W as W, VIDEO_H as H

    draw = ImageDraw.Draw(frame)
    # Workshop steel backdrop
    plate_top = 880
    for y in range(plate_top, H, 4):
        shade = int(42 + 12 * math.sin(y * 0.04))
        draw.rectangle([0, y, W, y + 4], fill=(shade, shade + 4, shade + 10))
    # Brushed metal highlight
    draw.rectangle([60, plate_top, W - 60, plate_top + 14], fill=(130, 140, 155))
    draw.rectangle([60, plate_top + 14, W - 60, plate_top + 22], fill=(70, 76, 86))

    # Drill bit descending into center
    cx = W // 2
    depth = 0 if scene_idx == 0 else (35 if scene_idx == 1 else (45 if scene_idx == 2 else int(30 + 130 * p)))
    bit_y = plate_top - 480 + depth
    is_cobalt = scene_idx >= 3
    bit_color = (205, 175, 95) if is_cobalt else (175, 182, 195)
    dark_color = (120, 95, 45) if is_cobalt else (95, 102, 115)

    # Bit body & spiral flutes
    draw.rectangle([cx - 34, bit_y, cx + 34, bit_y + 440], fill=bit_color, outline=dark_color, width=3)
    draw.polygon([(cx - 34, bit_y + 440), (cx + 34, bit_y + 440), (cx, bit_y + 495)], fill=bit_color, outline=dark_color)
    spin_offset = (t * 260) % 60
    for fy in range(int(bit_y + spin_offset), int(bit_y + 420), 60):
        draw.line([(cx - 32, fy), (cx + 32, fy + 28)], fill=dark_color, width=10)

    # Sparks / heat glow on contact
    if scene_idx in (1, 2):
        glow_r = int(55 + 25 * abs(math.sin(t * 10)))
        draw.ellipse([cx - glow_r, plate_top - 25, cx + glow_r, plate_top + 35], fill=(255, 110, 30))
        _draw_vfx_layer(frame, "impact_glow", t, p * 4.0)
    elif scene_idx >= 3:
        _draw_vfx_layer(frame, "sparks", t, p * 4.0)


def _render_hollow_brick(frame: Image.Image, scene_idx: int, t: float, p: float) -> None:
    from render_prueba_video import _draw_scene_frame

    rendered = _draw_scene_frame(
        scene_idx,
        t,
        p,
        1.0,
        frame.convert("RGB"),
        _get_brick_layer(),
        _get_screw(gold=True),
        _get_screw(gold=False),
        _get_plain_plug(),
    )
    frame.paste(rendered.convert("RGBA"))


def _render_family_frame(
    family: str,
    scene_idx: int,
    t: float,
    sc_elapsed: float,
    sc_dur: float,
    base_bg: Image.Image,
    product_cutout: Image.Image | None,
) -> Image.Image:
    p = max(0.0, min(1.0, sc_elapsed / max(0.2, sc_dur)))
    frame = base_bg.copy().convert("RGBA")

    from scene_animations import SCENE_RENDERERS

    if family in SCENE_RENDERERS:
        SCENE_RENDERERS[family](frame, scene_idx, t, p)
    elif family == "hollow_brick_anchor":
        _render_hollow_brick(frame, scene_idx, t, p)
    elif family == "tile_leveling":
        _render_tile_leveling(frame, scene_idx, t, p)
    elif family == "wood_vs_drywall":
        _render_wood_vs_drywall(frame, scene_idx, t, p)
    elif family == "electrical_circuit":
        _render_electrical(frame, scene_idx, t, p)
    else:
        _render_cutting(frame, scene_idx, t, p)

    if product_cutout is not None and scene_idx in (4, 5):
        draw = ImageDraw.Draw(frame)
        cx, cy = 740, 1020
        draw.rounded_rectangle([cx, cy, cx + 250, cy + 250], radius=28, fill=(255, 255, 255), outline=(255, 97, 0), width=5)
        fit = product_cutout.copy()
        fit.thumbnail((200, 200), Image.Resampling.LANCZOS)
        frame.paste(fit, (cx + 125 - fit.width // 2, cy + 125 - fit.height // 2), fit)

    return frame.convert("RGB")


def _draw_vfx_layer(frame: Image.Image, vfx_kind: str, t: float, sc_elapsed: float) -> None:
    from render_prueba_video import _draw_vfx_layer as _vfx

    _vfx(frame, vfx_kind, t, sc_elapsed)


def _slide_compose(prev_img: Image.Image, cur_img: Image.Image, prog: float, mode: str) -> Image.Image:
    from render_prueba_video import _slide_compose as _slide

    return _slide(prev_img, cur_img, prog, mode)


def _draw_story_hud(frame: Image.Image, scene: dict[str, Any], t: float, total_dur: float, sc_elapsed: float, logo: Image.Image | None) -> None:
    from render_prueba_video import _draw_story_hud as _hud

    _hud(frame, scene, t, total_dur, sc_elapsed, logo)


def render_immersive_video(
    script: dict[str, Any],
    product: dict[str, Any] | None,
    output_mp4: Path,
    cover_jpg: Path | None = None,
) -> dict[str, Any]:
    """Render any KALU Reel or YouTube Short using 2.5D shaded 24fps real-time animations."""
    scenes = list(script.get("scenes") or [])
    if not scenes:
        raise ValueError("El guion no tiene escenas.")
    platform = str(script.get("platform") or "instagram").strip().lower()
    family = _pick_simulation_family(script, product)

    base_bg = _build_base_bg()
    logo = Image.open(LOGO_REF).convert("RGBA") if LOGO_REF.exists() else None
    logo_large = logo.copy() if logo is not None else None
    if logo_large is not None:
        logo_large.thumbnail((140, 140), Image.Resampling.LANCZOS)
    mascots = _load_mascot_dict()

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
                cur_bg = _render_family_frame(family, active_idx, t, sc_elapsed, sc["dur"], base_bg, product_cutout)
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
