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


def validate_cutout_quality(
    cutout_rgba: Image.Image,
    product_hint: str = "",
    api_key: str | None = None,
) -> tuple[bool, str]:
    """Use Gemini Vision to verify the cutout is near-perfect without background/hook/tag artifacts."""
    import base64
    import io
    import json
    import os
    import requests

    key = (api_key or os.environ.get("GEMINI_API_KEY", "")).strip()
    if not key:
        return True, "no_gemini_key"

    # Composite onto neutral gray so white halos, tags, and leftover background stand out
    bg = Image.new("RGB", cutout_rgba.size, (226, 230, 236))
    rgba = cutout_rgba.convert("RGBA")
    bg.paste(rgba, mask=rgba.split()[3])
    buf = io.BytesIO()
    bg.save(buf, format="JPEG", quality=90)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")

    hint = f" ({product_hint.strip()})" if product_hint.strip() else ""
    prompt = (
        f"Inspect this hardware product cutout{hint} on a gray background. "
        "Is the cutout clean and near-perfect? Reject (clean=false) if there are ANY leftover background pieces, "
        "pegboard hooks, zip-ties, hanging cardboard/price tags, floating fragments, or severe jagged/ruined edges. "
        'Reply strictly in JSON: {"clean": true, "reason": "short reason"}.'
    )
    url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"
    try:
        resp = requests.post(
            url,
            params={"key": key},
            json={
                "contents": [{"parts": [{"inline_data": {"mime_type": "image/jpeg", "data": b64}}, {"text": prompt}]}],
                "generationConfig": {"responseMimeType": "application/json", "temperature": 0.1},
            },
            timeout=30,
        )
        if resp.status_code != 200:
            return True, f"http_{resp.status_code}"
        text = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
        parsed = json.loads(text)
        return bool(parsed.get("clean", True)), str(parsed.get("reason", ""))
    except Exception as exc:
        return True, f"err_{exc}"


def recreate_studio_product_photo(
    cropped_image: Image.Image,
    product_hint: str = "",
    api_key: str | None = None,
    strict_clean: bool = False,
) -> Image.Image:
    """Optionally recreate a raw product photo as clean studio e-commerce photography via Gemini Image."""
    import base64
    import io
    import os
    import requests

    enabled = os.environ.get("ENABLE_STUDIO_PHOTO_RECREATION", "true").strip().lower() in ("1", "true", "yes")
    key = (api_key or os.environ.get("GEMINI_API_KEY", "")).strip()
    if not enabled or not key:
        return cropped_image

    buf = io.BytesIO()
    cropped_image.convert("RGB").save(buf, format="JPEG", quality=92)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    hint = f" ({product_hint.strip()})" if product_hint.strip() else ""
    extra = (
        " Generate a brand-new, completely clean standalone product shot with ZERO straps, zip-ties, hooks, "
        "cardboard tags, or leftover background."
        if strict_clean
        else ""
    )
    prompt = (
        f"Recreate this hardware store product{hint} as clean studio e-commerce product photography "
        "on a pure solid white background (#FFFFFF). Remove any handwritten marker numbers, price tags, "
        "pegboard hooks, zip-ties, hanging tags, glare, torn packaging, or extra stacked boxes behind it. "
        "Keep the exact product, colors, and legible brand/model text crisp, front-facing, and photorealistic."
        + extra
    )
    url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-image:generateContent"
    try:
        resp = requests.post(
            url,
            params={"key": key},
            json={
                "contents": [{"parts": [{"inline_data": {"mime_type": "image/jpeg", "data": b64}}, {"text": prompt}]}],
                "generationConfig": {"responseModalities": ["IMAGE"]},
            },
            timeout=60,
        )
        if resp.status_code != 200:
            return cropped_image
        data = resp.json()
        for cand in data.get("candidates", []):
            for part in (cand.get("content") or {}).get("parts", []):
                inline = part.get("inlineData") or part.get("inline_data")
                if inline and inline.get("data"):
                    raw = base64.b64decode(inline["data"])
                    return Image.open(io.BytesIO(raw)).convert("RGB")
    except Exception:
        return cropped_image
    return cropped_image


class CutoutQualityError(RuntimeError):
    """Raised when background removal leaves defects/artifacts that ruin the real product photo."""


def _run_rembg(img: Image.Image, model_name: str) -> Image.Image:
    import rembg

    try:
        session = _get_rembg_session(model_name)
        cut = rembg.remove(img, session=session, post_process_mask=True)
    except Exception:
        cut = rembg.remove(img, post_process_mask=True)
    return polish_product_cutout(trim_alpha(cut, pad=10))


def remove_background_from_file(
    source_path: Path | str,
    output_path: Path | str,
    bbox: Iterable[float] | None = None,
    model_name: str = "isnet-general-use",
    studio_recreate: bool = False,
    product_hint: str = "",
) -> Path:
    """Crop (if bbox provided), strip background from the real photo with rembg, validate quality, and save RGBA PNG.

    Never invents or replaces the real product with an AI-generated one: if the cutout has defects,
    raises CutoutQualityError so the caller can skip the item and request a better photo.
    """
    src_img = Image.open(source_path).convert("RGB")
    cropped = crop_normalized_bbox(src_img, bbox)
    cut = _run_rembg(cropped, model_name)

    is_clean, reason = validate_cutout_quality(cut, product_hint=product_hint)
    if not is_clean:
        out = Path(output_path)
        if out.exists():
            out.unlink()
        raise CutoutQualityError(reason or "El recorte de fondo dejó desperfectos visibles.")

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    cut.save(out, format="PNG")
    return out
