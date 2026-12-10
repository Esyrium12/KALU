"""Notification helper for Ferretería KALU (Discord Webhook, Telegram, Gmail SMTP, or Antigravity CLI)."""
from __future__ import annotations

import os
import smtplib
import subprocess
from email.message import EmailMessage
from typing import Any

import requests


def build_notification_body(plan: dict[str, Any], pending_folder_url: str) -> tuple[str, str]:
    subject = (
        f"Ferretería KALU: {plan['total_pieces']} publicaciones listas "
        f"(Semana {plan['monday']} al {plan['friday']})"
    )
    lines = [
        "¡Hola! Ya quedaron armados y subidos a Google Drive los diseños de Instagram de esta semana para Ferretería KALU.",
        "",
        f"Semana: {plan['monday']} al {plan['friday']}",
        f"Total de piezas: {plan['total_pieces']} (Lunes a Viernes)",
        f"Carpeta en Drive (02_Pendientes): {pending_folder_url}",
        "",
        "Resumen por día:",
    ]
    for day in plan["days"]:
        summary = ", ".join(
            f"{it['product']['title']} ({'Historia' if it['format']=='story' else 'Post'} · Var.{it['variant']})"
            for it in day["items"]
        )
        lines.append(f"- {day['day_label']} {day['date']}: {summary}")

    lines.extend(
        [
            "",
            "Dentro de la carpeta semanal también tenés el archivo copys_y_plan_semanal.txt con todos los textos listos para copiar y pegar.",
        ]
    )
    return subject, "\n".join(lines)


def build_discord_payload(plan: dict[str, Any], pending_folder_url: str) -> dict[str, Any]:
    fields: list[dict[str, Any]] = []
    for day in plan["days"]:
        lines = []
        for it in day["items"]:
            fmt_label = "Historia 9:16" if it["format"] == "story" else "Post 4:5"
            prod = it["product"]
            lines.append(
                f"• **{fmt_label}** ({it['suggested_hour']}): {prod['brand']} — {prod['title']}"
            )
        value = "\n".join(lines)[:1024] or "Sin piezas"
        fields.append(
            {
                "name": f"📅 {day['day_label']} ({day['date']})",
                "value": value,
                "inline": False,
            }
        )

    embed = {
        "title": f"🟠 Ferretería KALU — {plan['total_pieces']} publicaciones listas",
        "url": pending_folder_url,
        "color": 0xFF6100,
        "description": (
            f"Ya se armó el calendario semanal (**{plan['monday']} al {plan['friday']}**).\n\n"
            f"[📂 Abrir carpeta en Google Drive (02_Pendientes)]({pending_folder_url})\n\n"
            "Dentro vas a encontrar cada día ordenado y el archivo `copys_y_plan_semanal.txt` "
            "listo para copiar y pegar."
        ),
        "fields": fields[:25],
        "footer": {"text": "Ferretería KALU · Modelo C · Domingos 12:00 hs ARG"},
    }
    return {
        "username": "Ferretería KALU · Instagram Bot",
        "embeds": [embed],
    }


def send_notifications(plan: dict[str, Any], pending_folder_url: str, mode: str = "auto") -> list[str]:
    subject, body = build_notification_body(plan, pending_folder_url)
    sent: list[str] = []

    # 1. Discord Webhook (primary channel)
    discord_url = os.environ.get("DISCORD_WEBHOOK_URL", "").strip()
    if discord_url:
        payload = build_discord_payload(plan, pending_folder_url)
        resp = requests.post(discord_url, json=payload, timeout=20)
        resp.raise_for_status()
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

    # 4. Antigravity gmail CLI fallback (only when explicitly requested via mode='cli' and NOTIFY_EMAIL set)
    if not sent and mode == "cli" and notify_to:
        subprocess.run(
            ["gmail", "mutate", "send", "--to", notify_to, "--subject", subject, "--body", body],
            check=True,
        )
        sent.append("gmail_cli")

    return sent
