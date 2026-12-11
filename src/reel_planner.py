"""Weekly animated Reels planner & Misiones/Argentine script generator for Ferretería KALU."""
from __future__ import annotations

import datetime as dt
import os
import random
import re
from pathlib import Path
from typing import Any

from vision_extractor import _strip_forbidden, call_gemini_json
from weekly_planner import ARG_TZ, WEEKDAY_LABELS_ES, next_monday_arg

_PILLOW_EMOJI_RE = re.compile(r"[\U00010000-\U0010ffff\u2600-\u27bf\ufe0f]+")


def _strip_pillow_emojis(text: str) -> str:
    return re.sub(r"\s{2,}", " ", _PILLOW_EMOJI_RE.sub("", text)).strip()


REEL_THEMES: list[dict[str, Any]] = [
    {
        "id": "funcionamiento",
        "label": "Muestra de funcionamiento",
        "hook_badge": "¿CÓMO TRABAJA?",
        "mood": "upbeat",
        "needs_product": True,
        "prompt_focus": "Mostrá cómo trabaja y rinde este producto en la práctica, con animaciones mentales claras de potencia, precisión y resultado en obra o casa.",
    },
    {
        "id": "dato_curioso",
        "label": "Dato curioso de ferretería",
        "hook_badge": "DATO CURIOSO",
        "mood": "curious",
        "needs_product": True,
        "prompt_focus": "Contá un dato curioso real y sorprendente sobre el origen, diseño o truco escondido de herramientas/materiales de este rubro y conectalo con el producto de KALU.",
    },
    {
        "id": "local_kalu",
        "label": "Personaje en Ferretería KALU",
        "hook_badge": "DESDE EL MOSTRADOR",
        "mood": "upbeat",
        "needs_product": True,
        "prompt_focus": "El personaje cómico atiende en el mostrador de Ferretería KALU en Eldorado, Misiones, y le muestra a un cliente este producto resolviéndole un problema común.",
    },
    {
        "id": "como_se_usa",
        "label": "Cómo se usa paso a paso",
        "hook_badge": "PASO A PASO",
        "mood": "upbeat",
        "needs_product": True,
        "prompt_focus": "Explicá en 3 pasos claros y seguros cómo usar este producto sin mandarse macanas, con tono amigable y consejo de ferretero.",
    },
    {
        "id": "gracioso",
        "label": "Situación graciosa de ferretería",
        "hook_badge": "COSAS DEL MOSTRADOR",
        "mood": "comedy",
        "needs_product": True,
        "prompt_focus": "Armá un sketch cómico típico de ferretería argentina (ej: el cliente que pide 'el cosito del coso', la cinta que desaparece, o el arreglo atado con alambre) cerrando con humor y solución en KALU.",
    },
    {
        "id": "chiste",
        "label": "Chiste ferretero",
        "hook_badge": "CHISTE FERRETERO",
        "mood": "comedy",
        "needs_product": False,
        "prompt_focus": "Contá un chiste limpio, picante/sano y muy gracioso de ferretería, albañiles, carpinteros o electricistas bien argentino, con remate y saludo amigable de Ferretería KALU.",
    },
    {
        "id": "mito_o_tip",
        "label": "Mito vs Realidad / Tip Pro",
        "hook_badge": "TIP FERRETERO",
        "mood": "curious",
        "needs_product": True,
        "prompt_focus": "Derribá un mito clásico de taller o dá un consejo profesional que ahorra plata y dolores de cabeza, recomendando hacerlo bien con herramientas de calidad en KALU.",
    },
]

REEL_WEEKDAYS = [0, 2, 4]  # Lunes, Miércoles, Viernes -> 3 Reels/semana
REEL_SUGGESTED_HOUR = "18:30 hs"
VALID_POSES = {"saludo", "explicando", "sorprendido", "risa", "mostrando", "cta"}
VALID_SFX = {"none", "whoosh", "pop", "ding", "rimshot", "grinder", "clank"}
VALID_CAMERAS = {"push_in", "pan_right", "pan_left", "action_shake", "pull_back"}
VALID_VFX = {"none", "motes", "sparks", "impact_glow"}


def pick_weekly_reel_slots(
    catalog: list[dict[str, Any]],
    history_themes: list[str] | None = None,
    monday: dt.date | None = None,
    count: int = 3,
) -> dict[str, Any]:
    """Select 3 distinct rotating Reel themes (Mon/Wed/Fri at 18:30 hs ARG)."""
    target_monday = monday or next_monday_arg()
    recent = list(history_themes or [])
    eligible = [p for p in catalog if p.get("cutout_path")]
    if not eligible:
        raise RuntimeError("No hay productos con recorte en catalog.json para armar Reels.")

    # Score themes by least recently used
    def theme_recency_key(th: dict[str, Any]) -> tuple[int, int]:
        tid = th["id"]
        if tid not in recent:
            return (0, 0)
        # More recent -> larger index -> picked later
        last_idx = len(recent) - 1 - recent[::-1].index(tid)
        return (1, last_idx)

    ordered_themes = sorted(REEL_THEMES, key=theme_recency_key)
    chosen_themes: list[dict[str, Any]] = []
    # Ensure at least one product demo/how-to and one comedy/curiosity mix
    fun_ids = {"gracioso", "chiste", "dato_curioso"}
    demo_ids = {"funcionamiento", "como_se_usa", "local_kalu", "mito_o_tip"}

    for th in ordered_themes:
        if len(chosen_themes) >= count:
            break
        if len(chosen_themes) == 0:
            if th["id"] in demo_ids:
                chosen_themes.append(th)
        elif len(chosen_themes) == 1:
            if th["id"] in fun_ids:
                chosen_themes.append(th)
        else:
            chosen_themes.append(th)

    for th in ordered_themes:
        if len(chosen_themes) >= count:
            break
        if th["id"] not in {c["id"] for c in chosen_themes}:
            chosen_themes.append(th)

    # Rotate products evenly
    seed = int(target_monday.strftime("%Y%W")) + 99
    rng = random.Random(seed)
    prod_pool = sorted(
        eligible,
        key=lambda p: (int(p.get("reel_times_used", 0)), str(p.get("added_at", ""))),
    )
    rng.shuffle(prod_pool[: min(6, len(prod_pool))])

    friday = target_monday + dt.timedelta(days=4)
    week_folder = f"Semana_{target_monday.isoformat()}_al_{friday.isoformat()}"
    weekday_indices = REEL_WEEKDAYS[:count] if count <= 3 else list(range(count))

    slots: list[dict[str, Any]] = []
    for idx, (wd, th) in enumerate(zip(weekday_indices, chosen_themes), start=1):
        slot_date = target_monday + dt.timedelta(days=wd)
        prod = prod_pool[(idx - 1) % len(prod_pool)]
        day_label = WEEKDAY_LABELS_ES.get(wd, "Lunes")
        day_folder = {
            0: "01_Lunes",
            1: "02_Martes",
            2: "03_Miercoles",
            3: "04_Jueves",
            4: "05_Viernes",
        }[wd]
        slots.append(
            {
                "piece_number": idx,
                "reel_number": idx,
                "day_folder": day_folder,
                "day_label": day_label,
                "date": slot_date.isoformat(),
                "suggested_hour": REEL_SUGGESTED_HOUR,
                "theme_id": th["id"],
                "theme_label": th["label"],
                "theme": th,
                "product_id": prod["id"],
                "product": prod,
                "filename": f"reel_{idx:02d}_{th['id']}_{prod['id']}.mp4",
                "cover_filename": f"reel_{idx:02d}_{th['id']}_portada.jpg",
            }
        )

    return {
        "week_folder": week_folder,
        "monday": target_monday.isoformat(),
        "friday": friday.isoformat(),
        "total_pieces": len(slots),
        "reels": slots,
    }


def _short_phrase(text: str, max_chars: int = 58) -> str:
    clean = _strip_pillow_emojis(_strip_forbidden(str(text or "").strip()))
    if len(clean) <= max_chars:
        return clean
    cut = clean[:max_chars].rsplit(" ", 1)[0].strip()
    return cut or clean[:max_chars]


def _fallback_reel_script(theme: dict[str, Any], product: dict[str, Any]) -> dict[str, Any]:
    title = _short_phrase(product.get("title", "HERRAMIENTA DE PRIMERA"), 42)
    brand = _short_phrase(product.get("brand", "KALU"), 24)
    subtitle = _short_phrase(product.get("subtitle", ""), 38)
    bullets = product.get("bullets") or []
    b1 = _short_phrase(bullets[0]["desc"] if len(bullets) > 0 else "Rendimiento firme para laburos exigentes", 56)
    b2 = _short_phrase(bullets[1]["desc"] if len(bullets) > 1 else "Ergonómica, segura y pensada para durar", 52)
    tid = theme["id"]

    if tid == "chiste":
        scenes = [
            {
                "pose": "saludo",
                "narration": "¡Buenas vecinos de Eldorado! Hoy te cuento algo que pasa seguido acá en Ferretería KALU.",
                "headline": "CHISTE DEL MOSTRADOR",
                "sub_badge": "FERRETERÍA KALU · MISIONES",
                "show_product": False,
                "sfx": "whoosh",
                "reaction_emoji": "",
            },
            {
                "pose": "explicando",
                "narration": "Entra un cliente apurado y me pide: maestro, dame el cosito metálico del coso raro.",
                "headline": "EL COSITO DEL COSO",
                "sub_badge": "CLÁSICO DE FERRETERÍA",
                "show_product": False,
                "sfx": "pop",
                "reaction_emoji": "",
            },
            {
                "pose": "sorprendido",
                "narration": "Lo miro serio y le pregunto la medida. ¡Y me muestra una foto toda borrosa!",
                "headline": "¿DE QUÉ MEDIDA ES?",
                "sub_badge": "SIN MEDIDA NI MUESTRA",
                "show_product": False,
                "sfx": "ding",
                "reaction_emoji": "",
            },
            {
                "pose": "risa",
                "narration": "¡Ja ja! Igual se la rebuscamos al toque porque de herramientas acá sabemos un montón.",
                "headline": "¡AL TOQUE LO RESOLVEMOS!",
                "sub_badge": "ACÁ NO TE DEJAMOS A GAMBA",
                "show_product": False,
                "sfx": "rimshot",
                "reaction_emoji": "",
            },
            {
                "pose": "mostrando",
                "narration": f"Y ya que pasás, mirá esta {title.lower()} marca {brand}: {b1.lower()}. ¡Una masa!",
                "headline": f"{brand} · CALIDAD REAL",
                "sub_badge": subtitle or "LISTA PARA EL LABURO",
                "show_product": True,
                "sfx": "pop",
                "reaction_emoji": "",
            },
            {
                "pose": "cta",
                "narration": "Mandanos foto de tu cosito al WhatsApp 3751-345909. En Ferretería KALU, ¡tu consulta no molesta!",
                "headline": "ESCRIBINOS AL WHATSAPP",
                "sub_badge": "3751-345909 · TU CONSULTA NO MOLESTA",
                "show_product": True,
                "sfx": "whoosh",
                "reaction_emoji": "",
            },
        ]
        caption = (
            "😂 ¡Decime si no te pasó alguna vez venir a pedir 'el cosito del coso'!\n"
            "Acá en Ferretería KALU nos reímos un rato y te ayudamos igual a encontrar justo lo que necesitás.\n\n"
            "📲 Mandanos foto por WhatsApp al 3751-345909, ¡tu consulta no molesta!"
        )
    elif tid in ("funcionamiento", "como_se_usa"):
        scenes = [
            {
                "pose": "saludo",
                "narration": f"¡Buenas Misiones! ¿Querés sacar un laburo prolijo sin renegar con tu {title.lower()}? Mirá esto.",
                "headline": f"{title[:30]}",
                "sub_badge": f"MARCA {brand}",
                "show_product": True,
                "sfx": "whoosh",
                "camera": "push_in",
                "vfx": "motes",
                "reaction_emoji": "",
            },
            {
                "pose": "mostrando",
                "narration": f"Primero preparate bien: lentes puestos, empuñadura firme y chequeá antes de arrancar: {b1.lower()}.",
                "headline": "PASO 1 · PREPARACIÓN",
                "sub_badge": "PROTECCIÓN Y AGARRE FIRME",
                "show_product": True,
                "sfx": "clank",
                "camera": "pan_right",
                "vfx": "motes",
                "reaction_emoji": "",
            },
            {
                "pose": "explicando",
                "narration": f"Ahora mirala en acción: dejá que corte parejo sin apretar de más. {b2}.",
                "headline": "EN ACCIÓN · CORTE LIMPIO",
                "sub_badge": "FIRME, PAREJO Y SIN FORZAR",
                "show_product": True,
                "sfx": "grinder",
                "camera": "action_shake",
                "vfx": "sparks",
                "reaction_emoji": "",
            },
            {
                "pose": "sorprendido",
                "narration": "Mirá el resultado en segundos: corte limpio, terminación pareja y control total en cada pasada.",
                "headline": "PASO 3 · TERMINACIÓN PRO",
                "sub_badge": "SEGURIDAD Y PRECISIÓN",
                "show_product": True,
                "sfx": "ding",
                "camera": "pull_back",
                "vfx": "impact_glow",
                "reaction_emoji": "",
            },
            {
                "pose": "risa",
                "narration": "Olvidate de herramientas viejas que se traban. Con esta salís ganando en cada arreglo.",
                "headline": "CERO RENEGADAS",
                "sub_badge": "CALIDAD QUE DURA",
                "show_product": True,
                "sfx": "rimshot",
                "camera": "push_in",
                "vfx": "motes",
                "reaction_emoji": "",
            },
            {
                "pose": "cta",
                "narration": f"Conseguí tu {brand} en Ferretería KALU, Eldorado. WhatsApp 3751-345909, ¡tu consulta no molesta!",
                "headline": "CONSEGUILO EN KALU",
                "sub_badge": "WHATSAPP 3751-345909",
                "show_product": True,
                "sfx": "whoosh",
                "camera": "push_in",
                "vfx": "motes",
                "reaction_emoji": "",
            },
        ]
        caption = (
            f"🔧 ¿Querés aprovechar al máximo tu {title.lower()} {brand}?\n"
            "Mirá estos pasos rápidos desde el mostrador de Ferretería KALU para laburar más cómodo, seguro y prolijo.\n\n"
            "📲 Escribinos por WhatsApp al 3751-345909, ¡tu consulta no molesta!"
        )
    else:
        scenes = [
            {
                "pose": "sorprendido",
                "narration": f"¡Pará un segundo! ¿Sabés por qué tanta gente reniega al elegir mal su {title.lower()}?",
                "headline": "¿SABÍAS ESTO DE TU TALLER?",
                "sub_badge": "DESDE FERRETERÍA KALU",
                "show_product": False,
                "sfx": "whoosh",
                "reaction_emoji": "",
            },
            {
                "pose": "mostrando",
                "narration": f"Muchos compran a las apuradas, pero con este modelo de {brand} notás la diferencia al instante.",
                "headline": f"{brand} EN KALU",
                "sub_badge": subtitle or title[:38],
                "show_product": True,
                "sfx": "pop",
                "reaction_emoji": "",
            },
            {
                "pose": "explicando",
                "narration": f"Mirá cómo rinde en la práctica: {b1.lower()}. Y además suma este detalle clave: {b2.lower()}.",
                "headline": "LA POSTA TÉCNICA",
                "sub_badge": "DETALLES QUE SUMAN",
                "show_product": True,
                "sfx": "ding",
                "reaction_emoji": "",
            },
            {
                "pose": "risa",
                "narration": "Te ahorrás viajes al pedo y arreglos atados con alambre que fallan justo un domingo.",
                "headline": "BASTA DE ATAR CON ALAMBRE",
                "sub_badge": "SOLUCIÓN DEFINITIVA",
                "show_product": True,
                "sfx": "rimshot",
                "reaction_emoji": "",
            },
            {
                "pose": "saludo",
                "narration": "Pasate por nuestro local en Eldorado o mandanos mensaje antes de arrancar tu proyecto en casa.",
                "headline": "TE ASESORAMOS EN ELDORADO",
                "sub_badge": "FERRETERÍA KALU · MISIONES",
                "show_product": True,
                "sfx": "pop",
                "reaction_emoji": "",
            },
            {
                "pose": "cta",
                "narration": "Agendate el WhatsApp 3751-345909. Acordate: en Ferretería KALU, ¡tu consulta no molesta!",
                "headline": "WHATSAPP 3751-345909",
                "sub_badge": "TU CONSULTA NO MOLESTA",
                "show_product": True,
                "sfx": "whoosh",
                "reaction_emoji": "",
            },
        ]
        caption = (
            f"💡 Mirá esta posta ferretera sobre {title.lower()} ({brand}) que te ahorra tiempo y dolores de cabeza.\n"
            "Guardate el Reel y compartíselo a ese amigo que siempre arregla todo a las apuradas.\n\n"
            "📲 Consultanos por WhatsApp al 3751-345909 (Eldorado, Misiones). ¡Tu consulta no molesta!"
        )

    return {
        "title": _strip_pillow_emojis(f"{theme['hook_badge']} · {brand}")[:38],
        "hook_badge": _strip_pillow_emojis(theme["hook_badge"]),
        "mood": theme["mood"],
        "caption_ig": caption,
        "hashtags": [
            "#FerreteriaKALU",
            "#EldoradoMisiones",
            "#Misiones",
            "#ReelsFerreteria",
            "#Herramientas",
            "#HumorFerretero",
        ],
        "scenes": scenes,
    }


def _word_count(scenes: list[dict[str, Any]]) -> int:
    return sum(len(str(s.get("narration", "")).split()) for s in scenes)


def _normalize_script(raw: dict[str, Any], theme: dict[str, Any], product: dict[str, Any]) -> dict[str, Any]:
    scenes_in = raw.get("scenes") or []
    scenes_out: list[dict[str, Any]] = []
    default_poses = ["saludo", "mostrando", "explicando", "sorprendido", "risa", "cta"]
    default_cameras = ["push_in", "pan_right", "action_shake", "pull_back", "push_in", "push_in"]

    for idx, sc in enumerate(scenes_in[:7]):
        pose = str(sc.get("pose", default_poses[min(idx, len(default_poses) - 1)])).strip().lower()
        if pose not in VALID_POSES:
            pose = default_poses[min(idx, len(default_poses) - 1)]
        sfx = str(sc.get("sfx", "pop" if idx > 0 else "whoosh")).strip().lower()
        if sfx not in VALID_SFX:
            sfx = "pop"
        default_cam = default_cameras[min(idx, len(default_cameras) - 1)]
        camera = str(sc.get("camera", default_cam)).strip().lower()
        if camera not in VALID_CAMERAS:
            camera = default_cam
        default_vfx = "sparks" if sfx == "grinder" else "motes"
        vfx = str(sc.get("vfx", default_vfx)).strip().lower()
        if vfx not in VALID_VFX:
            vfx = default_vfx
        narration = _strip_forbidden(str(sc.get("narration", "")).strip())
        if not narration:
            continue
        sc_norm: dict[str, Any] = {
            "pose": pose,
            "narration": narration,
            "headline": _strip_pillow_emojis(
                _strip_forbidden(str(sc.get("headline", product.get("title", "FERRETERÍA KALU"))))
            ).upper()[:34],
            "sub_badge": _strip_pillow_emojis(_strip_forbidden(str(sc.get("sub_badge", "")))).upper()[:42],
            "show_product": bool(sc.get("show_product", idx >= 1)),
            "sfx": sfx,
            "camera": camera,
            "vfx": vfx,
        }
        scene_img = str(sc.get("scene_image") or "").strip()
        if scene_img:
            sc_norm["scene_image"] = scene_img
        scenes_out.append(sc_norm)

    if not scenes_out or _word_count(scenes_out) < 68:
        return _fallback_reel_script(theme, product)

    # Guarantee total word count >= 82 so spoken audio + pauses comfortably exceeds 30 seconds
    if _word_count(scenes_out) < 82:
        scenes_out.append(
            {
                "pose": "cta",
                "narration": (
                    f"Si querés más detalles de {product.get('title', 'este producto').lower()} "
                    "para tu proyecto en casa o la obra, escribinos al WhatsApp 3751-345909 "
                    "que te asesoramos al toque en Eldorado, Misiones. ¡Tu consulta no molesta!"
                ),
                "headline": "CONSEGUILO EN KALU",
                "sub_badge": "WHATSAPP 3751-345909",
                "show_product": True,
                "sfx": "whoosh",
                "camera": "push_in",
                "vfx": "motes",
            }
        )

    return {
        "title": _strip_pillow_emojis(_strip_forbidden(str(raw.get("title") or theme["label"]))).upper()[:38],
        "hook_badge": _strip_pillow_emojis(_strip_forbidden(str(raw.get("hook_badge") or theme["hook_badge"]))).upper()[:28],
        "mood": str(raw.get("mood") or theme["mood"]) if raw.get("mood") in ("upbeat", "comedy", "curious") else theme["mood"],
        "caption_ig": _strip_forbidden(str(raw.get("caption_ig") or "")),
        "hashtags": [str(h).strip() for h in (raw.get("hashtags") or ["#FerreteriaKALU", "#EldoradoMisiones", "#Misiones"])[:8]],
        "scenes": scenes_out,
    }


def generate_reel_script(
    theme: dict[str, Any],
    product: dict[str, Any],
    api_key: str | None = None,
) -> dict[str, Any]:
    """Generate a >=30s comical Argentine/Misiones Reel script via Gemini (with rich deterministic fallback)."""
    key = (api_key or os.environ.get("GEMINI_API_KEY", "")).strip()
    if not key:
        return _fallback_reel_script(theme, product)

    prompt = f"""Sos el guionista y humorista creativo de **Ferretería KALU** (Eldorado, Misiones, Argentina).
Tu personaje animado masculino es simpático, carismático, medio pícaro/cómico y muy macanudo; atiende en el mostrador de la ferretería.

Creá el guion completo de un **Instagram Reel animado de 32 a 40 segundos** (entre **85 y 108 palabras habladas en total** para superar cómodo los 30 segundos al locutarse).

TEMÁTICA ELEGIDA:
- Tipo: {theme['label']}
- Objetivo: {theme['prompt_focus']}

PRODUCTO ASOCIADO DEL CATÁLOGO (sin precios):
- Marca: {product.get('brand')}
- Producto: {product.get('title')}
- Especificación: {product.get('subtitle')}
- Bullets: {product.get('bullets', [])[:4]}

Devolvé un JSON estricto con este esquema exacto:
{{
  "title": "TITULO CORTO DEL REEL (MAX 36 CHARS, SIN EMOJIS)",
  "hook_badge": "{theme['hook_badge']}",
  "mood": "{theme['mood']}",
  "caption_ig": "Descripción amigable misionera para publicar el Reel en Instagram (tuteo con vos, sin precios, WhatsApp 3751-345909, ¡Tu consulta no molesta!).",
  "hashtags": ["#FerreteriaKALU", "#EldoradoMisiones", "#Misiones", "#ReelsFerreteria", "#Herramientas"],
  "scenes": [
    {{
      "pose": "saludo | explicando | sorprendido | risa | mostrando | cta",
      "narration": "Texto hablado natural en español argentino/misionero (13 a 18 palabras por escena).",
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
1. Generá exactamente **6 escenas**, sumando entre **85 y 108 palabras** entre las 6 narraciones (clave para que el video dure **entre 32 y 42 segundos**).
2. Español argentino / misionero natural y simpático ("che", "vos", "laburo", "una masa", "re práctico", "Eldorado", "Misiones"), apto para todo público.
3. NUNCA menciones precios, plata ni signos "$". Solo características, uso, humor o curiosidad. No pongas emojis en `headline`, `sub_badge`, `title` ni `hook_badge` (solo en `caption_ig`).
4. La escena 1 tiene que enganchar en los primeros 3 segundos; en la escena 3 mostrá la herramienta trabajando en el taller (usando `"sfx": "grinder"`, `"camera": "action_shake"` y `"vfx": "sparks"` cuando corta/desbasta); y la escena 6 siempre cierra con `"pose": "cta"` invitando al WhatsApp **3751-345909** (*"¡Tu consulta no molesta!"*) en **Ferretería KALU**.
5. Si usás un chiste o remate gracioso en una escena, poné `"pose": "risa"` y `"sfx": "rimshot"`.
6. Los números escritos hablados mejor con letras en `"narration"` (ej. "ocho pulgadas", "ciento ochenta milímetros") salvo el teléfono `3751-345909`, para que el locutor los pronuncie natural."""

    try:
        parsed = call_gemini_json([{"text": prompt}], api_key=key)
        return _normalize_script(parsed, theme, product)
    except Exception as exc:
        print(f"Aviso Gemini script Reel ({exc}); usando guion respaldo KALU.")
        return _fallback_reel_script(theme, product)


def format_reels_plan_documents(reels_plan: dict[str, Any], brand_cfg: dict[str, Any]) -> tuple[str, str]:
    md_lines = [
        "# Plan Semanal Reels Animados — Ferretería KALU",
        f"**Semana:** {reels_plan['monday']} al {reels_plan['friday']}  ",
        f"**Total de Reels:** {reels_plan['total_pieces']} (Lunes, Miércoles y Viernes · 30+ seg cada uno)  ",
        "**Modalidad:** Solo producto + características + entretenimiento (sin precios)\n",
        "---\n",
    ]
    txt_lines = [
        "====================================================",
        "  REELS ANIMADOS SEMANALES - FERRETERÍA KALU",
        f"  Semana: {reels_plan['monday']} al {reels_plan['friday']}",
        "====================================================\n",
    ]

    for reel in reels_plan.get("reels", []):
        script = reel.get("script", {})
        dur = reel.get("duration_sec", 0)
        eff_date = str(reel.get("scheduled_date") or reel["date"])
        eff_hour = str(reel.get("scheduled_hour") or reel["suggested_hour"])
        cap = _strip_forbidden(
            f"{script.get('caption_ig', '')}\n\n{' '.join(script.get('hashtags', []))}".strip()
        )
        narration_full = "\n".join(
            f"  {i}. [{sc['pose'].upper()}] {sc['narration']}"
            for i, sc in enumerate(script.get("scenes", []), start=1)
        )
        md_lines.extend(
            [
                f"## Reel #{reel['piece_number']} — {reel['theme_label']} ({dur:.1f}s)",
                f"- **Archivo:** `{reel['filename']}`",
                f"- **Programado (ARG):** {reel['day_label']} ({eff_date}) · {eff_hour}",
                f"- **Producto asociado:** {reel['product']['brand']} — {reel['product']['title']}\n",
                "**Guion animado por escena:**",
                "```text",
                narration_full,
                "```",
                "**Descripción Instagram:**",
                "```text",
                cap,
                "```\n",
            ]
        )
        txt_lines.extend(
            [
                f"[REEL #{reel['piece_number']}] {reel['theme_label']} ({dur:.1f}s)",
                f"  Archivo    : {reel['filename']}",
                f"  Programado : {reel['day_label']} ({eff_date}) {eff_hour}",
                f"  Producto   : {reel['product']['brand']} - {reel['product']['title']}",
                "  Guion:",
                narration_full,
                "  Descripción Instagram:",
                *[f"    {ln}" for ln in cap.splitlines()],
                "",
            ]
        )
    return "\n".join(md_lines), "\n".join(txt_lines)
