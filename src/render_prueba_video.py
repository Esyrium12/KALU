"""Render a rich, immersive, real-time action storytelling video and upload it to Drive folder 'prueba'."""
from __future__ import annotations

import datetime as dt
import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "src"))

from drive_sync import get_backend, load_drive_folders
from notifier import post_discord_bot_message
from reel_models import _font
from reel_renderer import FONT_BLACK, FONT_BOLD, VIDEO_H, VIDEO_W, _draw_karaoke_subtitles
VIDEO_FPS = 24
from scene_generator import _generate_scene_with_gemini, MASCOT_REF, LOGO_REF
from sfx_music import mix_reel_audio
from tts_engine import synthesize_speech

PRUEBA_SCRIPT: dict[str, Any] = {
    "title": "ACERO VS MECHA COMÚN EN CÁMARA LENTA",
    "hook_badge": "DATO CURIOSO · EN TIEMPO REAL",
    "mood": "upbeat",
    "scenes": [
        {
            "narration": "¿Alguna vez viste qué pasa por dentro cuando una mecha común intenta perforar acero grueso?",
            "headline": "ACERO VS MECHA",
            "sub_badge": "MICROSCOPÍA EN VIVO",
            "visual_prompt": (
                "Extreme cinematic macro close-up inside a dark moody workshop: a silver twist drill bit tip pressing "
                "hard against a thick brushed steel plate, dramatic orange rim lighting, tiny glowing heat spot at contact, "
                "ultra-detailed metallic textures, shallow depth of field, vertical 9:16, zero text."
            ),
            "sfx": "whoosh",
            "transition": "flash",
            "vfx": "motes",
        },
        {
            "narration": "En los primeros dos segundos, la fricción dispara la temperatura a más de seiscientos grados.",
            "headline": "600°C EN 2 SEGUNDOS",
            "sub_badge": "FRICCIÓN EXTREMA",
            "visual_prompt": (
                "Dramatic thermal-style close-up action shot: the tip of a standard HSS drill bit glowing cherry-red hot "
                "against a steel beam, wisps of blue smoke rising, intense orange-red heat glow, dark workshop background, "
                "photorealistic macro 3D render, vertical 9:16, zero text."
            ),
            "sfx": "grinder",
            "transition": "slide_left",
            "vfx": "sparks",
        },
        {
            "narration": "El filo común pierde su temple, se achata y empieza a patinar sin sacar viruta.",
            "headline": "PIERDE EL FILO",
            "sub_badge": "SE QUEMA LA PUNTA",
            "visual_prompt": (
                "Detailed cutaway close-up of a dulled, blued and flattened steel drill bit tip slipping on a scratched "
                "shiny groove on metal, scorched blue-black heat marks on the steel, dramatic spotlight, "
                "hyper-detailed workshop macro, vertical 9:16, zero text."
            ),
            "sfx": "clank",
            "transition": "slide_up",
            "vfx": "impact_glow",
        },
        {
            "narration": "Ahora mirá la diferencia cuando entra una mecha con aleación de cobalto al cinco por ciento.",
            "headline": "ENTRA EL COBALTO 5%",
            "sub_badge": "ALEACIÓN INDUSTRIAL",
            "visual_prompt": (
                "Heroic dramatic close-up of a gleaming golden-bronze M35 cobalt drill bit spinning fast into thick steel, "
                "Kalu workshop clerk's gloved hand steadying the power drill in background bokeh, sharp metallic flutes, "
                "cinematic orange and cyan lighting, vertical 9:16, zero text."
            ),
            "sfx": "pop",
            "transition": "flash",
            "vfx": "motes",
        },
        {
            "narration": "El cobalto disipa el calor al instante y corta espirales continuas de acero como si fuera manteca.",
            "headline": "CORTA COMO MANTECA",
            "sub_badge": "VIRUTA CONTINUA",
            "visual_prompt": (
                "Dynamic high-speed action macro shot: a golden cobalt drill bit slicing cleanly through thick steel, "
                "two long continuous glowing silver-blue spiral metal shavings curling upward, bright sparks flying, "
                "crisp hole forming in real time, vertical 9:16, zero text."
            ),
            "sfx": "ding",
            "transition": "slide_left",
            "vfx": "sparks",
        },
        {
            "narration": "Usá siempre pocas revoluciones y aceite de corte, y tus mechas van a durar diez veces más.",
            "headline": "SECRETO DE TALLER",
            "sub_badge": "BAJAS RPM + ACEITE",
            "visual_prompt": (
                "Clean triumphant close-up in warm oak hardware workshop: a perfectly drilled gleaming hole in steel "
                "with a drop of golden cutting oil and the intact cobalt drill bit beside it, warm cinematic bokeh, "
                "vertical 9:16, zero text."
            ),
            "sfx": "rimshot",
            "transition": "slide_up",
            "vfx": "impact_glow",
        },
    ],
}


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
            cy = int(VIDEO_H // 2 + math.sin(ang) * dist * 1.15 + (dist * dist) * 0.0005)
            dx = int(math.cos(ang) * 18)
            dy = int(math.sin(ang) * 18)
            alpha = max(30, int(230 * (1.0 - dist / 520.0)))
            od.line([(cx, cy), (cx + dx, cy + dy)], fill=(255, 190, 70, alpha), width=4)
    elif kind == "impact_glow" and sc_elapsed < 0.7:
        r = int(80 + sc_elapsed * 680)
        alpha = max(0, int(170 * (1.0 - sc_elapsed / 0.7)))
        od.ellipse([VIDEO_W // 2 - r, VIDEO_H // 2 - r, VIDEO_W // 2 + r, VIDEO_H // 2 + r], outline=(255, 130, 30, alpha), width=8)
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
        flash_alpha = math.sin(p * math.pi) * 0.55
        white = Image.new("RGB", (VIDEO_W, VIDEO_H), (255, 240, 220))
        return Image.blend(base, white, flash_alpha)
    if mode == "slide_up":
        dy = int(round((1.0 - ease) * VIDEO_H))
        out = prev_img.copy()
        out.paste(cur_img, (0, dy))
        return out
    # slide_left
    dx = int(round((1.0 - ease) * VIDEO_W))
    out = prev_img.copy()
    out.paste(cur_img, (dx, 0))
    return out


def _draw_story_hud(
    frame: Image.Image,
    scene: dict[str, Any],
    scene_idx: int,
    total_scenes: int,
    t: float,
    total_dur: float,
    sc_elapsed: float,
    logo: Image.Image | None,
) -> None:
    # Darken top & bottom bands subtly for crisp readability without hiding the action
    ov = Image.new("RGBA", (VIDEO_W, VIDEO_H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    for y in range(0, 290):
        a = int(185 * (1.0 - y / 290.0))
        od.line([(0, y), (VIDEO_W, y)], fill=(10, 12, 18, a))
    for y in range(1380, VIDEO_H):
        a = int(215 * ((y - 1380) / float(VIDEO_H - 1380)))
        od.line([(0, y), (VIDEO_W, y)], fill=(10, 12, 18, a))
    frame.paste(Image.alpha_composite(frame.convert("RGBA"), ov).convert("RGB"))

    draw = ImageDraw.Draw(frame)
    # Top progress bar across all scenes
    bar_y = 28
    bar_w = VIDEO_W - 88
    draw.rounded_rectangle([44, bar_y, 44 + bar_w, bar_y + 10], radius=5, fill=(255, 255, 255, 70))
    fill_w = max(12, int(bar_w * min(1.0, t / max(0.1, total_dur))))
    draw.rounded_rectangle([44, bar_y, 44 + fill_w, bar_y + 10], radius=5, fill=(255, 97, 0))

    # Top-left badge + headline with pop-in animation
    pop = min(1.0, sc_elapsed / 0.22)
    x_off = int(round((1.0 - pop) * -40))
    badge_txt = str(scene.get("sub_badge") or "").upper()
    f_badge = _font(FONT_BOLD, 24)
    bb = draw.textbbox((0, 0), badge_txt, font=f_badge)
    bw = (bb[2] - bb[0]) + 40
    draw.rounded_rectangle([44 + x_off, 64, 44 + x_off + bw, 112], radius=16, fill=(255, 97, 0))
    draw.text((64 + x_off, 73), badge_txt, font=f_badge, fill=(255, 255, 255))

    head_txt = str(scene.get("headline") or "").upper()
    f_head = _font(FONT_BLACK, 54)
    draw.text((46 + x_off, 128), head_txt, font=f_head, fill=(0, 0, 0))
    draw.text((44 + x_off, 125), head_txt, font=f_head, fill=(255, 255, 255))

    if logo is not None:
        sm = logo.copy()
        sm.thumbnail((84, 84), Image.Resampling.LANCZOS)
        draw.ellipse([VIDEO_W - 140, 60, VIDEO_W - 44, 156], fill=(255, 255, 255), outline=(255, 97, 0), width=4)
        frame.paste(sm, (VIDEO_W - 92 - sm.width // 2, 108 - sm.height // 2), sm)


def render_immersive_prueba(output_mp4: Path) -> dict[str, Any]:
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("Falta GEMINI_API_KEY para generar las escenas detalladas.")

    scenes = PRUEBA_SCRIPT["scenes"]
    cache_dir = ROOT_DIR / "assets" / "scenes" / "prueba_cobalto"
    scene_imgs: list[Image.Image] = []

    for idx, sc in enumerate(scenes):
        dest = cache_dir / f"scene_{idx + 1:02d}.jpg"
        if not dest.exists():
            _generate_scene_with_gemini(sc["visual_prompt"], [], dest, api_key)
        im = Image.open(dest).convert("RGB").resize((VIDEO_W, VIDEO_H), Image.Resampling.LANCZOS)
        im = ImageEnhance.Contrast(im).enhance(1.06)
        scene_imgs.append(im)

    logo = Image.open(LOGO_REF).convert("RGBA") if LOGO_REF.exists() else None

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
            tts_providers.add(str(res.get("provider", "unknown")))

        # Concat with tight pacing (no dead pauses)
        from reel_models import _concat_voice_segments, _build_subtitle_chunks

        intro_silence = 0.2
        inter_gaps = [0.12] * (len(scenes) - 1)
        tail = 1.2
        voice_merged = tmp_dir / "voice_merged.wav"
        total_dur = _concat_voice_segments(scene_wavs, intro_silence, inter_gaps, tail, voice_merged)

        timeline: list[dict[str, Any]] = []
        sfx_events: list[tuple[float, str]] = []
        cursor = intro_silence
        for idx, (sc, res) in enumerate(zip(scenes, scene_synth)):
            sc_start = cursor
            sc_end = cursor + float(res["duration"])
            sfx = str(sc.get("sfx") or "none")
            if sfx != "none":
                sfx_events.append((sc_start + 0.05, sfx))
            shifted = [
                {"word": w["word"], "start": sc_start + float(w["start"]), "end": sc_start + float(w["end"])}
                for w in res["words"]
            ]
            chunks = _build_subtitle_chunks(shifted, max_words=4)
            gap = inter_gaps[idx] if idx < len(inter_gaps) else 0.0
            timeline.append({**sc, "start": sc_start, "end": sc_end + gap, "chunks": chunks})
            cursor = sc_end + gap

        final_audio = tmp_dir / "final_audio.wav"
        mix_reel_audio(voice_merged, total_dur, sfx_events, mood="upbeat", out_wav=final_audio)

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

        for fi in range(n_frames):
            t = fi / float(VIDEO_FPS)
            active_idx = len(timeline) - 1
            for idx, item in enumerate(timeline):
                if t < item["end"]:
                    active_idx = idx
                    break
            sc = timeline[active_idx]
            sc_elapsed = max(0.0, t - sc["start"])

            cur_bg = scene_imgs[active_idx].copy()
            # Subtle micro-shake on high-energy scenes (sparks/impact) instead of boring constant zoom
            if sc.get("vfx") == "sparks" and sc_elapsed < 0.8:
                dx = int(round(math.sin(t * 48.0) * 6))
                dy = int(round(math.cos(t * 41.0) * 5))
                shifted = Image.new("RGB", (VIDEO_W, VIDEO_H), (12, 14, 18))
                shifted.paste(cur_bg, (dx, dy))
                cur_bg = shifted

            if active_idx > 0 and sc_elapsed < 0.24:
                cur_bg = _slide_compose(scene_imgs[active_idx - 1], cur_bg, sc_elapsed / 0.24, str(sc.get("transition", "slide_left")))

            _draw_vfx_layer(cur_bg, str(sc.get("vfx", "motes")), t, sc_elapsed)
            _draw_story_hud(cur_bg, sc, active_idx, len(timeline), t, total_dur, sc_elapsed, logo)
            _draw_karaoke_subtitles(cur_bg, sc["chunks"], t)
            proc.stdin.write(cur_bg.tobytes())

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
    out_mp4 = ROOT_DIR / "out_prueba" / "prueba_cobalto_tiempo_real.mp4"
    res = render_immersive_prueba(out_mp4)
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
                "title": "🎬 Video de prueba inmersivo listo en Drive (`prueba`)",
                "url": folder_url,
                "color": 0xFF6100,
                "description": (
                    f"**Tema:** {PRUEBA_SCRIPT['title']}\n"
                    f"**Duración:** {res['duration_sec']}s | **Voz:** {', '.join(res['tts_providers'])}\n\n"
                    f"[▶️ Ver video en Drive]({file_url}) · [📂 Abrir carpeta `prueba`]({folder_url})"
                ),
            },
            bot_token=tok,
        )


if __name__ == "__main__":
    main()
