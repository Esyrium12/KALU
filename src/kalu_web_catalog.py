"""Live catalog fetcher from ferreteriakalu.com.ar (separate from Drive Instagram catalog)."""
from __future__ import annotations

import re
import urllib.parse
from pathlib import Path
from typing import Any

import requests

KALU_WEB_URL = "https://ferreteriakalu.com.ar"

# Curated rich items based on ferreteriakalu.com.ar products with studio cutouts in assets/shorts_cutouts/
CURATED_WEB_SHORTS_ITEMS: list[dict[str, Any]] = [
    {
        "id": "shorts_arco_ceramicos",
        "brand": "KALU PRO",
        "title": "ARCO ELEVADOR Y CUÑAS PARA CERÁMICOS",
        "subtitle": "NIVELACIÓN PERFECTA SIN DIENTES EN PISOS Y PAREDES",
        "cutout_path": "assets/shorts_cutouts/shorts_arco_ceramicos.png",
        "bullets": [
            {"head": "CERO DESNIVELES", "desc": "ALINEA BORDES DE PORCELANATOS Y CERÁMICOS"},
            {"head": "CUÑA REUTILIZABLE", "desc": "AJUSTE FIRME CON PINZA O A MANO"},
            {"head": "STOCK EN KALU", "desc": "DISPONIBLE EN FERRETERIAKALU.COM.AR"},
        ],
    },
    {
        "id": "shorts_tarugo_nylon_8mm",
        "brand": "KALU FIJACIONES",
        "title": "TARUGO NYLON CON TOPE 8MM Y TORNILLO",
        "subtitle": "FIJACIÓN SEGURA EN PARED SIN QUE GIRE NI SE SALGA",
        "cutout_path": "assets/shorts_cutouts/shorts_tarugo_nylon_8mm.png",
        "bullets": [
            {"head": "TOPE ANTIRROTACIÓN", "desc": "NO SE HUNDE DENTRO DEL LADRILLO HUECO"},
            {"head": "NYLON DE ALTA DENSIDAD", "desc": "EXPANSIÓN PAREJA Y FIRME AL AJUSTAR"},
            {"head": "MEDIDA EXACTA 8MM", "desc": "IDEAL PARA MÉNSULAS, ESTANTES Y MUEBLES"},
        ],
    },
    {
        "id": "shorts_remache_pop_4x10",
        "brand": "KALU BULONERÍA",
        "title": "REMACHE CABEZA ALOMADA 4X10 Y REMACHADORA",
        "subtitle": "UNIÓN FIRME EN CHAPA, ALUMINIO Y PERFILES EN SEGUNDOS",
        "cutout_path": "assets/shorts_cutouts/shorts_remache_pop_4x10.png",
        "bullets": [
            {"head": "NO SE AFLOJA", "desc": "RESISTE VIBRACIONES DONDE EL TORNILLO FALLA"},
            {"head": "DESDE UN SOLO LADO", "desc": "FIJA PERFILES CIEGOS SIN ACCESO TRASERO"},
            {"head": "ALUMINIO 4X10MM", "desc": "TERMINACIÓN PROLIJA Y RESISTENTE A ÓXIDO"},
        ],
    },
    {
        "id": "shorts_fix_vs_drywall",
        "brand": "KALU TORNILLERÍA",
        "title": "TORNILLO FIX MADERA VS TORNILLO DRYWALL",
        "subtitle": "¿CUÁL ELEGIR PARA CADA TRABAJO SIN QUE SE QUIEBRE?",
        "cutout_path": "assets/shorts_cutouts/shorts_fix_vs_drywall.png",
        "bullets": [
            {"head": "FIX DORADO", "desc": "PARA MADERA, MELAMINA Y TARUGOS CON MAYOR TORQUE"},
            {"head": "DRYWALL NEGRO", "desc": "PUNTA AGUJA IDEAL PARA PLACAS DE YESO Y PERFILES"},
            {"head": "ELECCIÓN EXACTA", "desc": "EVITA QUEBRAR CABEZAS O BARRER ROSCAS"},
        ],
    },
    {
        "id": "shorts_union_doble_ppn",
        "brand": "KALU SANITARIOS",
        "title": "UNIÓN DOBLE CON JUNTA 1/2 PULGADA PPN",
        "subtitle": "REPARÁ PÉRDIDAS DE AGUA SIN CORTAR CAÑOS NI SOLDAR",
        "cutout_path": "assets/shorts_cutouts/shorts_union_doble_ppn.png",
        "bullets": [
            {"head": "O-RING HERMÉTICO", "desc": "SELLA AL INSTANTE SIN GOTEO NI FUGAS"},
            {"head": "DESARMABLE 1/2\"", "desc": "PERMITE DESMONTAR BOMBAS O TERMOTANQUES"},
            {"head": "POLIPROPILENO PPN", "desc": "RESISTENTE A PRESIÓN Y CORROSIÓN"},
        ],
    },
]


def fetch_web_products(timeout: int = 10) -> list[dict[str, str]]:
    """Fetch product titles, codes & real product image URLs from ferreteriakalu.com.ar."""
    try:
        resp = requests.get(KALU_WEB_URL, timeout=timeout)
        if resp.status_code != 200:
            return []
        articles = re.findall(r"<article\b[^>]*>.*?</article>", resp.text, flags=re.DOTALL | re.IGNORECASE)
        seen: set[str] = set()
        items: list[dict[str, str]] = []
        for art in articles:
            wa_m = re.search(r"https://wa\.me/5493751345909\?text=([^\"'&]+)", art)
            if not wa_m:
                continue
            txt = urllib.parse.unquote(wa_m.group(1))
            m = re.search(r"•\s*(.+?)\s*\(cód\.\s*([^)]+)\)", txt)
            if not m:
                continue
            name = m.group(1).strip()
            code = m.group(2).strip()
            key = name.lower()
            if key in seen:
                continue
            seen.add(key)
            img_m = re.search(
                r'<img[^>]+src="(https://[^"]*supabase\.co/storage/v1/object/public/productos/[^"]+)"',
                art,
            )
            image_url = img_m.group(1).strip() if img_m else ""
            items.append(
                {
                    "code": code,
                    "title": name.upper(),
                    "image_url": image_url,
                    "source": KALU_WEB_URL,
                }
            )
        return items
    except Exception:
        return []


def ensure_web_product_cutout(
    product: dict[str, Any],
    dest_dir: Path | str = "assets/shorts_cutouts",
    timeout: int = 15,
) -> str | None:
    """Download the real web product image from ferreteriakalu.com.ar and create a clean transparent cutout."""
    existing = str(product.get("cutout_path") or "").strip()
    if existing and Path(existing).exists():
        return existing

    image_url = str(product.get("image_url") or "").strip()
    if not image_url:
        return None

    slug = re.sub(r"[^a-z0-9]+", "_", str(product.get("title") or "producto").lower()).strip("_")[:48]
    out_dir = Path(dest_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"web_{slug}.png"
    if out_path.exists():
        return str(out_path)

    try:
        resp = requests.get(image_url, timeout=timeout)
        if resp.status_code != 200 or not resp.content:
            return None
        import io
        import numpy as np
        from collections import deque
        from PIL import Image

        im = Image.open(io.BytesIO(resp.content)).convert("RGBA")
        if max(im.size) < 600:
            scale = 800 / max(im.size)
            im = im.resize((int(im.width * scale), int(im.height * scale)), Image.Resampling.LANCZOS)

        arr = np.array(im, dtype=np.float32)
        h, w = arr.shape[:2]
        bg = np.array([255.0, 255.0, 255.0], dtype=np.float32)
        dist = np.sqrt(np.sum((arr[:, :, :3] - bg) ** 2, axis=2))
        tol, soft = 18.0, 12.0
        visited = np.zeros((h, w), dtype=bool)
        q: deque[tuple[int, int]] = deque()
        for x in range(w):
            for y in (0, h - 1):
                if dist[y, x] <= tol + soft and not visited[y, x]:
                    visited[y, x] = True
                    q.append((y, x))
        for y in range(h):
            for x in (0, w - 1):
                if dist[y, x] <= tol + soft and not visited[y, x]:
                    visited[y, x] = True
                    q.append((y, x))
        while q:
            cy, cx = q.popleft()
            for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx]:
                    if dist[ny, nx] <= tol + soft:
                        visited[ny, nx] = True
                        q.append((ny, nx))
        alpha = arr[:, :, 3].copy()
        bg_hard = visited & (dist <= tol)
        bg_soft = visited & (dist > tol) & (dist <= tol + soft)
        alpha[bg_hard] = 0.0
        alpha[bg_soft] = np.clip(((dist[bg_soft] - tol) / soft) * 255.0, 0.0, 255.0)
        arr[:, :, 3] = alpha
        cut_im = Image.fromarray(arr.astype(np.uint8), "RGBA")

        bbox = cut_im.getbbox()
        if bbox:
            cut_im = cut_im.crop(bbox)
        cut_im.save(out_path)
        return str(out_path)
    except Exception:
        return None

