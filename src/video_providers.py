"""Pluggable Video Provider architecture (animated_storyboard default + gemini_omni / veo hooks)."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import requests

from reel_renderer import render_animated_reel

GEMINI_INTERACTIONS_URL = "https://generativelanguage.googleapis.com/v1beta/interactions"


def _try_gemini_omni_clip(script: dict[str, Any], product: dict[str, Any] | None, api_key: str) -> Path | None:
    """Optional paid hook for Gemini Omni 1.2 Flash Interactions API (requires billed tier)."""
    title = (product or {}).get("title") or "herramienta de ferretería"
    prompt = (
        f"Vertical 9:16 3D Pixar-style animated workshop clip showing Ferretería KALU's blonde "
        f"blue-eyed clerk actively holding and demonstrating {title} cleanly inside an oak hardware workshop."
    )
    resp = requests.post(
        GEMINI_INTERACTIONS_URL,
        headers={"x-goog-api-key": api_key, "Content-Type": "application/json"},
        json={
            "model": "gemini-omni-1.2-flash",
            "input": prompt,
            "generation_config": {"aspect_ratio": "9:16"},
        },
        timeout=30,
    )
    if resp.status_code != 200:
        raise RuntimeError(f"HTTP {resp.status_code}: {resp.text[:160]}")
    # If billing/tier is enabled and returns async interaction without inline video yet, fall through cleanly
    return None


def render_reel_with_provider(
    script: dict[str, Any],
    product: dict[str, Any] | None,
    output_mp4: Path,
    cover_jpg: Path | None = None,
    background_path: Path | None = None,
    seed: int = 0,
    provider: str | None = None,
) -> dict[str, Any]:
    chosen = (provider or os.environ.get("VIDEO_PROVIDER", "immersive")).strip().lower()

    if chosen in ("immersive", "animated_storyboard", ""):
        from immersive_video import render_immersive_video

        res = render_immersive_video(
            script=script,
            product=product,
            output_mp4=output_mp4,
            cover_jpg=cover_jpg,
        )
        res["video_provider"] = "immersive_24fps"
        return res

    if chosen == "gemini_omni":
        omni_key = (os.environ.get("VEO_API_KEY") or os.environ.get("GEMINI_API_KEY") or "").strip()
        if not omni_key:
            print("Aviso VIDEO_PROVIDER=gemini_omni sin API key; usando Storyboard 3D KALU ($0/mes).")
        else:
            try:
                _try_gemini_omni_clip(script, product, omni_key)
                print("Gemini Omni hook ejecutado sin clip completo; completando con Storyboard 3D KALU.")
            except Exception as exc:
                print(f"Aviso VIDEO_PROVIDER=gemini_omni ({exc}); usando Storyboard 3D KALU.")
    elif chosen == "veo":
        veo_key = os.environ.get("VEO_API_KEY", "").strip()
        if not veo_key:
            print("Aviso VIDEO_PROVIDER=veo sin VEO_API_KEY; usando Storyboard 3D KALU ($0/mes).")
        else:
            print("Nota: Veo 3.1 Preview fue reemplazado por gemini-omni-1.2-flash; usando Storyboard 3D KALU.")

    res = render_animated_reel(
        script=script,
        product=product,
        output_mp4=output_mp4,
        cover_jpg=cover_jpg,
        background_path=background_path,
        seed=seed,
    )
    res["video_provider"] = "animated_mascot" if chosen == "animated_mascot" else "animated_storyboard"
    return res
