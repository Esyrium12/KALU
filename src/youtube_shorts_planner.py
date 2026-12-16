"""YouTube Shorts planner & script generator (5 themes Mon-Fri, generated every Friday)."""
from __future__ import annotations

import datetime as dt
import os
import random
import re
from pathlib import Path
from typing import Any

from kalu_web_catalog import CURATED_WEB_SHORTS_ITEMS, ensure_web_product_cutout, fetch_web_products
from reel_planner import _normalize_script, _short_phrase, _strip_pillow_emojis, _strip_reel_banned_phrases
from vision_extractor import _strip_forbidden, call_gemini_json
from weekly_planner import ARG_TZ, WEEKDAY_LABELS_ES, next_monday_arg

_YT_FORBIDDEN_RE = re.compile(
    r"(?:por\s+|al\s+)?(?:whatsapp|cel(?:ular)?|tel[eé]fono)?[\s:]*3751[\s\-]*34[\s\-]*59[\s\-]*09"
    r"|\b(?:eldorado|misiones|whatsapp)\b"
    r"|(?:https?://)?ferreteriakalu(?:\.com\.ar)?",
    re.IGNORECASE,
)


def _strip_youtube_forbidden(text: str) -> str:
    out = _strip_reel_banned_phrases(str(text or ""), strip_trailing_esperamos=True)
    out = _YT_FORBIDDEN_RE.sub("", out)
    out = re.sub(r"[ \t]*[,·;:\-]+(?=[.!?\n]|$)", "", out)
    out = re.sub(r"[ \t]{2,}", " ", out)
    out = re.sub(r"\s+([.,!?])", r"\1", out)
    return out.strip()


SHORTS_THEMES: list[dict[str, Any]] = [
    {
        "id": "paso_a_paso",
        "label": "Paso a paso de ferretería",
        "hook_badge": "PASO A PASO",
        "visual_model": "tutorial_cards",
        "mood": "upbeat",
        "prompt_focus": "Explicá en 3 pasos claros, dinámicos y entretenidos cómo usar este elemento de ferretería para lograr un resultado profesional sin errores.",
    },
    {
        "id": "mito_vs_realidad",
        "label": "Mito vs Realidad",
        "hook_badge": "MITO VS REALIDAD",
        "visual_model": "mito_realidad",
        "mood": "curious",
        "prompt_focus": "Derribá un mito muy común de taller o del hogar con un giro entretenido y explicá la realidad técnica con este producto.",
    },
    {
        "id": "dato_curioso",
        "label": "Dato curioso de ferretería",
        "hook_badge": "DATO CURIOSO",
        "visual_model": "blueprint_curioso",
        "mood": "curious",
        "prompt_focus": "Contá un dato curioso llamativo sobre por qué existe o cómo funciona este elemento de ferretería y sorprendé en los primeros 3 segundos.",
    },
    {
        "id": "que_es_mejor",
        "label": "¿Qué es mejor para: esto o esto?",
        "hook_badge": "ESTO O ESTO",
        "visual_model": "mito_realidad",
        "mood": "curious",
        "prompt_focus": "Compará dos opciones típicas de ferretería (esto vs esto) explicando cuándo conviene cada una para no dañar materiales ni perder tiempo.",
    },
    {
        "id": "como_reparar",
        "label": "Cómo reparar cosas cotidianas",
        "hook_badge": "CÓMO REPARAR",
        "visual_model": "tutorial_cards",
        "mood": "upbeat",
        "prompt_focus": "Mostrá cómo resolver una reparación cotidiana del hogar (pérdidas de agua, fijaciones flojas, instalaciones) paso a paso de forma práctica.",
    },
]

SHORTS_WEEKDAYS = [0, 1, 2, 3, 4]  # Lunes a Viernes (1 Short por día = 5 por semana)
SHORTS_SUGGESTED_HOUR = "12:30 hs"


def _apply_youtube_cleanup(script: dict[str, Any]) -> dict[str, Any]:
    script["platform"] = "youtube_shorts"
    for sc in script.get("scenes", []):
        sc["narration"] = _strip_youtube_forbidden(sc.get("narration", ""))
        sc["headline"] = _strip_youtube_forbidden(sc.get("headline", ""))[:38]
        sc["sub_badge"] = _strip_youtube_forbidden(sc.get("sub_badge", ""))[:42]
    return script


def _fallback_short_script(theme: dict[str, Any], product: dict[str, Any]) -> dict[str, Any]:
    tid = theme["id"]
    title = _short_phrase(product.get("title", "HERRAMIENTA DE FERRETERÍA"), 42)
    bullets = product.get("bullets") or []
    b1 = _short_phrase(bullets[0]["desc"] if len(bullets) > 0 else "Rendimiento firme y terminación pareja", 56)
    b2 = _short_phrase(bullets[1]["desc"] if len(bullets) > 1 else "Material resistente para uso intensivo", 52)

    if tid == "paso_a_paso":
        scenes = [
            {
                "pose": "saludo",
                "narration": f"¿Colocando cerámicos o porcelanatos en casa? Así se evita el molesto desnivel usando {title.lower()}.",
                "headline": "NIVELACIÓN PERFECTA",
                "sub_badge": "PASO A PASO · FERRETERÍA KALU",
                "visual_cue": "intro_product",
                "sfx": "whoosh",
            },
            {
                "pose": "mostrando",
                "narration": "Primer paso: colocá el arco elevador debajo del borde del cerámico recién apoyado sobre el adhesivo.",
                "headline": "PASO 1 · UBICAR EL ARCO",
                "sub_badge": "BASE FIRME BAJO LA PLACA",
                "visual_cue": "angle_gauge",
                "sfx": "pop",
            },
            {
                "pose": "explicando",
                "narration": f"Segundo paso: insertá la cuña naranja hasta emparejar ambas placas. {b1}.",
                "headline": "PASO 2 · AJUSTAR LA CUÑA",
                "sub_badge": "ALINEACIÓN EXACTA AL INSTANTE",
                "visual_cue": "wall_pass",
                "sfx": "clank",
            },
            {
                "pose": "sorprendido",
                "narration": "Tercer paso: cuando fragua el pegamento, un golpe lateral suave retira el arco y deja la junta limpia.",
                "headline": "PASO 3 · RETIRO LIMPIO",
                "sub_badge": "CUÑAS REUTILIZABLES",
                "visual_cue": "checklist_3",
                "sfx": "ding",
            },
            {
                "pose": "mostrando",
                "narration": f"Lográ un acabado profesional en pisos y revestimientos: {b2.lower()}.",
                "headline": "ACABADO PROFESIONAL",
                "sub_badge": "PISOS Y REVESTIMIENTOS PRO",
                "visual_cue": "product_chips",
                "sfx": "pop",
            },
            {
                "pose": "cta",
                "narration": "Con este paso a paso trabajás más rápido, evitás errores comunes y lográs un acabado profesional.",
                "headline": "TRABAJO PROLIJO",
                "sub_badge": "CONSEJO PRÁCTICO DE OBRA",
                "visual_cue": "cta_editorial",
                "sfx": "whoosh",
            },
        ]
        yt_title = "Cómo nivelar cerámicos SIN desniveles paso a paso #Shorts"
    elif tid == "mito_vs_realidad":
        scenes = [
            {
                "pose": "sorprendido",
                "narration": "¿Cualquier tarugo sirve igual para colgar un estante pesado? Atención con ese mito de ferretería.",
                "headline": "¿CUALQUIER TARUGO SIRVE?",
                "sub_badge": "MITO VS REALIDAD · KALU",
                "visual_cue": "split_hook",
                "sfx": "whoosh",
            },
            {
                "pose": "explicando",
                "narration": "Muchos colocan tarugos comunes sin tope en ladrillo hueco y terminan girando adentro de la pared.",
                "headline": "EL ERROR MÁS COMÚN",
                "sub_badge": "SIN TOPE SE HUNDE Y GIRA",
                "visual_cue": "myth_stamp",
                "sfx": "stamp",
            },
            {
                "pose": "mostrando",
                "narration": f"La realidad técnica: el {title.lower()} traba en el borde y expande parejo al ajustar.",
                "headline": "FIJACIÓN CON TOPE 8MM",
                "sub_badge": "NYLON DE ALTA DENSIDAD",
                "visual_cue": "radar_wipe",
                "sfx": "ding",
            },
            {
                "pose": "explicando",
                "narration": f"Comparado con opciones económicas de plástico rígido, {b1.lower()} y soporta mucha más carga.",
                "headline": "NYLON VS PLÁSTICO RÍGIDO",
                "sub_badge": "AGARRE SEGURO Y DURADERO",
                "visual_cue": "savings_bars",
                "sfx": "pop",
            },
            {
                "pose": "mostrando",
                "narration": f"Elegí siempre la mecha exacta de ocho milímetros y el tornillo correcto: {b2.lower()}.",
                "headline": "MECHA Y TORNILLO EXACTOS",
                "sub_badge": "FIJACIÓN SEGURA",
                "visual_cue": "bulb_spotlight",
                "sfx": "ding",
            },
            {
                "pose": "cta",
                "narration": "Elegir el material correcto desde el principio te ahorra tiempo, esfuerzo y reparaciones futuras.",
                "headline": "ELEGÍ CON CRITERIO",
                "sub_badge": "MITO DERRIBADO EN OBRA",
                "visual_cue": "cta_myth",
                "sfx": "whoosh",
            },
        ]
        yt_title = "Mito vs Realidad: ¿Cualquier tarugo aguanta peso? #Shorts"
    elif tid == "dato_curioso":
        scenes = [
            {
                "pose": "sorprendido",
                "narration": "¿Sabías que los remaches ciegos nacieron para armar aviones donde no se podía sujetar desde atrás?",
                "headline": "EL SECRETO DEL REMACHE",
                "sub_badge": "DATO CURIOSO · FERRETERÍA KALU",
                "visual_cue": "wave_hook",
                "sfx": "whoosh",
            },
            {
                "pose": "explicando",
                "narration": "A diferencia de un tornillo que puede aflojarse con vibraciones, el remache expande su cuerpo por dentro.",
                "headline": "UNIÓN PERMANENTE",
                "sub_badge": "RESISTENCIA A VIBRACIONES",
                "visual_cue": "race_bars",
                "sfx": "pop",
            },
            {
                "pose": "mostrando",
                "narration": f"Con la remachadora manual y este {title.lower()}, fijás chapas y perfiles desde un solo lado.",
                "headline": "FIJACIÓN EN SEGUNDOS",
                "sub_badge": "SIN ACCESO TRASERO",
                "visual_cue": "circuit_leak",
                "sfx": "clank",
            },
            {
                "pose": "explicando",
                "narration": "Al accionar la pinza, el clavo interno tracciona, deforma el aluminio y se corta al punto exacto.",
                "headline": "CORTE EN EL PUNTO EXACTO",
                "sub_badge": "MEDIDA 4X10 MILÍMETROS",
                "visual_cue": "callout_pin",
                "sfx": "ding",
            },
            {
                "pose": "mostrando",
                "narration": f"Ideal para zinguería, portones y herrería liviana: {b1.lower()}.",
                "headline": "ALUMINIO ANTICORROSIÓN",
                "sub_badge": "UNIÓN FIRME Y DURADERA",
                "visual_cue": "spec_cards",
                "sfx": "pop",
            },
            {
                "pose": "cta",
                "narration": "Cada detalle técnico de una herramienta está pensado para darte precisión y seguridad al trabajar.",
                "headline": "PRECISIÓN TÉCNICA",
                "sub_badge": "DATO CLAVE DE FERRETERÍA",
                "visual_cue": "cta_badge",
                "sfx": "whoosh",
            },
        ]
        yt_title = "¿Por qué el remache pop NO se afloja como un tornillo? #Shorts"
    elif tid == "que_es_mejor":
        scenes = [
            {
                "pose": "sorprendido",
                "narration": "¿Tornillo dorado Fix o tornillo negro Drywall? Usar el equivocado puede quebrar la cabeza en plena obra.",
                "headline": "¿FIX O DRYWALL?",
                "sub_badge": "QUÉ ES MEJOR · ESTO O ESTO",
                "visual_cue": "split_hook",
                "sfx": "whoosh",
            },
            {
                "pose": "explicando",
                "narration": "El tornillo negro Drywall está pensado para placas de yeso; en madera dura puede partirse por torque.",
                "headline": "NO USES DRYWALL EN MADERAS",
                "sub_badge": "RIESGO DE QUIEBRE POR TORQUE",
                "visual_cue": "myth_stamp",
                "sfx": "stamp",
            },
            {
                "pose": "mostrando",
                "narration": "El tornillo Fix dorado tiene acero tratado para carpintería, melamina, bisagras y tarugos exigentes.",
                "headline": "FIX DORADO PARA MADERA",
                "sub_badge": "MAYOR RESISTENCIA AL TORQUE",
                "visual_cue": "radar_wipe",
                "sfx": "ding",
            },
            {
                "pose": "explicando",
                "narration": "Cada uno rinde al ciento por ciento en su material: Drywall en durlock y perfiles; Fix en madera y fijaciones.",
                "headline": "CADA TORNILLO EN SU LUGAR",
                "sub_badge": "RENDIMIENTO PROFESIONAL",
                "visual_cue": "savings_bars",
                "sfx": "pop",
            },
            {
                "pose": "mostrando",
                "narration": f"Elegir el tornillo correcto evita roturas y asegura el proyecto: {b1.lower()}.",
                "headline": "ELECCIÓN EXACTA",
                "sub_badge": "CALIDAD EN CADA ROSCA",
                "visual_cue": "bulb_spotlight",
                "sfx": "ding",
            },
            {
                "pose": "cta",
                "narration": "Usando la opción adecuada para cada superficie cuidás tus herramientas y asegurás una fijación firme.",
                "headline": "LA ELECCIÓN JUSTA",
                "sub_badge": "RENDIMIENTO Y DURABILIDAD",
                "visual_cue": "cta_myth",
                "sfx": "whoosh",
            },
        ]
        yt_title = "Tornillo Fix vs Drywall: ¿Cuál conviene usar? #Shorts"
    else:  # como_reparar
        scenes = [
            {
                "pose": "saludo",
                "narration": "¿Pérdida de agua en la conexión de la bomba o el termotanque? Reparalo fácil sin soldar caños.",
                "headline": "REPARÁ PÉRDIDAS SIN SOLDAR",
                "sub_badge": "CÓMO REPARAR · KALU",
                "visual_cue": "intro_product",
                "sfx": "whoosh",
            },
            {
                "pose": "mostrando",
                "narration": "Primer paso: cerrá la llave de paso principal y limpiá bien las roscas antes de armar la unión.",
                "headline": "PASO 1 · CERRAR Y LIMPIAR",
                "sub_badge": "PREPARACIÓN DE LA ROSCA",
                "visual_cue": "angle_gauge",
                "sfx": "pop",
            },
            {
                "pose": "explicando",
                "narration": f"Segundo paso: colocá la {title.lower()} alineada y verificá que el o-ring negro asiente parejo.",
                "headline": "PASO 2 · ASENTAR LA JUNTA",
                "sub_badge": "CIERRE HERMÉTICO SIN FUGAS",
                "visual_cue": "wall_pass",
                "sfx": "clank",
            },
            {
                "pose": "sorprendido",
                "narration": "Tercer paso: ajustá la tuerca unión a mano y da un cuarto de vuelta suave para sellar al instante.",
                "headline": "PASO 3 · AJUSTE SIN FORZAR",
                "sub_badge": "DESARMABLE PARA MANTENIMIENTO",
                "visual_cue": "checklist_3",
                "sfx": "ding",
            },
            {
                "pose": "mostrando",
                "narration": f"Además te permite desmontar la bomba cuando necesites servicio: {b1.lower()}.",
                "headline": "POLIPROPILENO DE ALTA CALIDAD",
                "sub_badge": "REPARACIÓN DURADERA",
                "visual_cue": "product_chips",
                "sfx": "pop",
            },
            {
                "pose": "cta",
                "narration": "Con estos ajustes simples resolvés el problema en pocos minutos y evitás que vuelva a fallar.",
                "headline": "SOLUCIÓN DEFINITIVA",
                "sub_badge": "REPARACIÓN PASO A PASO",
                "visual_cue": "cta_editorial",
                "sfx": "whoosh",
            },
        ]
        yt_title = "Cómo reparar pérdidas en caños sin soldar en minutos #Shorts"

    script = _normalize_script(
        {
            "title": yt_title[:38],
            "hook_badge": theme["hook_badge"],
            "mood": theme["mood"],
            "visual_model": theme["visual_model"],
            "caption_ig": yt_title,
            "hashtags": ["#Shorts", "#FerreteriaKALU", "#Herramientas", "#Bricolaje", "#Ferreteria"],
            "scenes": scenes,
        },
        {"id": tid, "label": theme["label"], "hook_badge": theme["hook_badge"], "mood": theme["mood"]},
        product,
    )
    script["visual_model"] = theme["visual_model"]
    script["youtube_title"] = _strip_youtube_forbidden(_strip_pillow_emojis(yt_title))[:95]
    script["youtube_description"] = _strip_youtube_forbidden(
        f"{yt_title}\n\n"
        f"Tema: {product.get('title')}\n\n"
        "👍 Dale like, suscribite al canal, compartilo y seguinos para más consejos.\n\n"
        "#Shorts #FerreteriaKALU #Ferreteria #Herramientas #Consejos"
    )
    return _apply_youtube_cleanup(script)


def adapt_short_script_for_platform(
    base_script: dict[str, Any],
    product: dict[str, Any],
    platform: str,
) -> dict[str, Any]:
    """Adapt a shared 6-scene script for either YouTube Shorts (no location/contact/web) or Instagram Reels (full CTA)."""
    import copy

    sc = copy.deepcopy(base_script)
    plat = (platform or "youtube_shorts").strip().lower()
    sc["platform"] = plat
    scenes = sc.get("scenes") or []
    if not scenes:
        return sc

    if plat == "youtube_shorts":
        last_nar = str(scenes[-1].get("narration") or "").lower()
        if "suscrib" in last_nar or "dale like" in last_nar:
            scenes[-1]["narration"] = (
                "Aplicando este consejo trabajás más rápido, seguro y con terminaciones de primera."
            )
            scenes[-1]["headline"] = "CONSEJO PRÁCTICO"
            scenes[-1]["sub_badge"] = "FERRETERÍA KALU"
        return _apply_youtube_cleanup(sc)

    # Instagram / TikTok: do NOT speak phone or website URL in Scene 6 (closing card shows them on screen)
    title_low = str(product.get("title") or "este producto").lower()
    last_nar = str(scenes[-1].get("narration") or "").lower()
    if "3751" in last_nar or "ferreteriakalu" in last_nar or "suscrib" in last_nar:
        scenes[-1]["narration"] = (
            f"Con {title_low} lográs un trabajo más firme, rápido y con terminación profesional."
        )
    scenes[-1]["headline"] = "CONSEGUILO EN KALU"
    scenes[-1]["sub_badge"] = "WHATSAPP · WEB OFICIAL"
    yt_title = str(sc.get("youtube_title") or sc.get("title") or product.get("title") or "").replace("#Shorts", "").strip()
    sc["caption_ig"] = _strip_reel_banned_phrases(
        f"🔧 {yt_title}\n\n"
        f"Encontrá {title_low} en nuestro local de Ferretería KALU (Eldorado, Misiones) o en https://ferreteriakalu.com.ar\n"
        "📲 Consultas por WhatsApp al 3751-345909. ¡¡Te esperamos!!"
    )
    sc["hashtags"] = ["#FerreteriaKALU", "#EldoradoMisiones", "#Misiones", "#ReelsFerreteria", "#Herramientas"]
    return sc


def generate_short_script(
    theme: dict[str, Any],
    product: dict[str, Any],
    api_key: str | None = None,
) -> dict[str, Any]:
    """Generate an engaging >=30s YouTube Short script via Gemini (or deterministic fallback)."""
    key = (api_key or os.environ.get("GEMINI_API_KEY", "")).strip()
    if not key:
        return _fallback_short_script(theme, product)

    prompt = f"""Sos el guionista de **Ferretería KALU** para **YouTube Shorts**.
Creá el guion de un **video animado de 32 a 42 segundos** (entre **85 y 108 palabras habladas en total**) que sea **llamativo, entretenido y útil**.

TEMÁTICA DEL DÍA:
- Tipo: {theme['label']}
- Objetivo: {theme['prompt_focus']}

PRODUCTO / TEMA DE FERRETERÍA (sin precios):
- Marca: {product.get('brand', 'KALU')}
- Producto: {product.get('title')}
- Especificación: {product.get('subtitle', '')}
- Puntos clave: {product.get('bullets', [])[:3]}

Devolvé un JSON estricto:
{{
  "youtube_title": "Título atractivo para YouTube Shorts (max 88 chars, incluir #Shorts al final)",
  "title": "TITULO CORTO EN VIDEO (MAX 36 CHARS SIN EMOJIS)",
  "hook_badge": "{theme['hook_badge']}",
  "mood": "{theme['mood']}",
  "caption_ig": "Descripción breve y entretenida del consejo (sin precios, sin teléfono, sin ubicación, sin web).",
  "hashtags": ["#Shorts", "#FerreteriaKALU", "#Herramientas", "#Bricolaje"],
  "scenes": [
    {{
      "pose": "saludo | explicando | sorprendido | risa | mostrando | cta",
      "narration": "Texto hablado claro y comercial de ferretería (13 a 18 palabras por escena).",
      "headline": "TITULO EN PANTALLA MAX 30 CHARS SIN EMOJIS",
      "sub_badge": "SUBTEXTO CORTO MAX 36 CHARS SIN EMOJIS",
      "show_product": true,
      "sfx": "whoosh | pop | ding | rimshot | grinder | clank | none",
      "camera": "push_in | pan_right | pan_left | action_shake | pull_back",
      "vfx": "motes | sparks | impact_glow | none"
    }}
  ]
}}

REGLAS OBLIGATORIAS:
1. Exactamente **6 escenas**, sumando entre **85 y 108 palabras** en total.
2. **Gancho en los primeros 3 segundos (regla 24h de algoritmo):** la Escena 1 debe arrancar con una pregunta o dato visual impactante que atrape en los primeros 3 segundos para maximizar retención.
3. Tono **profesional, comercial, entretenido y claro de ferretería/comercio**. **PROHIBIDO** usar muletillas informales como "che", "vos", "chamigo", "ey", "laburo", "una masa", "al pedo" o "posta".
4. NUNCA menciones precios ni "$", NUNCA menciones números de teléfono ni WhatsApp hablados, NUNCA menciones ubicación física, y NUNCA menciones páginas web habladas.
5. En la escena 6 cerrá con la conclusión práctica del consejo o herramienta (NO digas "suscribite", "dale like", "compartí", teléfono ni web, porque el cierre automático lo agrega una sola vez)."""

    try:
        parsed = call_gemini_json([{"text": prompt}], api_key=key)
        norm = _normalize_script(
            {**parsed, "visual_model": theme["visual_model"]},
            {"id": theme["id"], "label": theme["label"], "hook_badge": theme["hook_badge"], "mood": theme["mood"]},
            product,
        )
        norm["visual_model"] = theme["visual_model"]
        yt_title = _strip_youtube_forbidden(_strip_pillow_emojis(_strip_forbidden(str(parsed.get("youtube_title") or product.get("title")))))
        if "#shorts" not in yt_title.lower():
            yt_title = f"{yt_title[:85]} #Shorts".strip()
        norm["youtube_title"] = yt_title[:95]
        norm["youtube_description"] = _strip_youtube_forbidden(
            f"{yt_title}\n\n"
            f"Tema: {product.get('title')}\n\n"
            "👍 Dale like, suscribite al canal, compartilo y seguinos para más consejos.\n\n"
            + " ".join(norm.get("hashtags", ["#Shorts", "#FerreteriaKALU"]))
        )
        return _apply_youtube_cleanup(norm)
    except Exception as exc:
        print(f"Aviso Gemini script Short ({exc}); usando guion respaldo KALU.")
        return _fallback_short_script(theme, product)


def pick_weekly_shorts_slots(
    monday: dt.date | None = None,
    recent_ids: list[str] | None = None,
) -> dict[str, Any]:
    """Select 5 daily YouTube Shorts (Mon-Fri) using ferreteriakalu.com.ar + studio cutouts."""
    target_monday = monday or next_monday_arg()
    recent = set(recent_ids or [])

    # Combine studio-cutout curated items with live web products from ferreteriakalu.com.ar
    pool = list(CURATED_WEB_SHORTS_ITEMS)
    web_items = fetch_web_products()
    existing_titles = {p["title"].lower() for p in pool}
    seed = int(target_monday.strftime("%Y%W")) + 313
    rng = random.Random(seed)

    # Map web-only items onto matching studio cutouts by category so they always have crisp studio visuals
    cutout_by_kw = [
        (("ceramico", "cerámico", "cuña", "arco"), "assets/shorts_cutouts/shorts_arco_ceramicos.png"),
        (("tarugo", "piton", "pitón", "grampa"), "assets/shorts_cutouts/shorts_tarugo_nylon_8mm.png"),
        (("remache", "clavo", "bulon", "bulón"), "assets/shorts_cutouts/shorts_remache_pop_4x10.png"),
        (("tornillo", "tirafondo", "fix", "drywall"), "assets/shorts_cutouts/shorts_fix_vs_drywall.png"),
        (("caño", "cano"), "assets/shorts_cutouts/shorts_cano_pvc_40.png"),
        (("union", "unión", "inodoro", "valvula"), "assets/shorts_cutouts/shorts_union_doble_ppn.png"),
    ]
    for w in web_items:
        t_low = w["title"].lower()
        if t_low in existing_titles:
            continue
        chosen_cutout = None
        for kws, cpath in cutout_by_kw:
            if any(k in t_low for k in kws):
                chosen_cutout = cpath
                break
        if chosen_cutout or w.get("image_url"):
            slug = f"web_{w['code'].replace('/', '_')}"
            pool.append(
                {
                    "id": slug,
                    "brand": "FERRETERÍA KALU",
                    "title": w["title"][:44],
                    "subtitle": "STOCK DISPONIBLE EN FERRETERIAKALU.COM.AR",
                    "cutout_path": chosen_cutout or "",
                    "image_url": w.get("image_url", ""),
                    "bullets": [
                        {"head": "STOCK EN WEB", "desc": "ENCONTRALO EN FERRETERIAKALU.COM.AR"},
                        {"head": "USO PROFESIONAL", "desc": "IDEAL PARA HOGAR, TALLER Y OBRA"},
                        {"head": "ASESORAMIENTO REAL", "desc": "VISITÁ FERRETERIAKALU.COM.AR"},
                    ],
                }
            )
            existing_titles.add(t_low)

    fresh = [p for p in pool if p["id"] not in recent]
    if len(fresh) < 5:
        fresh = pool
    rng.shuffle(fresh)

    friday = target_monday + dt.timedelta(days=4)
    week_folder = f"Shorts_{target_monday.isoformat()}_al_{friday.isoformat()}"
    slots: list[dict[str, Any]] = []
    for idx, (wd, th) in enumerate(zip(SHORTS_WEEKDAYS, SHORTS_THEMES), start=1):
        slot_date = target_monday + dt.timedelta(days=wd)
        prod = dict(fresh[(idx - 1) % len(fresh)])
        if not prod.get("cutout_path") and prod.get("image_url"):
            prod["cutout_path"] = ensure_web_product_cutout(prod) or ""
        day_label = WEEKDAY_LABELS_ES.get(wd, "Lunes")
        slots.append(
            {
                "piece_number": idx,
                "short_number": idx,
                "day_label": day_label,
                "date": slot_date.isoformat(),
                "suggested_hour": SHORTS_SUGGESTED_HOUR,
                "theme_id": th["id"],
                "theme_label": th["label"],
                "theme": th,
                "product_id": prod["id"],
                "product": prod,
                "filename": f"short_{idx:02d}_{th['id']}.mp4",
                "cover_filename": f"short_{idx:02d}_{th['id']}_portada.jpg",
            }
        )

    return {
        "week_folder": week_folder,
        "monday": target_monday.isoformat(),
        "friday": friday.isoformat(),
        "total_pieces": len(slots),
        "shorts": slots,
    }


def build_five_sample_shorts_specs() -> list[dict[str, Any]]:
    """Return 5 deterministic sample Shorts specs (1 per theme) for immediate review."""
    today_mon = next_monday_arg()
    specs: list[dict[str, Any]] = []
    for idx, (th, prod) in enumerate(zip(SHORTS_THEMES, CURATED_WEB_SHORTS_ITEMS), start=1):
        wd = SHORTS_WEEKDAYS[idx - 1]
        day_label = WEEKDAY_LABELS_ES.get(wd, "Lunes")
        script = _fallback_short_script(th, prod)
        specs.append(
            {
                "piece_number": idx,
                "short_number": idx,
                "day_label": day_label,
                "date": (today_mon + dt.timedelta(days=wd)).isoformat(),
                "suggested_hour": SHORTS_SUGGESTED_HOUR,
                "theme_id": th["id"],
                "theme_label": th["label"],
                "theme": th,
                "product_id": prod["id"],
                "product": prod,
                "filename": f"muestra_short_{idx:02d}_{th['id']}.mp4",
                "cover_filename": f"muestra_short_{idx:02d}_{th['id']}_portada.jpg",
                "script": script,
            }
        )
    return specs
