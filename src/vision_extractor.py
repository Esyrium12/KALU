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

GEMINI_ENDPOINT = (
    "https://generativelanguage.googleapis.com/v1beta/models/"
    "gemini-2.5-flash:generateContent"
)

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
      "caption_ig": "Texto atractivo para Instagram en español argentino (tuteo con 'vos', sin precios, invitando a consultar al WhatsApp 3751-345909).",
      "hashtags": ["#FerreteriaKALU", "#Herramientas", "#Ferreteria", "#Misiones"]
    }
  ]
}

REGLAS OBLIGATORIAS:
1. NUNCA incluyas precios, montos ni signos "$" en títulos, subtítulos, bullets ni captions. Solo producto y características.
2. IGNORÁ por completo etiquetas manuscritas internas de stock (ej. "6/1077", "6/1395"), carteles de matafuegos/extintores, y stickers o teléfonos de distribuidores externos (ej. "@fyh.distribuciones", "3743457881", "F&H").
3. Cada "bbox" debe estar en coordenadas normalizadas de 0 a 1000 [ymin, xmin, ymax, xmax] encuadrando lo mejor posible solo ese producto o familia de producto.
4. No inventes especificaciones técnicas si no se leen en el envase o no son propias del tipo de herramienta.
5. Español argentino natural: "Conseguilo", "necesitás", "escribinos", "Tu consulta no molesta".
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


def extract_products_from_image(
    image_path: Path | str,
    api_key: str | None = None,
) -> list[dict[str, Any]]:
    key = api_key or os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        raise RuntimeError(
            "GEMINI_API_KEY no está configurada. Necesaria para detectar productos nuevos en fotos."
        )

    path = Path(image_path)
    mime, _ = mimetypes.guess_type(path.name)
    if not mime:
        mime = "image/jpeg"
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")

    payload = {
        "contents": [
            {
                "parts": [
                    {"text": EXTRACTION_PROMPT},
                    {"inline_data": {"mime_type": mime, "data": b64}},
                ]
            }
        ],
        "generationConfig": {
            "temperature": 0.2,
            "responseMimeType": "application/json",
        },
    }

    resp = requests.post(
        f"{GEMINI_ENDPOINT}?key={key}",
        json=payload,
        timeout=90,
    )
    resp.raise_for_status()
    data = resp.json()
    text = data["candidates"][0]["content"]["parts"][0]["text"]
    parsed = json.loads(text)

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
