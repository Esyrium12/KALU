"""Render a rich, immersive, real-time 24fps animated storytelling video and upload to Drive 'prueba'."""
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
from reel_models import _build_subtitle_chunks, _concat_voice_segments, _font
from reel_renderer import FONT_BLACK, FONT_BOLD, VIDEO_H, VIDEO_W, _draw_karaoke_subtitles
from scene_generator import LOGO_REF
from sfx_music import mix_reel_audio
from tts_engine import synthesize_speech

VIDEO_FPS = 24

PRUEBA_SCRIPT: dict[str, Any] = {
    "title": "ACERO VS MECHA COMÚN EN CÁMARA LENTA",
    "hook_badge": "DATO CURIOSO · EN TIEMPO REAL",
    "mood": "upbeat",
    "scenes": [
        {
            "narration": "¿Alguna vez viste qué pasa por dentro cuando una mecha común intenta perforar acero grueso?",
            "headline": "ACERO VS MECHA",
            "sub_badge": "MICROSCOPÍA EN VIVO",
            "sfx": "whoosh",
            "transition": "flash",
            "vfx": "motes",
        },
        {
            "narration": "En los primeros dos segundos, la fricción dispara la temperatura a más de seiscientos grados.",
            "headline": "600°C EN 2 SEGUNDOS",
            "sub_badge": "FRICCIÓN EXTREMA",
            "sfx": "grinder",
            "transition": "slide_left",
            "vfx": "sparks",
        },
        {
            "narration": "El filo común pierde su temple, se achata y empieza a patinar sin sacar viruta.",
            "headline": "PIERDE EL FILO",
            "sub_badge": "SE QUEMA LA PUNTA",
            "sfx": "clank",
            "transition": "slide_up",
            "vfx": "impact_glow",
        },
        {
            "narration": "Ahora mirá la diferencia cuando entra una mecha con aleación de cobalto al cinco por ciento.",
            "headline": "ENTRA EL COBALTO 5%",
            "sub_badge": "ALEACIÓN INDUSTRIAL",
            "sfx": "pop",
            "transition": "flash",
            "vfx": "motes",
        },
        {
            "narration": "El cobalto disipa el calor al instante y corta espirales continuas de acero como si fuera manteca.",
            "headline": "CORTA COMO MANTECA",
            "sub_badge": "VIRUTA CONTINUA",
            "sfx": "ding",
            "transition": "slide_left",
            "vfx": "sparks",
        },
        {
            "narration": "Usá siempre pocas revoluciones y aceite de corte, y tus mechas van a durar diez veces más.",
            "headline": "SECRETO DE TALLER",
            "sub_badge": "BAJAS RPM + ACEITE",
            "sfx": "rimshot",
            "transition": "slide_up",
            "vfx": "impact_glow",
        },
    ],
}


def _draw_steel_plate(draw: ImageDraw.ImageDraw, y_top: int, hole_depth: float = 0.0, bit_r: int = 44, scorch: bool = False) -> None:
    # Brushed steel cross-section block
    draw.rectangle([0, y_top, VIDEO_W, VIDEO_H], fill=(42, 48, 58))
    draw.rectangle([0, y_top, VIDEO_W, y_top + 12], fill=(140, 152, 168))
    for i in range(0, 14):
        yy = y_top + 24 + i * 32
        if yy < VIDEO_H:
            shade = 52 if i % 2 == 0 else 36
            draw.line([(0, yy), (VIDEO_W, yy)], fill=(shade, shade + 6, shade + 14), width=2)
    if scorch:
        draw.ellipse([VIDEO_W // 2 - 90, y_top - 12, VIDEO_W // 2 + 90, y_top + 48], fill=(35, 38, 65))
        draw.ellipse([VIDEO_W // 2 - 55, y_top - 6, VIDEO_W // 2 + 55, y_top + 28], fill=(95, 55, 45))
    if hole_depth > 0.01:
        depth_px = int(hole_depth * 260)
        cx = VIDEO_W // 2
        draw.polygon(
            [
                (cx - bit_r, y_top),
                (cx + bit_r, y_top),
                (cx + bit_r - 8, y_top + depth_px),
                (cx, y_top + depth_px + 26),
                (cx - bit_r + 8, y_top + depth_px),
            ],
            fill=(16, 18, 24),
            outline=(110, 122, 138),
        )


def _draw_drill_bit(
    draw: ImageDraw.ImageDraw,
    tip_y: int,
    t: float,
    cobalt: bool = False,
    red_hot: float = 0.0,
    dulled: bool = False,
    wobble_x: int = 0,
) -> None:
    cx = VIDEO_W // 2 + wobble_x
    r = 44
    top_y = tip_y - 680
    body_col = (214, 164, 62) if cobalt else (175, 184, 196)
    flute_col = (145, 102, 28) if cobalt else (98, 108, 122)
    hi_col = (255, 232, 150) if cobalt else (235, 242, 250)

    draw.rectangle([cx - r, top_y, cx + r, tip_y - 36], fill=body_col, outline=(30, 34, 42), width=3)
    # Animated spiral flutes moving downward as it spins
    phase = (t * 260.0) % 90.0
    for fy in range(int(top_y - 90 + phase), int(tip_y - 30), 90):
        y0 = max(top_y, fy)
        y1 = min(tip_y - 36, fy + 44)
        if y1 > y0:
            draw.polygon([(cx - r + 4, y0), (cx + r - 4, y0 + 28), (cx + r - 4, y1 + 28), (cx - r + 4, y1)], fill=flute_col)
    draw.line([(cx - r + 10, top_y), (cx - r + 10, tip_y - 36)], fill=hi_col, width=5)

    # Tip geometry (sharp vs dulled/red-hot)
    if dulled:
        tip_pts = [(cx - r, tip_y - 36), (cx + r, tip_y - 36), (cx + 22, tip_y - 6), (cx - 22, tip_y - 6)]
    else:
        tip_pts = [(cx - r, tip_y - 36), (cx + r, tip_y - 36), (cx, tip_y)]
    tip_col = body_col
    if red_hot > 0.05:
        tip_col = (
            min(255, int(body_col[0] + (255 - body_col[0]) * red_hot)),
            max(40, int(body_col[1] * (1.0 - red_hot * 0.65))),
            max(20, int(body_col[2] * (1.0 - red_hot * 0.85))),
        )
    draw.polygon(tip_pts, fill=tip_col, outline=(30, 34, 42))


def _render_scene_frame(scene_idx: int, t: float, sc_elapsed: float, sc_dur: float) -> Image.Image:
    p = max(0.0, min(1.0, sc_elapsed / max(0.2, sc_dur)))
    bg = Image.new("RGB", (VIDEO_W, VIDEO_H), (16, 20, 28))
    draw = ImageDraw.Draw(bg)

    # Subtle workshop grid lines
    for gx in range(0, VIDEO_W, 90):
        draw.line([(gx, 0), (gx, VIDEO_H)], fill=(24, 29, 40), width=1)
    for gy in range(0, VIDEO_H, 90):
        draw.line([(0, gy), (VIDEO_W, gy)], fill=(24, 29, 40), width=1)

    plate_y = 1140

    if scene_idx == 0:
        # Drill bit descending onto steel plate
        tip_y = int(760 + min(1.0, p * 1.25) * (plate_y - 760))
        _draw_steel_plate(draw, plate_y, hole_depth=0.0)
        _draw_drill_bit(draw, tip_y, t, cobalt=False)
        if p > 0.72:
            draw.ellipse([VIDEO_W // 2 - 42, plate_y - 24, VIDEO_W // 2 + 42, plate_y + 24], fill=(255, 140, 40))

    elif scene_idx == 1:
        # Temperature spikes to 600C, tip glows cherry red, smoke rises
        _draw_steel_plate(draw, plate_y, hole_depth=0.06, scorch=True)
        _draw_drill_bit(draw, plate_y + 12, t * 1.6, cobalt=False, red_hot=min(1.0, 0.35 + p * 0.65))
        # Animated thermometer bar on the right
        tx0, ty0, tx1, ty1 = 890, 420, 945, 980
        draw.rounded_rectangle([tx0, ty0, tx1, ty1], radius=24, fill=(28, 34, 46), outline=(120, 130, 148), width=4)
        fill_h = int((ty1 - ty0 - 24) * min(1.0, 0.2 + p * 0.8))
        draw.rounded_rectangle([tx0 + 10, ty1 - 12 - fill_h, tx1 - 10, ty1 - 12], radius=16, fill=(239, 68, 68))
        temp_val = int(120 + p * 510)
        draw.text((845, 365), f"{temp_val}°C", font=_font(FONT_BLACK, 42), fill=(255, 110, 60))
        # Rising smoke circles
        for i in range(7):
            sy = int(plate_y - 40 - ((sc_elapsed * 180 + i * 65) % 360))
            sx = VIDEO_W // 2 + int(math.sin(t * 4 + i) * 55)
            sr = 22 + i * 5
            draw.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill=(95, 102, 118))

    elif scene_idx == 2:
        # Dulled bit slipping left & right on scorched plate
        wobble = int(math.sin(t * 22.0) * 34)
        _draw_steel_plate(draw, plate_y, hole_depth=0.05, scorch=True)
        _draw_drill_bit(draw, plate_y + 6, t * 0.8, cobalt=False, red_hot=0.25, dulled=True, wobble_x=wobble)
        # Red warning ring
        r = 120 + int(math.sin(t * 10) * 14)
        draw.ellipse([VIDEO_W // 2 - r, plate_y - r // 2, VIDEO_W // 2 + r, plate_y + r // 2], outline=(239, 68, 68), width=6)

    elif scene_idx == 3:
        # Golden Cobalt 5% bit enters cleanly
        tip_y = int(780 + min(1.0, p * 1.15) * (plate_y + 20 - 780))
        _draw_steel_plate(draw, plate_y, hole_depth=max(0.0, (p - 0.7) * 0.4))
        _draw_drill_bit(draw, tip_y, t * 1.2, cobalt=True)
        # Cyan/gold tech badge ring
        draw.rounded_rectangle([80, 440, 430, 520], radius=20, fill=(20, 32, 48), outline=(56, 189, 248), width=4)
        draw.text((108, 460), "M35 · 5% COBALTO", font=_font(FONT_BLACK, 28), fill=(56, 189, 248))

    elif scene_idx == 4:
        # Cobalt slicing cleanly with curling spiral shavings
        depth = min(0.92, 0.15 + p * 0.82)
        _draw_steel_plate(draw, plate_y, hole_depth=depth)
        _draw_drill_bit(draw, plate_y + int(depth * 240), t * 1.3, cobalt=True)
        # Two animated curling spiral metal shavings
        for side in (-1, 1):
            pts = []
            for k in range(16):
                ang = k * 0.55 + t * 8.0 * side
                px = VIDEO_W // 2 + side * (55 + k * 14) + int(math.cos(ang) * 18)
                py = plate_y - k * 24 + int(math.sin(ang) * 14)
                pts.append((px, py))
            draw.line(pts, fill=(195, 225, 255), width=9)

    else:
        # Clean finished hole + golden oil drop + intact cobalt bit aside
        _draw_steel_plate(draw, plate_y, hole_depth=1.0)
        _draw_drill_bit(draw, plate_y - 70, t * 0.2, cobalt=True, wobble_x=230)
        # Golden cutting oil drop
        ox, oy = VIDEO_W // 2 - 220, plate_y - 36
        draw.polygon([(ox, oy - 48), (ox + 34, oy + 12), (ox - 34, oy + 12)], fill=(245, 197, 24))
        draw.ellipse([ox - 34, oy - 14, ox + 34, oy + 34], fill=(245, 197, 24))
        draw.rounded_rectangle([120, 460, VIDEO_W - 120, 560], radius=24, fill=(22, 163, 74))
        draw.text((205, 490), "VIDA ÚTIL x10 MAYOR", font=_font(FONT_BLACK, 40), fill=(255, 255, 255))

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
            dx = int(math.cos(ang) * 18)
            dy = int(math.sin(ang) * 18)
            alpha = max(30, int(230 * (1.0 - dist / 520.0)))
            od.line([(cx, cy), (cx + dx, cy + dy)], fill=(255, 190, 70, alpha), width=4)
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
        flash_alpha = math.sin(p * math.pi) * 0.55
        white = Image.new("RGB", (VIDEO_W, VIDEO_H), (255, 240, 220))
        return Image.blend(base, white, flash_alpha)
    if mode == "slide_up":
        dy = int(round((1.0 - ease) * VIDEO_H))
        out = prev_img.copy()
        out.paste(cur_img, (0, dy))
        return out
    dx = int(round((1.0 - ease) * VIDEO_W))
    out = prev_img.copy()
    out.paste(cur_img, (dx, 0))
    return out


def _draw_story_hud(
    frame: Image.Image,
    scene: dict[str, Any],
    t: float,
    total_dur: float,
    sc_elapsed: float,
    logo: Image.Image | None,
) -> None:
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
    bar_y = 28
    bar_w = VIDEO_W - 88
    draw.rounded_rectangle([44, bar_y, 44 + bar_w, bar_y + 10], radius=5, fill=(75, 82, 98))
    fill_w = max(12, int(bar_w * min(1.0, t / max(0.1, total_dur))))
    draw.rounded_rectangle([44, bar_y, 44 + fill_w, bar_y + 10], radius=5, fill=(255, 97, 0))

    pop = min(1.0, sc_elapsed / 0.22)
    x_off = int(round((1.0 - pop) * -40))
    badge_txt = str(scene.get("sub_badge") or "").upper()
    f_badge = _font(FONT_BOLD, 24)
    bb = draw.textbbox((0, 0), badge_txt, font=f_badge)
    bw = (bb[2] - bb[0]) + 40
    draw.rounded_rectangle([44 + x_off, 64, 44 + x_off + bw, 112], radius=16, fill=(255, 97, 0))
    draw.text((64 + x_off, 73), badge_txt, font=f_badge, fill=(255, 255, 255))

    head_txt = str(scene.get("headline") or "").upper()
    f_head = _font(FONT_BLACK, 52)
    draw.text((46 + x_off, 128), head_txt, font=f_head, fill=(0, 0, 0))
    draw.text((44 + x_off, 125), head_txt, font=f_head, fill=(255, 255, 255))

    if logo is not None:
        sm = logo.copy()
        sm.thumbnail((84, 84), Image.Resampling.LANCZOS)
        draw.ellipse([VIDEO_W - 140, 60, VIDEO_W - 44, 156], fill=(255, 255, 255), outline=(255, 97, 0), width=4)
        frame.paste(sm, (VIDEO_W - 92 - sm.width // 2, 108 - sm.height // 2), sm)


def render_immersive_prueba(output_mp4: Path) -> dict[str, Any]:
    scenes = PRUEBA_SCRIPT["scenes"]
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
            timeline.append({**sc, "start": sc_start, "end": sc_end + gap, "dur": (sc_end + gap) - sc_start, "chunks": chunks})
            cursor = sc_end + gap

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
            active_idx = len(timeline) - 1
            for idx, item in enumerate(timeline):
                if t < item["end"]:
                    active_idx = idx
                    break
            sc = timeline[active_idx]
            sc_elapsed = max(0.0, t - sc["start"])

            cur_bg = _render_scene_frame(active_idx, t, sc_elapsed, sc["dur"])
            if active_idx > 0 and sc_elapsed < 0.22 and prev_frame is not None:
                cur_bg = _slide_compose(prev_frame, cur_bg, sc_elapsed / 0.22, str(sc.get("transition", "slide_left")))
            prev_frame = cur_bg.copy()

            _draw_vfx_layer(cur_bg, str(sc.get("vfx", "motes")), t, sc_elapsed)
            _draw_story_hud(cur_bg, sc, t, total_dur, sc_elapsed, logo)
            active_chunk = next((c for c in sc["chunks"] if c["start"] <= t <= c["end"]), None)
            if active_chunk is not None:
                _draw_karaoke_subtitles(cur_bg, active_chunk, t, _font(FONT_BLACK, 52))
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


def publish_existing_drive_video(drive_file_id: str) -> None:
    """Download an already-rendered MP4 from Drive and publish it to Instagram Reels and YouTube Shorts."""
    from instagram_publisher import TempPublicMediaStage, publish_reel_to_instagram, resolve_instagram_account
    from youtube_publisher import get_youtube_access_token, upload_short_to_youtube

    mp4_path = ROOT_DIR / "out_prueba" / "prueba_cobalto_tiempo_real.mp4"
    mp4_path.parent.mkdir(parents=True, exist_ok=True)
    backend = get_backend("api")
    backend.download_file(drive_file_id, mp4_path)

    # 1. Publish to Instagram Reels
    ig_token = os.environ.get("IG_ACCESS_TOKEN", "").strip()
    if ig_token:
        acct = resolve_instagram_account(ig_token)
        caption = (
            "🔩 ¿Por qué una mecha común patina en acero y la de cobalto 5% lo corta como manteca?\n\n"
            "💡 Tip de taller: usá bajas RPM y aceite de corte para que tus mechas duren 10 veces más.\n"
            "📲 Consultanos por WhatsApp al 3751-345909 (Eldorado, Misiones) o en https://ferreteriakalu.com.ar\n\n"
            "#FerreteriaKALU #Herramientas #Taller #Bricolaje #ConsejosDeFerreteria"
        )
        with TempPublicMediaStage(mp4_path, label="prueba_cobalto") as public_url:
            ig_res = publish_reel_to_instagram(
                acct["api_base"],
                acct["ig_user_id"],
                ig_token,
                public_url,
                caption=caption,
            )
        print(f"IG_REEL_PUBLISHED: {ig_res}")

    # 2. Publish to YouTube Shorts
    cid = os.environ.get("YOUTUBE_CLIENT_ID", "").strip()
    csec = os.environ.get("YOUTUBE_CLIENT_SECRET", "").strip()
    rtok = os.environ.get("YOUTUBE_REFRESH_TOKEN", "").strip()
    if cid and csec and rtok:
        yt_tok = get_youtube_access_token(cid, csec, rtok)
        yt_desc = (
            "¿Alguna vez viste qué pasa en cámara lenta cuando una mecha común intenta perforar acero grueso "
            "vs una mecha con aleación de cobalto al 5%?\n\n"
            "Usá siempre pocas revoluciones y aceite de corte para multiplicar la vida útil de tus mechas.\n\n"
            "👍 Dale like, suscribite al canal y compartilo para más consejos de ferretería."
        )
        vid = upload_short_to_youtube(
            mp4_path,
            title="Acero vs mecha común vs mecha de cobalto 5% #Shorts",
            description=yt_desc,
            tags=["Shorts", "FerreteriaKALU", "Herramientas", "Cobalto", "Taller"],
            access_token=yt_tok,
        )
        print(f"YT_SHORT_PUBLISHED: https://youtube.com/shorts/{vid}")


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--publish-drive-id", default="", help="Publish an existing Drive MP4 ID to IG + YT")
    args = parser.parse_args()
    if args.publish_drive_id.strip():
        publish_existing_drive_video(args.publish_drive_id.strip())
        return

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
