"""Cached & optional Gemini-powered 9:16 3D action scene generator for Ferretería KALU."""
from __future__ import annotations

import base64
import io
import os
from pathlib import Path
from typing import Any

import requests
from PIL import Image, ImageOps

ROOT_DIR = Path(__file__).resolve().parent.parent
SCENES_DIR = ROOT_DIR / "assets" / "scenes"
MASCOT_REF = ROOT_DIR / "assets" / "mascot" / "saludo.png"
LOGO_REF = ROOT_DIR / "brand" / "logo_kalu.png"

GEMINI_IMAGE_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-image:generateContent"


def _crop_portrait_1080x1920(raw_bytes: bytes, dest_jpg: Path) -> Path:
    dest_jpg.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(io.BytesIO(raw_bytes)) as im:
        rgb = ImageOps.exif_transpose(im).convert("RGB")
        scale = max(1080 / rgb.width, 1920 / rgb.height)
        resized = rgb.resize((int(round(rgb.width * scale)), int(round(rgb.height * scale))), Image.Resampling.LANCZOS)
        left = (resized.width - 1080) // 2
        top = (resized.height - 1920) // 2
        resized.crop((left, top, left + 1080, top + 1920)).save(dest_jpg, format="JPEG", quality=90, optimize=True)
    return dest_jpg


def _b64_part(path: Path) -> dict[str, Any]:
    mime = "image/png" if path.suffix.lower() == ".png" else "image/jpeg"
    return {
        "inline_data": {
            "mime_type": mime,
            "data": base64.b64encode(path.read_bytes()).decode("ascii"),
        }
    }


def _generate_scene_with_gemini(
    prompt: str,
    refs: list[Path],
    dest_jpg: Path,
    api_key: str,
) -> Path | None:
    parts: list[dict[str, Any]] = [_b64_part(r) for r in refs if r.exists()]
    parts.append({"text": prompt})
    payload = {
        "contents": [{"parts": parts}],
        "generationConfig": {"responseModalities": ["IMAGE"]},
    }
    resp = requests.post(
        GEMINI_IMAGE_URL,
        params={"key": api_key},
        json=payload,
        timeout=90,
    )
    if resp.status_code != 200:
        raise RuntimeError(f"gemini-2.5-flash-image HTTP {resp.status_code}: {resp.text[:180]}")
    data = resp.json()
    for cand in data.get("candidates", []):
        for part in (cand.get("content") or {}).get("parts", []):
            inline = part.get("inlineData") or part.get("inline_data")
            if inline and inline.get("data"):
                raw = base64.b64decode(inline["data"])
                return _crop_portrait_1080x1920(raw, dest_jpg)
    return None


def ensure_product_action_scenes(
    product: dict[str, Any],
    script: dict[str, Any],
    api_key: str | None = None,
) -> list[Path | None]:
    """Return cached 3D action scene paths (or generate via Gemini Image if enabled & billed)."""
    scenes = list(script.get("scenes") or [])
    prod_id = str(product.get("id") or "generic").strip()
    prod_dir = SCENES_DIR / prod_id
    out_paths: list[Path | None] = []

    all_cached = True
    for idx in range(len(scenes)):
        p = prod_dir / f"scene_{idx + 1:02d}.jpg"
        if p.exists():
            out_paths.append(p)
        else:
            out_paths.append(None)
            all_cached = False

    if all_cached:
        return out_paths

    enabled = os.environ.get("ENABLE_GEMINI_SCENE_GEN", "").strip().lower() in ("1", "true", "yes")
    key = (api_key or os.environ.get("GEMINI_API_KEY", "")).strip()
    if not enabled or not key:
        return out_paths

    cutout_rel = product.get("cutout_path")
    cutout_p = ROOT_DIR / cutout_rel if cutout_rel else None
    refs = [r for r in (MASCOT_REF, cutout_p, LOGO_REF) if r is not None and r.exists()]
    title = str(product.get("title") or "herramienta de ferretería")
    brand = str(product.get("brand") or "KALU")

    anchor_ref: Path | None = None
    for idx, sc in enumerate(scenes):
        dest = prod_dir / f"scene_{idx + 1:02d}.jpg"
        if out_paths[idx] is not None:
            if anchor_ref is None:
                anchor_ref = out_paths[idx]
            continue

        cur_refs = [anchor_ref] + [r for r in (cutout_p, LOGO_REF) if r and r.exists()] if anchor_ref else refs
        prompt = (
            "Full vertical 9:16 3D Pixar-style animated scene inside a bright, warm stylized wooden hardware "
            "workshop (oak workbench, blue vise, tidy orange pegboard wall, NO text on walls). "
            "The EXACT golden-blonde, light-blue eyed male KALU clerk (orange polo with KALU badge, charcoal apron, "
            f"navy/orange cap) is actively holding and using the exact {title} ({brand}) from the reference photo "
            f"to match this beat: pose={sc.get('pose', 'mostrando')}, headline='{sc.get('headline', '')}', "
            f"action context='{sc.get('narration', '')}'. Keep bottom 25% workbench darker and clear for subtitles."
        )
        try:
            saved = _generate_scene_with_gemini(prompt, cur_refs[:3], dest, key)
            if saved is not None:
                out_paths[idx] = saved
                if anchor_ref is None:
                    anchor_ref = saved
        except Exception as exc:
            print(f"Aviso scene_generator ({prod_id} escena {idx + 1}): {exc}; usando taller 3D animado.")
            break

    return out_paths
