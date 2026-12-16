"""Render a bespoke 24fps real-time animated prueba video (Hollow Brick vs Nylon Anchor) to Drive 'prueba'."""
from __future__ import annotations

import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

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


def _draw_hollow_brick(draw: ImageDraw.ImageDraw, crack: float = 0.0) -> tuple[int, int]:
    """Draw a cross-section of a hollow ceramic brick wall on the left side (x: 0..430, y: 420..1460)."""
    wall_x = 430
    outer_t = 76
    # Outer plaster + ceramic front shell
    draw.rectangle([0, 420, wall_x, 1460], fill=(168, 86, 58))
    draw.rectangle([wall_x - 24, 420, wall_x, 1460], fill=(215, 206, 194))
    # Hollow internal cells (dark voids inside the brick)
    for cy0 in (460, 740, 1020, 1280):
        cy1 = min(1420, cy0 + 210)
        draw.rounded_rectangle([60, cy0, wall_x - outer_t, cy1], radius=18, fill=(22, 24, 32), outline=(120, 56, 36), width=5)
    # Drilled bore hole centered at y=845 (right through the middle hollow cell)
    hy = 845
    draw.rectangle([wall_x - outer_t - 4, hy - 34, wall_x + 2, hy + 34], fill=(22, 24, 32))
    if crack > 0.05:
        for dy, dx in ((-42, -52), (44, -48), (-22, -68), (28, -60)):
            draw.line([(wall_x - 24, hy + dy // 2), (wall_x - 24 + int(dx * crack), hy + dy)], fill=(239, 68, 68), width=6)
    return wall_x, hy


def _draw_scene_frame(scene_idx: int, t: float, sc_elapsed: float, sc_dur: float) -> Image.Image:
    p = max(0.0, min(1.0, sc_elapsed / max(0.2, sc_dur)))
    bg = Image.new("RGB", (VIDEO_W, VIDEO_H), (16, 20, 28))
    draw = ImageDraw.Draw(bg)
    for gx in range(0, VIDEO_W, 90):
        draw.line([(gx, 0), (gx, VIDEO_H)], fill=(24, 29, 40), width=1)
    for gy in range(0, VIDEO_H, 90):
        draw.line([(0, gy), (VIDEO_W, gy)], fill=(24, 29, 40), width=1)

    wall_x, hy = _draw_hollow_brick(draw, crack=min(1.0, p * 1.4) if scene_idx == 1 else (0.6 if scene_idx == 0 and p > 0.6 else 0.0))

    if scene_idx == 0:
        # Plain gray plug enters and falls/spins loosely into hollow cell
        sink = int(min(1.0, p * 1.3) * 260)
        drop_y = int(max(0.0, p - 0.55) * 140)
        wobble = int(math.sin(t * 18.0) * 10)
        px0 = wall_x + 120 - sink
        cy = hy + drop_y + wobble
        draw.rounded_rectangle([px0, cy - 26, px0 + 210, cy + 26], radius=10, fill=(160, 168, 180), outline=(45, 50, 60), width=3)
        # Screw spinning inside
        draw.rectangle([px0 + 90, cy - 12, px0 + 290, cy + 12], fill=(205, 212, 224))
        draw.rectangle([px0 + 290, cy - 28, px0 + 314, cy + 28], fill=(175, 182, 195))

    elif scene_idx == 1:
        # Broken brick wall + grip meter dropping to 15%
        px0 = wall_x - 210
        cy = hy + 28
        draw.rounded_rectangle([px0, cy - 26, px0 + 210, cy + 26], radius=10, fill=(150, 158, 170), outline=(239, 68, 68), width=4)
        # Grip meter on right
        mx0, my0, mx1, my1 = 620, 560, 980, 630
        draw.text((mx0, 500), "AGARRE EN PARED", font=_font(FONT_BLACK, 32), fill=(220, 226, 236))
        draw.rounded_rectangle([mx0, my0, mx1, my1], radius=18, fill=(28, 34, 46), outline=(239, 68, 68), width=4)
        pct = max(0.15, 0.55 - p * 0.40)
        draw.rounded_rectangle([mx0 + 8, my0 + 8, mx0 + 8 + int(344 * pct), my1 - 8], radius=12, fill=(239, 68, 68))
        draw.text((mx0, 650), f"{int(pct * 100)}% — SE ZAFÓ", font=_font(FONT_BLACK, 36), fill=(239, 68, 68))

    elif scene_idx == 2:
        # Nylon anchor with anti-rotation collar enters cleanly and stops flush
        adv = min(1.0, p * 1.25)
        px0 = wall_x + 180 - int(adv * 390)
        px0 = max(wall_x - 210, px0)
        draw.rounded_rectangle([px0, hy - 28, px0 + 210, hy + 28], radius=12, fill=(255, 97, 0), outline=(255, 220, 180), width=3)
        # Anti-rotation collar at wall_x
        draw.rounded_rectangle([px0 + 196, hy - 44, px0 + 218, hy + 44], radius=6, fill=(245, 197, 24))
        # Lateral wings
        draw.polygon([(px0 + 110, hy - 28), (px0 + 150, hy - 48), (px0 + 165, hy - 28)], fill=(255, 130, 40))
        draw.polygon([(px0 + 110, hy + 28), (px0 + 150, hy + 48), (px0 + 165, hy + 28)], fill=(255, 130, 40))
        if adv > 0.85:
            draw.rounded_rectangle([540, 520, 1000, 610], radius=20, fill=(20, 34, 52), outline=(56, 189, 248), width=4)
            draw.text((575, 545), "TOPE ANTIRROTACIÓN", font=_font(FONT_BLACK, 32), fill=(56, 189, 248))

    elif scene_idx == 3:
        # Screw drives in and nylon knots/expands tightly behind the brick shell
        knot = min(1.0, p * 1.2)
        px0 = wall_x - 210
        exp = int(knot * 54)
        # Expanded/knotted nylon behind outer shell
        draw.polygon(
            [
                (px0 + 125, hy - 26),
                (px0 + 70, hy - 26 - exp),
                (px0 + 15, hy - 24),
                (px0 + 15, hy + 24),
                (px0 + 70, hy + 26 + exp),
                (px0 + 125, hy + 26),
            ],
            fill=(255, 97, 0),
            outline=(255, 220, 180),
        )
        draw.rectangle([px0 + 125, hy - 26, wall_x, hy + 26], fill=(255, 97, 0))
        draw.rounded_rectangle([wall_x - 16, hy - 44, wall_x + 8, hy + 44], radius=6, fill=(245, 197, 24))
        # Screw advancing
        sx = wall_x + 190 - int(knot * 180)
        draw.rectangle([sx - 230, hy - 14, sx, hy + 14], fill=(230, 185, 70), outline=(40, 44, 52), width=3)
        draw.rectangle([sx, hy - 32, sx + 28, hy + 32], fill=(210, 165, 55))

    elif scene_idx == 4:
        # Fully knotted nylon anchor + downward load arrow (+45 KG) + 100% green meter
        px0 = wall_x - 210
        draw.polygon([(px0 + 125, hy - 26), (px0 + 70, hy - 80), (px0 + 15, hy - 24), (px0 + 15, hy + 24), (px0 + 70, hy + 80), (px0 + 125, hy + 26)], fill=(255, 97, 0), outline=(255, 220, 180))
        draw.rectangle([px0 + 125, hy - 26, wall_x, hy + 26], fill=(255, 97, 0))
        draw.rounded_rectangle([wall_x - 16, hy - 44, wall_x + 8, hy + 44], radius=6, fill=(245, 197, 24))
        draw.rectangle([px0 + 10, hy - 14, wall_x + 42, hy + 14], fill=(230, 185, 70))
        # Load arrow pulling down
        ay = hy + 60 + int(math.sin(t * 8) * 10)
        draw.line([(wall_x + 30, hy + 20), (wall_x + 30, ay + 140)], fill=(245, 197, 24), width=12)
        draw.polygon([(wall_x + 30, ay + 175), (wall_x - 4, ay + 125), (wall_x + 64, ay + 125)], fill=(245, 197, 24))
        draw.text((wall_x + 76, ay + 95), "+45 KG", font=_font(FONT_BLACK, 44), fill=(245, 197, 24))
        # 100% green meter
        mx0, my0, mx1, my1 = 580, 520, 990, 595
        draw.rounded_rectangle([mx0, my0, mx1, my1], radius=18, fill=(28, 34, 46), outline=(22, 163, 74), width=4)
        pct = min(1.0, 0.45 + p * 0.55)
        draw.rounded_rectangle([mx0 + 8, my0 + 8, mx0 + 8 + int(394 * pct), my1 - 8], radius=12, fill=(22, 163, 74))
        draw.text((mx0, 615), f"{int(pct * 100)}% FIJACIÓN FIRME", font=_font(FONT_BLACK, 34), fill=(22, 163, 74))

    else:
        # Clean side-by-side exact match: 8mm drill bit + 8mm nylon anchor
        px0 = wall_x - 210
        draw.polygon([(px0 + 125, hy - 26), (px0 + 70, hy - 80), (px0 + 15, hy - 24), (px0 + 15, hy + 24), (px0 + 70, hy + 80), (px0 + 125, hy + 26)], fill=(255, 97, 0))
        draw.rectangle([px0 + 125, hy - 26, wall_x, hy + 26], fill=(255, 97, 0))
        draw.rectangle([px0 + 10, hy - 14, wall_x + 42, hy + 14], fill=(230, 185, 70))
        draw.rounded_rectangle([540, 540, 990, 645], radius=24, fill=(22, 163, 74))
        draw.text((585, 572), "MECHA 8MM = TARUGO 8MM", font=_font(FONT_BLACK, 28), fill=(255, 255, 255))

    return bg


def _draw_vfx_layer(frame: Image.Image, vfx_kind: str, t: float, sc_elapsed: float) -> None:
    kind = (vfx_kind or "motes").strip().lower()
    if kind == "none":
        return
    ov = Image.new("RGBA", (VIDEO_W, VIDEO_H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    if kind == "sparks":
        for i in range(24):
            ang = (i * 0.49 + t * 2.4) % (2 * math.pi)
            dist = (sc_elapsed * (180 + (i % 5) * 80) + i * 27) % 420
            cx = int(430 + math.cos(ang) * dist)
            cy = int(845 + math.sin(ang) * dist)
            od.line([(cx, cy), (cx + int(math.cos(ang) * 16), cy + int(math.sin(ang) * 16))], fill=(255, 190, 70, max(30, int(220 * (1.0 - dist / 420.0)))), width=4)
    elif kind == "impact_glow" and sc_elapsed < 0.7:
        r = int(70 + sc_elapsed * 600)
        od.ellipse([430 - r, 845 - r, 430 + r, 845 + r], outline=(255, 130, 30, max(0, int(160 * (1.0 - sc_elapsed / 0.7)))), width=8)
    else:
        for i in range(18):
            x = int((i * 137 + t * (28 + (i % 4) * 12)) % VIDEO_W)
            y = int((i * 251 - t * (35 + (i % 3) * 18)) % VIDEO_H)
            r = 3 + (i % 4)
            od.ellipse([x - r, y - r, x + r, y + r], fill=(255, 195, 110, 90))
    frame.paste(Image.alpha_composite(frame.convert("RGBA"), ov).convert("RGB"))


def _slide_compose(prev_img: Image.Image, cur_img: Image.Image, prog: float, mode: str) -> Image.Image:
    p = max(0.0, min(1.0, prog))
    ease = 1.0 - (1.0 - p) ** 3
    if mode == "flash":
        base = prev_img if p < 0.45 else cur_img
        return Image.blend(base, Image.new("RGB", (VIDEO_W, VIDEO_H), (255, 240, 220)), math.sin(p * math.pi) * 0.5)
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
                cur_bg = _draw_scene_frame(active_idx, t, sc_elapsed, sc["dur"])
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
    out_mp4 = ROOT_DIR / "out_prueba" / "prueba_tarugo_ladrillo_hueco.mp4"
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
                "title": "🎬 Borrador de prueba (sin gastar ElevenLabs) en Drive (`prueba`)",
                "url": folder_url,
                "color": 0xFF6100,
                "description": (
                    f"**Tema:** {PRUEBA_SCRIPT['title']}\n"
                    f"**Duración:** {res['duration_sec']}s | **Voz borrador:** {', '.join(res['tts_providers'])}\n\n"
                    f"[▶️ Ver video en Drive]({file_url}) · [📂 Abrir carpeta `prueba`]({folder_url})"
                ),
            },
            bot_token=tok,
        )


if __name__ == "__main__":
    main()
