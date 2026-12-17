"""3D perspective projection, Blinn-Phong numpy surface shading, and volumetric effects for KALU videos."""
from __future__ import annotations

import math
from typing import Sequence

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from reel_renderer import VIDEO_H, VIDEO_W

_CACHE_3D: dict[str, Image.Image] = {}


def project_pt(
    x: float,
    y: float,
    z: float,
    cx: float = VIDEO_W / 2.0,
    cy: float = VIDEO_H * 0.54,
    fov: float = 950.0,
) -> tuple[float, float, float]:
    """Perspective project 3D point (x, y, z) where +z goes into the screen."""
    denom = max(120.0, fov + z)
    scale = fov / denom
    return cx + x * scale, cy + y * scale, scale


def draw_3d_box(
    frame: Image.Image,
    x0: float,
    y0: float,
    z0: float,
    w: float,
    h: float,
    d: float,
    top_col: tuple[int, int, int],
    front_col: tuple[int, int, int],
    side_col: tuple[int, int, int],
    edge_col: tuple[int, int, int] | None = None,
    cx: float = VIDEO_W / 2.0,
    cy: float = VIDEO_H * 0.54,
    fov: float = 950.0,
) -> None:
    """Draw a 3D perspective cuboid with shaded top, front, and right/left side faces."""
    draw = ImageDraw.Draw(frame)
    # 8 corners: front (z0) and back (z0 + d)
    fl_t = project_pt(x0, y0, z0, cx, cy, fov)[:2]
    fr_t = project_pt(x0 + w, y0, z0, cx, cy, fov)[:2]
    fr_b = project_pt(x0 + w, y0 + h, z0, cx, cy, fov)[:2]
    fl_b = project_pt(x0, y0 + h, z0, cx, cy, fov)[:2]

    bl_t = project_pt(x0, y0, z0 + d, cx, cy, fov)[:2]
    br_t = project_pt(x0 + w, y0, z0 + d, cx, cy, fov)[:2]
    br_b = project_pt(x0 + w, y0 + h, z0 + d, cx, cy, fov)[:2]
    bl_b = project_pt(x0, y0 + h, z0 + d, cx, cy, fov)[:2]

    # Top face (visible when box top is below eye level cy)
    if y0 > -40:
        draw.polygon([fl_t, fr_t, br_t, bl_t], fill=top_col)
    # Side face (left if box is right of cx, right if box is left of cx)
    if x0 + w < 0:
        draw.polygon([fr_t, br_t, br_b, fr_b], fill=side_col)
    elif x0 > 0:
        draw.polygon([bl_t, fl_t, fl_b, bl_b], fill=side_col)
    else:
        draw.polygon([fr_t, br_t, br_b, fr_b], fill=side_col)

    # Front face
    draw.polygon([fl_t, fr_t, fr_b, fl_b], fill=front_col)

    # Specular bevel highlight on front-top edge
    bevel = tuple(min(255, c + 48) for c in top_col)
    draw.line([fl_t, fr_t], fill=bevel, width=3)
    if edge_col:
        draw.line([fl_t, fr_t, fr_b, fl_b, fl_t], fill=edge_col, width=2)


def draw_3d_workshop_floor(frame: Image.Image, t: float, yaw: float = 0.0) -> None:
    """Render a 3D perspective workshop bench/floor with depth grid and warm rim reflections."""
    draw = ImageDraw.Draw(frame)
    horizon_y = int(VIDEO_H * 0.48)
    # Floor gradient
    for y in range(horizon_y, VIDEO_H, 6):
        k = (y - horizon_y) / max(1, VIDEO_H - horizon_y)
        r = int(12 + 16 * k)
        g = int(15 + 18 * k)
        b = int(22 + 24 * k)
        draw.rectangle([0, y, VIDEO_W, y + 6], fill=(r, g, b))

    # Perspective grid lines on z=0..1800, y=260
    cam_x = VIDEO_W / 2.0 + math.sin(yaw) * 45.0
    for gx in range(-900, 901, 150):
        p0 = project_pt(gx, 280, -100, cx=cam_x)[:2]
        p1 = project_pt(gx, 280, 1800, cx=cam_x)[:2]
        draw.line([p0, p1], fill=(32, 39, 54), width=2)
    for gz in range(0, 1800, 180):
        p0 = project_pt(-900, 280, gz, cx=cam_x)[:2]
        p1 = project_pt(900, 280, gz, cx=cam_x)[:2]
        draw.line([p0, p1], fill=(28, 34, 48), width=2)


def draw_soft_shadow(frame: Image.Image, cx: int, cy: int, rx: int, ry: int, alpha: int = 125) -> None:
    """Soft Gaussian 3D contact shadow."""
    sh = Image.new("RGBA", (rx * 3, ry * 3), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.ellipse([rx // 2, ry // 2, rx // 2 + rx * 2, ry // 2 + ry * 2], fill=(0, 0, 0, alpha))
    sh = sh.filter(ImageFilter.GaussianBlur(radius=max(6, rx // 6)))
    frame.alpha_composite(sh, (cx - int(rx * 1.5), cy - int(ry * 1.5)))


def make_3d_cylinder_sprite(
    key: str,
    width: int,
    height: int,
    base_rgb: tuple[int, int, int],
    metallic: float = 0.85,
    thread_pitch: int = 0,
    taper_tip: bool = False,
) -> Image.Image:
    """Generate a Blinn-Phong 3D shaded vertical cylinder (or threaded screw) with numpy."""
    if key in _CACHE_3D:
        return _CACHE_3D[key]

    w, h = width, height
    xs = np.linspace(-1.0, 1.0, w, dtype=np.float32)[None, :]
    ys = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]

    # Cylindrical surface normal
    nx = np.clip(xs, -0.99, 0.99)
    nz = np.sqrt(np.maximum(0.02, 1.0 - nx * nx))
    ny = np.zeros_like(nx)

    # Optional 3D helical threads
    if thread_pitch > 0:
        phase = (ys * height / float(thread_pitch) + xs * 0.45) * 2.0 * np.pi
        thread_wave = np.sin(phase)
        ny = thread_wave * 0.55
        norm_len = np.sqrt(nx * nx + ny * ny + nz * nz)
        nx, ny, nz = nx / norm_len, ny / norm_len, nz / norm_len

    # Key light (-0.45, -0.35, 0.82) + warm KALU rim light (0.75, 0.1, 0.45)
    lx, ly, lz = -0.45, -0.35, 0.82
    diff = np.maximum(0.0, nx * lx + ny * ly + nz * lz)
    # Half-vector for Blinn-Phong specular
    hx, hy, hz = lx * 0.5, ly * 0.5, (lz + 1.0) * 0.5
    hlen = math.sqrt(hx * hx + hy * hy + hz * hz)
    spec = np.maximum(0.0, (nx * hx + ny * hy + nz * hz) / hlen) ** (28 if metallic > 0.5 else 10)
    rim = np.maximum(0.0, nx * 0.85 + nz * 0.35) ** 3 * 0.32

    shade = 0.24 + 0.76 * diff + rim
    r = np.clip(base_rgb[0] * shade + 255 * spec * metallic, 0, 255)
    g = np.clip(base_rgb[1] * shade + 245 * spec * metallic, 0, 255)
    b = np.clip(base_rgb[2] * shade + 235 * spec * metallic, 0, 255)

    alpha = np.full((h, w), 255, dtype=np.uint8)
    if taper_tip:
        tip_start = 0.80
        mask_tip = ys >= tip_start
        frac = np.clip((ys - tip_start) / (1.0 - tip_start), 0.0, 1.0)
        half_w = 1.0 - frac
        inside = np.abs(xs) <= half_w
        alpha = np.where(mask_tip & (~inside), 0, 255).astype(np.uint8)

    rgba = np.stack(
        [
            np.broadcast_to(r.astype(np.uint8), (h, w)),
            np.broadcast_to(g.astype(np.uint8), (h, w)),
            np.broadcast_to(b.astype(np.uint8), (h, w)),
            alpha,
        ],
        axis=-1,
    )
    img = Image.fromarray(rgba, mode="RGBA")
    _CACHE_3D[key] = img
    return img


def make_3d_sphere_sprite(key: str, diameter: int, base_rgb: tuple[int, int, int], emissive: float = 0.0) -> Image.Image:
    """Generate a Blinn-Phong 3D shaded sphere (bulbs, joints, heads) with numpy."""
    if key in _CACHE_3D:
        return _CACHE_3D[key]

    d = diameter
    lin = np.linspace(-1.0, 1.0, d, dtype=np.float32)
    xx, yy = np.meshgrid(lin, lin)
    r2 = xx * xx + yy * yy
    mask = r2 <= 1.0
    nz = np.sqrt(np.maximum(0.0, 1.0 - r2))

    diff = np.maximum(0.0, xx * -0.45 + yy * -0.45 + nz * 0.77)
    spec = np.maximum(0.0, xx * -0.25 + yy * -0.25 + nz * 0.93) ** 24
    shade = np.clip(0.22 + 0.78 * diff + emissive, 0.0, 1.6)

    rr = np.clip(base_rgb[0] * shade + 220 * spec, 0, 255)
    gg = np.clip(base_rgb[1] * shade + 215 * spec, 0, 255)
    bb = np.clip(base_rgb[2] * shade + 205 * spec, 0, 255)
    aa = np.where(mask, 255, 0).astype(np.uint8)

    rgba = np.stack([rr.astype(np.uint8), gg.astype(np.uint8), bb.astype(np.uint8), aa], axis=-1)
    img = Image.fromarray(rgba, mode="RGBA")
    _CACHE_3D[key] = img
    return img


def draw_3d_sparks(frame: Image.Image, ox: int, oy: int, t: float, count: int = 16, spread: float = 220.0) -> None:
    """Volumetric glowing 3D ballistic sparks with additive halo."""
    layer = Image.new("RGBA", (VIDEO_W, VIDEO_H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    for i in range(count):
        seed = i * 1.731
        life = (t * 2.4 + i * 0.13) % 1.0
        vx = math.cos(seed * 3.1) * spread
        vy = -abs(math.sin(seed * 2.3)) * (spread * 0.85) + 320.0 * life
        px = ox + vx * life
        py = oy + vy * life
        px_prev = ox + vx * max(0.0, life - 0.08)
        py_prev = oy + vy * max(0.0, life - 0.08)
        a = int(255 * (1.0 - life))
        ld.line([(px_prev, py_prev), (px, py)], fill=(255, 175, 55, a), width=6)
        ld.ellipse([px - 4, py - 4, px + 4, py + 4], fill=(255, 245, 200, a))
    glow = layer.filter(ImageFilter.GaussianBlur(radius=4))
    frame.alpha_composite(glow)
    frame.alpha_composite(layer)
