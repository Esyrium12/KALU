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

POST_SUGGESTED_HOURS = ["08:00 hs", "08:00 hs", "08:00 hs"]
NORMAL_DAY_HOURS = ["08:00 hs", "08:00 hs", "08:00 hs"]
AFTERNOON_RESCHEDULE_HOURS: dict[int, list[str]] = {
    1: ["14:30 hs"],
    2: ["14:30 hs", "19:00 hs"],
    3: ["14:30 hs", "17:00 hs", "19:30 hs"],
}
WEEKDAY_LABELS_ES = {
    0: "Lunes",
    1: "Martes",
    2: "Miércoles",
    3: "Jueves",
    4: "Viernes",
}

# Unified approved format (Modelo C: Ficha Técnica) for all Posts and Stories
POST_VARIANTS = ["C"]
STORY_VARIANTS = ["C"]


def next_monday_arg(now: dt.datetime | None = None) -> dt.date:
    current = (now or dt.datetime.now(ARG_TZ)).astimezone(ARG_TZ).date()
    # weekday(): Monday=0 ... Sunday=6
    days_ahead = (7 - current.weekday()) % 7
    if days_ahead == 0:
        days_ahead = 7 if (now and now.astimezone(ARG_TZ).hour >= 15) else 0
    # Always target 1 full week ahead (+7 days) so there is a full week for review/changes.
    return current + dt.timedelta(days=days_ahead + 7)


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

    eligible = [p for p in catalog if p.get("cutout_path") and not p.get("needs_better_photo")]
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


def _build_schedule_lines(plan: dict[str, Any]) -> list[str]:
    grouped: dict[str, list[dict[str, Any]]] = {}
    deferred: list[dict[str, Any]] = []
    for day in plan.get("days", []):
        for it in day.get("items", []):
            if it.get("deferred_to_next_week"):
                deferred.append(it)
            else:
                eff_date = str(it.get("scheduled_date") or day["date"])
                grouped.setdefault(eff_date, []).append(it)

    lines: list[str] = []
    for date_str in sorted(grouped.keys()):
        d = dt.date.fromisoformat(date_str)
        day_name = WEEKDAY_LABELS_ES.get(d.weekday(), d.strftime("%A"))
        parts = []
        for it in sorted(
            grouped[date_str],
            key=lambda x: (str(x.get("scheduled_hour") or x.get("suggested_hour", "")), int(x.get("piece_number", 0))),
        ):
            eff_hour = str(it.get("scheduled_hour") or it.get("suggested_hour", ""))
            fmt_short = "Historia" if it.get("format") == "story" else "Post"
            parts.append(f"#{it['piece_number']} {fmt_short} ({eff_hour})")
        lines.append(f"• **{day_name} ({date_str})**: " + ", ".join(parts))

    if deferred:
        def_nums = ", ".join(f"#{it['piece_number']}" for it in deferred)
        lines.append(f"• **Próxima semana (reprogramadas)**: {def_nums}")
    return lines


def reschedule_plan_for_confirmation(plan: dict[str, Any], confirmed_dt: dt.datetime) -> dict[str, Any]:
    """Apply late-approval scheduling rules based on confirmation time in Argentina (UTC-3)."""
    conf_arg = confirmed_dt.astimezone(ARG_TZ)
    conf_date = conf_arg.date()
    plan_monday = dt.date.fromisoformat(str(plan["monday"]))
    plan_friday = dt.date.fromisoformat(str(plan["friday"]))

    if conf_date < plan_monday:
        for day in plan.get("days", []):
            for item in day.get("items", []):
                item["scheduled_date"] = day["date"]
                item["scheduled_hour"] = item.get("suggested_hour", "08:00 hs")
                item["deferred_to_next_week"] = False
        publish_not_before = dt.datetime(
            plan_monday.year, plan_monday.month, plan_monday.day, 8, 0, tzinfo=ARG_TZ
        ).isoformat()
        return {
            "rescheduled": False,
            "start_date": plan_monday.isoformat(),
            "start_hour": "08:00 hs",
            "publish_not_before": publish_not_before,
            "summary": f"Confirmado a tiempo: arranca el Lunes {plan_monday.isoformat()} a las 08:00 hs (calendario original).",
            "schedule_lines": _build_schedule_lines(plan),
            "deferred_product_ids": [],
        }

    # Late confirmation on/after Monday of target week
    if conf_date.weekday() <= 4 and conf_arg.hour < 12:
        start_date = conf_date
        afternoon_first_day = True
    else:
        cand = conf_date + dt.timedelta(days=1)
        while cand.weekday() > 4:
            cand += dt.timedelta(days=1)
        start_date = cand
        afternoon_first_day = False

    target_weekdays: list[dt.date] = []
    if start_date <= plan_friday:
        cursor = start_date
        while cursor <= plan_friday:
            if cursor.weekday() <= 4:
                target_weekdays.append(cursor)
            cursor += dt.timedelta(days=1)
    else:
        cursor = start_date
        while len(target_weekdays) < 5:
            if cursor.weekday() <= 4:
                target_weekdays.append(cursor)
            cursor += dt.timedelta(days=1)

    deferred_product_ids: list[str] = []

    if start_date == plan_monday and afternoon_first_day:
        for day_idx, day in enumerate(plan.get("days", [])):
            day_items = day.get("items", [])
            if day_idx == 0:
                cnt = max(1, min(len(day_items), 3))
                hours = AFTERNOON_RESCHEDULE_HOURS[cnt]
                for idx, item in enumerate(day_items):
                    item["scheduled_date"] = day["date"]
                    item["scheduled_hour"] = hours[min(idx, len(hours) - 1)]
                    item["deferred_to_next_week"] = False
            else:
                for item in day_items:
                    item["scheduled_date"] = day["date"]
                    item["scheduled_hour"] = item.get("suggested_hour", "10:30 hs")
                    item["deferred_to_next_week"] = False
    else:
        all_items: list[dict[str, Any]] = []
        for day in plan.get("days", []):
            for item in day.get("items", []):
                all_items.append(item)
        all_items.sort(key=lambda it: int(it.get("piece_number", it.get("slot", 0))))

        max_capacity = len(target_weekdays) * 3
        active_items = all_items[:max_capacity]
        deferred_items = all_items[max_capacity:]

        for item in deferred_items:
            item["deferred_to_next_week"] = True
            item["scheduled_date"] = None
            item["scheduled_hour"] = None
            pid = str(item.get("product_id") or "")
            if pid:
                deferred_product_ids.append(pid)

        num_days = len(target_weekdays)
        base, rem = divmod(len(active_items), num_days)
        bucket_sizes = [base + (1 if i < rem else 0) for i in range(num_days)]

        offset = 0
        for idx, (target_d, cnt) in enumerate(zip(target_weekdays, bucket_sizes)):
            slice_items = active_items[offset : offset + cnt]
            offset += cnt
            if not slice_items:
                continue
            if idx == 0 and afternoon_first_day:
                hours = AFTERNOON_RESCHEDULE_HOURS[min(cnt, 3)]
            else:
                hours = NORMAL_DAY_HOURS[:cnt]
            for slot_j, item in enumerate(slice_items):
                item["scheduled_date"] = target_d.isoformat()
                item["scheduled_hour"] = hours[min(slot_j, len(hours) - 1)]
                item["deferred_to_next_week"] = False

    start_h, start_m = (14, 30) if afternoon_first_day else (10, 30)
    start_hour = f"{start_h:02d}:{start_m:02d} hs"
    publish_not_before = dt.datetime(
        start_date.year, start_date.month, start_date.day, start_h, start_m, tzinfo=ARG_TZ
    ).isoformat()

    conf_day_name = WEEKDAY_LABELS_ES.get(conf_date.weekday(), conf_date.strftime("%A"))
    start_day_name = WEEKDAY_LABELS_ES.get(start_date.weekday(), start_date.strftime("%A"))
    conf_hm = conf_arg.strftime("%H:%M hs")

    if afternoon_first_day:
        reason = (
            f"Confirmaste el {conf_day_name} a las {conf_hm} (antes de las 12:00 hs) "
            f"→ arranca hoy **{start_day_name} {start_date.isoformat()}** desde las **14:30 hs**."
        )
    else:
        reason = (
            f"Confirmaste el {conf_day_name} a las {conf_hm} (después de las 12:00 hs) "
            f"→ arranca el **{start_day_name} {start_date.isoformat()}** desde las **10:30 hs**."
        )
    if deferred_product_ids:
        reason += f" ({len(deferred_product_ids)} pieza(s) pasaron a la próxima semana para no pasar de 3/día)."

    return {
        "rescheduled": True,
        "start_date": start_date.isoformat(),
        "start_hour": start_hour,
        "publish_not_before": publish_not_before,
        "summary": reason,
        "schedule_lines": _build_schedule_lines(plan),
        "deferred_product_ids": deferred_product_ids,
    }


def _default_caption(prod: dict[str, Any], brand_cfg: dict[str, Any]) -> str:
    if prod.get("caption_ig"):
        base = prod["caption_ig"].strip()
    else:
        bullets_txt = "\n".join(
            f"✅ {b['head']}: {b['desc']}" for b in prod.get("bullets", [])[:4]
        )
        base = (
            f"🔧 ¿Metiendo mano en casa o en la obra? Mirá este {prod.get('title', '').title()} ({prod.get('brand', '')}), una masa para laburar tranquilo.\n"
            f"{prod.get('subtitle', '')}\n\n"
            f"{bullets_txt}\n\n"
            f"📲 Escribinos al WhatsApp {brand_cfg['whatsapp']} ({brand_cfg['slogan']}).\n"
            f"🟠 Conseguilo acá en Ferretería KALU (Eldorado, Misiones)."
        )
    hashtags = prod.get("hashtags") or brand_cfg.get("default_hashtags", [])
    tags_line = " ".join(hashtags[:8])
    return f"{base}\n\n{tags_line}".strip()


def format_plan_documents(plan: dict[str, Any], brand_cfg: dict[str, Any]) -> tuple[str, str]:
    """Return (markdown_text, plain_text) for copys_y_plan_semanal (captions generated only for Posts)."""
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
            is_story = item["format"] == "story"
            fmt_label = "Historia (9:16 · 1080×1920)" if is_story else "Post Feed (4:5 · 1080×1350)"
            eff_hour = str(item.get("scheduled_hour") or item["suggested_hour"])
            eff_date = str(item.get("scheduled_date") or day["date"])
            sched_note = f"{eff_date} · {eff_hour}" if eff_date != day["date"] else eff_hour

            md_lines.extend(
                [
                    f"### #{item.get('piece_number', item['slot'])} · {prod['brand']} — {prod['title']}",
                    f"- **Archivo:** `{day['day_folder']}/{item['filename']}`",
                    f"- **Formato:** {fmt_label} · **Plantilla:** Variante {item['variant']} · **Origen:** {item['origin']}",
                    f"- **Horario programado (ARG):** {sched_note}\n",
                ]
            )
            txt_lines.extend(
                [
                    f"  [#{item.get('piece_number', item['slot'])}] {prod['brand']} - {prod['title']}",
                    f"      Archivo : {day['day_folder']}/{item['filename']}",
                    f"      Formato : {fmt_label} | Variante {item['variant']} | {item['origin']}",
                    f"      Horario : {sched_note}",
                ]
            )

            if is_story:
                md_lines.append("*Historia 9:16 — sin descripción de feed (se publica solo la imagen).*\n")
                txt_lines.append("      Copy: (Historia 9:16 - se publica solo la imagen)")
                txt_lines.append("")
            else:
                caption = _default_caption(prod, brand_cfg)
                md_lines.extend(
                    [
                        "**Descripción lista para Instagram (Post):**",
                        "```text",
                        caption,
                        "```\n",
                    ]
                )
                txt_lines.extend(
                    [
                        "      Descripción Post:",
                        *[f"        {line}" for line in caption.splitlines()],
                        "",
                    ]
                )

    return "\n".join(md_lines), "\n".join(txt_lines)
