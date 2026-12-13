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


_REEL_CONSULTA_BANNED_RE = re.compile(
    r"¡*\s*tu\s+consulta\s+no\s+molesta\s*[!¡]*",
    re.IGNORECASE,
)
_REEL_TRAILING_ESPERAMOS_RE = re.compile(
    r"(?:[\s.,;·\-!¡]*¡+\s*te\s+esperamos(?:\s+en\s+ferreter[ií]a\s+kalu)?\s*!+|[\s.,;·\-]*te\s+esperamos(?:\s+en\s+ferreter[ií]a\s+kalu)?\s*[!.]*)\s*$",
    re.IGNORECASE,
)
_REEL_INFORMAL_WORDS_RE = re.compile(
    r"(?:,\s*)?\b(?:che|chamigo|chamigos|ey|vos|o\s+sea)\b(?:\s*,)?",
    re.IGNORECASE,
)
_REEL_INFORMAL_REPLACEMENTS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\bal\s+pedo\b", re.IGNORECASE), "innecesarios"),
    (re.compile(r"\buna\s+masa(?:\s+total)?\b", re.IGNORECASE), "excelente"),
    (re.compile(r"\bla\s+posta\b", re.IGNORECASE), "la solución"),
    (re.compile(r"\bposta\b", re.IGNORECASE), "clave"),
    (re.compile(r"\blaburos\b", re.IGNORECASE), "trabajos"),
    (re.compile(r"\blaburo\b", re.IGNORECASE), "trabajo"),
    (re.compile(r"\blaburar\b", re.IGNORECASE), "trabajar"),
    (re.compile(r"\blaburamos\b", re.IGNORECASE), "trabajamos"),
    (re.compile(r"\blabura\b", re.IGNORECASE), "trabaja"),
]


def _strip_reel_banned_phrases(text: str, strip_trailing_esperamos: bool = False) -> str:
    out = _REEL_CONSULTA_BANNED_RE.sub("", str(text or ""))
    if strip_trailing_esperamos:
        out = _REEL_TRAILING_ESPERAMOS_RE.sub("", out)
    out = _REEL_INFORMAL_WORDS_RE.sub(" ", out)
    for pat, repl in _REEL_INFORMAL_REPLACEMENTS:
        out = pat.sub(repl, out)
    out = re.sub(r"[¡¿]\s*[!?.]+", " ", out)
    out = re.sub(r"[ \t]*[·,;:]+\s*(?=[.!?\n]|$)", "", out)
    out = re.sub(r"\.\s*\.", ".", out)
    out = re.sub(r"[ \t]{2,}", " ", out)
    out = re.sub(r"[ \t]+([.,!?])", r"\1", out)
    out = re.sub(r"([¡¿])\s+", r"\1", out)
    lines = [re.sub(r"^[·,;\s!?.]+(?=[A-ZÁÉÍÓÚÑ¿¡])|^[·,;\s]+|[·,;\s]+$", "", ln) for ln in out.splitlines()]
    return "\n".join(lines).strip()


REEL_THEMES: list[dict[str, Any]] = [
    {
        "id": "dato_curioso",
        "label": "Dato curioso de ferretería",
        "hook_badge": "DATO CURIOSO",
        "mood": "curious",
        "needs_product": True,
        "prompt_focus": "Contá un dato curioso real y sorprendente sobre el origen, diseño o truco escondido de herramientas/materiales de este rubro y conectalo con el producto de KALU.",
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
        "id": "mito_o_tip",
        "label": "Mito vs Realidad",
        "hook_badge": "MITO VS REALIDAD",
        "mood": "curious",
        "needs_product": True,
        "prompt_focus": "Derribá un mito clásico de taller o dá un consejo profesional que ahorra plata y dolores de cabeza, recomendando hacerlo bien con herramientas de calidad en KALU.",
    },
]

REEL_WEEKDAYS = [0, 2, 4]  # Lunes, Miércoles y Viernes -> 3 Reels/semana
REEL_SUGGESTED_HOUR = "18:30 hs"
VALID_POSES = {"saludo", "explicando", "sorprendido", "risa", "mostrando", "cta"}
VALID_SFX = {"none", "whoosh", "pop", "ding", "rimshot", "grinder", "clank", "zap", "stamp", "msg", "boing"}
VALID_CAMERAS = {"push_in", "pan_right", "pan_left", "action_shake", "pull_back"}
VALID_VFX = {"none", "motes", "sparks", "impact_glow"}

THEME_TO_VISUAL_MODEL: dict[str, str] = {
    "dato_curioso": "blueprint_curioso",
    "como_se_usa": "tutorial_cards",
    "mito_o_tip": "mito_realidad",
    "chiste": "comic_strip",
    "funcionamiento": "action_3d",
    "local_kalu": "action_3d",
}


def pick_weekly_reel_slots(
    catalog: list[dict[str, Any]],
    history_themes: list[str] | None = None,
    monday: dt.date | None = None,
    count: int = 3,
) -> dict[str, Any]:
    """Select the fixed weekly Reels: Lunes=Dato curioso, Miércoles=Paso a paso, Viernes=Mito vs Realidad (18:30 hs ARG)."""
    target_monday = monday or next_monday_arg()
    _ = history_themes  # kept for signature compatibility
    eligible = [p for p in catalog if p.get("cutout_path")]
    if not eligible:
        raise RuntimeError("No hay productos con recorte en catalog.json para armar Reels.")

    chosen_themes = [REEL_THEMES[i % len(REEL_THEMES)] for i in range(max(1, count))]

    # Rotate products evenly
    seed = int(target_monday.strftime("%Y%W")) + 99
    rng = random.Random(seed)
    prod_pool = sorted(
        eligible,
        key=lambda p: (int(p.get("reel_times_used", 0)), str(p.get("added_at", ""))),
    )
    head = prod_pool[: min(6, len(prod_pool))]
    rng.shuffle(head)
    prod_pool = head + prod_pool[min(6, len(prod_pool)) :]

    friday = target_monday + dt.timedelta(days=4)
    week_folder = f"Semana_{target_monday.isoformat()}_al_{friday.isoformat()}"
    weekday_indices = REEL_WEEKDAYS[:count] if count <= len(REEL_WEEKDAYS) else list(range(count))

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
    b1 = _short_phrase(bullets[0]["desc"] if len(bullets) > 0 else "Rendimiento firme para trabajos exigentes", 56)
    b2 = _short_phrase(bullets[1]["desc"] if len(bullets) > 1 else "Ergonómica, segura y pensada para durar", 52)
    tid = theme["id"]

    if tid == "chiste":
        scenes = [
            {
                "pose": "saludo",
                "narration": "Bienvenidos a Ferretería KALU en Eldorado. Hoy compartimos una situación clásica de mostrador.",
                "headline": "CLÁSICO DE MOSTRADOR",
                "sub_badge": "FERRETERÍA KALU · MISIONES",
                "show_product": False,
                "sfx": "whoosh",
                "reaction_emoji": "",
            },
            {
                "pose": "explicando",
                "narration": "Llega un cliente apurado al local y pide el repuesto metálico de la pieza del lavadero.",
                "headline": "EL REPUESTO SIN MEDIDA",
                "sub_badge": "ASESORAMIENTO EN LOCAL",
                "show_product": False,
                "sfx": "pop",
                "reaction_emoji": "",
            },
            {
                "pose": "sorprendido",
                "narration": "Le pedimos la medida exacta para darle el correcto y nos muestra una foto borrosa.",
                "headline": "¿DE QUÉ MEDIDA ES?",
                "sub_badge": "PRECISIÓN EN CADA PIEZA",
                "show_product": False,
                "sfx": "ding",
                "reaction_emoji": "",
            },
            {
                "pose": "risa",
                "narration": "Por suerte en nuestro mostrador identificamos rápido cada medida y te damos la solución exacta.",
                "headline": "SOLUCIÓN AL INSTANTE",
                "sub_badge": "ASESORAMIENTO TÉCNICO",
                "show_product": False,
                "sfx": "rimshot",
                "reaction_emoji": "",
            },
            {
                "pose": "mostrando",
                "narration": f"Además contamos con {title.lower()} marca {brand}: {b1.lower()}. Calidad profesional.",
                "headline": f"{brand} · CALIDAD REAL",
                "sub_badge": subtitle or "LISTA PARA EL TALLER",
                "show_product": True,
                "sfx": "pop",
                "reaction_emoji": "",
            },
            {
                "pose": "cta",
                "narration": "Envianos la foto de tu repuesto al WhatsApp 3751-345909. En Ferretería KALU te asesoramos.",
                "headline": "ESCRIBINOS AL WHATSAPP",
                "sub_badge": "WHATSAPP 3751-345909",
                "show_product": True,
                "sfx": "whoosh",
                "reaction_emoji": "",
            },
        ]
        caption = (
            "🔧 En Ferretería KALU te ayudamos a encontrar el repuesto o la herramienta exacta que necesitás.\n"
            "Asesoramiento técnico en mostrador para obra, taller y hogar.\n\n"
            "📲 Consultanos por WhatsApp al 3751-345909 (Eldorado, Misiones). ¡¡Te esperamos!!"
        )
    elif tid in ("funcionamiento", "como_se_usa"):
        scenes = [
            {
                "pose": "saludo",
                "narration": f"En Ferretería KALU te mostramos cómo lograr un trabajo prolijo y seguro con {title.lower()}.",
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
                "narration": f"Primer paso: elementos de protección, agarre firme y revisión previa de la herramienta: {b1.lower()}.",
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
                "narration": f"Segundo paso: aplicá presión uniforme sin forzar el material. {b2}.",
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
                "narration": "Observá el resultado en segundos: terminación pareja, precisión y control total en cada pasada.",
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
                "narration": "Dejá atrás las herramientas desgastadas que se traban y ganá rendimiento en cada proyecto.",
                "headline": "RENDIMIENTO ASEGURADO",
                "sub_badge": "CALIDAD QUE DURA",
                "show_product": True,
                "sfx": "rimshot",
                "camera": "push_in",
                "vfx": "motes",
                "reaction_emoji": "",
            },
            {
                "pose": "cta",
                "narration": f"Conseguí tu {brand} en Ferretería KALU, Eldorado. Escribinos al WhatsApp 3751-345909.",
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
            "Mirá estos pasos técnicos desde Ferretería KALU para trabajar con mayor seguridad, precisión y durabilidad.\n\n"
            "📲 Escribinos por WhatsApp al 3751-345909 (Eldorado, Misiones). ¡¡Te esperamos!!"
        )
    else:
        scenes = [
            {
                "pose": "sorprendido",
                "narration": f"¿Sabías por qué tantas instalaciones fallan por elegir una herramienta inadecuada para {title.lower()}?",
                "headline": "¿SABÍAS ESTO DE TU TALLER?",
                "sub_badge": "DESDE FERRETERÍA KALU",
                "show_product": False,
                "sfx": "whoosh",
                "reaction_emoji": "",
            },
            {
                "pose": "mostrando",
                "narration": f"Elegir sin asesoramiento genera desgaste rápido, pero con este modelo de {brand} la diferencia es inmediata.",
                "headline": f"{brand} EN KALU",
                "sub_badge": subtitle or title[:38],
                "show_product": True,
                "sfx": "pop",
                "reaction_emoji": "",
            },
            {
                "pose": "explicando",
                "narration": f"En el uso diario se destaca su desempeño: {b1.lower()}. Y suma una ventaja clave: {b2.lower()}.",
                "headline": "CLAVE TÉCNICA",
                "sub_badge": "DETALLES QUE SUMAN",
                "show_product": True,
                "sfx": "ding",
                "reaction_emoji": "",
            },
            {
                "pose": "risa",
                "narration": "Evitás retrabajos innecesarios y reparaciones provisorias que terminan fallando en el momento menos pensado.",
                "headline": "SOLUCIÓN PROFESIONAL",
                "sub_badge": "DURABILIDAD GARANTIZADA",
                "show_product": True,
                "sfx": "rimshot",
                "reaction_emoji": "",
            },
            {
                "pose": "saludo",
                "narration": "Acercate a nuestro local en Eldorado o consultanos por mensaje antes de iniciar tu obra o proyecto.",
                "headline": "ASESORAMIENTO EN ELDORADO",
                "sub_badge": "FERRETERÍA KALU · MISIONES",
                "show_product": True,
                "sfx": "pop",
                "reaction_emoji": "",
            },
            {
                "pose": "cta",
                "narration": "Agendá nuestro WhatsApp 3751-345909. Stock disponible en Ferretería KALU, Eldorado.",
                "headline": "WHATSAPP 3751-345909",
                "sub_badge": "FERRETERÍA KALU · ELDORADO",
                "show_product": True,
                "sfx": "whoosh",
                "reaction_emoji": "",
            },
        ]
        caption = (
            f"💡 Conocé este dato técnico sobre {title.lower()} ({brand}) para ahorrar tiempo y lograr terminaciones profesionales.\n"
            "Guardá este Reel y consultanos por stock disponible en nuestro local.\n\n"
            "📲 WhatsApp 3751-345909 (Eldorado, Misiones). ¡¡Te esperamos!!"
        )

    vmodel = THEME_TO_VISUAL_MODEL.get(tid, "action_3d")
    default_cues_map: dict[str, list[str]] = {
        "blueprint_curioso": ["wave_hook", "race_bars", "circuit_leak", "callout_pin", "spec_cards", "cta_badge"],
        "tutorial_cards": ["intro_product", "angle_gauge", "wall_pass", "checklist_3", "product_chips", "cta_editorial"],
        "sketch_chat": ["clock_intro", "blur_photo", "kalu_reply", "clac_shake", "solved_product", "cta_chat"],
        "comic_strip": ["comic_cover", "panel_cliente", "panel_kalu_tool", "panel_tension", "panel_jaja", "panel_cta"],
        "mito_realidad": ["split_hook", "myth_stamp", "radar_wipe", "savings_bars", "bulb_spotlight", "cta_myth"],
    }
    if vmodel in default_cues_map:
        cues = default_cues_map[vmodel]
        for i_sc, sc_d in enumerate(scenes):
            sc_d.setdefault("visual_cue", cues[min(i_sc, len(cues) - 1)])
            sc_d.setdefault("speaker", "kalu")

    return {
        "title": _strip_pillow_emojis(f"{theme['hook_badge']} · {brand}")[:38],
        "hook_badge": _strip_pillow_emojis(theme["hook_badge"]),
        "mood": theme["mood"],
        "visual_model": vmodel,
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
    vmodel = str(raw.get("visual_model") or THEME_TO_VISUAL_MODEL.get(theme["id"], "action_3d")).strip().lower()
    default_cues_map: dict[str, list[str]] = {
        "blueprint_curioso": ["wave_hook", "race_bars", "circuit_leak", "callout_pin", "spec_cards", "cta_badge"],
        "tutorial_cards": ["intro_product", "angle_gauge", "wall_pass", "checklist_3", "product_chips", "cta_editorial"],
        "sketch_chat": ["clock_intro", "blur_photo", "kalu_reply", "clac_shake", "solved_product", "cta_chat"],
        "comic_strip": ["comic_cover", "panel_cliente", "panel_kalu_tool", "panel_tension", "panel_jaja", "panel_cta"],
        "mito_realidad": ["split_hook", "myth_stamp", "radar_wipe", "savings_bars", "bulb_spotlight", "cta_myth"],
    }
    max_hl = 64 if vmodel in ("sketch_chat", "comic_strip") else 38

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
        narration = _strip_reel_banned_phrases(_strip_forbidden(str(sc.get("narration", "")).strip()))
        if not narration:
            continue
        raw_hl = _strip_pillow_emojis(
            _strip_reel_banned_phrases(_strip_forbidden(str(sc.get("headline", product.get("title", "FERRETERÍA KALU")))))
        )
        hl_text = raw_hl if vmodel == "sketch_chat" else raw_hl.upper()
        sc_norm: dict[str, Any] = {
            "pose": pose,
            "narration": narration,
            "headline": hl_text[:max_hl],
            "sub_badge": _strip_pillow_emojis(_strip_reel_banned_phrases(_strip_forbidden(str(sc.get("sub_badge", ""))))).upper()[:42],
            "show_product": bool(sc.get("show_product", idx >= 1)),
            "sfx": sfx,
            "camera": camera,
            "vfx": vfx,
        }
        speaker = str(sc.get("speaker") or "").strip().lower()
        if speaker in ("kalu", "narrador", "cliente", "clienta"):
            sc_norm["speaker"] = speaker
        vcue = str(sc.get("visual_cue") or "").strip()
        if not vcue and vmodel in default_cues_map:
            cues = default_cues_map[vmodel]
            vcue = cues[min(idx, len(cues) - 1)]
        if vcue:
            sc_norm["visual_cue"] = vcue
        scene_img = str(sc.get("scene_image") or "").strip()
        if scene_img:
            sc_norm["scene_image"] = scene_img
        scenes_out.append(sc_norm)

    if not scenes_out or _word_count(scenes_out) < 68:
        return _fallback_reel_script(theme, product)

    # Guarantee total word count >= 82 so spoken audio + pauses comfortably exceeds 30 seconds
    if _word_count(scenes_out) < 82:
        cta_cue = default_cues_map[vmodel][-1] if vmodel in default_cues_map else ""
        cta_sc: dict[str, Any] = {
            "pose": "cta",
            "narration": (
                f"Si querés más detalles de {product.get('title', 'este producto').lower()} "
                "para tu proyecto en casa o la obra, escribinos al WhatsApp 3751-345909 "
                "que te asesoramos al toque en Eldorado, Misiones."
            ),
            "headline": "CONSEGUILO EN KALU",
            "sub_badge": "WHATSAPP 3751-345909",
            "show_product": True,
            "sfx": "whoosh",
            "camera": "push_in",
            "vfx": "motes",
        }
        if cta_cue:
            cta_sc["visual_cue"] = cta_cue
        scenes_out.append(cta_sc)

    if scenes_out:
        cleaned_last = _strip_reel_banned_phrases(scenes_out[-1]["narration"], strip_trailing_esperamos=True)
        if cleaned_last:
            scenes_out[-1]["narration"] = cleaned_last

    return {
        "title": _strip_pillow_emojis(_strip_forbidden(str(raw.get("title") or theme["label"]))).upper()[:38],
        "hook_badge": _strip_pillow_emojis(_strip_forbidden(str(raw.get("hook_badge") or theme["hook_badge"]))).upper()[:28],
        "mood": str(raw.get("mood") or theme["mood"]) if raw.get("mood") in ("upbeat", "comedy", "curious") else theme["mood"],
        "visual_model": vmodel,
        "caption_ig": _strip_reel_banned_phrases(_strip_forbidden(str(raw.get("caption_ig") or ""))),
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
  "caption_ig": "Descripción comercial y amigable para publicar el Reel en Instagram (sin precios, sin muletillas informales, WhatsApp 3751-345909, ¡¡Te esperamos!!).",
  "hashtags": ["#FerreteriaKALU", "#EldoradoMisiones", "#Misiones", "#ReelsFerreteria", "#Herramientas"],
  "scenes": [
    {{
      "pose": "saludo | explicando | sorprendido | risa | mostrando | cta",
      "narration": "Texto hablado claro y profesional en español argentino comercial de ferretería (13 a 18 palabras por escena).",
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
2. Tono **profesional, amigable y comercial de ferretería/comercio** (Eldorado, Misiones). Usá vocabulario técnico y de mostrador (rendimiento, precisión, durabilidad, seguridad, terminación, asesoramiento, stock). **PROHIBIDO** usar muletillas o vocabulario informal como "che", "vos", "chamigo", "ey", "laburo", "una masa", "al pedo" o "posta".
3. NUNCA menciones precios, plata ni signos "$". Tampoco uses el antiguo slogan del mostrador sobre consultas que no molestan. Solo características, uso, humor o curiosidad. No pongas emojis en `headline`, `sub_badge`, `title` ni `hook_badge` (solo en `caption_ig`).
4. La escena 1 tiene que enganchar en los primeros 3 segundos; en la escena 3 mostrá la herramienta trabajando en el taller (usando `"sfx": "grinder"`, `"camera": "action_shake"` y `"vfx": "sparks"` cuando corta/desbasta); y la escena 6 siempre cierra con `"pose": "cta"` invitando al WhatsApp **3751-345909** en **Ferretería KALU** **sin** añadir slogans de consulta ni decir *"te esperamos"* (porque el sistema agrega automáticamente el remate **"¡¡Te esperamos!!"** tras 1 segundo de pausa).
5. Si usás un chiste o remate gracioso en una escena, poné `"pose": "risa"` y `"sfx": "rimshot"`.
6. Los números escritos hablados mejor con letras en `"narration"` (ej. "ocho pulgadas", "ciento ochenta milímetros") salvo el teléfono `3751-345909`, para que el locutor los pronuncie natural."""

    try:
        parsed = call_gemini_json([{"text": prompt}], api_key=key)
        return _normalize_script(parsed, theme, product)
    except Exception as exc:
        print(f"Aviso Gemini script Reel ({exc}); usando guion respaldo KALU.")
        return _fallback_reel_script(theme, product)


def format_reels_plan_documents(reels_plan: dict[str, Any], brand_cfg: dict[str, Any]) -> tuple[str, str]:
    days = [str(r.get("day_label") or "") for r in reels_plan.get("reels", []) if r.get("day_label")]
    if len(days) >= 2:
        days_str = f"{', '.join(days[:-1])} y {days[-1]}"
    elif days:
        days_str = days[0]
    else:
        days_str = "Lunes, Miércoles y Viernes"
    md_lines = [
        "# Plan Semanal Reels Animados — Ferretería KALU",
        f"**Semana:** {reels_plan['monday']} al {reels_plan['friday']}  ",
        f"**Total de Reels:** {reels_plan['total_pieces']} ({days_str} · 30+ seg cada uno)  ",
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


def build_five_model_showcase_specs(catalog: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Build 5 distinct ~32-36s showcase Reel specs (Dato Curioso, Paso a Paso, Gracioso, Chiste, Mito vs Realidad)."""
    by_id = {str(p.get("id")): p for p in catalog}
    fallback_prod = next((p for p in catalog if p.get("cutout_path")), catalog[0] if catalog else {})

    def _pick(pid: str) -> dict[str, Any]:
        return by_id.get(pid) or fallback_prod

    specs = [
        {
            "filename": "modelo_01_dato_curioso_disyuntor_sica.mp4",
            "cover_filename": "modelo_01_dato_curioso_portada.jpg",
            "label": "Modelo 1 · Dato Curioso (Blueprint Técnico)",
            "product": _pick("disyuntor_diferencial_bipolar_sica"),
            "script": {
                "title": "DATO CURIOSO DISYUNTOR SICA",
                "hook_badge": "DATO CURIOSO",
                "mood": "curious",
                "visual_model": "blueprint_curioso",
                "caption_ig": (
                    "⚡ ¿Sabías que este aparatito de tu tablero es diez veces más rápido que un parpadeo humano?\n"
                    "El disyuntor diferencial bipolar SICA detecta fugas en milisegundos y corta antes de que lo sientas.\n\n"
                    "📲 Consultanos por WhatsApp al 3751-345909 (Eldorado, Misiones). ¡¡Te esperamos!!"
                ),
                "hashtags": ["#FerreteriaKALU", "#EldoradoMisiones", "#DatoCurioso", "#Electricidad", "#SICA"],
                "scenes": [
                    {
                        "pose": "sorprendido",
                        "speaker": "narrador",
                        "visual_cue": "wave_hook",
                        "sfx": "zap",
                        "headline": "¿10 VECES MÁS RÁPIDO QUE UN PARPADEO?",
                        "sub_badge": "DATO ELÉCTRICO EN KALU",
                        "show_product": False,
                        "narration": "¿Sabías que este aparato de tu tablero es diez veces más rápido que un parpadeo humano?",
                    },
                    {
                        "pose": "explicando",
                        "speaker": "narrador",
                        "visual_cue": "race_bars",
                        "sfx": "ding",
                        "headline": "TREINTA MILISEGUNDOS REALES",
                        "sub_badge": "CARRERA CONTRA EL TIEMPO",
                        "show_product": True,
                        "narration": "Un parpadeo tarda trescientos milisegundos, pero el disyuntor SICA corta en menos de treinta milisegundos.",
                    },
                    {
                        "pose": "explicando",
                        "speaker": "narrador",
                        "visual_cue": "circuit_leak",
                        "sfx": "zap",
                        "headline": "MIDE FASE Y NEUTRO",
                        "sub_badge": "DETECCIÓN DE FUGA EN VIVO",
                        "show_product": False,
                        "narration": "Mide todo el tiempo lo que entra y vuelve; si algo se fuga, corta antes de la descarga.",
                    },
                    {
                        "pose": "mostrando",
                        "speaker": "kalu",
                        "visual_cue": "callout_pin",
                        "sfx": "pop",
                        "headline": "APRETÁ EL BOTÓN TEST",
                        "sub_badge": "UNA VEZ AL MES EN TU TABLERO",
                        "show_product": True,
                        "narration": "Dato clave de taller: apretá el botón test una vez al mes para probar el mecanismo.",
                    },
                    {
                        "pose": "mostrando",
                        "speaker": "kalu",
                        "visual_cue": "spec_cards",
                        "sfx": "ding",
                        "headline": "DISYUNTOR BIPOLAR SICA",
                        "sub_badge": "HOGAR · OBRA · TALLER",
                        "show_product": True,
                        "narration": "El disyuntor bipolar SICA cuida a tu familia y tus herramientas sin fallar en Misiones.",
                    },
                    {
                        "pose": "cta",
                        "speaker": "kalu",
                        "visual_cue": "cta_badge",
                        "sfx": "whoosh",
                        "headline": "CONSEGUILO EN KALU",
                        "sub_badge": "WHATSAPP 3751-345909",
                        "show_product": True,
                        "narration": "Conseguilo en Ferretería KALU, Eldorado. Escribinos al WhatsApp 3751-345909.",
                    },
                ],
            },
        },
        {
            "filename": "modelo_02_paso_a_paso_espatula_bremen.mp4",
            "cover_filename": "modelo_02_paso_a_paso_portada.jpg",
            "label": "Modelo 2 · Paso a Paso (Tarjetas Limpias)",
            "product": _pick("espatulas_bremen_madera"),
            "script": {
                "title": "PASO A PASO ESPÁTULA BREMEN",
                "hook_badge": "PASO A PASO",
                "mood": "upbeat",
                "visual_model": "tutorial_cards",
                "caption_ig": (
                    "🎨 ¿Querés dejar la pared liso espejo sin rayar todo con el enduido?\n"
                    "Guardate estos 3 pasos rápidos con la espátula BREMEN de acero templado y mango madera.\n\n"
                    "📲 Escribinos al WhatsApp 3751-345909 (Eldorado, Misiones). ¡¡Te esperamos!!"
                ),
                "hashtags": ["#FerreteriaKALU", "#EldoradoMisiones", "#PasoAPaso", "#Pintura", "#BREMEN"],
                "scenes": [
                    {
                        "pose": "saludo",
                        "speaker": "kalu",
                        "visual_cue": "intro_product",
                        "sfx": "whoosh",
                        "headline": "ENDUÍ PROLIJO SIN RAYAS",
                        "sub_badge": "CON ESPÁTULA BREMEN",
                        "show_product": True,
                        "narration": "¿Querés dejar la pared liso espejo sin renegar con el enduido? Mirá estos tres pasos con Bremen.",
                    },
                    {
                        "pose": "explicando",
                        "speaker": "kalu",
                        "visual_cue": "angle_gauge",
                        "sfx": "ding",
                        "headline": "PASO 1 · ÁNGULO IDEAL",
                        "sub_badge": "INCLINACIÓN DE CUARENTA GRADOS",
                        "show_product": True,
                        "narration": "Paso uno: apoyá la hoja a cuarenta grados, nunca muy parada ni muy acostada sobre la pared.",
                    },
                    {
                        "pose": "mostrando",
                        "speaker": "kalu",
                        "visual_cue": "wall_pass",
                        "sfx": "pop",
                        "headline": "PASO 2 · PASADA CONTINUA",
                        "sub_badge": "CAPA FINA SIN APRETAR",
                        "show_product": False,
                        "narration": "Paso dos: deslizá de un tirón largo y parejo sin apretar fuerte, dejando que el acero acompañe.",
                    },
                    {
                        "pose": "explicando",
                        "speaker": "kalu",
                        "visual_cue": "checklist_3",
                        "sfx": "ding",
                        "headline": "PASO 3 · LIMPIÁ Y REPASÁ",
                        "sub_badge": "MENOS LIJA DESPUÉS",
                        "show_product": False,
                        "narration": "Paso tres: limpiá el filo en cada pasada y aplicá capas finas para lijar casi nada después.",
                    },
                    {
                        "pose": "mostrando",
                        "speaker": "kalu",
                        "visual_cue": "product_chips",
                        "sfx": "pop",
                        "headline": "ESPÁTULA BREMEN EN KALU",
                        "sub_badge": "ACERO TEMPLADO · MANGO MADERA",
                        "show_product": True,
                        "narration": "La espátula Bremen de acero templado y mango madera te da flexibilidad justa desde la primera mano.",
                    },
                    {
                        "pose": "cta",
                        "speaker": "kalu",
                        "visual_cue": "cta_editorial",
                        "sfx": "whoosh",
                        "headline": "PEDILA EN KALU ELDORADO",
                        "sub_badge": "WHATSAPP 3751-345909",
                        "show_product": True,
                        "narration": "Pasate por Ferretería KALU en Eldorado o escribinos al WhatsApp 3751-345909.",
                    },
                ],
            },
        },
        {
            "filename": "modelo_03_situacion_graciosa_chat_kalu.mp4",
            "cover_filename": "modelo_03_situacion_graciosa_portada.jpg",
            "label": "Modelo 3 · Situación Graciosa (Sketch Chat Doble Voz)",
            "product": _pick("llave_ajustable_con_grip_biassoni_8"),
            "script": {
                "title": "COSAS DEL MOSTRADOR · EL COSITO",
                "hook_badge": "COSAS DEL MOSTRADOR",
                "mood": "comedy",
                "visual_model": "sketch_chat",
                "caption_ig": (
                    "😂 ¿Cuántas veces vinieron o mandaron foto pidiendo 'el cosito metálico que hace clac clac'?\n"
                    "En Ferretería KALU nos reímos un rato y te desciframos al toque la herramienta justa.\n\n"
                    "📲 Mandanos tu foto real al WhatsApp 3751-345909 (Eldorado, Misiones). ¡¡Te esperamos!!"
                ),
                "hashtags": ["#FerreteriaKALU", "#EldoradoMisiones", "#HumorFerretero", "#CosasDelMostrador", "#BIASSONI"],
                "scenes": [
                    {
                        "pose": "saludo",
                        "speaker": "cliente",
                        "visual_cue": "clock_intro",
                        "sfx": "msg",
                        "headline": "Che maestro, necesito el cosito metálico que aprieta caños",
                        "sub_badge": "SIN MEDIDA PERO CON FE",
                        "show_product": False,
                        "narration": "Che maestro, buen día, necesito el cosito metálico que aprieta los caños abajo del lavadero.",
                    },
                    {
                        "pose": "sorprendido",
                        "speaker": "cliente",
                        "visual_cue": "blur_photo",
                        "sfx": "boing",
                        "headline": "Te mandé esta foto borrosa... pero era más grande creo",
                        "sub_badge": "ZOOM EXTREMO A LA NADA",
                        "show_product": False,
                        "narration": "Acá te muestro esta foto re borrosa de ayer, igual creo que era un poquito más grande.",
                    },
                    {
                        "pose": "explicando",
                        "speaker": "kalu",
                        "visual_cue": "kalu_reply",
                        "sfx": "msg",
                        "headline": "¿Tiene ruedita para regular o es fija? Decime la medida",
                        "sub_badge": "MODO DETECTIVE ACTIVADO",
                        "show_product": False,
                        "narration": "A ver amigo, decime si tiene ruedita para regular o qué medida de tuerca querés agarrar.",
                    },
                    {
                        "pose": "risa",
                        "speaker": "cliente",
                        "visual_cue": "clac_shake",
                        "sfx": "clank",
                        "headline": "Y hace así clac clac cuando movés el pulgar viste",
                        "sub_badge": "EFECTO DE SONIDO INCLUIDO",
                        "show_product": False,
                        "narration": "No sé la medida, pero hace clac clac cuando girás la ruedita con el dedo gordo, ¿viste?",
                    },
                    {
                        "pose": "mostrando",
                        "speaker": "kalu",
                        "visual_cue": "solved_product",
                        "sfx": "rimshot",
                        "headline": "¡Listo! Llave Ajustable Biassoni de ocho pulgadas",
                        "sub_badge": "TE ENTENDEMOS IGUAL",
                        "show_product": True,
                        "narration": "¡Ya te saqué la ficha! Buscabas una llave ajustable Biassoni de ocho pulgadas con grip antideslizante.",
                    },
                    {
                        "pose": "cta",
                        "speaker": "kalu",
                        "visual_cue": "cta_chat",
                        "sfx": "msg",
                        "headline": "MANDANOS FOTO POR WHATSAPP",
                        "sub_badge": "3751-345909 · KALU ELDORADO",
                        "show_product": True,
                        "narration": "No adivines más: mandanos tu foto al WhatsApp 3751-345909 que en KALU te ayudamos al toque.",
                    },
                ],
            },
        },
        {
            "filename": "modelo_04_chiste_comic_pinza_biassoni.mp4",
            "cover_filename": "modelo_04_chiste_comic_portada.jpg",
            "label": "Modelo 4 · Chiste Ferretero (Historieta Cómic)",
            "product": _pick("pinza_universal_biassoni_8_2"),
            "script": {
                "title": "CHISTE · LA PINZA Y LA SUEGRA",
                "hook_badge": "CHISTE FERRETERO",
                "mood": "comedy",
                "visual_model": "comic_strip",
                "caption_ig": (
                    "😂 ¡Decime si no te sacó una sonrisa este chiste del mostrador de KALU!\n"
                    "Para alambre, cables y tornillos, la Pinza Universal BIASSONI de 8\" se la re banca.\n\n"
                    "📲 Etiquetá a tu amigo y escribinos al 3751-345909 (Eldorado, Misiones). ¡¡Te esperamos!!"
                ),
                "hashtags": ["#FerreteriaKALU", "#EldoradoMisiones", "#ChisteFerretero", "#Humor", "#BIASSONI"],
                "scenes": [
                    {
                        "pose": "saludo",
                        "speaker": "kalu",
                        "visual_cue": "comic_cover",
                        "sfx": "whoosh",
                        "headline": "CHISTE DEL MOSTRADOR",
                        "sub_badge": "EDICIÓN ELDORADO · KALU",
                        "show_product": True,
                        "narration": "¡Buenas Misiones! Escuchate este chiste clásico que nos contaron hoy temprano acá en Ferretería KALU.",
                    },
                    {
                        "pose": "sorprendido",
                        "speaker": "kalu",
                        "visual_cue": "panel_cliente",
                        "sfx": "pop",
                        "headline": "¡MAESTRO! ESTA PINZA NO ME SIRVE PARA NADA",
                        "sub_badge": "EL CLIENTE MUY DECIDIDO",
                        "show_product": True,
                        "narration": "Llega un vecino medio apurado y me dice: maestro, vengo a devolver esta pinza, no corta nada.",
                    },
                    {
                        "pose": "explicando",
                        "speaker": "kalu",
                        "visual_cue": "panel_kalu_tool",
                        "sfx": "ding",
                        "headline": "PERO SI LA BIASSONI CORTA ALAMBRE ACERADO AL TOQUE",
                        "sub_badge": "ACERO FORJADO REAL",
                        "show_product": True,
                        "narration": "Lo miro sorprendido y le digo: imposible che, si esta Biassoni corta alambre acerado de una.",
                    },
                    {
                        "pose": "sorprendido",
                        "speaker": "kalu",
                        "visual_cue": "panel_tension",
                        "sfx": "boing",
                        "headline": "ES QUE QUERÍA CORTAR LA LENGUA DE MI SUEGRA",
                        "sub_badge": "ALERTA EN CASA",
                        "show_product": False,
                        "narration": "Y el tipo me mira serio y contesta: es que la probé con la lengua de mi suegra.",
                    },
                    {
                        "pose": "risa",
                        "speaker": "kalu",
                        "visual_cue": "panel_jaja",
                        "sfx": "rimshot",
                        "headline": "¡PARA ESO NO HAY GARANTÍA AMIGO!",
                        "sub_badge": "¡CLÁSICO EN KALU!",
                        "show_product": True,
                        "narration": "¡Ja ja! Para alambre, cables y tornillos va como piña; para suegras ya no damos garantía.",
                    },
                    {
                        "pose": "cta",
                        "speaker": "kalu",
                        "visual_cue": "panel_cta",
                        "sfx": "whoosh",
                        "headline": "COMPARTILO CON ESE AMIGO",
                        "sub_badge": "WHATSAPP 3751-345909",
                        "show_product": True,
                        "narration": "Etiquetá a tu amigo ferretero y pasate por Ferretería KALU, Eldorado. WhatsApp 3751-345909.",
                    },
                ],
            },
        },
        {
            "filename": "modelo_05_mito_vs_realidad_led_candela.mp4",
            "cover_filename": "modelo_05_mito_vs_realidad_portada.jpg",
            "label": "Modelo 5 · Mito vs Realidad (Sello + Radar en Vivo)",
            "product": _pick("lampara_led_candela_a60_sensor_movimiento"),
            "script": {
                "title": "MITO VS REALIDAD · LED SENSOR",
                "hook_badge": "MITO VS REALIDAD",
                "mood": "curious",
                "visual_model": "mito_realidad",
                "caption_ig": (
                    "💡 ¿Mito o realidad que las lámparas con sensor de movimiento gastan todo el día?\n"
                    "La LED A60 con sensor CANDELA solo se activa cuando pasás y se enrosca en portalámpara común E27.\n\n"
                    "📲 Consultanos al WhatsApp 3751-345909 (Eldorado, Misiones). ¡¡Te esperamos!!"
                ),
                "hashtags": ["#FerreteriaKALU", "#EldoradoMisiones", "#MitoVsRealidad", "#CANDELA", "#AhorroEnergia"],
                "scenes": [
                    {
                        "pose": "sorprendido",
                        "speaker": "narrador",
                        "visual_cue": "split_hook",
                        "sfx": "whoosh",
                        "headline": "¿EL FOCO CON SENSOR GASTA TODO EL DÍA?",
                        "sub_badge": "MITO VS REALIDAD EN KALU",
                        "show_product": True,
                        "narration": "Mucha gente piensa que la lámpara LED con sensor gasta luz todo el día. ¿Mito o realidad?",
                    },
                    {
                        "pose": "explicando",
                        "speaker": "narrador",
                        "visual_cue": "myth_stamp",
                        "sfx": "stamp",
                        "headline": "DICEN QUE NO PARA DE CONSUMIR",
                        "sub_badge": "VEREDICTO DEL TALLER",
                        "show_product": False,
                        "narration": "Muchos creen que el sensor queda gastando como un foco común prendido toda la noche. Mito falso.",
                    },
                    {
                        "pose": "mostrando",
                        "speaker": "narrador",
                        "visual_cue": "radar_wipe",
                        "sfx": "ding",
                        "headline": "SOLO SE ENCIENDE AL PASAR",
                        "sub_badge": "SENSOR INTELIGENTE CANDELA",
                        "show_product": True,
                        "narration": "La realidad es que de día ni prende y de noche solo enciende segundos cuando alguien pasa.",
                    },
                    {
                        "pose": "explicando",
                        "speaker": "kalu",
                        "visual_cue": "savings_bars",
                        "sfx": "pop",
                        "headline": "AHORRO REAL EN PASILLOS",
                        "sub_badge": "HASTA OCHENTA POR CIENTO MENOS",
                        "show_product": True,
                        "narration": "En pasillos, cocheras o entradas terminás ahorrando muchísimo en consumo frente a una luz fija.",
                    },
                    {
                        "pose": "mostrando",
                        "speaker": "kalu",
                        "visual_cue": "bulb_spotlight",
                        "sfx": "ding",
                        "headline": "LED SENSOR CANDELA A60",
                        "sub_badge": "ROSCA COMÚN · CERO CABLES",
                        "show_product": True,
                        "narration": "Esta lámpara Candela se enrosca en cualquier portalámpara común y no necesita cables extra ni electricista.",
                    },
                    {
                        "pose": "cta",
                        "speaker": "kalu",
                        "visual_cue": "cta_myth",
                        "sfx": "whoosh",
                        "headline": "PEDILA EN FERRETERÍA KALU",
                        "sub_badge": "WHATSAPP 3751-345909",
                        "show_product": True,
                        "narration": "Buscala en Ferretería KALU, Eldorado. Escribinos al WhatsApp 3751-345909.",
                    },
                ],
            },
        },
    ]
    return specs

