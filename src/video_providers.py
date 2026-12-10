"""Pluggable Video Provider architecture (Option C Hybrid: free Mascot Studio now + Veo 3.1 hook)."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from reel_renderer import render_animated_reel


def render_reel_with_provider(
    script: dict[str, Any],
    product: dict[str, Any] | None,
    output_mp4: Path,
    cover_jpg: Path | None = None,
    background_path: Path | None = None,
    seed: int = 0,
    provider: str | None = None,
) -> dict[str, Any]:
    chosen = (provider or os.environ.get("VIDEO_PROVIDER", "animated_mascot")).strip().lower()

    if chosen == "veo":
        veo_key = os.environ.get("VEO_API_KEY", "").strip()
        if not veo_key:
            print("Aviso VIDEO_PROVIDER=veo sin VEO_API_KEY; usando Mascota Animada KALU ($0/mes).")
        else:
            # Future plug-in hook for Google Veo 3.1 API clips stitched into reel_renderer
            print("Veo 3.1 hook listo (requiere endpoint Vertex/Cloud); usando Mascota Animada KALU.")

    res = render_animated_reel(
        script=script,
        product=product,
        output_mp4=output_mp4,
        cover_jpg=cover_jpg,
        background_path=background_path,
        seed=seed,
    )
    res["video_provider"] = "animated_mascot"
    return res
