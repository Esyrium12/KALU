"""HTML/CSS -> PNG renderer using Playwright Chromium for Ferretería KALU."""
from __future__ import annotations

import base64
import html
import json
import os
import shutil
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
BRAND_DIR = ROOT_DIR / "brand"
TEMPLATES_DIR = ROOT_DIR / "templates"

VARIANT_FILES = {
    "A": "variant_a_diagonal.html",
    "B": "variant_b_dark_taller.html",
    "C": "variant_c_ficha_tecnica.html",
    "D": "variant_d_story_impacto.html",
}

FORMAT_DIMENSIONS = {
    "post": (1080, 1350),
    "story": (1080, 1920),
}

_FONT_CSS_CACHE: str | None = None


def load_brand_config() -> dict[str, Any]:
    with open(BRAND_DIR / "brand_config.json", "r", encoding="utf-8") as f:
        return json.load(f)


def _to_data_uri(path: Path, mime: str) -> str:
    raw = path.read_bytes()
    b64 = base64.b64encode(raw).decode("ascii")
    return f"data:{mime};base64,{b64}"


def build_font_css() -> str:
    global _FONT_CSS_CACHE
    if _FONT_CSS_CACHE is not None:
        return _FONT_CSS_CACHE

    fonts_dir = BRAND_DIR / "fonts"
    weights = [
        (500, "Montserrat-Medium.ttf"),
        (600, "Montserrat-SemiBold.ttf"),
        (700, "Montserrat-Bold.ttf"),
        (800, "Montserrat-ExtraBold.ttf"),
        (900, "Montserrat-Black.ttf"),
    ]
    rules = []
    for weight, filename in weights:
        fpath = fonts_dir / filename
        if not fpath.exists():
            otf = fonts_dir / filename.replace(".ttf", ".otf")
            if otf.exists():
                fpath = otf
        if fpath.exists():
            fmt = "opentype" if fpath.suffix == ".otf" else "truetype"
            mime = "font/otf" if fpath.suffix == ".otf" else "font/ttf"
            data_uri = _to_data_uri(fpath, mime)
            rules.append(
                f"@font-face {{\n"
                f"  font-family: 'Montserrat';\n"
                f"  src: url('{data_uri}') format('{fmt}');\n"
                f"  font-weight: {weight};\n"
                f"  font-style: normal;\n"
                f"}}"
            )
    _FONT_CSS_CACHE = "\n".join(rules)
    return _FONT_CSS_CACHE


def _build_bullets_html(bullets: list[dict[str, str]], variant: str, fmt: str) -> str:
    max_bullets = 5 if variant == "A" and fmt == "story" else (4 if variant in ("B", "C") else (4 if variant == "D" else 5))
    selected = bullets[:max_bullets]
    is_grid = variant in ("B", "C") and not (variant == "B" and fmt == "story")
    parts = []
    check_svg = '<svg viewBox="0 0 24 24"><polyline points="20 6 9 17 4 12"></polyline></svg>'
    for idx, b in enumerate(selected):
        head = html.escape(str(b.get("head", "")).strip())
        desc = html.escape(str(b.get("desc", "")).strip())
        extra_cls = ""
        if is_grid and len(selected) % 2 == 1 and idx == len(selected) - 1:
            extra_cls = " full-span"
        parts.append(
            f'<div class="bullet-card{extra_cls}">\n'
            f'  <div class="bullet-icon">{check_svg}</div>\n'
            f'  <div class="bullet-copy">\n'
            f'    <div class="bullet-head">{head}</div>\n'
            f'    <div class="bullet-desc">{desc}</div>\n'
            f'  </div>\n'
            f'</div>'
        )
    return "\n".join(parts)


def _resolve_chrome_executable() -> str | None:
    for candidate in (
        os.environ.get("CHROME_EXECUTABLE"),
        shutil.which("google-chrome"),
        shutil.which("chromium"),
        shutil.which("chromium-browser"),
    ):
        if candidate and Path(candidate).exists():
            return candidate
    return None


def render_html(
    product: dict[str, Any],
    variant: str,
    fmt: str,
    product_image_path: Path,
    brand_cfg: dict[str, Any] | None = None,
) -> str:
    if variant not in VARIANT_FILES:
        raise ValueError(f"Unknown template variant: {variant}")
    if fmt not in FORMAT_DIMENSIONS:
        raise ValueError(f"Unknown format: {fmt}")

    cfg = brand_cfg or load_brand_config()
    tpl = (TEMPLATES_DIR / VARIANT_FILES[variant]).read_text(encoding="utf-8")

    logo_path = ROOT_DIR / cfg["assets"]["logo"]
    logo_uri = _to_data_uri(logo_path, "image/png")

    ext = product_image_path.suffix.lower().lstrip(".")
    mime = "image/png" if ext == "png" else f"image/{'jpeg' if ext in ('jpg', 'jpeg') else ext}"
    product_uri = _to_data_uri(product_image_path, mime)

    bullets = product.get("bullets", [])
    bullets_html = _build_bullets_html(bullets, variant, fmt)

    replacements = {
        "{{FONT_CSS}}": build_font_css(),
        "{{FORMAT}}": fmt,
        "{{BRAND}}": html.escape(str(product.get("brand", "KALU SELECCIÓN")).strip()),
        "{{TITLE}}": html.escape(str(product.get("title", "")).strip()),
        "{{SUBTITLE}}": html.escape(str(product.get("subtitle", "")).strip()),
        "{{BULLETS_HTML}}": bullets_html,
        "{{LOGO_DATA_URI}}": logo_uri,
        "{{PRODUCT_DATA_URI}}": product_uri,
        "{{WHATSAPP}}": html.escape(cfg["whatsapp"]),
        "{{SLOGAN}}": html.escape(cfg["slogan"]),
        "{{CTA_TEXT}}": html.escape(cfg["cta_text"]),
    }
    for k, v in replacements.items():
        tpl = tpl.replace(k, v)
    return tpl


def render_batch(jobs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """
    Each job dict has:
      - product: dict
      - variant: 'A'|'B'|'C'|'D'
      - format: 'post'|'story'
      - cutout_path: Path | str
      - output_path: Path | str
    """
    cfg = load_brand_config()
    exe = _resolve_chrome_executable()
    results: list[dict[str, Any]] = []

    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        launch_kwargs: dict[str, Any] = {"args": ["--no-sandbox", "--disable-dev-shm-usage"]}
        if exe:
            launch_kwargs["executable_path"] = exe
        browser = p.chromium.launch(**launch_kwargs)
        try:
            for job in jobs:
                variant = job["variant"]
                fmt = job["format"]
                width, height = FORMAT_DIMENSIONS[fmt]
                cutout_path = Path(job["cutout_path"])
                output_path = Path(job["output_path"])
                output_path.parent.mkdir(parents=True, exist_ok=True)

                html_content = render_html(job["product"], variant, fmt, cutout_path, cfg)
                page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=1)
                page.set_content(html_content, wait_until="load")
                page.evaluate("() => document.fonts.ready")

                # Check vertical overflow and auto-compact slightly if needed
                overflow = page.evaluate(
                    """() => {
                        const c = document.querySelector('.content') || document.querySelector('.canvas');
                        const b = document.body;
                        return {
                            bodyScroll: b.scrollHeight,
                            bodyClient: b.clientHeight,
                            contentScroll: c ? c.scrollHeight : 0,
                            contentClient: c ? c.clientHeight : 0
                        };
                    }"""
                )
                if overflow["contentScroll"] > overflow["contentClient"] + 4:
                    page.evaluate(
                        """() => {
                            const t = document.querySelector('.product-title');
                            if (t) t.style.fontSize = '38px';
                            document.querySelectorAll('.bullet-card').forEach(el => {
                                el.style.padding = '9px 14px';
                            });
                            document.querySelectorAll('.bullet-head').forEach(el => {
                                el.style.fontSize = '15px';
                            });
                            document.querySelectorAll('.bullet-desc').forEach(el => {
                                el.style.fontSize = '13px';
                            });
                        }"""
                    )

                page.screenshot(path=str(output_path), type="png")
                page.close()
                results.append(
                    {
                        "output_path": str(output_path),
                        "variant": variant,
                        "format": fmt,
                        "width": width,
                        "height": height,
                        "overflow": overflow,
                    }
                )
        finally:
            browser.close()
    return results
