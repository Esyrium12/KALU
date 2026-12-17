"""Topic-specific 2.5D shaded 24fps real-time scene animations for Ferretería KALU."""
from __future__ import annotations

import math
from typing import Callable

from PIL import Image, ImageDraw

from reel_models import _font
from reel_renderer import FONT_BLACK, VIDEO_H, VIDEO_W


def _ease_out(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3


def _draw_gauge(
    draw: ImageDraw.ImageDraw,
    x0: int,
    y0: int,
    label: str,
    pct: float,
    col: tuple[int, int, int],
    status: str,
) -> None:
    w, h = 440, 58
    draw.text((x0, y0 - 44), label, font=_font(FONT_BLACK, 28), fill=(225, 232, 244))
    draw.rounded_rectangle([x0, y0, x0 + w, y0 + h], radius=16, fill=(20, 24, 34), outline=col, width=4)
    fw = max(22, int((w - 16) * max(0.0, min(1.0, pct))))
    draw.rounded_rectangle([x0 + 8, y0 + 8, x0 + 8 + fw, y0 + h - 8], radius=10, fill=col)
    draw.text((x0, y0 + h + 14), status, font=_font(FONT_BLACK, 30), fill=col)


def _vfx(frame: Image.Image, kind: str, t: float, sc_elapsed: float) -> None:
    from render_prueba_video import _draw_vfx_layer

    _draw_vfx_layer(frame, kind, t, sc_elapsed)


def _draw_tank_screw_sprite(frame: Image.Image, cx: int, y_tip: int, angle_t: float, scale: float = 1.0) -> None:
    """Draw a 2.5D chrome pan-head self-drilling (punta mecha) screw pointing down."""
    draw = ImageDraw.Draw(frame)
    head_w = int(68 * scale)
    head_h = int(26 * scale)
    shank_w = int(22 * scale)
    shank_h = int(175 * scale)
    y_head = y_tip - shank_h - int(45 * scale)

    # Wide domed tank head with specular highlight
    draw.ellipse([cx - head_w, y_head - head_h, cx + head_w, y_head + head_h], fill=(165, 174, 188), outline=(75, 82, 95), width=4)
    draw.ellipse([cx - int(head_w * 0.72), y_head - int(head_h * 0.72), cx + int(head_w * 0.3), y_head], fill=(228, 234, 244))
    draw.line([(cx - 20, y_head - 4), (cx + 20, y_head - 4)], fill=(65, 72, 84), width=6)

    # Threaded shank
    y_sh = y_head + head_h - 4
    draw.rectangle([cx - shank_w, y_sh, cx + shank_w, y_sh + shank_h], fill=(148, 156, 170), outline=(70, 76, 88), width=3)
    draw.rectangle([cx - shank_w + 5, y_sh, cx - 2, y_sh + shank_h], fill=(208, 215, 226))
    phase = int((angle_t * 140) % 24)
    for ty in range(y_sh + phase, y_sh + shank_h - 10, 24):
        draw.line([(cx - shank_w - 6, ty + 6), (cx + shank_w + 6, ty)], fill=(80, 88, 102), width=6)
        draw.line([(cx - shank_w - 4, ty + 3), (cx + shank_w + 4, ty - 3)], fill=(222, 228, 238), width=2)

    # Self-drilling flute tip
    tip_top = y_sh + shank_h
    draw.polygon([(cx - shank_w + 2, tip_top), (cx + shank_w - 2, tip_top), (cx, y_tip)], fill=(125, 134, 148), outline=(65, 72, 85))
    draw.line([(cx - 8, tip_top + 10), (cx + 6, tip_top + 28)], fill=(220, 228, 238), width=4)


def render_tank_screw_sheet_metal(frame: Image.Image, scene_idx: int, t: float, p: float) -> None:
    """2.5D galvanized steel sheets vibrating vs locked tight by tank-head self-drilling screw."""
    draw = ImageDraw.Draw(frame)
    e = _ease_out(p)
    cx = VIDEO_W // 2

    # Lower structural C-channel steel profile
    draw.rounded_rectangle([110, 1130, VIDEO_W - 110, 1270], radius=14, fill=(78, 86, 102), outline=(135, 145, 162), width=5)
    draw.rectangle([120, 1134, VIDEO_W - 120, 1154], fill=(155, 165, 182))

    # Upper corrugated / flat metal sheet (vibrates loosely in scenes 0-1, clamps down in 2-5)
    vib = int(10 * math.sin(t * 28)) if scene_idx <= 1 else 0
    gap = 26 if scene_idx <= 1 else int(26 * (1.0 - min(1.0, e * 1.4))) if scene_idx == 2 else 0
    sheet_y = 1045 - gap + vib
    draw.rounded_rectangle([90, sheet_y, VIDEO_W - 90, sheet_y + 74], radius=10, fill=(135, 144, 160), outline=(210, 218, 230), width=4)
    draw.rectangle([100, sheet_y + 8, VIDEO_W - 100, sheet_y + 24], fill=(195, 204, 218))

    if scene_idx <= 1:
        # Loose oversized hole & ordinary screw wobbling
        draw.ellipse([cx - 32, sheet_y - 6, cx + 32, sheet_y + 16], fill=(28, 32, 42))
        wobble = int(14 * math.sin(t * 18))
        draw.line([(cx + wobble, sheet_y - 160), (cx - wobble, sheet_y + 40)], fill=(180, 188, 200), width=18)
        draw.text((cx - 190, 810), "CHAPA FLOJA · HOLGURA", font=_font(FONT_BLACK, 34), fill=(239, 68, 68))
        _vfx(frame, "impact_glow", t, p * 3.0)
    elif scene_idx in (2, 3):
        # Tank screw drilling straight through sheet into profile with sparks
        y_tip = int(990 + e * 245) if scene_idx == 2 else int(1235 + e * 35)
        _draw_tank_screw_sprite(frame, cx, y_tip, t, scale=1.15)
        _vfx(frame, "sparks", t, p * 4.0)
        _draw_gauge(draw, 320, 520, "PERFORACIÓN DIRECTA", 0.35 + e * 0.55, (255, 140, 30), "SIN MECHA PREVIA")
    else:
        # Clamped tight + wide tank head flush on sheet
        _draw_tank_screw_sprite(frame, cx, 1270, t * 0.1, scale=1.15)
        _draw_gauge(draw, 320, 520, "FIJACIÓN METÁLICA", 1.0, (22, 163, 74), "100% FIRME · CERO VIBRACIÓN")


def render_receptacle_wiring(frame: Image.Image, scene_idx: int, t: float, p: float) -> None:
    """2.5D porcelain/bakelite straight lamp receptacle, stripped phase/neutral wires, terminals & lit LED bulb."""
    draw = ImageDraw.Draw(frame)
    e = _ease_out(p)
    cx = VIDEO_W // 2

    # Ceiling / electrical octagonal box at top
    draw.rounded_rectangle([cx - 210, 620, cx + 210, 740], radius=22, fill=(38, 44, 58), outline=(92, 102, 122), width=5)

    # Breaker indicator pill
    breaker_on = scene_idx in (0, 4, 5)
    b_col = (239, 68, 68) if scene_idx == 0 else ((22, 163, 74) if breaker_on else (56, 189, 248))
    draw.rounded_rectangle([110, 520, 430, 590], radius=16, fill=(24, 28, 38), outline=b_col, width=4)
    draw.text((135, 536), "TÉRMICA: ON ⚡" if breaker_on else "TÉRMICA: OFF 🔒", font=_font(FONT_BLACK, 30), fill=b_col)

    # Phase (brown) and Neutral (light blue) wires coming down from box
    strip_len = 50 if scene_idx >= 1 else 15
    for wx, wcol, lbl in ((cx - 85, (150, 82, 42), "FASE"), (cx + 85, (56, 165, 235), "NEUTRO")):
        wire_end = 890 if scene_idx >= 2 else int(760 + e * 100)
        draw.line([(wx, 740), (wx, wire_end - strip_len)], fill=wcol, width=22)
        # Exposed shiny copper strands
        draw.line([(wx, wire_end - strip_len), (wx, wire_end)], fill=(235, 160, 75), width=12)
        draw.text((wx - 48, 755), lbl, font=_font(FONT_BLACK, 24), fill=wcol)

    # Straight receptacle body (2.5D white/cream cylinder + mounting flange)
    rec_y = 890 if scene_idx >= 3 else 940 - int(e * 40)
    draw.ellipse([cx - 190, rec_y - 36, cx + 190, rec_y + 42], fill=(235, 234, 228), outline=(145, 148, 158), width=5)
    draw.rounded_rectangle([cx - 105, rec_y + 10, cx + 105, rec_y + 175], radius=24, fill=(245, 244, 238), outline=(150, 154, 164), width=5)

    # Brass screw terminals inside/on sides
    for bx in (cx - 85, cx + 85):
        draw.ellipse([bx - 22, rec_y - 12, bx + 22, rec_y + 32], fill=(215, 168, 62), outline=(120, 86, 22), width=4)
        rot = int(12 * math.sin(t * 14)) if scene_idx == 2 else 0
        draw.line([(bx - 12, rec_y + 10 + rot), (bx + 12, rec_y + 10 - rot)], fill=(80, 56, 15), width=5)

    if scene_idx == 0:
        _vfx(frame, "sparks", t, p * 4.0)
        draw.text((cx - 210, 1180), "CABLE FLOJO = CHISPA", font=_font(FONT_BLACK, 34), fill=(239, 68, 68))
    elif scene_idx == 1:
        draw.text((cx - 220, 1180), "1. CORTÁ LA LUZ Y PELÁ 12mm", font=_font(FONT_BLACK, 32), fill=(56, 189, 248))
    elif scene_idx == 2:
        draw.text((cx - 220, 1180), "2. AJUSTÁ BORNES DE LATÓN", font=_font(FONT_BLACK, 32), fill=(255, 165, 35))
    elif scene_idx == 3:
        # Mounting screws securing flange
        for sx in (cx - 150, cx + 150):
            sy = rec_y - 60 + int(e * 55)
            draw.rectangle([sx - 8, sy, sx + 8, sy + 50], fill=(185, 192, 205))
            draw.ellipse([sx - 18, sy - 10, sx + 18, sy + 8], fill=(215, 222, 232))
        draw.text((cx - 190, 1180), "3. FIJÁ LA BASE FIRME", font=_font(FONT_BLACK, 32), fill=(22, 163, 74))
    else:
        # LED bulb screwed in & glowing warm white
        by = rec_y + 170
        draw.rectangle([cx - 52, by, cx + 52, by + 48], fill=(175, 182, 194), outline=(105, 112, 125), width=3)
        glow_layer = Image.new("RGBA", (VIDEO_W, VIDEO_H), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow_layer)
        pulse = 1.0 + 0.08 * math.sin(t * 8)
        for rad, alpha in ((int(270 * pulse), 26), (int(190 * pulse), 48), (int(120 * pulse), 90)):
            gd.ellipse([cx - rad, by + 130 - rad, cx + rad, by + 130 + rad], fill=(255, 235, 150, alpha))
        frame.alpha_composite(glow_layer)
        draw = ImageDraw.Draw(frame)
        draw.ellipse([cx - 95, by + 35, cx + 95, by + 235], fill=(255, 250, 220), outline=(245, 210, 110), width=5)
        _draw_gauge(draw, 320, 1340, "CONEXIÓN SEGURA", 1.0, (22, 163, 74), "100% CONTACTO FIRME")


def render_wood_type17_screw(frame: Image.Image, scene_idx: int, t: float, p: float) -> None:
    """2.5D solid timber beam: ordinary screw splitting wood vs BUL Type-17 fluted needle-point ejecting wood shavings."""
    draw = ImageDraw.Draw(frame)
    e = _ease_out(p)
    cx = VIDEO_W // 2

    # 2.5D Hardwood beam with grain & top chamfer
    draw.rounded_rectangle([110, 1020, VIDEO_W - 110, 1340], radius=20, fill=(148, 92, 48), outline=(92, 52, 24), width=6)
    draw.rectangle([120, 1024, VIDEO_W - 120, 1054], fill=(178, 118, 68))
    for yy in range(1080, 1320, 44):
        draw.line([(135, yy), (VIDEO_W - 135, yy + 6)], fill=(116, 68, 32), width=4)

    if scene_idx <= 1:
        # Ordinary screw forcing fibers & splitting wood with red crack
        sy = 770 + int(min(1.0, e * 1.2) * 280)
        draw.rectangle([cx - 18, sy, cx + 18, sy + 210], fill=(140, 146, 158), outline=(70, 76, 86), width=3)
        draw.ellipse([cx - 38, sy - 14, cx + 38, sy + 14], fill=(165, 172, 184), outline=(70, 76, 86), width=3)
        if scene_idx == 1:
            # Jagged split crack
            draw.line([(cx, 1020), (cx - 16, 1110), (cx + 12, 1190), (cx - 8, 1275)], fill=(239, 68, 68), width=9)
            _draw_gauge(draw, 320, 520, "TORNILLO COMÚN SIN GUÍA", 0.3, (239, 68, 68), "RAJA LA MADERA")
    else:
        # Gold BUL Type 17 screw with sharp needle point & milled slot ejecting wood chips
        sy = 740 + int((e if scene_idx in (2, 3) else 1.0) * 305)
        draw.rectangle([cx - 20, sy, cx + 20, sy + 230], fill=(215, 175, 72), outline=(135, 98, 28), width=3)
        draw.polygon([(cx - 20, sy + 230), (cx + 20, sy + 230), (cx, sy + 285)], fill=(228, 188, 84), outline=(135, 98, 28))
        # Type-17 cutting flute notch
        draw.polygon([(cx + 2, sy + 225), (cx + 18, sy + 225), (cx + 4, sy + 275)], fill=(65, 45, 15))
        draw.ellipse([cx - 42, sy - 14, cx + 42, sy + 14], fill=(235, 195, 88), outline=(135, 98, 28), width=4)
        for ty in range(sy + 20, sy + 220, 26):
            draw.line([(cx - 25, ty + 6), (cx + 25, ty)], fill=(120, 86, 20), width=5)

        # Flying golden wood shavings!
        if scene_idx in (2, 3):
            for i in range(10):
                ang = (t * 6.0 + i * 0.65) % 3.14
                dx = int(math.cos(ang + i) * (40 + ((t * 140 + i * 25) % 150)))
                dy = int(1020 - abs(math.sin(ang)) * (30 + ((t * 120 + i * 20) % 120)))
                draw.arc([cx + dx - 16, dy - 10, cx + dx + 16, dy + 10], 0, 220, fill=(235, 188, 108), width=5)
            _draw_gauge(draw, 320, 520, "RANURA TIPO 17", 0.55 + e * 0.45, (255, 165, 35), "EXPULSA VIRUTA SIN MECHA")
        else:
            _draw_gauge(draw, 320, 520, "AGARRE EN VIGA MACIZA", 1.0, (22, 163, 74), "0% RAJADURAS · 100% FIRME")


def render_flap_disc_grinding(frame: Image.Image, scene_idx: int, t: float, p: float) -> None:
    """2.5D steel weld bead: flat sandpaper clogging vs Tigerlion curved Flap Disc grinding sparks to mirror finish."""
    draw = ImageDraw.Draw(frame)
    e = _ease_out(p)
    cx = VIDEO_W // 2

    # Steel workpiece bar
    bar_y = 1040
    draw.rounded_rectangle([90, bar_y, VIDEO_W - 90, bar_y + 180], radius=16, fill=(76, 84, 98), outline=(140, 150, 168), width=5)
    # Left side: rough weld / rust; Right side: polished mirror steel as disc progresses
    polish_w = int(e * 420) if scene_idx in (2, 3) else (440 if scene_idx >= 4 else 0)
    if scene_idx <= 3:
        for wx in range(cx - 210, cx + 210 - polish_w // 2, 26):
            draw.ellipse([wx, bar_y - 16, wx + 36, bar_y + 18], fill=(128, 74, 48), outline=(85, 48, 30), width=2)
    if polish_w > 0:
        draw.rectangle([cx - 210, bar_y + 2, cx - 210 + polish_w * 2, bar_y + 42], fill=(215, 224, 238))

    if scene_idx <= 1:
        # Clogged torn flat sandpaper sheet
        draw.rounded_rectangle([cx - 160, 770, cx + 160, 910], radius=14, fill=(145, 110, 78), outline=(239, 68, 68), width=5)
        draw.line([(cx - 80, 790), (cx + 40, 895)], fill=(45, 35, 28), width=10)
        _draw_gauge(draw, 320, 520, "LIJA COMÚN", 0.25, (239, 68, 68), "SE EMPASTA Y ROMPE")
    else:
        # 2.5D Spinning Curved Flap Disc at 15-degree angle
        disc_cx = cx - 120 + int((e if scene_idx in (2, 3) else 0.7) * 240)
        disc_cy = 910
        rx, ry = 185, 68
        draw.ellipse([disc_cx - rx, disc_cy - ry, disc_cx + rx, disc_cy + ry], fill=(64, 38, 28), outline=(255, 120, 40), width=5)
        # Overlapping abrasive flaps rotating in real time
        flaps = 14
        rot = t * 18.0
        for i in range(flaps):
            ang = rot + (2 * math.pi * i / flaps)
            fx = disc_cx + int(math.cos(ang) * (rx - 22))
            fy = disc_cy + int(math.sin(ang) * (ry - 10))
            fcol = (185, 92, 46) if i % 2 == 0 else (155, 74, 36)
            draw.polygon([(disc_cx, disc_cy), (fx - 18, fy - 8), (fx + 18, fy + 8)], fill=fcol)
        # Depressed center hub
        draw.ellipse([disc_cx - 46, disc_cy - 20, disc_cx + 46, disc_cy + 20], fill=(190, 198, 210), outline=(95, 102, 114), width=4)
        draw.ellipse([disc_cx - 18, disc_cy - 8, disc_cx + 18, disc_cy + 8], fill=(28, 32, 42))

        if scene_idx in (2, 3):
            _vfx(frame, "sparks", t, p * 4.0)
            _draw_gauge(draw, 320, 520, "LÁMINAS SUPERPUESTAS", 0.5 + e * 0.45, (255, 140, 30), "RENUEVA GRANO CONTINUO")
        else:
            _draw_gauge(draw, 320, 520, "DISCO FLAP CURVO", 1.0, (22, 163, 74), "2X DURACIÓN · ACERO ESPEJO")


def render_sensor_lamp_comparison(frame: Image.Image, scene_idx: int, t: float, p: float) -> None:
    """2.5D hallway night scene: wasteful always-on standard bulb vs radar/PIR motion sensor LED lamp."""
    draw = ImageDraw.Draw(frame)
    e = _ease_out(p)
    cx = VIDEO_W // 2

    # Hallway floor & wall
    draw.rectangle([90, 1160, VIDEO_W - 90, 1290], fill=(42, 48, 62), outline=(85, 94, 115), width=4)

    # Ceiling lamp fixture
    draw.rounded_rectangle([cx - 80, 620, cx + 80, 675], radius=14, fill=(225, 228, 235), outline=(120, 126, 138), width=4)
    draw.rectangle([cx - 38, 675, cx + 38, 720], fill=(175, 182, 196))

    if scene_idx <= 1:
        # Standard bulb wasting power 24/7
        draw.ellipse([cx - 75, 710, cx + 75, 865], fill=(255, 210, 120), outline=(239, 68, 68), width=5)
        draw.text((cx - 175, 920), "ENCENDIDA 24 HS = GASTO", font=_font(FONT_BLACK, 32), fill=(239, 68, 68))
        _draw_gauge(draw, 320, 500, "LÁMPARA COMÚN", 0.95, (239, 68, 68), "DESPERDICIO ELÉCTRICO")
    else:
        # Person silhouette walking across hallway
        px = int(200 + e * 680) if scene_idx in (2, 3) else (cx if scene_idx == 4 else 920)
        py = 1020
        draw.ellipse([px - 26, py - 95, px + 26, py - 43], fill=(165, 180, 205))
        draw.rounded_rectangle([px - 32, py - 40, px + 32, py + 75], radius=16, fill=(135, 150, 178))
        draw.line([(px - 14, py + 75), (px - 20, 1160)], fill=(135, 150, 178), width=16)
        draw.line([(px + 14, py + 75), (px + 20, 1160)], fill=(135, 150, 178), width=16)

        # Radar / PIR detection waves expanding from sensor tip
        for i in range(3):
            rr = int(95 + ((t * 210 + i * 95) % 280))
            draw.arc([cx - rr, 760 - rr // 2, cx + rr, 760 + rr], 20, 160, fill=(56, 189, 248), width=5)

        lamp_on = scene_idx in (3, 4)
        if lamp_on:
            glow_layer = Image.new("RGBA", (VIDEO_W, VIDEO_H), (0, 0, 0, 0))
            gd = ImageDraw.Draw(glow_layer)
            gd.polygon([(cx - 40, 820), (cx + 40, 820), (cx + 360, 1160), (cx - 360, 1160)], fill=(255, 248, 200, 58))
            frame.alpha_composite(glow_layer)
            draw = ImageDraw.Draw(frame)

        bulb_col = (255, 252, 225) if lamp_on else (120, 128, 142)
        draw.ellipse([cx - 75, 710, cx + 75, 865], fill=bulb_col, outline=(22, 163, 74) if lamp_on else (95, 102, 115), width=5)
        draw.ellipse([cx - 22, 835, cx + 22, 868], fill=(56, 189, 248))
        status_txt = "AUTO ON EN 0.1s" if lamp_on else "AUTO OFF · AHORRO 80%"
        _draw_gauge(draw, 320, 500, "SENSOR DE MOVIMIENTO", 1.0, (22, 163, 74), status_txt)


def render_trimmer_line_spool(frame: Image.Image, scene_idx: int, t: float, p: float) -> None:
    """2.5D string trimmer spool: frayed line -> clean housing -> yellow 3mm line winding -> eyelets -> cutting grass."""
    draw = ImageDraw.Draw(frame)
    e = _ease_out(p)
    cx, cy = VIDEO_W // 2, 920

    # Green grass blades along bottom
    for gx in range(90, VIDEO_W - 90, 28):
        cut_h = 1180 if (scene_idx >= 5 and abs(gx - cx) < int(e * 420)) else 1070
        sway = int(8 * math.sin(t * 5 + gx * 0.1))
        draw.polygon([(gx, 1250), (gx + 14, 1250), (gx + 7 + sway, cut_h)], fill=(34, 165, 72))

    # Spool housing (2.5D dark polymer drum + metallic eyelets)
    draw.ellipse([cx - 210, cy - 210, cx + 210, cy + 210], fill=(32, 36, 46), outline=(110, 118, 134), width=6)
    draw.ellipse([cx - 165, cy - 165, cx + 165, cy + 165], fill=(48, 54, 68), outline=(85, 92, 108), width=4)
    # Metallic eyelets on left and right
    for ex in (cx - 212, cx + 188):
        draw.rounded_rectangle([ex, cy - 18, ex + 24, cy + 18], radius=6, fill=(195, 204, 218), outline=(95, 102, 115), width=3)

    if scene_idx == 0:
        # Frayed broken stub line
        draw.line([(cx - 210, cy), (cx - 270, cy - 25), (cx - 295, cy + 12)], fill=(239, 68, 68), width=8)
        draw.text((cx - 190, 620), "TANZA CORTADA / ENREDADA", font=_font(FONT_BLACK, 32), fill=(239, 68, 68))
    elif scene_idx == 1:
        # Open spool cleaning dust/debris
        draw.ellipse([cx - 95, cy - 95, cx + 95, cy + 95], fill=(24, 28, 36), outline=(255, 140, 30), width=4)
        _vfx(frame, "motes", t, p * 3.0)
        draw.text((cx - 190, 620), "1. ABRÍ Y LIMPIÁ EL CARRETE", font=_font(FONT_BLACK, 32), fill=(56, 189, 248))
    elif scene_idx == 2:
        # Winding bright yellow 3mm round line following orange guide arrow
        turns = max(1, int(e * 6))
        for r in range(85, 85 + turns * 14, 14):
            draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(250, 204, 21), width=9)
        # Orange guide arrow
        draw.arc([cx - 135, cy - 135, cx + 135, cy + 135], 210, 330, fill=(255, 97, 0), width=8)
        draw.text((cx - 210, 620), "2. ENROLLÁ SIGUIENDO LA FLECHA", font=_font(FONT_BLACK, 32), fill=(250, 204, 21))
    elif scene_idx == 3:
        # Wound spool + both ends threading out through eyelets
        for r in range(85, 155, 14):
            draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(250, 204, 21), width=9)
        ext = int(80 + e * 140)
        draw.line([(cx - 212, cy), (cx - 212 - ext, cy)], fill=(250, 204, 21), width=10)
        draw.line([(cx + 212, cy), (cx + 212 + ext, cy)], fill=(250, 204, 21), width=10)
        draw.text((cx - 205, 620), "3. PASÁ POR LOS OJALES", font=_font(FONT_BLACK, 32), fill=(22, 163, 74))
    else:
        # Closed cap spinning at high RPM with yellow cutting blur & flying grass clippings
        draw.ellipse([cx - 125, cy - 125, cx + 125, cy + 125], fill=(255, 97, 0), outline=(22, 26, 36), width=6)
        spin_r = 390
        for a_off in (0, 180):
            start_a = int((t * 720 + a_off) % 360)
            draw.arc([cx - spin_r, cy - spin_r, cx + spin_r, cy + spin_r], start_a, start_a + 110, fill=(250, 204, 21), width=12)
        _draw_gauge(draw, 320, 500, "TANZA REDONDA 3MM", 1.0, (22, 163, 74), "CORTE PAREJO · ALTA DURACIÓN")


SCENE_RENDERERS: dict[str, Callable[[Image.Image, int, float, float], None]] = {
    "tank_screw_sheet_metal": render_tank_screw_sheet_metal,
    "receptacle_wiring": render_receptacle_wiring,
    "wood_type17_screw": render_wood_type17_screw,
    "flap_disc_grinding": render_flap_disc_grinding,
    "sensor_lamp_comparison": render_sensor_lamp_comparison,
    "trimmer_line_spool": render_trimmer_line_spool,
}
