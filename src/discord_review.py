"""Two-way Discord review & auto-modification handler for Ferretería KALU."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

import requests

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "src"))

from drive_sync import get_backend
from notifier import (
    build_post_captions_embeds,
    post_discord_bot_message,
)
from reel_planner import _normalize_script, format_reels_plan_documents
from renderer import load_brand_config
from vision_extractor import _strip_forbidden, call_gemini_json
from weekly_planner import (
    ARG_TZ,
    _default_caption,
    format_plan_documents,
    reschedule_plan_for_confirmation,
)

STATE_PATH = ROOT_DIR / "state" / "catalog.json"
PENDING_REVIEW_PATH = ROOT_DIR / "state" / "pending_review.json"
PENDING_REELS_PATH = ROOT_DIR / "state" / "pending_reels.json"
PENDING_SHORTS_PATH = ROOT_DIR / "state" / "pending_shorts.json"
DISCORD_API = "https://discord.com/api/v10"

APPROVE_RE = re.compile(
    r"(?:^|\b)(?:✅|aprobar|aprobado|apruebo|arpuebo|confirmar|confirmado|confirmo|ok|listo|dale|si|sí)\b",
    re.IGNORECASE,
)
APPROVE_REELS_CMD_RE = re.compile(
    r"(?:^|[\s,;])a/r(?=$|[\s,;])|\b(?:apruebo|arpuebo|aprobar|confirmar|confirmo)\s+reels?\b",
    re.IGNORECASE,
)
APPROVE_SHORTS_CMD_RE = re.compile(
    r"(?:^|[\s,;])a/s(?=$|[\s,;])|\b(?:apruebo|arpuebo|aprobar|confirmar|confirmo)\s+shor(?:t|ts)?\b",
    re.IGNORECASE,
)
APPROVE_POSTS_CMD_RE = re.compile(
    r"(?:^|[\s,;])a/p(?=$|[\s,;])|\b(?:apruebo|arpuebo|aprobar|confirmar|confirmo)\s+posts?\b",
    re.IGNORECASE,
)
APPROVE_STORIES_CMD_RE = re.compile(
    r"(?:^|[\s,;])a/h(?=$|[\s,;])|\b(?:apruebo|arpuebo|aprobar|confirmar|confirmo)\s+(?:historias?|historys?)\b",
    re.IGNORECASE,
)


def _load_json(path: Path) -> dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _save_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def _discord_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bot {token}"}


def _has_approve_reaction(channel_id: str, message_id: str, token: str) -> bool:
    if not channel_id or not message_id:
        return False
    url = f"{DISCORD_API}/channels/{channel_id}/messages/{message_id}/reactions/%E2%9C%85"
    resp = requests.get(url, headers=_discord_headers(token), timeout=20)
    if resp.status_code == 404:
        return False
    resp.raise_for_status()
    users = resp.json()
    return any(not u.get("bot", False) for u in users)


def _fetch_human_messages(channel_id: str, after_id: str | None, token: str) -> list[dict[str, Any]]:
    params: dict[str, Any] = {"limit": 25}
    if after_id:
        params["after"] = after_id
    resp = requests.get(
        f"{DISCORD_API}/channels/{channel_id}/messages",
        headers=_discord_headers(token),
        params=params,
        timeout=20,
    )
    resp.raise_for_status()
    msgs = resp.json()
    msgs.sort(key=lambda m: int(m["id"]))
    humans = []
    for m in msgs:
        author = m.get("author", {})
        if author.get("bot") or m.get("webhook_id"):
            continue
        if str(m.get("content", "")).strip():
            humans.append(m)
    return humans


def _decide_action(review: dict[str, Any], token: str, channel_id: str) -> tuple[str, list[dict[str, Any]], str | None]:
    after_id = review.get("last_checked_message_id") or review.get("review_message_id")
    humans = _fetch_human_messages(channel_id, after_id, token)
    newest_id = humans[-1]["id"] if humans else after_id

    if humans:
        combined_text = "\n".join(str(m["content"]).strip() for m in humans)
        # If every human message is a clear approval and none asks to modify
        if len(humans) == 1 and APPROVE_RE.search(combined_text) and "corregir" not in combined_text.lower() and "cambiar" not in combined_text.lower():
            return "APPROVE", humans, newest_id
        return "MODIFY", humans, newest_id

    review_msg_id = review.get("review_message_id")
    if review_msg_id and _has_approve_reaction(channel_id, review_msg_id, token):
        return "APPROVE", [], newest_id

    return "NONE", [], newest_id


def _parse_discord_approval_time(human_msgs: list[dict[str, Any]]) -> dt.datetime:
    if human_msgs:
        raw_ts = str(human_msgs[-1].get("timestamp", "")).strip()
        if raw_ts:
            try:
                return dt.datetime.fromisoformat(raw_ts.replace("Z", "+00:00")).astimezone(ARG_TZ)
            except ValueError:
                pass
    return dt.datetime.now(ARG_TZ)


def _is_reels_message(text: str, has_posts_pending: bool, has_reels_pending: bool) -> bool:
    low = text.lower()
    if "reel" in low or "video" in low or "vídeo" in low:
        return True
    if not has_posts_pending and has_reels_pending:
        return True
    return False


def _decide_reels_action(
    reels_rev: dict[str, Any],
    token: str,
    channel_id: str,
    has_posts_pending: bool,
) -> tuple[str, list[dict[str, Any]], str | None]:
    after_id = reels_rev.get("last_checked_message_id") or reels_rev.get("review_message_id")
    humans = _fetch_human_messages(channel_id, after_id, token)
    newest_id = humans[-1]["id"] if humans else after_id

    relevant = [m for m in humans if _is_reels_message(str(m.get("content", "")), has_posts_pending, True)]
    if relevant:
        combined = "\n".join(str(m["content"]).strip() for m in relevant)
        low = combined.lower()
        if (
            APPROVE_RE.search(combined)
            and "corregir" not in low
            and "cambiar" not in low
        ):
            return "APPROVE_REEL", relevant, newest_id
        if "corregir" in low or "cambiar" in low or "reel" in low or not has_posts_pending:
            return "MODIFY_REEL", relevant, newest_id

    rev_msg_id = reels_rev.get("review_message_id")
    if rev_msg_id and _has_approve_reaction(channel_id, rev_msg_id, token):
        return "APPROVE_REEL", [], newest_id

    return "NONE", [], newest_id


def _plan_modifications_with_gemini(
    plan: dict[str, Any],
    feedback_text: str,
    api_key: str,
) -> list[dict[str, Any]]:
    pieces_summary = []
    for day in plan["days"]:
        for it in day["items"]:
            p = it["product"]
            pieces_summary.append(
                {
                    "piece_number": it["piece_number"],
                    "day": day["day_label"],
                    "format": it["format"],
                    "brand": p.get("brand"),
                    "title": p.get("title"),
                    "subtitle": p.get("subtitle"),
                    "bullets": p.get("bullets", [])[:4],
                    "caption_ig": p.get("caption_ig", "") if it["format"] == "post" else "",
                    "hashtags": p.get("hashtags", []) if it["format"] == "post" else [],
                }
            )

    prompt = (
        "Sos el diseñador y redactor de Ferretería KALU (Eldorado, Misiones, Argentina).\n"
        "El dueño revisó las piezas y las descripciones de los Posts de la semana y pidió correcciones por Discord.\n\n"
        f"PIEZAS ACTUALES:\n{json.dumps(pieces_summary, ensure_ascii=False, indent=2)}\n\n"
        f"PEDIDO DEL DUEÑO:\n\"\"\"{feedback_text}\"\"\"\n\n"
        "Devolvé un JSON estricto con la lista de piezas a modificar:\n"
        "{\n"
        '  "updates": [\n'
        "    {\n"
        '      "piece_number": 1,\n'
        '      "format": "post" o "story" (opcional si pidió cambiar formato),\n'
        '      "brand": "MARCA EN MAYUSCULAS (opcional si no cambia)",\n'
        '      "title": "TITULO EN MAYUSCULAS (opcional si no cambia)",\n'
        '      "subtitle": "SUBTITULO EN MAYUSCULAS (opcional si no cambia)",\n'
        '      "bullets": [{"head": "...", "desc": "..."}, ...] (opcional si no cambian),\n'
        '      "caption_ig": "Descripción amigable para Instagram con jerga argentina/misionera natural sin precios (solo para Posts)",\n'
        '      "hashtags": ["#FerreteriaKALU", "..."] (opcional)\n'
        "    }\n"
        "  ]\n"
        "}\n\n"
        "REGLAS:\n"
        "- Solo incluí en cada update los campos que realmente cambian (si solo pidió cambiar la descripción de un Post, NO cambies título/bullets ni format).\n"
        "- Usá jerga argentina y misionera natural y amigable (tuteo con 'vos', tono cercano de ferretería de Eldorado, Misiones).\n"
        "- ÚNICAMENTE los Posts ('format == post') llevan descripción/caption_ig + hashtags; las Historias NO.\n"
        "- NUNCA precios ni signos '$', mantener 4 bullets claros y breves si se modifican."
    )

    parsed = call_gemini_json([{"text": prompt}], api_key=api_key)
    return parsed.get("updates", [])


def _plan_reel_modifications_with_gemini(
    reels_plan: dict[str, Any],
    feedback_text: str,
    api_key: str,
) -> list[dict[str, Any]]:
    reels_summary = []
    for r in reels_plan.get("reels", []):
        reels_summary.append(
            {
                "piece_number": r["piece_number"],
                "day": r["day_label"],
                "theme": r["theme_label"],
                "product": f"{r['product'].get('brand')} - {r['product'].get('title')}",
                "script": r.get("script", {}),
            }
        )

    prompt = (
        "Sos el guionista y humorista de Ferretería KALU (Eldorado, Misiones, Argentina).\n"
        "El dueño revisó los Reels animados de la semana (cada uno >= 30 seg con personaje masculino cómico) "
        "y pidió modificaciones por Discord.\n\n"
        f"REELS ACTUALES:\n{json.dumps(reels_summary, ensure_ascii=False, indent=2)}\n\n"
        f"PEDIDO DEL DUEÑO:\n\"\"\"{feedback_text}\"\"\"\n\n"
        "Devolvé un JSON estricto con la lista de Reels a actualizar:\n"
        "{\n"
        '  "reel_updates": [\n'
        "    {\n"
        '      "piece_number": 1,\n'
        '      "script": {\n'
        '        "title": "...",\n'
        '        "hook_badge": "...",\n'
        '        "mood": "upbeat|comedy|curious",\n'
        '        "caption_ig": "...",\n'
        '        "hashtags": ["#FerreteriaKALU", "..."],\n'
        '        "scenes": [{"pose": "saludo|explicando|sorprendido|risa|mostrando|cta", "narration": "...", "headline": "...", "sub_badge": "...", "show_product": true, "sfx": "whoosh|pop|ding|rimshot|none"}]\n'
        "      }\n"
        "    }\n"
        "  ]\n"
        "}\n\n"
        'REGLAS: Español argentino comercial y técnico de ferretería (tono profesional de mostrador, sin muletillas informales como "che", "vos", "chamigo", "ey", "laburo" o "una masa"), NUNCA precios ni "$", mantener 6 escenas con 95-120 palabras totales para superar los 30 segundos.'
    )
    parsed = call_gemini_json([{"text": prompt}], api_key=api_key)
    return parsed.get("reel_updates", [])


def send_captions_review() -> None:
    if not PENDING_REVIEW_PATH.exists():
        print("NO_PENDING_REVIEW")
        return
    review = _load_json(PENDING_REVIEW_PATH)
    if review.get("status") != "PENDING_REVIEW":
        print(f"SKIP: status={review.get('status')}")
        return
    token = os.environ.get("DISCORD_BOT_TOKEN", "").strip()
    channel_id = (os.environ.get("DISCORD_CHANNEL_ID", "").strip() or str(review.get("discord_channel_id") or "")).strip()
    caption_embeds = build_post_captions_embeds(review["plan"])
    if not caption_embeds:
        print("NO_POST_ITEMS")
        return
    resp = post_discord_bot_message(channel_id, embeds=caption_embeds, bot_token=token)
    if resp.get("id"):
        review["last_checked_message_id"] = resp["id"]
        _save_json(PENDING_REVIEW_PATH, review)
    print("CAPTIONS_REVIEW_SENT")


def _upgrade_edge_drafts_to_elevenlabs(
    items: list[dict[str, Any]],
    folder_id: str,
    week_folder: str,
    backend: Any,
    is_shorts: bool = False,
) -> int:
    """Phase 2: Re-render approved edge_tts drafts with ElevenLabs and upload to Drive."""
    if not os.environ.get("ELEVENLABS_API_KEY", "").strip():
        return 0
    to_upgrade = [
        it for it in items
        if not it.get("published_at") and it.get("tts_providers") == ["edge_tts"] and it.get("script")
    ]
    if not to_upgrade or not folder_id:
        return 0

    from immersive_video import render_immersive_video

    prev_force = os.environ.get("TTS_FORCE_FREE")
    os.environ["TTS_FORCE_FREE"] = "false"
    out_dir = ROOT_DIR / ("out_shorts" if is_shorts else "out_reels") / (week_folder or "approved")
    out_dir.mkdir(parents=True, exist_ok=True)
    upgraded = 0
    try:
        for it in to_upgrade:
            prefix = "short" if is_shorts else "reel"
            fname = it.get("filename") or f"{prefix}_{it['piece_number']:02d}_{it['theme_id']}_{it['product_id']}.mp4"
            cov_name = it.get("cover_filename") or fname.replace(".mp4", "_portada.jpg")
            out_mp4 = out_dir / fname
            out_cov = out_dir / cov_name
            res = render_immersive_video(
                script=it["script"],
                product=it["product"],
                output_mp4=out_mp4,
                cover_jpg=out_cov,
            )
            fid = backend.upload_file(out_mp4, folder_id)
            it["drive_file_id"] = fid
            it["drive_file_url"] = f"https://drive.google.com/file/d/{fid}/view"
            it["duration_sec"] = res["duration_sec"]
            it["size_bytes"] = res["size_bytes"]
            it["tts_providers"] = res.get("tts_providers", ["elevenlabs"])
            if out_cov.exists():
                backend.upload_file(out_cov, folder_id)
            upgraded += 1
    finally:
        if prev_force is None:
            os.environ.pop("TTS_FORCE_FREE", None)
        else:
            os.environ["TTS_FORCE_FREE"] = prev_force
    return upgraded


def _process_reels_review(
    reels_rev: dict[str, Any],
    action: str,
    human_msgs: list[dict[str, Any]],
    newest_id: str | None,
    token: str,
    channel_id: str,
    drive_mode: str,
) -> str:
    backend = get_backend(drive_mode)
    if action == "APPROVE_REEL":
        approval_dt = _parse_discord_approval_time(human_msgs)
        conf_arg = approval_dt.astimezone(ARG_TZ)
        reels = reels_rev.get("plan", {}).get("reels", [])
        _upgrade_edge_drafts_to_elevenlabs(
            reels,
            reels_rev.get("reels_folder_id", ""),
            reels_rev.get("week_folder", ""),
            backend,
            is_shorts=False,
        )

        # Wrap reels into weekly_planner-compatible buckets to reuse the exact 12:00 hs ARG rule
        compat_plan = {
            "monday": reels_rev["plan"]["monday"],
            "friday": reels_rev["plan"]["friday"],
            "days": [{"date": r["date"], "items": [r]} for r in reels],
        }
        resched = reschedule_plan_for_confirmation(compat_plan, conf_arg)

        reels_rev["status"] = "CONFIRMED"
        reels_rev["confirmed_at"] = conf_arg.isoformat()
        reels_rev["publish_not_before"] = resched["publish_not_before"]
        reels_rev["reschedule_summary"] = resched["summary"]
        reels_rev["last_checked_message_id"] = newest_id
        _save_json(PENDING_REELS_PATH, reels_rev)

        shorts_p = ROOT_DIR / "state" / "pending_shorts.json"
        if shorts_p.exists():
            shorts_rev = _load_json(shorts_p)
            if shorts_rev.get("status") == "PENDING_REVIEW":
                _upgrade_edge_drafts_to_elevenlabs(
                    shorts_rev.get("plan", {}).get("shorts", []),
                    shorts_rev.get("shorts_folder_id", ""),
                    shorts_rev.get("week_folder", ""),
                    backend,
                    is_shorts=True,
                )
                shorts_rev["status"] = "CONFIRMED"
                shorts_rev["confirmed_at"] = conf_arg.isoformat()
                shorts_rev["publish_not_before"] = resched["publish_not_before"]
                _save_json(shorts_p, shorts_rev)

        marker = ROOT_DIR / "out_reels" / reels_rev["week_folder"] / "00_REELS_CONFIRMADOS.txt"
        marker.parent.mkdir(parents=True, exist_ok=True)
        sched_lines = [
            f"• Reel #{r['piece_number']} ({r.get('scheduled_date') or r['date']} · {r.get('scheduled_hour') or r['suggested_hour']}): {r['theme_label']}"
            for r in reels
            if not r.get("deferred_to_next_week")
        ]
        marker.write_text(
            f"Reels confirmados por Discord el {conf_arg.isoformat()}.\n"
            f"Semana: {reels_rev['week_folder']}\n\n" + "\n".join(sched_lines) + "\n",
            encoding="utf-8",
        )
        backend.upload_file(marker, reels_rev["reels_folder_id"])

        post_discord_bot_message(
            channel_id,
            {
                "title": "✅ Reels animados confirmados — Listos para Instagram",
                "url": reels_rev["pending_url"],
                "color": 0x22C55E,
                "description": (
                    f"Confirmados los **{len(reels)} Reels** de la semana **{reels_rev['week_folder']}**.\n\n"
                    f"🗓️ {resched['summary']}\n"
                    + "\n".join(sched_lines)
                    + f"\n\n[📂 Abrir Reels en Drive]({reels_rev['pending_url']})"
                )[:4000],
                "footer": {"text": "Ferretería KALU · Reels aprobados"},
            },
            bot_token=token,
        )
        print("ACTION=APPROVE_REEL_DONE")
        return "APPROVE_REEL"

    # action == "MODIFY_REEL"
    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not gemini_key:
        raise RuntimeError("Falta GEMINI_API_KEY para corregir Reels desde Discord.")

    feedback_text = "\n".join(str(m["content"]).strip() for m in human_msgs)
    updates = _plan_reel_modifications_with_gemini(reels_rev["plan"], feedback_text, gemini_key)
    if not updates:
        reply = post_discord_bot_message(
            channel_id,
            {
                "title": "🤔 No identifiqué qué Reel corregir",
                "color": 0xF5C518,
                "description": "Indicame el número de Reel, por ejemplo: `CORREGIR REEL #2: ...` o `APROBAR REELS`.",
            },
            bot_token=token,
        )
        reels_rev["last_checked_message_id"] = reply.get("id") or newest_id
        _save_json(PENDING_REELS_PATH, reels_rev)
        print("ACTION=CLARIFY_REEL")
        return "MODIFY_REEL"

    from notifier import build_reels_preview_collage
    from video_providers import render_reel_with_provider

    reels_plan = reels_rev["plan"]
    by_num = {int(r["piece_number"]): r for r in reels_plan.get("reels", [])}
    out_root = ROOT_DIR / "out_reels" / reels_plan["week_folder"]
    out_root.mkdir(parents=True, exist_ok=True)
    bg_dir = ROOT_DIR / "assets" / "backgrounds"
    user_bgs = sorted(p for p in bg_dir.glob("store_*.jpg")) if bg_dir.exists() else []
    default_bgs = sorted(p for p in bg_dir.glob("default_*.jpg")) if bg_dir.exists() else []
    bg_pool = user_bgs or default_bgs

    updated_desc = []
    for idx, upd in enumerate(updates):
        num = int(upd.get("piece_number", 0))
        if num not in by_num:
            continue
        reel = by_num[num]
        raw_upd_script = dict(upd.get("script") or {})
        if not raw_upd_script.get("visual_model") and reel.get("script", {}).get("visual_model"):
            raw_upd_script["visual_model"] = reel["script"]["visual_model"]
        new_script = _normalize_script(raw_upd_script, reel["theme"], reel["product"])
        out_mp4 = out_root / reel["filename"]
        out_cover = out_root / reel["cover_filename"]
        bg_choice = bg_pool[(num - 1) % len(bg_pool)] if bg_pool else None

        res = render_reel_with_provider(
            script=new_script,
            product=reel["product"],
            output_mp4=out_mp4,
            cover_jpg=out_cover,
            background_path=bg_choice,
            seed=num + idx,
        )
        fid = backend.upload_file(out_mp4, reels_rev["reels_folder_id"])
        backend.upload_file(out_cover, reels_rev["reels_folder_id"])
        reel["script"] = new_script
        reel["duration_sec"] = res["duration_sec"]
        reel["size_bytes"] = res["size_bytes"]
        reel["tts_providers"] = res.get("tts_providers", [])
        reel["drive_file_id"] = fid
        reel["drive_file_url"] = f"https://drive.google.com/file/d/{fid}/view"
        reel["cover_path"] = str(out_cover)
        updated_desc.append(
            f"• **Reel #{num} ({reel['theme_label']} · {res['duration_sec']:.1f}s)**: [▶️ Ver MP4 en Drive]({reel['drive_file_url']})"
        )

    brand_cfg = load_brand_config()
    md_doc, txt_doc = format_reels_plan_documents(reels_plan, brand_cfg)
    (out_root / "reels_guiones_semana.md").write_text(md_doc, encoding="utf-8")
    (out_root / "reels_guiones_semana.txt").write_text(txt_doc, encoding="utf-8")
    backend.upload_file(out_root / "reels_guiones_semana.md", reels_rev["reels_folder_id"])
    backend.upload_file(out_root / "reels_guiones_semana.txt", reels_rev["reels_folder_id"])

    # Clean local cover paths after building preview if needed
    covers_ready = [r for r in reels_plan["reels"] if r.get("cover_path") and Path(r["cover_path"]).exists()]
    attached = []
    if covers_ready:
        preview_p = build_reels_preview_collage(covers_ready, out_root / "preview_reels_semana.png")
        backend.upload_file(preview_p, reels_rev["reels_folder_id"])
        attached.append(preview_p)

    for r in reels_plan["reels"]:
        r.pop("cover_path", None)

    reply = post_discord_bot_message(
        channel_id,
        {
            "title": "✏️ Reels actualizados — Revisar antes de confirmar",
            "url": reels_rev["pending_url"],
            "color": 0xFF6100,
            "description": (
                "Ya re-rendericé los Reels modificados y los subí a **Google Drive**:\n\n"
                + "\n".join(updated_desc)
                + "\n\nRespondé **`APROBAR REELS`** (o reaccioná ✅) para confirmar."
            ),
            "footer": {"text": "Ferretería KALU · Corrección automática de Reels"},
        },
        attachment_paths=attached,
        bot_token=token,
    )
    new_msg_id = reply.get("id") or newest_id
    reels_rev["review_message_id"] = new_msg_id
    reels_rev["last_checked_message_id"] = new_msg_id
    _save_json(PENDING_REELS_PATH, reels_rev)
    print("ACTION=MODIFY_REEL_DONE")
    return "MODIFY_REEL"


def _approve_shorts_only(
    shorts_rev: dict[str, Any],
    approval_dt: dt.datetime,
    newest_id: str | None,
    token: str,
    channel_id: str,
    drive_mode: str = "api",
) -> None:
    conf_arg = approval_dt.astimezone(ARG_TZ)
    shorts = shorts_rev.get("plan", {}).get("shorts", [])
    backend = get_backend(drive_mode)
    _upgrade_edge_drafts_to_elevenlabs(
        shorts,
        shorts_rev.get("shorts_folder_id", ""),
        shorts_rev.get("week_folder", ""),
        backend,
        is_shorts=True,
    )
    compat_plan = {
        "monday": shorts_rev["plan"]["monday"],
        "friday": shorts_rev["plan"]["friday"],
        "days": [{"date": s["date"], "items": [s]} for s in shorts],
    }
    resched = reschedule_plan_for_confirmation(compat_plan, conf_arg)
    shorts_rev["status"] = "CONFIRMED"
    shorts_rev["confirmed_at"] = conf_arg.isoformat()
    shorts_rev["publish_not_before"] = resched["publish_not_before"]
    shorts_rev["reschedule_summary"] = resched["summary"]
    if newest_id:
        shorts_rev["last_checked_message_id"] = newest_id
    _save_json(PENDING_SHORTS_PATH, shorts_rev)

    post_discord_bot_message(
        channel_id,
        {
            "title": "✅ YouTube Shorts confirmados — Listos para publicar",
            "url": shorts_rev.get("pending_url", ""),
            "color": 0x22C55E,
            "description": (
                f"Confirmados los **{len(shorts)} YouTube Shorts** de la semana **{shorts_rev.get('week_folder', '')}**.\n\n"
                f"🗓️ {resched['summary']}"
            )[:4000],
            "footer": {"text": "Ferretería KALU · Shorts aprobados"},
        },
        bot_token=token,
    )


def _approve_posts_or_stories(
    review: dict[str, Any],
    approve_posts: bool,
    approve_stories: bool,
    approval_dt: dt.datetime,
    newest_id: str | None,
    token: str,
    channel_id: str,
    drive_mode: str,
) -> None:
    conf_arg = approval_dt.astimezone(ARG_TZ)
    if not review.get("publish_not_before"):
        resched = reschedule_plan_for_confirmation(review["plan"], conf_arg)
        review["publish_not_before"] = resched["publish_not_before"]
        review["reschedule_summary"] = resched["summary"]

    if approve_posts:
        review["posts_status"] = "CONFIRMED"
    if approve_stories:
        review["stories_status"] = "CONFIRMED"

    if review.get("posts_status") == "CONFIRMED" and review.get("stories_status") == "CONFIRMED":
        review["status"] = "CONFIRMED"
    review["confirmed_at"] = conf_arg.isoformat()
    if newest_id:
        review["last_checked_message_id"] = newest_id
    _save_json(PENDING_REVIEW_PATH, review)

    labels = []
    if approve_posts:
        labels.append("Posts")
    if approve_stories:
        labels.append("Historias")
    post_discord_bot_message(
        channel_id,
        {
            "title": f"✅ {' y '.join(labels)} confirmados — Listos para Instagram",
            "url": review.get("pending_url", ""),
            "color": 0x22C55E,
            "description": (
                f"Quedaron confirmados: **{' y '.join(labels)}** de la semana **{review.get('week_folder', '')}**."
            ),
            "footer": {"text": "Ferretería KALU · Aprobación parcial/total registrada"},
        },
        bot_token=token,
    )


def process_review(check_only: bool = False, drive_mode: str = "api") -> str:
    has_posts = False
    posts_rev: dict[str, Any] = {}
    if PENDING_REVIEW_PATH.exists():
        posts_rev = _load_json(PENDING_REVIEW_PATH)
        has_posts = posts_rev.get("status") == "PENDING_REVIEW"

    has_reels = False
    reels_rev: dict[str, Any] = {}
    if PENDING_REELS_PATH.exists():
        reels_rev = _load_json(PENDING_REELS_PATH)
        has_reels = reels_rev.get("status") == "PENDING_REVIEW"

    has_shorts = False
    shorts_rev: dict[str, Any] = {}
    if PENDING_SHORTS_PATH.exists():
        shorts_rev = _load_json(PENDING_SHORTS_PATH)
        has_shorts = shorts_rev.get("status") == "PENDING_REVIEW"

    if not has_posts and not has_reels and not has_shorts:
        print("NO_PENDING_REVIEW")
        return "NONE"

    token = os.environ.get("DISCORD_BOT_TOKEN", "").strip()
    channel_id = (
        os.environ.get("DISCORD_CHANNEL_ID", "").strip()
        or str((posts_rev if has_posts else (reels_rev if has_reels else shorts_rev)).get("discord_channel_id") or "")
    ).strip()
    if not token or not channel_id:
        print("BOT_TOKEN_NOT_CONFIGURED")
        return "NONE"

    # Explicit shorthand / category approvals (A/R, A/S, A/P, A/H or "apruebo reels/shorts/posts/historias")
    # Fetch recent human messages once from the earliest unread cursor across pending states.
    cursors = [
        str(d.get("last_checked_message_id") or d.get("review_message_id") or "")
        for ok, d in ((has_posts, posts_rev), (has_reels, reels_rev), (has_shorts, shorts_rev))
        if ok
    ]
    cursors = [c for c in cursors if c.isdigit()]
    min_cursor = str(min(int(c) for c in cursors)) if cursors else None
    all_humans = _fetch_human_messages(channel_id, min_cursor, token)
    newest_global_id = all_humans[-1]["id"] if all_humans else min_cursor

    explicit_actions: list[str] = []
    if all_humans:
        combined_all = "\n".join(str(m.get("content", "")).strip() for m in all_humans)
        low_all = combined_all.lower()
        if "corregir" not in low_all and "cambiar" not in low_all:
            if has_reels and APPROVE_REELS_CMD_RE.search(combined_all):
                explicit_actions.append("APPROVE_REEL")
            if has_shorts and APPROVE_SHORTS_CMD_RE.search(combined_all):
                explicit_actions.append("APPROVE_SHORTS")
            if has_posts and APPROVE_POSTS_CMD_RE.search(combined_all):
                explicit_actions.append("APPROVE_POSTS")
            if has_posts and APPROVE_STORIES_CMD_RE.search(combined_all):
                explicit_actions.append("APPROVE_STORIES")

    if not explicit_actions and has_shorts:
        s_msg_id = shorts_rev.get("review_message_id")
        if s_msg_id and _has_approve_reaction(channel_id, s_msg_id, token):
            explicit_actions.append("APPROVE_SHORTS")

    if explicit_actions:
        if check_only:
            print(f"ACTION={explicit_actions[0]}")
            return explicit_actions[0]
        approval_dt = _parse_discord_approval_time(all_humans)
        if "APPROVE_REEL" in explicit_actions and has_reels:
            _process_reels_review(reels_rev, "APPROVE_REEL", all_humans, newest_global_id, token, channel_id, drive_mode)
        if "APPROVE_SHORTS" in explicit_actions and has_shorts:
            _approve_shorts_only(shorts_rev, approval_dt, newest_global_id, token, channel_id, drive_mode=drive_mode)
        if ("APPROVE_POSTS" in explicit_actions or "APPROVE_STORIES" in explicit_actions) and has_posts:
            _approve_posts_or_stories(
                posts_rev,
                approve_posts="APPROVE_POSTS" in explicit_actions,
                approve_stories="APPROVE_STORIES" in explicit_actions,
                approval_dt=approval_dt,
                newest_id=newest_global_id,
                token=token,
                channel_id=channel_id,
                drive_mode=drive_mode,
            )
        print(f"ACTION={explicit_actions[0]}_DONE")
        return explicit_actions[0]

    if has_reels:
        r_action, r_msgs, r_newest = _decide_reels_action(reels_rev, token, channel_id, has_posts_pending=has_posts)
        if r_action in ("APPROVE_REEL", "MODIFY_REEL"):
            if check_only:
                print(f"ACTION={r_action}")
                return r_action
            return _process_reels_review(reels_rev, r_action, r_msgs, r_newest, token, channel_id, drive_mode)

    if not has_posts:
        print("ACTION=NONE")
        return "NONE"

    action, human_msgs, newest_id = _decide_action(posts_rev, token, channel_id)
    if check_only:
        print(f"ACTION={action}")
        return action

    if action == "NONE":
        print("ACTION=NONE")
        return "NONE"

    review = posts_rev

    backend = get_backend(drive_mode)
    now_iso = dt.datetime.now(ARG_TZ).isoformat()

    if action == "APPROVE":
        approval_dt = _parse_discord_approval_time(human_msgs)
        resched = reschedule_plan_for_confirmation(review["plan"], approval_dt)

        review["status"] = "CONFIRMED"
        review["confirmed_at"] = approval_dt.isoformat()
        review["publish_not_before"] = resched["publish_not_before"]
        review["reschedule_summary"] = resched["summary"]
        review["last_checked_message_id"] = newest_id
        _save_json(PENDING_REVIEW_PATH, review)

        # If any pieces were deferred to next week due to late approval, return 1 credit in catalog.json
        deferred_ids = resched.get("deferred_product_ids", [])
        if deferred_ids and STATE_PATH.exists():
            state = _load_json(STATE_PATH)
            cat_by_id = {p["id"]: p for p in state.get("products", [])}
            for pid in deferred_ids:
                if pid in cat_by_id:
                    cat_by_id[pid]["times_used"] = max(0, int(cat_by_id[pid].get("times_used", 0)) - 1)
            _save_json(STATE_PATH, state)

        # Drop confirmation marker file inside the weekly Drive folder
        sched_txt = "\n".join(line.replace("**", "") for line in resched["schedule_lines"])
        marker = ROOT_DIR / "out_weekly" / review["week_folder"] / "00_CONFIRMADO_LISTO_PARA_PUBLICAR.txt"
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.write_text(
            f"Confirmado por Discord el {approval_dt.isoformat()}.\n"
            f"Semana: {review['week_folder']}\n"
            f"{resched['summary'].replace('**', '')}\n\n"
            f"Cronograma definitivo:\n{sched_txt}\n",
            encoding="utf-8",
        )
        backend.upload_file(marker, review["week_folder_id"])

        ig_connected = bool(os.environ.get("IG_ACCESS_TOKEN", "").strip())
        extra_msg = (
            "🚀 **Publicación automática activada:** cada Post e Historia se va a subir solo a tu Instagram según este cronograma, "
            "moviéndose automáticamente a `03_Hechos_y_Publicados` en Drive."
            if ig_connected
            else (
                "📌 *Todavía falta conectar tu token de Instagram (`IG_ACCESS_TOKEN`) para que se publiquen solos "
                "(ver `docs/CONECTAR_INSTAGRAM.md`). Mientras tanto podés subirlos desde Drive.*"
            )
        )
        sched_preview = "\n".join(resched["schedule_lines"])[:1100]

        post_discord_bot_message(
            channel_id,
            {
                "title": "✅ Semana confirmada — Lista para publicar en Instagram",
                "url": review["pending_url"],
                "color": 0x22C55E,
                "description": (
                    f"Perfecto, quedó confirmada la semana **{review['week_folder']}**.\n\n"
                    f"🗓️ {resched['summary']}\n"
                    f"{sched_preview}\n\n"
                    f"{extra_msg}\n\n"
                    f"[📂 Abrir carpeta aprobada en Drive]({review['pending_url']})\n"
                    "También dejé el archivo `00_CONFIRMADO_LISTO_PARA_PUBLICAR.txt` dentro de la carpeta."
                )[:4000],
                "footer": {"text": "Ferretería KALU · Aprobación registrada"},
            },
            bot_token=token,
        )
        print("ACTION=APPROVE_DONE")
        return "APPROVE"

    # action == "MODIFY"
    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not gemini_key:
        raise RuntimeError("Falta GEMINI_API_KEY para procesar correcciones solicitadas en Discord.")

    feedback_text = "\n".join(str(m["content"]).strip() for m in human_msgs)
    updates = _plan_modifications_with_gemini(review["plan"], feedback_text, gemini_key)
    if not updates:
        reply = post_discord_bot_message(
            channel_id,
            {
                "title": "🤔 No identifiqué qué pieza cambiar",
                "color": 0xF5C518,
                "description": (
                    "Indicame el número de pieza, por ejemplo:\n"
                    "`CORREGIR #2: cambiar el título a ...` o `APROBAR` para confirmar."
                ),
            },
            bot_token=token,
        )
        review["last_checked_message_id"] = reply.get("id") or newest_id
        _save_json(PENDING_REVIEW_PATH, review)
        print("ACTION=CLARIFY")
        return "MODIFY"

    plan = review["plan"]
    by_num: dict[int, tuple[dict[str, Any], dict[str, Any]]] = {}
    for day in plan["days"]:
        for it in day["items"]:
            by_num[int(it["piece_number"])] = (day, it)

    render_jobs: list[dict[str, Any]] = []
    rerender_items: list[tuple[dict[str, Any], dict[str, Any], Path]] = []
    all_modified_items: list[tuple[dict[str, Any], dict[str, Any]]] = []
    out_root = ROOT_DIR / "out_weekly" / plan["week_folder"]
    brand_cfg = load_brand_config()

    state = _load_json(STATE_PATH)
    catalog_by_id = {p["id"]: p for p in state.get("products", [])}

    for upd in updates:
        num = int(upd.get("piece_number", 0))
        if num not in by_num:
            continue
        day, it = by_num[num]
        prod = it["product"]

        before_visual = (
            it.get("format"),
            prod.get("brand"),
            prod.get("title"),
            prod.get("subtitle"),
            json.dumps(prod.get("bullets", []), sort_keys=True, ensure_ascii=False),
        )

        if upd.get("format") in ("post", "story"):
            it["format"] = upd["format"]
            it["filename"] = f"{it['slot']:02d}_{it['format']}_{prod['id']}_var{it['variant']}.png"
        for field in ("brand", "title", "subtitle"):
            if upd.get(field):
                prod[field] = _strip_forbidden(str(upd[field])).upper()
        if upd.get("bullets"):
            prod["bullets"] = [
                {"head": _strip_forbidden(str(b.get("head", ""))), "desc": _strip_forbidden(str(b.get("desc", "")))}
                for b in upd["bullets"][:4]
            ]
        if upd.get("caption_ig"):
            prod["caption_ig"] = _strip_forbidden(str(upd["caption_ig"]))
        if isinstance(upd.get("hashtags"), list) and upd["hashtags"]:
            prod["hashtags"] = [_strip_forbidden(str(h)) for h in upd["hashtags"][:8] if str(h).strip()]

        # Sync text updates back into catalog.json too
        if prod["id"] in catalog_by_id:
            for k in ("brand", "title", "subtitle", "bullets", "caption_ig", "hashtags"):
                if k in prod:
                    catalog_by_id[prod["id"]][k] = prod[k]

        all_modified_items.append((day, it))

        after_visual = (
            it.get("format"),
            prod.get("brand"),
            prod.get("title"),
            prod.get("subtitle"),
            json.dumps(prod.get("bullets", []), sort_keys=True, ensure_ascii=False),
        )
        if before_visual != after_visual:
            out_png = out_root / day["day_folder"] / it["filename"]
            render_jobs.append(
                {
                    "product": prod,
                    "variant": it["variant"],
                    "format": it["format"],
                    "cutout_path": ROOT_DIR / prod["cutout_path"],
                    "output_path": out_png,
                }
            )
            rerender_items.append((day, it, out_png))

    if render_jobs:
        from renderer import render_batch

        render_batch(render_jobs)

    md_doc, txt_doc = format_plan_documents(plan, brand_cfg)
    out_root.mkdir(parents=True, exist_ok=True)
    (out_root / "copys_y_plan_semanal.md").write_text(md_doc, encoding="utf-8")
    (out_root / "copys_y_plan_semanal.txt").write_text(txt_doc, encoding="utf-8")

    # Upload updated plans + any re-rendered PNGs cleanly in-place to Drive
    backend.upload_file(out_root / "copys_y_plan_semanal.md", review["week_folder_id"])
    backend.upload_file(out_root / "copys_y_plan_semanal.txt", review["week_folder_id"])
    attached_pngs: list[Path] = []
    for day, it, out_png in rerender_items:
        day_fid = review["day_folder_ids"].get(day["day_folder"])
        if day_fid:
            it["drive_file_id"] = backend.upload_file(out_png, day_fid)
        attached_pngs.append(out_png)

    _save_json(STATE_PATH, state)

    changed_desc: list[str] = []
    caption_previews: list[str] = []
    seen_pieces: set[int] = set()
    for day, it in all_modified_items:
        pnum = int(it["piece_number"])
        if pnum in seen_pieces:
            continue
        seen_pieces.add(pnum)
        fmt_tag = "Historia" if it["format"] == "story" else "Post"
        changed_desc.append(f"• **#{pnum} ({fmt_tag} · {day['day_label']})**: {it['product']['brand']} — {it['product']['title']}")
        if it["format"] == "post":
            cap = _strip_forbidden(_default_caption(it["product"], brand_cfg))
            caption_previews.append(f"**📝 Post #{pnum} — Nueva descripción:**\n{cap[:700]}")

    body_parts = [
        "Ya actualicé estas piezas en **Google Drive** (`02_Pendientes`):",
        "\n".join(changed_desc),
    ]
    if caption_previews:
        body_parts.append("\n\n".join(caption_previews))
    body_parts.append("Respondé **`APROBAR`** (o reaccioná ✅) para confirmar, o **`CORREGIR #N: ...`** si querés otro ajuste.")
    full_desc = "\n\n".join(body_parts)
    if len(full_desc) > 3950:
        full_desc = full_desc[:3900] + "\n...\nRespondé **`APROBAR`** o **`CORREGIR #N: ...`**."

    reply = post_discord_bot_message(
        channel_id,
        {
            "title": "✏️ Correcciones aplicadas — Revisar antes de confirmar",
            "url": review["pending_url"],
            "color": 0xFF6100,
            "description": full_desc,
            "footer": {"text": "Ferretería KALU · Corrección automática"},
        },
        attachment_paths=attached_pngs,
        bot_token=token,
    )

    new_msg_id = reply.get("id") or newest_id
    review["review_message_id"] = new_msg_id
    review["last_checked_message_id"] = new_msg_id
    _save_json(PENDING_REVIEW_PATH, review)
    print("ACTION=MODIFY_DONE")
    return "MODIFY"


def main() -> None:
    parser = argparse.ArgumentParser(description="Ferretería KALU Discord Approval & Modification Loop")
    parser.add_argument("--check-only", action="store_true", help="Only inspect Discord and output ACTION=...")
    parser.add_argument("--send-captions-review", action="store_true", help="Post current pending Post captions to Discord")
    parser.add_argument("--drive-mode", choices=["api", "cli"], default="api")
    args = parser.parse_args()
    if args.send_captions_review:
        send_captions_review()
    else:
        process_review(check_only=args.check_only, drive_mode=args.drive_mode)


if __name__ == "__main__":
    main()
