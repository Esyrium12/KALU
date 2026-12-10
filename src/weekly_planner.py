"""Weekly Mon-Fri Instagram content planner for Ferretería KALU (1-3 items/day, varied styles & formats)."""
from __future__ import annotations

import datetime as dt
import random
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

ARG_TZ = ZoneInfo("America/Argentina/Buenos_Aires")

DAY_LABELS = [
    ("01_Lunes", "Lunes"),
    ("02_Martes", "Martes"),
    ("03_Miercoles", "Miércoles"),
    ("04_Jueves", "Jueves"),
    ("05_Viernes", "Viernes"),
]

POST_SUGGESTED_HOURS = ["10:30 hs", "15:30 hs", "19:30 hs"]

# Unified approved format (Modelo C: Ficha Técnica) for all Posts and Stories
POST_VARIANTS = ["C"]
STORY_VARIANTS = ["C"]


def next_monday_arg(now: dt.datetime | None = None) -> dt.date:
    current = (now or dt.datetime.now(ARG_TZ)).astimezone(ARG_TZ).date()
    # weekday(): Monday=0 ... Sunday=6
    days_ahead = (7 - current.weekday()) % 7
    if days_ahead == 0:
        days_ahead = 7 if (now and now.astimezone(ARG_TZ).hour >= 15) else 0
    return current + dt.timedelta(days=days_ahead)


def _daily_counts_for_week(monday: dt.date) -> list[int]:
    """Generate a varied 1..3 count for each day Mon-Fri (total typically 9-11)."""
    seed = int(monday.strftime("%Y%W"))
    rng = random.Random(seed)
    counts = [rng.choice([1, 2, 2, 3]) for _ in range(5)]
    # Ensure variety: not all identical, at least one 2 or 3, and between 7 and 13 total
    if len(set(counts)) == 1:
        counts[rng.randrange(5)] = 3 if counts[0] < 3 else 1
    if sum(counts) < 7:
        counts[2] = 3
    return counts


def _daily_formats(count: int, day_idx: int, rng: random.Random) -> list[str]:
    """Pick varied combinations of post (4:5) and story (9:16) for a day."""
    if count == 1:
        return ["post" if day_idx % 2 == 0 else "story"]
    if count == 2:
        return ["post", "story"] if day_idx % 2 == 0 else ["story", "post"]
    return rng.sample(["post", "story", "story"], 3) if day_idx % 2 == 1 else ["post", "post", "story"]


def build_weekly_plan(
    catalog: list[dict[str, Any]],
    new_product_ids: set[str] | None = None,
    monday: dt.date | None = None,
) -> dict[str, Any]:
    """Build Monday-Friday plan picking new items first, then queued unused, then oldest recycled."""
    target_monday = monday or next_monday_arg()
    new_ids = new_product_ids or set()
    seed = int(target_monday.strftime("%Y%W"))
    rng = random.Random(seed + 17)

    eligible = [p for p in catalog if p.get("cutout_path")]
    if not eligible:
        raise RuntimeError("El catálogo no tiene productos con imagen recortada disponible.")

    def sort_key(prod: dict[str, Any]) -> tuple[int, int, str, int]:
        is_new = 0 if prod["id"] in new_ids else 1
        never_used = 0 if int(prod.get("times_used", 0)) == 0 else 1
        last_used = str(prod.get("last_used_at") or "1970-01-01T00:00:00")
        times = int(prod.get("times_used", 0))
        return (is_new, never_used, last_used, times)

    ordered = sorted(eligible, key=sort_key)

    counts = _daily_counts_for_week(target_monday)
    used_this_week: set[str] = set()
    used_variants_recently: list[str] = []
    days_plan: list[dict[str, Any]] = []
    piece_counter = 1

    for day_idx, (folder_name, label_es) in enumerate(DAY_LABELS):
        day_date = target_monday + dt.timedelta(days=day_idx)
        day_count = counts[day_idx]
        formats = _daily_formats(day_count, day_idx, rng)
        day_items = []

        for slot_idx, fmt in enumerate(formats):
            # Choose next unused product in week; fall back to full rotation if catalog smaller than slots
            candidates = [p for p in ordered if p["id"] not in used_this_week]
            if not candidates:
                candidates = ordered
            prod = candidates[0]
            used_this_week.add(prod["id"])
            # Rotate chosen item to back if catalog overflows slots
            ordered = [p for p in ordered if p["id"] != prod["id"]] + [prod]

            pool = STORY_VARIANTS if fmt == "story" else POST_VARIANTS
            last_var = prod.get("last_variant")
            variant_candidates = [v for v in pool if v != last_var and (not used_variants_recently or v != used_variants_recently[-1])]
            if not variant_candidates:
                variant_candidates = [v for v in pool if v != last_var] or pool
            variant = variant_candidates[0]
            used_variants_recently.append(variant)

            origin_tag = (
                "NUEVO"
                if prod["id"] in new_ids
                else ("EN COLA" if int(prod.get("times_used", 0)) == 0 else "RECICLADO")
            )
            suggested_hour = POST_SUGGESTED_HOURS[min(slot_idx, len(POST_SUGGESTED_HOURS) - 1)]
            filename = f"{slot_idx + 1:02d}_{fmt}_{prod['id']}_var{variant}.png"

            day_items.append(
                {
                    "piece_number": piece_counter,
                    "slot": slot_idx + 1,
                    "product_id": prod["id"],
                    "product": prod,
                    "format": fmt,
                    "variant": variant,
                    "origin": origin_tag,
                    "suggested_hour": suggested_hour,
                    "filename": filename,
                }
            )
            piece_counter += 1

        days_plan.append(
            {
                "day_folder": folder_name,
                "day_label": label_es,
                "date": day_date.isoformat(),
                "items": day_items,
            }
        )

    friday = target_monday + dt.timedelta(days=4)
    week_folder = f"Semana_{target_monday.isoformat()}_al_{friday.isoformat()}"
    return {
        "week_folder": week_folder,
        "monday": target_monday.isoformat(),
        "friday": friday.isoformat(),
        "total_pieces": sum(len(d["items"]) for d in days_plan),
        "days": days_plan,
    }


def _default_caption(prod: dict[str, Any], brand_cfg: dict[str, Any]) -> str:
    if prod.get("caption_ig"):
        base = prod["caption_ig"].strip()
    else:
        bullets_txt = "\n".join(
            f"✅ {b['head']}: {b['desc']}" for b in prod.get("bullets", [])[:4]
        )
        base = (
            f"🔧 {prod.get('title', '').title()} — {prod.get('brand', '')}\n"
            f"{prod.get('subtitle', '')}\n\n"
            f"{bullets_txt}\n\n"
            f"📲 Consultanos por WhatsApp al {brand_cfg['whatsapp']} ({brand_cfg['slogan']}).\n"
            f"🟠 Conseguilo en Ferretería KALU."
        )
    hashtags = prod.get("hashtags") or brand_cfg.get("default_hashtags", [])
    tags_line = " ".join(hashtags[:8])
    return f"{base}\n\n{tags_line}".strip()


def format_plan_documents(plan: dict[str, Any], brand_cfg: dict[str, Any]) -> tuple[str, str]:
    """Return (markdown_text, plain_text) for copys_y_plan_semanal."""
    md_lines = [
        f"# Plan Semanal Instagram — Ferretería KALU",
        f"**Semana:** {plan['monday']} al {plan['friday']}  ",
        f"**Total de piezas:** {plan['total_pieces']} (Lunes a Viernes, 1 a 3 por día)  ",
        f"**Modalidad:** Solo producto + características (sin precios)\n",
        "---\n",
    ]
    txt_lines = [
        "====================================================",
        "  PLAN SEMANAL INSTAGRAM - FERRETERÍA KALU",
        f"  Semana: {plan['monday']} al {plan['friday']}",
        f"  Total de piezas: {plan['total_pieces']}",
        "====================================================\n",
    ]

    for day in plan["days"]:
        md_lines.append(f"## {day['day_label']} ({day['date']}) — {len(day['items'])} publicación(es)\n")
        txt_lines.append(f"--- {day['day_label'].upper()} ({day['date']}) [{len(day['items'])} pieza(s)] ---")

        for item in day["items"]:
            prod = item["product"]
            fmt_label = "Historia (9:16 · 1080×1920)" if item["format"] == "story" else "Post Feed (4:5 · 1080×1350)"
            caption = _default_caption(prod, brand_cfg)

            md_lines.extend(
                [
                    f"### {item['slot']}. {prod['brand']} — {prod['title']}",
                    f"- **Archivo:** `{day['day_folder']}/{item['filename']}`",
                    f"- **Formato:** {fmt_label} · **Plantilla:** Variante {item['variant']} · **Origen:** {item['origin']}",
                    f"- **Horario sugerido (ARG):** {item['suggested_hour']}\n",
                    "**Copy listo para copiar y pegar:**",
                    "```text",
                    caption,
                    "```\n",
                ]
            )
            txt_lines.extend(
                [
                    f"  [{item['slot']}] {prod['brand']} - {prod['title']}",
                    f"      Archivo : {day['day_folder']}/{item['filename']}",
                    f"      Formato : {fmt_label} | Variante {item['variant']} | {item['origin']}",
                    f"      Horario : {item['suggested_hour']}",
                    "      Copy:",
                    *[f"        {line}" for line in caption.splitlines()],
                    "",
                ]
            )

    return "\n".join(md_lines), "\n".join(txt_lines)
