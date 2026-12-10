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
from PIL import Image, ImageDraw, ImageFont

ROOT_DIR = Path(__file__).resolve().parent.parent
FONT_BOLD = ROOT_DIR / "brand" / "fonts" / "Montserrat-Bold.ttf"
FONT_EXTRABOLD = ROOT_DIR / "brand" / "fonts" / "Montserrat-ExtraBold.ttf"


def _load_font(path: Path, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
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


def build_discord_payload(
    plan: dict[str, Any],
    pending_folder_url: str,
    attach_preview_name: str | None = None,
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
                "• **Pedir cambios:** escribí **`CORREGIR #N: qué querés cambiar`** "
                "(ej: `CORREGIR #2: cambiar el título a DISCO DE CORTE FINO`)."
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

    return {
        "username": "Ferretería KALU · Instagram Bot",
        "embeds": [embed],
    }


def _webhook_with_wait(url: str) -> str:
    sep = "&" if "?" in url else "?"
    return url if "wait=" in url else f"{url}{sep}wait=true"


def post_discord_bot_message(
    channel_id: str | None,
    embed: dict[str, Any],
    attachment_paths: list[Path] | None = None,
    bot_token: str | None = None,
) -> dict[str, Any]:
    """Post a rich embed message to Discord using Bot API (preferred) or Webhook fallback."""
    token = (bot_token or os.environ.get("DISCORD_BOT_TOKEN", "")).strip()
    attachments = [p for p in (attachment_paths or []) if p.exists()]

    if token and channel_id:
        endpoint = f"https://discord.com/api/v10/channels/{channel_id}/messages"
        headers = {"Authorization": f"Bot {token}"}
        payload = {"embeds": [embed]}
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
        payload = {"username": "Ferretería KALU · Instagram Bot", "embeds": [embed]}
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
        attach_name = preview_image_path.name if (preview_image_path and preview_image_path.exists()) else None
        payload = build_discord_payload(plan, pending_folder_url, attach_preview_name=attach_name)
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
