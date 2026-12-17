"""Topic-specific 3D perspective & Blinn-Phong shaded 24fps scene animations for Ferretería KALU."""
from __future__ import annotations

import math
from typing import Callable

from PIL import Image, ImageDraw, ImageFilter

from reel_models import _font
from reel_renderer import FONT_BLACK, VIDEO_H, VIDEO_W
from render_3d_kit import (
    draw_3d_box,
    draw_3d_sparks,
    draw_3d_workshop_floor,
    draw_soft_shadow,
    make_3d_cylinder_sprite,
    make_3d_sphere_sprite,
    project_pt,
)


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
    w, h = 460, 56
    draw.text((x0, y0 - 42), label, font=_font(FONT_BLACK, 28), fill=(228, 234, 246))
    draw.rounded_rectangle([x0, y0, x0 + w, y0 + h], radius=16, fill=(18, 22, 32), outline=col, width=4)
    fw = max(22, int((w - 16) * max(0.0, min(1.0, pct))))
    draw.rounded_rectangle([x0 + 8, y0 + 8, x0 + 8 + fw, y0 + h - 8], radius=10, fill=col)
    draw.text((x0, y0 + h + 14), status, font=_font(FONT_BLACK, 30), fill=col)


def render_tank_screw_sheet_metal(frame: Image.Image, scene_idx: int, t: float, p: float) -> None:
    """3D perspective galvanized C-channel + sheet metal + Blinn-Phong chrome tank self-drilling screw."""
    e = _ease_out(p)
    yaw = math.sin(t * 0.7) * 0.25
    cam_x = VIDEO_W / 2.0 + math.sin(yaw) * 40.0
    draw_3d_workshop_floor(frame, t, yaw=yaw)
    draw_soft_shadow(frame, VIDEO_W // 2, 1320, 360, 52, alpha=145)

    # Lower 3D structural C-channel steel profile
    draw_3d_box(
        frame, -340, 145, 40, 680, 115, 280,
        top_col=(118, 128, 146), front_col=(74, 82, 98), side_col=(48, 54, 68),
        edge_col=(165, 176, 195), cx=cam_x,
    )

    # Upper 3D metal sheet (vibrating loose in scenes 0-1, clamping flush in 2-5)
    vib = int(10 * math.sin(t * 28)) if scene_idx <= 1 else 0
    gap = 34 if scene_idx <= 1 else int(34 * (1.0 - min(1.0, e * 1.4))) if scene_idx == 2 else 0
    draw_3d_box(
        frame, -390, 72 - gap + vib, 0, 780, 56, 320,
        top_col=(198, 208, 224), front_col=(135, 146, 165), side_col=(92, 102, 118),
        edge_col=(230, 236, 245), cx=cam_x,
    )

    draw = ImageDraw.Draw(frame)
    cx = int(cam_x)
    if scene_idx <= 1:
        # Loose oversized hole + wobbling 3D ordinary screw
        hx, hy, _ = project_pt(0, 72 - gap + vib, 120, cx=cam_x)
        draw.ellipse([hx - 28, hy - 10, hx + 28, hy + 12], fill=(20, 24, 34), outline=(239, 68, 68), width=3)
        shank = make_3d_cylinder_sprite("plain_steel_shank", 34, 185, (160, 168, 182), metallic=0.8, thread_pitch=22, taper_tip=True)
        rot_shank = shank.rotate(12 * math.sin(t * 16), expand=True)
        frame.alpha_composite(rot_shank, (int(hx - rot_shank.width // 2), int(hy - 140)))
        _draw_gauge(draw, 310, 500, "CHAPA FLOJA · SIN ROSCA", 0.25, (239, 68, 68), "VIBRA Y SE SUELTA")
    else:
        # 3D Blinn-Phong Tank-Head Self-Drilling Screw
        hx, hy, _ = project_pt(0, 72 - gap, 120, cx=cam_x)
        penetration = int(e * 175) if scene_idx == 2 else (175 + int(e * 25) if scene_idx == 3 else 200)
        shank = make_3d_cylinder_sprite("tank_shank_3d", 44, 210, (185, 195, 210), metallic=0.95, thread_pitch=20, taper_tip=True)
        head = make_3d_cylinder_sprite("tank_head_3d", 118, 34, (205, 214, 228), metallic=0.98)
        top_y = int(hy - 210 + penetration)
        frame.alpha_composite(shank, (int(hx - shank.width // 2), top_y + 24))
        frame.alpha_composite(head, (int(hx - head.width // 2), top_y))
        if scene_idx in (2, 3):
            draw_3d_sparks(frame, int(hx), int(hy + 8), t, count=18, spread=210.0)
            _draw_gauge(draw, 310, 500, "TORNILLO TANQUE 8X3/4", 0.45 + e * 0.45, (255, 145, 30), "PERFORA Y ROSCA DIRECTO")
        else:
            _draw_gauge(draw, 310, 500, "FIJACIÓN METÁLICA 3D", 1.0, (22, 163, 74), "100% APRIETE · CERO HOLGURA")


def render_receptacle_wiring(frame: Image.Image, scene_idx: int, t: float, p: float) -> None:
    """3D electrical octagonal ceiling box, 3D copper phase/neutral wires, bakelite receptacle & glowing 3D LED bulb."""
    e = _ease_out(p)
    yaw = math.sin(t * 0.6) * 0.22
    cam_x = VIDEO_W / 2.0 + math.sin(yaw) * 35.0
    draw_3d_workshop_floor(frame, t, yaw=yaw)

    # 3D Ceiling octagonal box
    draw_3d_box(
        frame, -220, -340, 60, 440, 120, 220,
        top_col=(58, 66, 86), front_col=(36, 42, 56), side_col=(24, 28, 38),
        edge_col=(96, 108, 134), cx=cam_x,
    )

    draw = ImageDraw.Draw(frame)
    cx = int(cam_x)
    breaker_on = scene_idx in (0, 4, 5)
    b_col = (239, 68, 68) if scene_idx == 0 else ((22, 163, 74) if breaker_on else (56, 189, 248))
    draw.rounded_rectangle([100, 490, 440, 558], radius=16, fill=(20, 24, 34), outline=b_col, width=4)
    draw.text((126, 506), "TÉRMICA: ON ⚡" if breaker_on else "TÉRMICA: OFF 🔒", font=_font(FONT_BLACK, 30), fill=b_col)

    # 3D shaded phase (brown) and neutral (light blue) wires + shiny 3D copper cores
    w_len = 135 if scene_idx >= 2 else int(70 + e * 65)
    phase_ins = make_3d_cylinder_sprite("wire_brown", 28, w_len, (158, 86, 44), metallic=0.25)
    neut_ins = make_3d_cylinder_sprite("wire_blue", 28, w_len, (48, 158, 228), metallic=0.25)
    copper = make_3d_cylinder_sprite("copper_core", 14, 54, (235, 152, 68), metallic=0.95)
    frame.alpha_composite(phase_ins, (cx - 95, 760))
    frame.alpha_composite(neut_ins, (cx + 67, 760))
    if scene_idx >= 1:
        frame.alpha_composite(copper, (cx - 88, 760 + w_len - 4))
        frame.alpha_composite(copper, (cx + 74, 760 + w_len - 4))

    # 3D Bakelite straight receptacle base + cylindrical socket
    rec_y = 925 if scene_idx >= 3 else int(975 - e * 48)
    flange = make_3d_cylinder_sprite("rec_flange_3d", 360, 42, (238, 236, 228), metallic=0.35)
    body = make_3d_cylinder_sprite("rec_body_3d", 200, 150, (244, 242, 234), metallic=0.35)
    frame.alpha_composite(flange, (cx - 180, rec_y))
    frame.alpha_composite(body, (cx - 100, rec_y + 34))

    # 3D Brass terminals
    brass = make_3d_sphere_sprite("brass_term_3d", 42, (224, 174, 58), emissive=0.05)
    frame.alpha_composite(brass, (cx - 102, rec_y + 2))
    frame.alpha_composite(brass, (cx + 60, rec_y + 2))

    if scene_idx == 0:
        draw_3d_sparks(frame, cx - 80, rec_y + 20, t, count=14, spread=160.0)
        _draw_gauge(draw, 310, 1340, "INSTALACIÓN ELÉCTRICA", 0.2, (239, 68, 68), "CABLE FLOJO = CORTOCIRCUITO")
    elif scene_idx == 1:
        _draw_gauge(draw, 310, 1340, "PASO 1 · SEGURIDAD", 0.4, (56, 189, 248), "CORTAR TÉRMICA Y PELAR 12mm")
    elif scene_idx == 2:
        _draw_gauge(draw, 310, 1340, "PASO 2 · BORNES", 0.65, (255, 150, 30), "AJUSTAR FASE Y NEUTRO")
    elif scene_idx == 3:
        scr = make_3d_cylinder_sprite("rec_mount_scr", 18, 56, (195, 202, 215), metallic=0.9)
        sy = rec_y - 52 + int(e * 48)
        frame.alpha_composite(scr, (cx - 155, sy))
        frame.alpha_composite(scr, (cx + 137, sy))
        _draw_gauge(draw, 310, 1340, "PASO 3 · FIJACIÓN", 0.85, (22, 163, 74), "FIJAR BASE AL TECHO / CAJA")
    else:
        # 3D Illuminated LED Bulb with volumetric warm glow
        by = rec_y + 180
        collar = make_3d_cylinder_sprite("bulb_collar", 104, 42, (185, 192, 204), metallic=0.92)
        frame.alpha_composite(collar, (cx - 52, by))
        glow = Image.new("RGBA", (VIDEO_W, VIDEO_H), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)
        pulse = 1.0 + 0.08 * math.sin(t * 7)
        for rad, alpha in ((int(290 * pulse), 26), (int(200 * pulse), 52), (int(125 * pulse), 95)):
            gd.ellipse([cx - rad, by + 135 - rad, cx + rad, by + 135 + rad], fill=(255, 236, 155, alpha))
        frame.alpha_composite(glow)
        bulb = make_3d_sphere_sprite("led_bulb_lit", 190, (255, 248, 212), emissive=0.45)
        frame.alpha_composite(bulb, (cx - 95, by + 32))
        _draw_gauge(ImageDraw.Draw(frame), 310, 1340, "RECEPTÁCULO RECTO KALU", 1.0, (22, 163, 74), "100% CONTACTO FIRME Y SEGURO")


def render_wood_type17_screw(frame: Image.Image, scene_idx: int, t: float, p: float) -> None:
    """3D solid hardwood timber beam: ordinary screw splitting wood vs 3D gold BUL Type-17 fluted screw."""
    e = _ease_out(p)
    yaw = math.sin(t * 0.7) * 0.25
    cam_x = VIDEO_W / 2.0 + math.sin(yaw) * 40.0
    draw_3d_workshop_floor(frame, t, yaw=yaw)
    draw_soft_shadow(frame, VIDEO_W // 2, 1340, 350, 50, alpha=145)

    # 3D Hardwood beam
    draw_3d_box(
        frame, -340, 90, 20, 680, 220, 300,
        top_col=(184, 122, 72), front_col=(142, 86, 44), side_col=(96, 56, 26),
        edge_col=(205, 145, 92), cx=cam_x,
    )
    draw = ImageDraw.Draw(frame)
    cx = int(cam_x)

    if scene_idx <= 1:
        scr = make_3d_cylinder_sprite("wood_bad_scr", 38, 220, (150, 158, 170), metallic=0.82, thread_pitch=24, taper_tip=True)
        head = make_3d_cylinder_sprite("wood_bad_head", 76, 20, (170, 178, 190), metallic=0.85)
        sy = int(760 + min(1.0, e * 1.2) * 265)
        frame.alpha_composite(scr, (cx - 19, sy + 18))
        frame.alpha_composite(head, (cx - 38, sy))
        if scene_idx == 1:
            draw.line([(cx, 1020), (cx - 18, 1105), (cx + 14, 1190), (cx - 10, 1280)], fill=(239, 68, 68), width=9)
            _draw_gauge(draw, 310, 500, "TORNILLO COMÚN SIN GUÍA", 0.25, (239, 68, 68), "ABRE Y RAJA LA MADERA")
    else:
        scr = make_3d_cylinder_sprite("bul17_shank_3d", 44, 245, (222, 178, 68), metallic=0.92, thread_pitch=24, taper_tip=True)
        head = make_3d_cylinder_sprite("bul17_head_3d", 88, 24, (236, 192, 82), metallic=0.95)
        sy = int(735 + (e if scene_idx in (2, 3) else 1.0) * 290)
        frame.alpha_composite(scr, (cx - 22, sy + 20))
        frame.alpha_composite(head, (cx - 44, sy))
        if scene_idx in (2, 3):
            # 3D flying wood shavings
            for i in range(12):
                life = (t * 2.2 + i * 0.17) % 1.0
                vx = math.cos(i * 2.1) * 190
                vy = -170 * (1.0 - life) + 210 * life
                sx = int(cx + vx * life)
                sy_chip = int(1020 + vy * life)
                draw.arc([sx - 16, sy_chip - 10, sx + 16, sy_chip + 10], 0, 230, fill=(238, 192, 112), width=5)
            _draw_gauge(draw, 310, 500, "BUL TIPO 17 PUNTA AGUJA", 0.5 + e * 0.45, (255, 155, 30), "FRESA Y EXPULSA VIRUTA")
        else:
            _draw_gauge(draw, 310, 500, "AGARRE ESTRUCTURAL 3D", 1.0, (22, 163, 74), "0% GRIETAS · SIN MECHA PREVIA")


def render_flap_disc_grinding(frame: Image.Image, scene_idx: int, t: float, p: float) -> None:
    """3D steel bar with raised weld bead vs spinning 3D curved Tigerlion Flap Disc grinding sparks to mirror finish."""
    e = _ease_out(p)
    yaw = math.sin(t * 0.7) * 0.25
    cam_x = VIDEO_W / 2.0 + math.sin(yaw) * 40.0
    draw_3d_workshop_floor(frame, t, yaw=yaw)
    draw_soft_shadow(frame, VIDEO_W // 2, 1300, 350, 48, alpha=145)

    # 3D Steel workpiece bar
    draw_3d_box(
        frame, -340, 120, 40, 680, 140, 260,
        top_col=(145, 155, 172), front_col=(82, 90, 106), side_col=(52, 58, 72),
        edge_col=(195, 204, 220), cx=cam_x,
    )
    draw = ImageDraw.Draw(frame)
    cx = int(cam_x)

    polish_w = int(e * 400) if scene_idx in (2, 3) else (440 if scene_idx >= 4 else 0)
    if scene_idx <= 3:
        for wx in range(cx - 210, cx + 210 - polish_w // 2, 24):
            draw.ellipse([wx, 1020, wx + 36, 1054], fill=(124, 68, 42), outline=(82, 42, 24), width=2)
    if polish_w > 0:
        draw.rectangle([cx - 210, 1024, cx - 210 + polish_w * 2, 1062], fill=(224, 232, 246))

    if scene_idx <= 1:
        draw_3d_box(frame, -160, -80, 20, 320, 24, 180, top_col=(155, 118, 82), front_col=(115, 84, 56), side_col=(85, 62, 40), edge_col=(239, 68, 68), cx=cam_x)
        _draw_gauge(draw, 310, 500, "LIJA COMÚN", 0.25, (239, 68, 68), "SE EMPASTA Y DESGARRA")
    else:
        disc_cx = cx - 120 + int((e if scene_idx in (2, 3) else 0.65) * 240)
        disc_cy = 915
        rx, ry = 195, 72
        draw.ellipse([disc_cx - rx, disc_cy - ry + 14, disc_cx + rx, disc_cy + ry + 14], fill=(38, 22, 16))
        draw.ellipse([disc_cx - rx, disc_cy - ry, disc_cx + rx, disc_cy + ry], fill=(72, 42, 30), outline=(255, 120, 40), width=5)
        rot = t * 20.0
        for i in range(16):
            ang = rot + (2 * math.pi * i / 16)
            fx = disc_cx + int(math.cos(ang) * (rx - 20))
            fy = disc_cy + int(math.sin(ang) * (ry - 10))
            fcol = (196, 98, 48) if i % 2 == 0 else (158, 76, 36)
            draw.polygon([(disc_cx, disc_cy), (fx - 18, fy - 8), (fx + 18, fy + 8)], fill=fcol)
        hub = make_3d_cylinder_sprite("flap_hub_3d", 96, 32, (200, 208, 222), metallic=0.95)
        frame.alpha_composite(hub, (disc_cx - 48, disc_cy - 18))
        if scene_idx in (2, 3):
            draw_3d_sparks(frame, disc_cx + 35, disc_cy + 55, t, count=22, spread=240.0)
            _draw_gauge(draw, 310, 500, "DISCO FLAP CURVO", 0.5 + e * 0.45, (255, 145, 30), "RENUEVA GRANO POR CAPAS")
        else:
            _draw_gauge(draw, 310, 500, "ACABADO TIGERLION 3D", 1.0, (22, 163, 74), "2X DURACIÓN · ACERO ESPEJO")


def render_sensor_lamp_comparison(frame: Image.Image, scene_idx: int, t: float, p: float) -> None:
    """3D perspective hallway + 3D ceiling LED sensor lamp with volumetric light cone & radar waves."""
    e = _ease_out(p)
    yaw = math.sin(t * 0.6) * 0.2
    cam_x = VIDEO_W / 2.0 + math.sin(yaw) * 35.0
    draw_3d_workshop_floor(frame, t, yaw=yaw)

    # 3D Hallway floor & back wall
    draw_3d_box(frame, -420, 210, 40, 840, 75, 420, top_col=(58, 66, 86), front_col=(36, 42, 56), side_col=(24, 28, 38), cx=cam_x)

    draw = ImageDraw.Draw(frame)
    cx = int(cam_x)
    base = make_3d_cylinder_sprite("sensor_base_3d", 150, 48, (230, 232, 238), metallic=0.4)
    collar = make_3d_cylinder_sprite("sensor_collar_3d", 84, 40, (182, 188, 200), metallic=0.9)
    frame.alpha_composite(base, (cx - 75, 625))
    frame.alpha_composite(collar, (cx - 42, 670))

    if scene_idx <= 1:
        bulb = make_3d_sphere_sprite("std_bulb_waste", 160, (255, 205, 110), emissive=0.3)
        frame.alpha_composite(bulb, (cx - 80, 704))
        _draw_gauge(draw, 310, 500, "LÁMPARA COMÚN 24 HS", 0.92, (239, 68, 68), "DESPERDICIO ELÉCTRICO")
    else:
        px = int(220 + e * 640) if scene_idx in (2, 3) else (cx if scene_idx == 4 else 900)
        py = 1030
        head_s = make_3d_sphere_sprite("person_head_3d", 54, (165, 182, 210))
        torso_s = make_3d_cylinder_sprite("person_torso_3d", 68, 120, (132, 150, 180), metallic=0.1)
        frame.alpha_composite(head_s, (px - 27, py - 102))
        frame.alpha_composite(torso_s, (px - 34, py - 46))
        draw.line([(px - 14, py + 72), (px - 20, 1165)], fill=(120, 138, 168), width=16)
        draw.line([(px + 14, py + 72), (px + 20, 1165)], fill=(120, 138, 168), width=16)

        for i in range(3):
            rr = int(95 + ((t * 220 + i * 95) % 290))
            draw.arc([cx - rr, 760 - rr // 2, cx + rr, 760 + rr], 20, 160, fill=(56, 189, 248), width=5)

        lamp_on = scene_idx in (3, 4)
        if lamp_on:
            cone = Image.new("RGBA", (VIDEO_W, VIDEO_H), (0, 0, 0, 0))
            cd = ImageDraw.Draw(cone)
            cd.polygon([(cx - 45, 815), (cx + 45, 815), (cx + 380, 1175), (cx - 380, 1175)], fill=(255, 248, 195, 65))
            cone = cone.filter(ImageFilter.GaussianBlur(radius=8))
            frame.alpha_composite(cone)
        bulb = make_3d_sphere_sprite(
            "sensor_bulb_on" if lamp_on else "sensor_bulb_off",
            160,
            (255, 250, 222) if lamp_on else (120, 128, 144),
            emissive=0.45 if lamp_on else 0.0,
        )
        frame.alpha_composite(bulb, (cx - 80, 704))
        sensor_tip = make_3d_sphere_sprite("sensor_dome_3d", 46, (56, 189, 248), emissive=0.35)
        frame.alpha_composite(sensor_tip, (cx - 23, 836))
        _draw_gauge(ImageDraw.Draw(frame), 310, 500, "SENSOR INTEGRADO 3D", 1.0, (22, 163, 74), "AUTO ON EN 0.1s · -80% CONSUMO" if lamp_on else "AUTO OFF AL SALIR")


def render_trimmer_line_spool(frame: Image.Image, scene_idx: int, t: float, p: float) -> None:
    """3D perspective trimmer spool drum, metallic eyelets, yellow 3mm helical line & grass cutting."""
    e = _ease_out(p)
    yaw = math.sin(t * 0.7) * 0.25
    cam_x = VIDEO_W / 2.0 + math.sin(yaw) * 40.0
    draw_3d_workshop_floor(frame, t, yaw=yaw)
    cx, cy = int(cam_x), 910
    draw_soft_shadow(frame, cx, cy + 250, 250, 48, alpha=145)

    draw = ImageDraw.Draw(frame)
    # 3D grass blades
    for gx in range(90, VIDEO_W - 90, 26):
        cut_h = 1190 if (scene_idx >= 5 and abs(gx - cx) < int(e * 430)) else 1070
        sway = int(8 * math.sin(t * 5 + gx * 0.1))
        draw.polygon([(gx, 1265), (gx + 14, 1265), (gx + 7 + sway, cut_h)], fill=(34, 168, 72))

    # 3D Shaded Polymer Spool Drum (depth shadow + bevel)
    draw.ellipse([cx - 215, cy - 195, cx + 215, cy + 225], fill=(22, 26, 34))
    draw.ellipse([cx - 210, cy - 210, cx + 210, cy + 210], fill=(38, 44, 56), outline=(120, 128, 145), width=6)
    draw.ellipse([cx - 165, cy - 165, cx + 165, cy + 165], fill=(54, 60, 74), outline=(90, 98, 115), width=4)
    for ex in (cx - 214, cx + 190):
        draw.rounded_rectangle([ex, cy - 18, ex + 24, cy + 18], radius=6, fill=(205, 214, 228), outline=(95, 102, 115), width=3)

    if scene_idx == 0:
        draw.line([(cx - 210, cy), (cx - 275, cy - 25), (cx - 305, cy + 14)], fill=(239, 68, 68), width=9)
        _draw_gauge(draw, 310, 500, "TANZA CORTADA", 0.2, (239, 68, 68), "SE DESHILACHA Y CORTA")
    elif scene_idx == 1:
        draw.ellipse([cx - 95, cy - 95, cx + 95, cy + 95], fill=(24, 28, 36), outline=(255, 140, 30), width=4)
        _draw_gauge(draw, 310, 500, "PASO 1 · LIMPIEZA", 0.45, (56, 189, 248), "ABRÍ Y LIMPIÁ EL CARRETE")
    elif scene_idx == 2:
        turns = max(1, int(e * 6))
        for r in range(85, 85 + turns * 14, 14):
            draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(250, 204, 21), width=10)
        draw.arc([cx - 135, cy - 135, cx + 135, cy + 135], 210, 330, fill=(255, 97, 0), width=8)
        _draw_gauge(draw, 310, 500, "PASO 2 · BOBINADO", 0.65, (250, 204, 21), "ENROLLÁ SIN CRUZAR LA TANZA")
    elif scene_idx == 3:
        for r in range(85, 155, 14):
            draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(250, 204, 21), width=10)
        ext = int(85 + e * 145)
        draw.line([(cx - 214, cy), (cx - 214 - ext, cy)], fill=(250, 204, 21), width=10)
        draw.line([(cx + 214, cy), (cx + 214 + ext, cy)], fill=(250, 204, 21), width=10)
        _draw_gauge(draw, 310, 500, "PASO 3 · OJALES", 0.85, (22, 163, 74), "PASÁ AMBOS EXTREMOS PAREJOS")
    else:
        cap = make_3d_sphere_sprite("trimmer_cap_3d", 250, (255, 97, 0), emissive=0.08)
        frame.alpha_composite(cap, (cx - 125, cy - 125))
        spin_r = 395
        for a_off in (0, 180):
            start_a = int((t * 760 + a_off) % 360)
            draw.arc([cx - spin_r, cy - spin_r, cx + spin_r, cy + spin_r], start_a, start_a + 115, fill=(250, 204, 21), width=12)
        _draw_gauge(draw, 310, 500, "TANZA REDONDA 3MM", 1.0, (22, 163, 74), "CORTE PAREJO · ALTA DURACIÓN")


SCENE_RENDERERS: dict[str, Callable[[Image.Image, int, float, float], None]] = {
    "tank_screw_sheet_metal": render_tank_screw_sheet_metal,
    "receptacle_wiring": render_receptacle_wiring,
    "wood_type17_screw": render_wood_type17_screw,
    "flap_disc_grinding": render_flap_disc_grinding,
    "sensor_lamp_comparison": render_sensor_lamp_comparison,
    "trimmer_line_spool": render_trimmer_line_spool,
}
