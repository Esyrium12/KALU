"""YouTube Data API v3 Shorts publisher for Ferretería KALU (separate from Instagram)."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
from pathlib import Path
from typing import Any

import requests

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "src"))

from drive_sync import get_backend
from notifier import post_discord_bot_message
from weekly_planner import ARG_TZ

PENDING_SHORTS_PATH = ROOT_DIR / "state" / "pending_shorts.json"
TOKEN_URL = "https://oauth2.googleapis.com/token"
UPLOAD_URL = "https://www.googleapis.com/upload/youtube/v3/videos"


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _save_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def get_youtube_access_token(client_id: str, client_secret: str, refresh_token: str) -> str:
    resp = requests.post(
        TOKEN_URL,
        data={
            "client_id": client_id,
            "client_secret": client_secret,
            "refresh_token": refresh_token,
            "grant_type": "refresh_token",
        },
        timeout=20,
    )
    if resp.status_code != 200:
        raise RuntimeError(f"YouTube OAuth error {resp.status_code}: {resp.text[:250]}")
    tok = resp.json().get("access_token", "").strip()
    if not tok:
        raise RuntimeError("No se obtuvo access_token de YouTube OAuth.")
    return tok


def upload_short_to_youtube(
    mp4_path: Path,
    title: str,
    description: str,
    tags: list[str],
    access_token: str,
    privacy_status: str = "public",
) -> str:
    """Resumable upload of a vertical MP4 Short to YouTube Data API v3."""
    safe_title = title if "#shorts" in title.lower() else f"{title[:88]} #Shorts"
    metadata = {
        "snippet": {
            "title": safe_title[:100],
            "description": description[:4900],
            "tags": [t.lstrip("#") for t in tags[:10]] or ["Shorts", "FerreteriaKALU", "Herramientas"],
            "categoryId": "26",  # Howto & Style
            "defaultLanguage": "es",
        },
        "status": {
            "privacyStatus": privacy_status,
            "selfDeclaredMadeForKids": False,
        },
    }
    file_size = mp4_path.stat().st_size
    init_resp = requests.post(
        UPLOAD_URL,
        params={"uploadType": "resumable", "part": "snippet,status"},
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json; charset=UTF-8",
            "X-Upload-Content-Length": str(file_size),
            "X-Upload-Content-Type": "video/mp4",
        },
        json=metadata,
        timeout=30,
    )
    if init_resp.status_code not in (200, 201):
        raise RuntimeError(f"YouTube upload init error {init_resp.status_code}: {init_resp.text[:300]}")
    upload_uri = init_resp.headers.get("Location")
    if not upload_uri:
        raise RuntimeError("YouTube no devolvió Location header para subida resumable.")

    with mp4_path.open("rb") as fh:
        put_resp = requests.put(
            upload_uri,
            headers={
                "Authorization": f"Bearer {access_token}",
                "Content-Length": str(file_size),
                "Content-Type": "video/mp4",
            },
            data=fh,
            timeout=180,
        )
    if put_resp.status_code not in (200, 201):
        raise RuntimeError(f"YouTube upload PUT error {put_resp.status_code}: {put_resp.text[:300]}")
    video_id = put_resp.json().get("id", "")
    if not video_id:
        raise RuntimeError(f"YouTube no devolvió video id: {put_resp.text[:250]}")
    return video_id


def find_due_shorts(pending: dict[str, Any], now_arg: dt.datetime | None = None) -> list[dict[str, Any]]:
    now_arg = now_arg or dt.datetime.now(ARG_TZ)
    if pending.get("status") != "CONFIRMED":
        return []
    due: list[dict[str, Any]] = []
    for sh in pending.get("plan", {}).get("shorts", []):
        if sh.get("published_youtube_id"):
            continue
        date_str = sh.get("scheduled_date") or sh.get("date")
        hour_str = str(sh.get("scheduled_hour") or sh.get("suggested_hour") or "12:30 hs").replace("hs", "").strip()
        hh, mm = [int(x) for x in hour_str.split(":")]
        slot_dt = dt.datetime.combine(dt.date.fromisoformat(date_str), dt.time(hh, mm), tzinfo=ARG_TZ)
        if now_arg >= slot_dt:
            due.append(sh)
    return due


def run_youtube_publish(check_only: bool = False, drive_mode: str = "api") -> str:
    if not PENDING_SHORTS_PATH.exists():
        print("NO_PENDING_SHORTS")
        return "NONE"

    client_id = os.environ.get("YOUTUBE_CLIENT_ID", "").strip()
    client_secret = os.environ.get("YOUTUBE_CLIENT_SECRET", "").strip()
    refresh_token = os.environ.get("YOUTUBE_REFRESH_TOKEN", "").strip()
    if not (client_id and client_secret and refresh_token):
        print("YOUTUBE_NOT_CONFIGURED")
        return "NOT_CONFIGURED"

    pending = _load_json(PENDING_SHORTS_PATH)
    due = find_due_shorts(pending)
    if not due:
        print("ACTION=NONE")
        return "NONE"
    if check_only:
        print("ACTION=DUE")
        return "DUE"

    access_token = get_youtube_access_token(client_id, client_secret, refresh_token)
    backend = get_backend(drive_mode)
    tmp_dir = ROOT_DIR / "out_shorts_pub"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    discord_token = os.environ.get("DISCORD_BOT_TOKEN", "").strip()
    discord_channel = (os.environ.get("DISCORD_CHANNEL_ID", "").strip() or str(pending.get("discord_channel_id") or "")).strip()

    for sh in due:
        local_mp4 = tmp_dir / sh["filename"]
        backend.download_file(sh["drive_file_id"], local_mp4)
        sc = sh.get("script", {})
        yt_id = upload_short_to_youtube(
            local_mp4,
            title=sc.get("youtube_title") or sh["product"]["title"],
            description=sc.get("youtube_description") or sc.get("caption_ig", ""),
            tags=sc.get("hashtags", []),
            access_token=access_token,
        )
        sh["published_youtube_id"] = yt_id
        sh["published_youtube_url"] = f"https://youtube.com/shorts/{yt_id}"
        sh["published_at"] = dt.datetime.now(ARG_TZ).isoformat()
        if discord_token and discord_channel:
            post_discord_bot_message(
                discord_channel,
                {
                    "title": f"▶️ YouTube Short #{sh['piece_number']} publicado",
                    "url": sh["published_youtube_url"],
                    "color": 0xFF0000,
                    "description": (
                        f"**{sc.get('youtube_title', sh['theme_label'])}**\n"
                        f"[Ver Short en YouTube]({sh['published_youtube_url']})"
                    ),
                    "footer": {"text": "Ferretería KALU · YouTube Shorts"},
                },
                bot_token=discord_token,
            )

    all_done = all(s.get("published_youtube_id") for s in pending.get("plan", {}).get("shorts", []))
    if all_done:
        pending["status"] = "PUBLISHED"
    _save_json(PENDING_SHORTS_PATH, pending)
    print("ACTION=PUBLISHED_DONE")
    return "PUBLISHED_DONE"


def main() -> None:
    parser = argparse.ArgumentParser(description="Ferretería KALU YouTube Shorts Publisher")
    parser.add_argument("--check-only", action="store_true")
    parser.add_argument("--drive-mode", choices=["api", "cli"], default="api")
    args = parser.parse_args()
    run_youtube_publish(check_only=args.check_only, drive_mode=args.drive_mode)


if __name__ == "__main__":
    main()
