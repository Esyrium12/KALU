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
from notifier import post_discord_bot_message
from renderer import load_brand_config, render_batch
from vision_extractor import _strip_forbidden, call_gemini_json
from weekly_planner import ARG_TZ, format_plan_documents

STATE_PATH = ROOT_DIR / "state" / "catalog.json"
PENDING_REVIEW_PATH = ROOT_DIR / "state" / "pending_review.json"
DISCORD_API = "https://discord.com/api/v10"

APPROVE_RE = re.compile(
    r"^\s*(?:✅|aprobar|aprobado|confirmar|confirmado|ok|listo|dale|si|sí)\b",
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
                    "caption_ig": p.get("caption_ig", ""),
                }
            )

    prompt = (
        "Sos el diseñador y redactor de Ferretería KALU (Argentina).\n"
        "El dueño revisó las piezas de la semana y pidió correcciones por Discord.\n\n"
        f"PIEZAS ACTUALES:\n{json.dumps(pieces_summary, ensure_ascii=False, indent=2)}\n\n"
        f"PEDIDO DEL DUEÑO:\n\"\"\"{feedback_text}\"\"\"\n\n"
        "Devolvé un JSON estricto con la lista de piezas a modificar:\n"
        "{\n"
        '  "updates": [\n'
        "    {\n"
        '      "piece_number": 1,\n'
        '      "format": "post" o "story" (opcional si pidió cambiar formato),\n'
        '      "brand": "MARCA EN MAYUSCULAS",\n'
        '      "title": "TITULO EN MAYUSCULAS",\n'
        '      "subtitle": "SUBTITULO EN MAYUSCULAS",\n'
        '      "bullets": [{"head": "...", "desc": "..."}, ...],\n'
        '      "caption_ig": "Texto para Instagram sin precios"\n'
        "    }\n"
        "  ]\n"
        "}\n\n"
        "REGLAS: Español argentino ('vos'), NUNCA precios ni signos '$', mantener 4 bullets claros y breves."
    )

    parsed = call_gemini_json([{"text": prompt}], api_key=api_key)
    return parsed.get("updates", [])


def process_review(check_only: bool = False, drive_mode: str = "api") -> str:
    if not PENDING_REVIEW_PATH.exists():
        print("NO_PENDING_REVIEW")
        return "NONE"

    review = _load_json(PENDING_REVIEW_PATH)
    if review.get("status") != "PENDING_REVIEW":
        print("NO_PENDING_REVIEW")
        return "NONE"

    token = os.environ.get("DISCORD_BOT_TOKEN", "").strip()
    channel_id = (os.environ.get("DISCORD_CHANNEL_ID", "").strip() or str(review.get("discord_channel_id") or "")).strip()
    if not token or not channel_id:
        print("BOT_TOKEN_NOT_CONFIGURED")
        return "NONE"

    action, human_msgs, newest_id = _decide_action(review, token, channel_id)
    if check_only:
        print(f"ACTION={action}")
        return action

    if action == "NONE":
        print("ACTION=NONE")
        return "NONE"

    backend = get_backend(drive_mode)
    now_iso = dt.datetime.now(ARG_TZ).isoformat()

    if action == "APPROVE":
        review["status"] = "CONFIRMED"
        review["confirmed_at"] = now_iso
        review["last_checked_message_id"] = newest_id
        _save_json(PENDING_REVIEW_PATH, review)

        # Drop confirmation marker file inside the weekly Drive folder
        marker = ROOT_DIR / "out_weekly" / review["week_folder"] / "00_CONFIRMADO_LISTO_PARA_PUBLICAR.txt"
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.write_text(
            f"Confirmado por Discord el {now_iso}.\n"
            f"Semana: {review['week_folder']}\n"
            "Todas las piezas aprobadas y listas para publicar en Instagram.\n",
            encoding="utf-8",
        )
        backend.upload_file(marker, review["week_folder_id"])

        ig_connected = bool(os.environ.get("IG_ACCESS_TOKEN", "").strip())
        extra_msg = (
            "🚀 **Publicación automática activada:** cada Post e Historia se va a subir solo a tu Instagram en su día y horario (lunes a viernes), "
            "moviéndose automáticamente a `03_Hechos_y_Publicados` en Drive."
            if ig_connected
            else (
                "📌 *Todavía falta conectar tu token de Instagram (`IG_ACCESS_TOKEN`) para que se publiquen solos "
                "(ver `docs/CONECTAR_INSTAGRAM.md`). Mientras tanto podés subirlos desde Drive.*"
            )
        )

        post_discord_bot_message(
            channel_id,
            {
                "title": "✅ Semana confirmada — Lista para publicar en Instagram",
                "url": review["pending_url"],
                "color": 0x22C55E,
                "description": (
                    f"Perfecto, quedó confirmada la semana **{review['week_folder']}**.\n\n"
                    f"{extra_msg}\n\n"
                    f"[📂 Abrir carpeta aprobada en Drive]({review['pending_url']})\n"
                    "También dejé el archivo `00_CONFIRMADO_LISTO_PARA_PUBLICAR.txt` dentro de la carpeta."
                ),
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
    updated_items: list[tuple[dict[str, Any], dict[str, Any], Path]] = []
    out_root = ROOT_DIR / "out_weekly" / plan["week_folder"]

    state = _load_json(STATE_PATH)
    catalog_by_id = {p["id"]: p for p in state.get("products", [])}

    for upd in updates:
        num = int(upd.get("piece_number", 0))
        if num not in by_num:
            continue
        day, it = by_num[num]
        prod = it["product"]
        if upd.get("format") in ("post", "story"):
            it["format"] = upd["format"]
            it["filename"] = f"{it['slot']:02d}_{it['format']}_{prod['id']}_var{it['variant']}.png"
        for field in ("brand", "title", "subtitle"):
            if upd.get(field):
                prod[field] = _strip_forbidden(str(upd[field])).upper()
        if upd.get("caption_ig"):
            prod["caption_ig"] = _strip_forbidden(str(upd["caption_ig"]))
        if upd.get("bullets"):
            prod["bullets"] = [
                {"head": _strip_forbidden(str(b.get("head", ""))), "desc": _strip_forbidden(str(b.get("desc", "")))}
                for b in upd["bullets"][:4]
            ]

        # Sync text updates back into catalog.json too
        if prod["id"] in catalog_by_id:
            for k in ("brand", "title", "subtitle", "bullets", "caption_ig"):
                catalog_by_id[prod["id"]][k] = prod[k]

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
        updated_items.append((day, it, out_png))

    if render_jobs:
        render_batch(render_jobs)

    brand_cfg = load_brand_config()
    md_doc, txt_doc = format_plan_documents(plan, brand_cfg)
    (out_root / "copys_y_plan_semanal.md").write_text(md_doc, encoding="utf-8")
    (out_root / "copys_y_plan_semanal.txt").write_text(txt_doc, encoding="utf-8")

    # Upload updated plans + re-rendered PNGs cleanly in-place to Drive
    backend.upload_file(out_root / "copys_y_plan_semanal.md", review["week_folder_id"])
    backend.upload_file(out_root / "copys_y_plan_semanal.txt", review["week_folder_id"])
    attached_pngs: list[Path] = []
    changed_desc = []
    for day, it, out_png in updated_items:
        day_fid = review["day_folder_ids"].get(day["day_folder"])
        if day_fid:
            it["drive_file_id"] = backend.upload_file(out_png, day_fid)
        attached_pngs.append(out_png)
        changed_desc.append(f"• **#{it['piece_number']}** ({day['day_label']}): {it['product']['brand']} — {it['product']['title']}")

    _save_json(STATE_PATH, state)

    reply = post_discord_bot_message(
        channel_id,
        {
            "title": "✏️ Correcciones aplicadas — Revisar antes de confirmar",
            "url": review["pending_url"],
            "color": 0xFF6100,
            "description": (
                "Ya actualicé estas piezas en **Google Drive** (`02_Pendientes`) y te las adjunto acá:\n\n"
                + "\n".join(changed_desc)
                + "\n\nRespondé **`APROBAR`** (o reaccioná ✅) para confirmar, o **`CORREGIR #N: ...`** si querés otro ajuste."
            ),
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
    parser.add_argument("--drive-mode", choices=["api", "cli"], default="api")
    args = parser.parse_args()
    process_review(check_only=args.check_only, drive_mode=args.drive_mode)


if __name__ == "__main__":
    main()
