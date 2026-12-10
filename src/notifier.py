"""Notification helper & visual Discord review collage for Ferretería KALU."""
from __future__ import annotations

import json
import math
import os
import smtplib
import subprocess
from email.message import EmailMessage
from pathlib import Path
from typing import Any

import requests

ROOT_DIR = Path(__file__).resolve().parent.parent
FONT_BOLD = ROOT_DIR / "brand" / "fonts" / "Montserrat-Bold.ttf"
FONT_EXTRABOLD = ROOT_DIR / "brand" / "fonts" / "Montserrat-ExtraBold.ttf"


def _load_font(path: Path, size: int) -> Any:
    from PIL import ImageFont

    try:
        if path.exists():
            return ImageFont.truetype(str(path), size=size)
    except Exception:
        pass
    return ImageFont.load_default()


def build_preview_collage(
    items_with_paths: list[dict[str, Any]],
    output_path: Path,
) -> Path:
    """Compose a crisp numbered contact sheet (preview_semana.png) for quick mobile/Discord review."""
    from PIL import Image, ImageDraw

    if not items_with_paths:
        raise ValueError("No items provided for preview collage.")

    cols = 4 if len(items_with_paths) > 6 else 3
    rows = math.ceil(len(items_with_paths) / cols)

    cell_w = 390
    pad = 26
    header_h = 84
    pill_h = 44
    thumb_max_h = 620
    row_gap = 28

    canvas_w = pad + cols * (cell_w + pad)
    # Pre-compute thumbnail sizes to fit each row cleanly
    thumbs: list[tuple[dict[str, Any], Image.Image]] = []
    for entry in items_with_paths:
        im = Image.open(entry["path"]).convert("RGB")
        scale = min(cell_w / im.width, thumb_max_h / im.height)
        tw, th = int(round(im.width * scale)), int(round(im.height * scale))
        thumbs.append((entry, im.resize((tw, th), Image.Resampling.LANCZOS)))

    row_heights = []
    for r in range(rows):
        chunk = thumbs[r * cols : (r + 1) * cols]
        max_h = max(t[1].height for t in chunk)
        row_heights.append(pill_h + 10 + max_h)

    canvas_h = header_h + pad + sum(row_heights) + max(0, rows - 1) * row_gap + pad
    canvas = Image.new("RGB", (canvas_w, canvas_h), (24, 27, 34))
    draw = ImageDraw.Draw(canvas)

    font_title = _load_font(FONT_EXTRABOLD, 30)
    font_sub = _load_font(FONT_BOLD, 18)
    font_pill = _load_font(FONT_EXTRABOLD, 19)

    # Top header bar
    draw.rectangle([0, 0, canvas_w, 8], fill=(255, 97, 0))
    draw.text((pad, 20), "FERRETERÍA KALU — REVISIÓN SEMANAL", font=font_title, fill=(255, 255, 255))
    draw.text(
        (pad, 56),
        "Respondé en Discord: APROBAR (o OK)  |  CORREGIR #N: detalle del cambio",
        font=font_sub,
        fill=(245, 197, 24),
    )

    y_cursor = header_h + pad
    for r in range(rows):
        chunk = thumbs[r * cols : (r + 1) * cols]
        for c, (entry, thumb) in enumerate(chunk):
            x = pad + c * (cell_w + pad)
            num = entry["piece_number"]
            day_short = entry["day_label"][:3].upper()
            fmt_short = "HISTORIA 9:16" if entry["format"] == "story" else "POST 4:5"
            label = f"#{num} · {day_short} · {fmt_short}"

            # Orange label pill above thumbnail
            draw.rounded_rectangle([x, y_cursor, x + cell_w, y_cursor + pill_h], radius=10, fill=(255, 97, 0))
            bbox = draw.textbbox((0, 0), label, font=font_pill)
            tw_txt, th_txt = bbox[2] - bbox[0], bbox[3] - bbox[1]
            draw.text(
                (x + (cell_w - tw_txt) // 2, y_cursor + (pill_h - th_txt) // 2 - 2),
                label,
                font=font_pill,
                fill=(255, 255, 255),
            )

            # Center thumbnail horizontally in cell
            tx = x + (cell_w - thumb.width) // 2
            ty = y_cursor + pill_h + 10
            canvas.paste(thumb, (tx, ty))
            draw.rectangle([tx, ty, tx + thumb.width - 1, ty + thumb.height - 1], outline=(55, 62, 78), width=2)

        y_cursor += row_heights[r] + row_gap

    output_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(output_path, format="PNG", optimize=True)
    # Ensure comfortably under Discord's 8 MB webhook limit
    if output_path.stat().st_size > 6_500_000:
        scale_down = 0.78
        smaller = canvas.resize(
            (int(canvas.width * scale_down), int(canvas.height * scale_down)),
            Image.Resampling.LANCZOS,
        )
        smaller.save(output_path, format="PNG", optimize=True)
    return output_path


def build_notification_body(plan: dict[str, Any], pending_folder_url: str) -> tuple[str, str]:
    subject = (
        f"REVISIÓN PENDIENTE — Ferretería KALU ({plan['total_pieces']} piezas · "
        f"{plan['monday']} al {plan['friday']})"
    )
    lines = [
        "¡Hola! Ya quedaron armados los diseños de esta semana para Ferretería KALU.",
        "Nada se publica en Instagram hasta que confirmes por acá.",
        "",
        f"Semana: {plan['monday']} al {plan['friday']}",
        f"Carpeta en Drive (02_Pendientes): {pending_folder_url}",
        "",
        "Resumen numerado:",
    ]
    for day in plan["days"]:
        items_str = ", ".join(
            f"#{it['piece_number']} {it['product']['title']} ({'Historia' if it['format']=='story' else 'Post'})"
            for it in day["items"]
        )
        lines.append(f"- {day['day_label']} {day['date']}: {items_str}")

    lines.extend(
        [
            "",
            "Para confirmar: respondé APROBAR (o reaccioná con ✅).",
            "Para corregir algo: escribí CORREGIR #N: qué querés cambiar.",
        ]
    )
    return subject, "\n".join(lines)


def _embed_char_count(embed: dict[str, Any]) -> int:
    total = len(str(embed.get("title", ""))) + len(str(embed.get("description", ""))) + len(str((embed.get("footer") or {}).get("text", "")))
    for fld in embed.get("fields", []):
        total += len(str(fld.get("name", ""))) + len(str(fld.get("value", "")))
    return total


def build_post_captions_embeds(
    plan: dict[str, Any],
    brand_cfg: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Build Discord embed(s) showing the Instagram caption ONLY for Feed Posts (never Stories)."""
    from renderer import load_brand_config
    from vision_extractor import _strip_forbidden
    from weekly_planner import _default_caption

    cfg = brand_cfg or load_brand_config()
    post_fields: list[dict[str, Any]] = []

    for day in plan.get("days", []):
        for it in day.get("items", []):
            if it.get("format") != "post":
                continue
            prod = it.get("product", {})
            num = it.get("piece_number", it.get("slot"))
            eff_hour = str(it.get("scheduled_hour") or it.get("suggested_hour", ""))
            caption = _strip_forbidden(_default_caption(prod, cfg))
            if len(caption) > 1000:
                caption = caption[:997] + "..."
            name = f"📌 Post #{num} · {day['day_label']} ({eff_hour}) — {prod.get('brand', '')}: {prod.get('title', '')}"
            post_fields.append(
                {
                    "name": name[:256],
                    "value": caption or "(Sin descripción)",
                    "inline": False,
                }
            )

    if not post_fields:
        return []

    intro = (
        "Leé el texto que va a acompañar a cada **Post** en Instagram (estilo misionero/argentino, sin precios).\n"
        "Si querés cambiar alguno, escribí **`CORREGIR #N: ...`** *(las Historias no llevan descripción)*."
    )
    chunks: list[list[dict[str, Any]]] = []
    cur_fields: list[dict[str, Any]] = []
    cur_chars = len(intro) + 80

    for fld in post_fields:
        f_len = len(fld["name"]) + len(fld["value"])
        if cur_fields and (len(cur_fields) >= 6 or cur_chars + f_len > 3800):
            chunks.append(cur_fields)
            cur_fields = [fld]
            cur_chars = 80 + f_len
        else:
            cur_fields.append(fld)
            cur_chars += f_len
    if cur_fields:
        chunks.append(cur_fields)

    embeds: list[dict[str, Any]] = []
    total_parts = len(chunks)
    for idx, flds in enumerate(chunks, start=1):
        suffix = f" (parte {idx}/{total_parts})" if total_parts > 1 else ""
        emb: dict[str, Any] = {
            "title": f"📝 Descripciones de los POSTS para revisar (solo Posts){suffix}",
            "color": 0xF5C518,
            "fields": flds,
            "footer": {"text": "Ferretería KALU · Descripciones únicamente para Posts 4:5"},
        }
        if idx == 1:
            emb["description"] = intro
        embeds.append(emb)
    return embeds


def build_discord_payload(
    plan: dict[str, Any],
    pending_folder_url: str,
    attach_preview_name: str | None = None,
    extra_embeds: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    fields: list[dict[str, Any]] = []
    for day in plan["days"]:
        lines = []
        for it in day["items"]:
            fmt_label = "Historia 9:16" if it["format"] == "story" else "Post 4:5"
            prod = it["product"]
            num = it.get("piece_number", it["slot"])
            lines.append(
                f"**#{num}** · **{fmt_label}** ({it['suggested_hour']}): {prod['brand']} — {prod['title']}"
            )
        value = "\n".join(lines)[:1024] or "Sin piezas"
        fields.append(
            {
                "name": f"📅 {day['day_label']} ({day['date']})",
                "value": value,
                "inline": False,
            }
        )

    fields.append(
        {
            "name": "👇 Cómo responder",
            "value": (
                "• **Confirmar todo:** respondé **`APROBAR`** o reaccioná con ✅ en este mensaje.\n"
                "• **Pedir cambios (imagen o descripción de Post):** escribí **`CORREGIR #N: qué querés cambiar`** "
                "(ej: `CORREGIR #1: hacé la descripción más corta`).\n"
                "• **Si aprobás tarde:** Lun–Vie antes de las 12 hs arranca ese mismo día a las 14:30 hs; después de las 12 hs arranca al día hábil siguiente."
            ),
            "inline": False,
        }
    )

    embed: dict[str, Any] = {
        "title": f"🔎 REVISIÓN PENDIENTE — Ferretería KALU ({plan['total_pieces']} piezas)",
        "url": pending_folder_url,
        "color": 0xFF6100,
        "description": (
            f"**Nada se publica en Instagram hasta que confirmes por acá.**\n"
            f"Semana: **{plan['monday']} al {plan['friday']}**\n\n"
            f"[📂 Abrir carpeta en Google Drive (02_Pendientes)]({pending_folder_url})\n"
            "Dentro tenés cada imagen en alta resolución y `copys_y_plan_semanal.txt`."
        ),
        "fields": fields[:25],
        "footer": {"text": "Ferretería KALU · Modelo C · Domingos 12:00 hs ARG"},
    }
    if attach_preview_name:
        embed["image"] = {"url": f"attachment://{attach_preview_name}"}

    embeds = [embed, *(extra_embeds or [])][:10]
    return {
        "username": "Ferretería KALU · Instagram Bot",
        "embeds": embeds,
    }


def _webhook_with_wait(url: str) -> str:
    sep = "&" if "?" in url else "?"
    return url if "wait=" in url else f"{url}{sep}wait=true"


def post_discord_bot_message(
    channel_id: str | None,
    embed: dict[str, Any] | None = None,
    attachment_paths: list[Path] | None = None,
    bot_token: str | None = None,
    embeds: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Post rich embed message(s) to Discord using Bot API (preferred) or Webhook fallback."""
    token = (bot_token or os.environ.get("DISCORD_BOT_TOKEN", "")).strip()
    attachments = [p for p in (attachment_paths or []) if p.exists()]
    embed_list = list(embeds) if embeds else ([embed] if embed else [])

    if token and channel_id:
        endpoint = f"https://discord.com/api/v10/channels/{channel_id}/messages"
        headers = {"Authorization": f"Bot {token}"}
        payload = {"embeds": embed_list[:10]}
        if attachments:
            files = {
                f"files[{idx}]": (p.name, p.read_bytes(), "image/png")
                for idx, p in enumerate(attachments[:10])
            }
            resp = requests.post(
                endpoint,
                headers=headers,
                data={"payload_json": json.dumps(payload)},
                files=files,
                timeout=30,
            )
        else:
            resp = requests.post(endpoint, headers=headers, json=payload, timeout=30)
        resp.raise_for_status()
        return resp.json()

    webhook_url = os.environ.get("DISCORD_WEBHOOK_URL", "").strip()
    if webhook_url:
        payload = {"username": "Ferretería KALU · Instagram Bot", "embeds": embed_list[:10]}
        wait_url = _webhook_with_wait(webhook_url)
        if attachments:
            files = {
                f"files[{idx}]": (p.name, p.read_bytes(), "image/png")
                for idx, p in enumerate(attachments[:10])
            }
            resp = requests.post(
                wait_url,
                data={"payload_json": json.dumps(payload)},
                files=files,
                timeout=30,
            )
        else:
            resp = requests.post(wait_url, json=payload, timeout=30)
        resp.raise_for_status()
        return resp.json()

    return {}


def send_notifications(
    plan: dict[str, Any],
    pending_folder_url: str,
    mode: str = "auto",
    preview_image_path: Path | None = None,
) -> dict[str, Any]:
    subject, body = build_notification_body(plan, pending_folder_url)
    sent: list[str] = []
    meta: dict[str, Any] = {
        "sent": sent,
        "discord_message_id": None,
        "discord_channel_id": os.environ.get("DISCORD_CHANNEL_ID", "").strip() or None,
    }

    # 1. Discord Webhook (primary channel)
    discord_url = os.environ.get("DISCORD_WEBHOOK_URL", "").strip()
    if discord_url:
        caption_embeds = build_post_captions_embeds(plan)
        attach_name = preview_image_path.name if (preview_image_path and preview_image_path.exists()) else None
        base_payload = build_discord_payload(plan, pending_folder_url, attach_preview_name=attach_name)
        main_embed = base_payload["embeds"][0]
        combined_chars = _embed_char_count(main_embed) + sum(_embed_char_count(e) for e in caption_embeds)
        can_combine = bool(caption_embeds) and combined_chars <= 5500 and (1 + len(caption_embeds)) <= 10

        payload = build_discord_payload(
            plan,
            pending_folder_url,
            attach_preview_name=attach_name,
            extra_embeds=caption_embeds if can_combine else None,
        )
        wait_url = _webhook_with_wait(discord_url)
        if attach_name and preview_image_path is not None:
            resp = requests.post(
                wait_url,
                data={"payload_json": json.dumps(payload)},
                files={"files[0]": (attach_name, preview_image_path.read_bytes(), "image/png")},
                timeout=35,
            )
        else:
            resp = requests.post(wait_url, json=payload, timeout=20)
        resp.raise_for_status()
        data = resp.json() if resp.content else {}
        meta["discord_message_id"] = data.get("id")
        if data.get("channel_id"):
            meta["discord_channel_id"] = data["channel_id"]

        if caption_embeds and not can_combine:
            resp2 = requests.post(
                wait_url,
                json={"username": "Ferretería KALU · Instagram Bot", "embeds": caption_embeds[:10]},
                timeout=20,
            )
            resp2.raise_for_status()
            data2 = resp2.json() if resp2.content else {}
            if data2.get("id"):
                meta["discord_message_id"] = data2["id"]

        sent.append("discord")

    # 2. Optional Telegram Bot notification
    tg_token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    tg_chat = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if tg_token and tg_chat:
        resp = requests.post(
            f"https://api.telegram.org/bot{tg_token}/sendMessage",
            json={"chat_id": tg_chat, "text": f"{subject}\n\n{body}"},
            timeout=20,
        )
        resp.raise_for_status()
        sent.append("telegram")

    # 3. Optional Gmail SMTP (GitHub Actions)
    gmail_user = os.environ.get("GMAIL_USER", "").strip()
    gmail_pass = os.environ.get("GMAIL_APP_PASSWORD", "").strip()
    notify_to = os.environ.get("NOTIFY_EMAIL", "").strip() or gmail_user
    if gmail_user and gmail_pass and notify_to:
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = gmail_user
        msg["To"] = notify_to
        msg.set_content(body)
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30) as smtp:
            smtp.login(gmail_user, gmail_pass)
            smtp.send_message(msg)
        sent.append("gmail_smtp")

    # 4. Antigravity gmail CLI fallback
    if not sent and mode == "cli" and notify_to:
        subprocess.run(
            ["gmail", "mutate", "send", "--to", notify_to, "--subject", subject, "--body", body],
            check=True,
        )
        sent.append("gmail_cli")

    return meta


def build_reels_preview_collage(
    reels: list[dict[str, Any]],
    output_path: Path,
) -> Path:
    """Compose a crisp 1-row contact sheet (preview_reels_semana.png) of the weekly Reel covers."""
    from PIL import Image, ImageDraw

    if not reels:
        raise ValueError("No reels provided for preview collage.")

    cols = min(3, max(1, len(reels)))
    cell_w = 420
    pad = 28
    header_h = 96
    pill_h = 46
    thumb_max_h = 740

    grid_w = cols * cell_w + (cols - 1) * pad
    canvas_w = max(860, grid_w + 2 * pad)
    grid_x0 = (canvas_w - grid_w) // 2
    thumbs: list[tuple[dict[str, Any], Image.Image]] = []
    for entry in reels:
        im = Image.open(entry["cover_path"]).convert("RGB")
        scale = min(cell_w / im.width, thumb_max_h / im.height)
        tw, th = int(round(im.width * scale)), int(round(im.height * scale))
        thumbs.append((entry, im.resize((tw, th), Image.Resampling.LANCZOS)))

    max_h = max(t[1].height for t in thumbs)
    canvas_h = header_h + pad + pill_h + 12 + max_h + pad
    canvas = Image.new("RGB", (canvas_w, canvas_h), (24, 27, 34))
    draw = ImageDraw.Draw(canvas)

    font_title = _load_font(FONT_EXTRABOLD, 30)
    font_sub = _load_font(FONT_BOLD, 18)
    font_pill = _load_font(FONT_EXTRABOLD, 19)

    draw.rectangle([0, 0, canvas_w, 8], fill=(255, 97, 0))
    draw.text((pad, 20), "FERRETERÍA KALU — REELS ANIMADOS", font=font_title, fill=(255, 255, 255))
    draw.text(
        (pad, 58),
        "Respondé: APROBAR REELS (o reaccioná con check)  |  CORREGIR REEL #N: detalle",
        font=font_sub,
        fill=(245, 197, 24),
    )

    y_cursor = header_h + pad
    for c, (entry, thumb) in enumerate(thumbs):
        x = grid_x0 + c * (cell_w + pad)
        num = entry["piece_number"]
        day_short = str(entry.get("day_label", "LUN"))[:3].upper()
        dur = entry.get("duration_sec", 32)
        label = f"REEL #{num} · {day_short} · {dur:.0f}s"

        draw.rounded_rectangle([x, y_cursor, x + cell_w, y_cursor + pill_h], radius=10, fill=(255, 97, 0))
        bbox = draw.textbbox((0, 0), label, font=font_pill)
        tw_txt, th_txt = bbox[2] - bbox[0], bbox[3] - bbox[1]
        draw.text(
            (x + (cell_w - tw_txt) // 2, y_cursor + (pill_h - th_txt) // 2 - 2),
            label,
            font=font_pill,
            fill=(255, 255, 255),
        )

        tx = x + (cell_w - thumb.width) // 2
        ty = y_cursor + pill_h + 12
        canvas.paste(thumb, (tx, ty))
        draw.rectangle([tx, ty, tx + thumb.width - 1, ty + thumb.height - 1], outline=(55, 62, 78), width=2)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(output_path, format="PNG", optimize=True)
    return output_path


def send_reels_notifications(
    reels_plan: dict[str, Any],
    reels_folder_url: str,
    preview_image_path: Path | None = None,
) -> dict[str, Any]:
    """Send Discord weekly Reels review card with cover collage, Drive MP4 watch links, and captions."""
    from vision_extractor import _strip_forbidden

    discord_url = os.environ.get("DISCORD_WEBHOOK_URL", "").strip()
    bot_token = os.environ.get("DISCORD_BOT_TOKEN", "").strip()
    channel_id = os.environ.get("DISCORD_CHANNEL_ID", "").strip() or None

    fields: list[dict[str, Any]] = []
    for reel in reels_plan.get("reels", []):
        num = reel["piece_number"]
        script = reel.get("script", {})
        dur = reel.get("duration_sec", 0)
        cap = _strip_forbidden(
            f"{script.get('caption_ig', '')}\n{' '.join(script.get('hashtags', [])[:6])}".strip()
        )
        if len(cap) > 460:
            cap = cap[:457] + "..."
        video_url = reel.get("drive_file_url") or reels_folder_url
        val = (
            f"• **Tema:** {reel['theme_label']} (`{dur:.1f}s` · `{','.join(reel.get('tts_providers', []))}`)\n"
            f"• **Producto:** {reel['product']['brand']} — {reel['product']['title']}\n"
            f"• [▶️ **Ver y escuchar MP4 completo en Drive**]({video_url})\n"
            f"• **Descripción IG:** {cap}"
        )
        fields.append(
            {
                "name": f"🎬 Reel #{num} · {reel['day_label']} ({reel['date']} · {reel['suggested_hour']})"[:256],
                "value": val[:1024],
                "inline": False,
            }
        )

    fields.append(
        {
            "name": "👇 Cómo aprobar o corregir los Reels",
            "value": (
                "• **Confirmar los 3 Reels:** respondé **`APROBAR REELS`** o reaccioná con ✅ en este mensaje.\n"
                "• **Pedir cambios:** escribí **`CORREGIR REEL #N: qué querés cambiar`** "
                "(ej: `CORREGIR REEL #2: hacé el chiste más corto y mencioná el cepillo`).\n"
                "• **Regla si aprobás tarde:** Lun–Vie antes de las 12 hs arranca ese día a las 14:30 hs; después de las 12 hs pasa al día hábil siguiente."
            ),
            "inline": False,
        }
    )

    embed: dict[str, Any] = {
        "title": f"🎬 REELS ANIMADOS — Revisión Semanal ({reels_plan['total_pieces']} videos · +30s)",
        "url": reels_folder_url,
        "color": 0xFF6100,
        "description": (
            f"**Nada se publica en Instagram hasta que confirmes por acá.**\n"
            f"Semana: **{reels_plan['monday']} al {reels_plan['friday']}**\n\n"
            f"[📂 Abrir carpeta de Reels en Google Drive]({reels_folder_url})"
        ),
        "fields": fields[:25],
        "footer": {"text": "Ferretería KALU · Mascota KALU + Voz masculina · Sábados 03:00 hs ARG"},
    }

    attach_name = preview_image_path.name if (preview_image_path and preview_image_path.exists()) else None
    if attach_name:
        embed["image"] = {"url": f"attachment://{attach_name}"}

    meta: dict[str, Any] = {"sent": [], "discord_message_id": None, "discord_channel_id": channel_id}

    if discord_url:
        payload = {"username": "Ferretería KALU · Reels Bot", "embeds": [embed]}
        wait_url = _webhook_with_wait(discord_url)
        if attach_name and preview_image_path is not None:
            resp = requests.post(
                wait_url,
                data={"payload_json": json.dumps(payload)},
                files={"files[0]": (attach_name, preview_image_path.read_bytes(), "image/png")},
                timeout=35,
            )
        else:
            resp = requests.post(wait_url, json=payload, timeout=20)
        resp.raise_for_status()
        data = resp.json() if resp.content else {}
        meta["discord_message_id"] = data.get("id")
        if data.get("channel_id"):
            meta["discord_channel_id"] = data["channel_id"]
        meta["sent"].append("discord")
    elif bot_token and channel_id:
        resp_data = post_discord_bot_message(
            channel_id,
            embed,
            attachment_paths=[preview_image_path] if preview_image_path else None,
            bot_token=bot_token,
        )
        meta["discord_message_id"] = resp_data.get("id")
        meta["sent"].append("discord_bot")

    return meta
