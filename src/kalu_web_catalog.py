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
    """Fetch product titles & codes directly from ferreteriakalu.com.ar WhatsApp catalog links."""
    try:
        resp = requests.get(KALU_WEB_URL, timeout=timeout)
        if resp.status_code != 200:
            return []
        wa_links = re.findall(r"https://wa\.me/5493751345909\?text=([^\"'&]+)", resp.text)
        seen: set[str] = set()
        items: list[dict[str, str]] = []
        for raw in wa_links:
            txt = urllib.parse.unquote(raw)
            m = re.search(r"•\s*(.+?)\s*\(cód\.\s*([^)]+)\)", txt)
            if not m:
                continue
            name = m.group(1).strip()
            code = m.group(2).strip()
            key = name.lower()
            if key in seen:
                continue
            seen.add(key)
            items.append({"code": code, "title": name.upper(), "source": KALU_WEB_URL})
        return items
    except Exception:
        return []
