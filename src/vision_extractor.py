"""Gemini Vision product & multi-product shelf extractor for Ferretería KALU."""
from __future__ import annotations

import base64
import json
import mimetypes
import os
import re
from pathlib import Path
from typing import Any

import requests

GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta"

PREFERRED_GEMINI_MODELS = [
    "gemini-3.8-flash",
    "gemini-3.6-flash",
    "gemini-3.5-flash-lite",
    "gemini-4-hydrogen",
    "gemini-3.1-flash-lite",
    "gemini-3-flash-preview",
    "gemini-2.5-flash-lite",
    "gemini-2.5-flash",
]

EXCLUDED_MODEL_TOKENS = (
    "tts",
    "embedding",
    "imagen",
    "veo",
    "audio",
    "transcribe",
    "live",
    "aqa",
    "bisheng",
    "robotics",
    "computer-use",
)

_DISCOVERED_MODELS_CACHE: list[str] | None = None

EXTRACTION_PROMPT = """Sos el director de catálogo y marketing digital de **Ferretería KALU** (Eldorado, Misiones, Argentina).
Analizá esta foto de mercadería. Puede mostrar UN solo producto o VARIOS productos colgados/exhibidos en góndola o tablero.

Tu tarea es identificar los productos vendibles claramente visibles (hasta 6 productos o líneas de producto distintas por foto, priorizando los más nítidos y centrales) y devolver un JSON estricto con este esquema:

{
  "is_multi_product": true/false,
  "products": [
    {
      "id_slug": "slug_en_minusculas_sin_acentos",
      "brand": "MARCA DEL PRODUCTO EN MAYUSCULAS",
      "title": "NOMBRE CORTO Y CLARO DEL PRODUCTO",
      "subtitle": "MEDIDA O ESPECIFICACION PRINCIPAL • USO",
      "bullets": [
        {"head": "TITULO CORTO", "desc": "Descripción clara de beneficio o dato técnico (sin precios)"},
        {"head": "TITULO CORTO 2", "desc": "Descripción corta"},
        {"head": "TITULO CORTO 3", "desc": "Descripción corta"},
        {"head": "TITULO CORTO 4", "desc": "Descripción corta"}
      ],
      "bbox": [ymin, xmin, ymax, xmax],
      "caption_ig": "Descripción llamativa y amigable para Post de Instagram con jerga argentina/misionera natural (Eldorado, Misiones): tuteo con 'vos', tono cercano de ferretería de barrio (ej: 'laburo', 'una masa', 're práctico', 'no te deja a gamba', 'de primera'), 2 o 3 emojis, características principales sin precios, cerrando con WhatsApp 3751-345909, '¡Tu consulta no molesta!' y 'Conseguilo en Ferretería KALU'.",
      "hashtags": ["#FerreteriaKALU", "#EldoradoMisiones", "#Misiones", "#Herramientas", "#Ferreteria"]
    }
  ]
}

REGLAS OBLIGATORIAS:
1. NUNCA incluyas precios, montos ni signos "$" en títulos, subtítulos, bullets ni captions. Solo producto y características.
2. IGNORÁ por completo etiquetas manuscritas internas de stock (ej. "6/1077", "6/1395"), carteles de matafuegos/extintores, y stickers o teléfonos de distribuidores externos (ej. "@fyh.distribuciones", "3743457881", "F&H").
3. Cada "bbox" debe estar en coordenadas normalizadas de 0 a 1000 [ymin, xmin, ymax, xmax] encuadrando lo mejor posible solo ese producto o familia de producto.
4. No inventes especificaciones técnicas si no se leen en el envase o no son propias del tipo de herramienta.
5. Para "caption_ig" (pensado para Posts de feed): usá jerga argentina y misionera amigable y natural manteniendo siempre un lenguaje profesional, técnico y respetuoso (sin exagerar ni usar vulgaridades/lunfardo grosero), hablándole de "vos" al vecino/laburante de Eldorado y Misiones ("Si estás metiendo mano en casa o en la obra...", "Una herramienta de alta resistencia...", "Te esperamos en Ferretería KALU", "¡Tu consulta no molesta!").
6. Devolvé entre 4 y 5 bullets por producto. Cada bullet "head" máximo 28 caracteres y "desc" máximo 65 caracteres.
"""


def _strip_forbidden(text: str, forbidden: list[str] | None = None) -> str:
    cleaned = text
    for term in (forbidden or ["fyh.distribuciones", "3743457881"]):
        cleaned = re.sub(re.escape(term), "", cleaned, flags=re.IGNORECASE)
    # Remove accidental price strings like $12.500 or ARS 5000
    cleaned = re.sub(r"(\$|ARS)\s*\d[\d.,]*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\bconciguelo\b", "conseguilo", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\bcompustos\b", "compuestos", cleaned, flags=re.IGNORECASE)
    return re.sub(r"\s{2,}", " ", cleaned).strip()


def _normalize_model_id(raw_name: str) -> str:
    name = raw_name.strip()
    if name.startswith("models/"):
        name = name[len("models/") :]
    return name


def list_available_gemini_models(api_key: str) -> list[str]:
    """Query Google AI Studio models available to this API key and return prioritized candidates."""
    global _DISCOVERED_MODELS_CACHE
    if _DISCOVERED_MODELS_CACHE is not None:
        return _DISCOVERED_MODELS_CACHE

    discovered: list[str] = []
    try:
        resp = requests.get(
            f"{GEMINI_API_BASE}/models",
            headers={"x-goog-api-key": api_key},
            params={"pageSize": 100},
            timeout=20,
        )
        if resp.status_code == 200:
            for item in resp.json().get("models", []):
                methods = item.get("supportedGenerationMethods", [])
                if "generateContent" not in methods:
                    continue
                mid = _normalize_model_id(str(item.get("name", "")))
                low = mid.lower()
                if not mid or any(tok in low for tok in EXCLUDED_MODEL_TOKENS):
                    continue
                if "gemini" in low or "gemma-4" in low:
                    discovered.append(mid)
    except Exception as exc:
        print(f"Aviso al listar modelos Gemini: {exc}")

    ordered: list[str] = []
    seen: set[str] = set()
    # 1. Preferred models that exist in discovered (or all preferred if discovery returned empty)
    if discovered:
        disc_set = set(discovered)
        for m in PREFERRED_GEMINI_MODELS:
            if m in disc_set and m not in seen:
                ordered.append(m)
                seen.add(m)
        # 2. Other flash / hydrogen / general models from discovery
        for m in discovered:
            low = m.lower()
            if m not in seen and ("flash" in low or "hydrogen" in low):
                ordered.append(m)
                seen.add(m)
        for m in discovered:
            if m not in seen:
                ordered.append(m)
                seen.add(m)
    else:
        ordered = list(PREFERRED_GEMINI_MODELS)

    _DISCOVERED_MODELS_CACHE = ordered
    return ordered


def _parse_json_response(raw_text: str) -> dict[str, Any]:
    txt = raw_text.strip()
    if txt.startswith("```"):
        txt = re.sub(r"^```(?:json)?\s*", "", txt)
        txt = re.sub(r"\s*```$", "", txt).strip()
    return json.loads(txt)


def call_gemini_json(parts: list[dict[str, Any]], api_key: str | None = None) -> dict[str, Any]:
    """Call Gemini generateContent across active models with automatic 404/429/503 fallback."""
    key = (api_key or os.environ.get("GEMINI_API_KEY", "")).strip()
    if not key:
        raise RuntimeError(
            "GEMINI_API_KEY no está configurada. Necesaria para detectar productos y procesar correcciones."
        )

    candidates = list_available_gemini_models(key)
    payload = {
        "contents": [{"parts": parts}],
        "generationConfig": {
            "responseMimeType": "application/json",
        },
    }

    errors: list[str] = []
    for model_id in candidates:
        url = f"{GEMINI_API_BASE}/models/{model_id}:generateContent"
        try:
            resp = requests.post(
                url,
                headers={"Content-Type": "application/json", "x-goog-api-key": key},
                json=payload,
                timeout=180,
            )
        except requests.exceptions.RequestException as exc:
            errors.append(f"{model_id} -> {type(exc).__name__}: {exc}")
            print(f"Modelo {model_id} dio error/timeout ({type(exc).__name__}), probando siguiente...")
            continue

        if resp.status_code == 200:
            print(f"Gemini OK using model: {model_id}")
            data = resp.json()
            text = data["candidates"][0]["content"]["parts"][0]["text"]
            return _parse_json_response(text)

        short_msg = resp.text[:220].replace("\n", " ")
        errors.append(f"{model_id} -> HTTP {resp.status_code}: {short_msg}")
        if resp.status_code in (400, 403, 404, 429, 500, 503):
            print(f"Modelo {model_id} falló (HTTP {resp.status_code}), probando siguiente...")
            continue
        resp.raise_for_status()

    raise RuntimeError(
        "Ningún modelo de Gemini respondió con éxito. Intentados:\n" + "\n".join(errors[-5:])
    )


def extract_products_from_image(
    image_path: Path | str,
    api_key: str | None = None,
) -> list[dict[str, Any]]:
    path = Path(image_path)
    mime, _ = mimetypes.guess_type(path.name)
    if not mime:
        mime = "image/jpeg"
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")

    parsed = call_gemini_json(
        [
            {"text": EXTRACTION_PROMPT},
            {"inline_data": {"mime_type": mime, "data": b64}},
        ],
        api_key=api_key,
    )

    products = parsed.get("products", [])
    sanitized: list[dict[str, Any]] = []
    for item in products:
        slug = re.sub(r"[^a-z0-9_]+", "_", str(item.get("id_slug", "producto")).lower()).strip("_")
        bullets = []
        for b in item.get("bullets", [])[:5]:
            bullets.append(
                {
                    "head": _strip_forbidden(str(b.get("head", ""))),
                    "desc": _strip_forbidden(str(b.get("desc", ""))),
                }
            )
        sanitized.append(
            {
                "id": slug or "producto_kalu",
                "brand": _strip_forbidden(str(item.get("brand", "KALU SELECCIÓN"))).upper(),
                "title": _strip_forbidden(str(item.get("title", "PRODUCTO DE FERRETERÍA"))).upper(),
                "subtitle": _strip_forbidden(str(item.get("subtitle", ""))).upper(),
                "bullets": bullets,
                "bbox": item.get("bbox"),
                "caption_ig": _strip_forbidden(str(item.get("caption_ig", ""))),
                "hashtags": item.get("hashtags", ["#FerreteriaKALU", "#Herramientas"]),
            }
        )
    return sanitized
