"""Background removal and multi-product crop pipeline for Ferretería KALU."""
from __future__ import annotations

from pathlib import Path
from typing import Iterable

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter


def crop_normalized_bbox(
    image: Image.Image,
    bbox: Iterable[float] | None,
    margin_ratio: float = 0.04,
) -> Image.Image:
    """Crop image using [ymin, xmin, ymax, xmax] normalized 0-1000 coordinates."""
    if not bbox:
        return image
    ymin, xmin, ymax, xmax = [float(v) for v in bbox]
    w, h = image.size
    bw = max(1.0, (xmax - xmin) / 1000.0 * w)
    bh = max(1.0, (ymax - ymin) / 1000.0 * h)
    mx = bw * margin_ratio
    my = bh * margin_ratio
    x0 = max(0, int(round(xmin / 1000.0 * w - mx)))
    y0 = max(0, int(round(ymin / 1000.0 * h - my)))
    x1 = min(w, int(round(xmax / 1000.0 * w + mx)))
    y1 = min(h, int(round(ymax / 1000.0 * h + my)))
    if x1 <= x0 + 10 or y1 <= y0 + 10:
        return image
    return image.crop((x0, y0, x1, y1))


def trim_alpha(image: Image.Image, pad: int = 12, alpha_threshold: int = 14) -> Image.Image:
    """Trim transparent borders neatly with uniform padding."""
    rgba = image.convert("RGBA")
    arr = np.array(rgba)
    mask = arr[:, :, 3] > alpha_threshold
    ys, xs = np.where(mask)
    if len(xs) == 0 or len(ys) == 0:
        return rgba
    x0 = max(0, int(xs.min()) - pad)
    y0 = max(0, int(ys.min()) - pad)
    x1 = min(rgba.width, int(xs.max()) + pad + 1)
    y1 = min(rgba.height, int(ys.max()) + pad + 1)
    return rgba.crop((x0, y0, x1, y1))


def polish_product_cutout(image: Image.Image) -> Image.Image:
    """Light studio polish: clean alpha fringe and crisp micro-contrast without distorting brand colors."""
    rgba = image.convert("RGBA")
    r, g, b, a = rgba.split()
    rgb = Image.merge("RGB", (r, g, b))
    rgb = ImageEnhance.Contrast(rgb).enhance(1.05)
    rgb = ImageEnhance.Sharpness(rgb).enhance(1.12)
    # Soften extreme 1px alpha halo gently
    a_smooth = a.filter(ImageFilter.GaussianBlur(radius=0.4))
    arr_a = np.minimum(np.array(a), np.array(a_smooth))
    arr_a[arr_a < 18] = 0
    nr, ng, nb = rgb.split()
    return Image.merge("RGBA", (nr, ng, nb, Image.fromarray(arr_a, "L")))


_REMBG_SESSIONS: dict[str, object] = {}


def _get_rembg_session(model_name: str):
    import rembg

    if model_name not in _REMBG_SESSIONS:
        _REMBG_SESSIONS[model_name] = rembg.new_session(model_name)
    return _REMBG_SESSIONS[model_name]


def remove_background_from_file(
    source_path: Path | str,
    output_path: Path | str,
    bbox: Iterable[float] | None = None,
    model_name: str = "isnet-general-use",
) -> Path:
    """Crop (if bbox provided), strip background with rembg, trim, and save RGBA PNG."""
    import rembg

    src_img = Image.open(source_path).convert("RGB")
    cropped = crop_normalized_bbox(src_img, bbox)
    try:
        session = _get_rembg_session(model_name)
        cut = rembg.remove(cropped, session=session, post_process_mask=True)
    except Exception:
        cut = rembg.remove(cropped, post_process_mask=True)

    cut = trim_alpha(cut, pad=10)
    cut = polish_product_cutout(cut)
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    cut.save(out, format="PNG")
    return out
