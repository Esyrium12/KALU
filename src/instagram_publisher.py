"""Official Meta Instagram Graph API auto-publisher for Ferretería KALU.

Strictly enforces the Discord approval gate: nothing is ever published to Instagram
unless state/pending_review.json has status == "CONFIRMED".
Supports Feed Posts (4:5) and Stories (9:16), across Instagram Login, Unified Login,
and Facebook Page Login tokens.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import requests

ROOT_DIR = Path(__file__).resolve().parent.parent
PENDING_REVIEW_PATH = ROOT_DIR / "state" / "pending_review.json"
PENDING_REELS_PATH = ROOT_DIR / "state" / "pending_reels.json"
ARG_TZ = ZoneInfo("America/Argentina/Buenos_Aires")
IG_GRAPH_VERSION = os.environ.get("IG_GRAPH_VERSION", "v25.0")
MAX_PUBLISH_ATTEMPTS = 3
MAX_ITEMS_PER_RUN = 2


class InstagramAuthError(RuntimeError):
    """Raised on Meta OAuth code 190 or HTTP 401 so token expiry never burns item retries."""


class InstagramPublishError(RuntimeError):
    """Raised when container creation, processing, or publishing fails for a specific piece."""


def _load_json(path: Path) -> dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _save_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def _auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _sanitize_error_text(text: str, secret: str | None = None) -> str:
    cleaned = text or ""
    if secret:
        cleaned = cleaned.replace(secret, "***")
    cleaned = re.sub(r"x-access-token:[^@\s/]+@", "x-access-token:***@", cleaned)
    cleaned = re.sub(r"access_token=[^&\s]+", "access_token=***", cleaned)
    return cleaned


def _parse_meta_response(resp: requests.Response, token: str) -> dict[str, Any]:
    try:
        data = resp.json() if resp.content else {}
    except ValueError:
        data = {"raw": _sanitize_error_text(resp.text[:300], token)}

    if isinstance(data, dict) and "error" in data:
        err = data["error"] if isinstance(data["error"], dict) else {"message": str(data["error"])}
        code = err.get("code")
        subcode = err.get("error_subcode")
        msg = _sanitize_error_text(str(err.get("message", resp.text[:300])), token)
        detail = f"Meta API error (HTTP {resp.status_code}, code={code}, subcode={subcode}): {msg}"
        if resp.status_code == 401 or code == 190:
            raise InstagramAuthError(detail)
        if resp.status_code >= 500:
            raise InstagramPublishError(detail)
        raise InstagramPublishError(detail)

    if resp.status_code == 401:
        raise InstagramAuthError(f"Meta API HTTP 401: {_sanitize_error_text(resp.text[:200], token)}")
    if resp.status_code >= 400:
        raise InstagramPublishError(
            f"Meta API HTTP {resp.status_code}: {_sanitize_error_text(resp.text[:300], token)}"
        )
    return data if isinstance(data, dict) else {}


def _meta_get(url: str, token: str, params: dict[str, Any] | None = None, timeout: int = 30) -> dict[str, Any]:
    resp = requests.get(url, headers=_auth_headers(token), params=params, timeout=timeout)
    return _parse_meta_response(resp, token)


def _meta_post(url: str, token: str, payload: dict[str, Any], timeout: int = 60) -> dict[str, Any]:
    resp = requests.post(
        url,
        headers={**_auth_headers(token), "Content-Type": "application/json"},
        json=payload,
        timeout=timeout,
    )
    return _parse_meta_response(resp, token)


def resolve_instagram_account(token: str, explicit_user_id: str | None = None) -> dict[str, str]:
    """Auto-detect Instagram Business/Creator ID and Graph host across IG Login, Unified Login, and FB Login."""
    clean_token = token.strip()
    if not clean_token:
        raise InstagramAuthError("IG_ACCESS_TOKEN está vacío.")

    explicit = (explicit_user_id or os.environ.get("IG_USER_ID", "")).strip() or None
    ig_base = f"https://graph.instagram.com/{IG_GRAPH_VERSION}"
    fb_base = f"https://graph.facebook.com/{IG_GRAPH_VERSION}"

    def _try_ig_login() -> dict[str, str]:
        if explicit:
            try:
                data = _meta_get(f"{ig_base}/{explicit}", clean_token, {"fields": "user_id,username,account_type"})
            except InstagramPublishError:
                data = _meta_get(f"{ig_base}/{explicit}", clean_token, {"fields": "id,username"})
            ig_id = str(data.get("user_id") or data.get("id") or explicit)
        else:
            data = _meta_get(f"{ig_base}/me", clean_token, {"fields": "user_id,username,account_type"})
            ig_id = str(data.get("user_id") or data.get("id") or "")
        if not ig_id:
            raise InstagramPublishError("Instagram Login /me no devolvió user_id.")
        return {
            "api_base": ig_base,
            "ig_user_id": ig_id,
            "username": str(data.get("username", "")),
            "account_type": str(data.get("account_type", "")),
            "flavor": "instagram_login",
        }

    # Flavor A: Instagram API with Instagram Login (tokens typically start with IG)
    if clean_token.startswith("IG"):
        return _try_ig_login()

    # Flavor B/C: Unified Login or Facebook Login via graph.facebook.com
    if explicit:
        data = _meta_get(f"{fb_base}/{explicit}", clean_token, {"fields": "id,username"})
        return {
            "api_base": fb_base,
            "ig_user_id": str(data.get("id") or explicit),
            "username": str(data.get("username", "")),
            "account_type": "BUSINESS",
            "flavor": "graph_facebook",
        }

    last_err: Exception | None = None

    # 1. Unified Login: /me/assigned_instagram_accounts
    try:
        assigned = _meta_get(f"{fb_base}/me/assigned_instagram_accounts", clean_token, {"fields": "id,username"})
        rows = assigned.get("data", [])
        if rows:
            first = rows[0]
            return {
                "api_base": fb_base,
                "ig_user_id": str(first["id"]),
                "username": str(first.get("username", "")),
                "account_type": "BUSINESS",
                "flavor": "unified_login",
            }
    except InstagramAuthError:
        raise
    except InstagramPublishError as exc:
        last_err = exc

    # 2. Classic Facebook Login linked to a Page: /me/accounts?fields=...{instagram_business_account}
    try:
        pages = _meta_get(
            f"{fb_base}/me/accounts",
            clean_token,
            {"fields": "id,name,instagram_business_account{id,username}"},
        )
        for page in pages.get("data", []):
            ig_acct = page.get("instagram_business_account")
            if isinstance(ig_acct, dict) and ig_acct.get("id"):
                return {
                    "api_base": fb_base,
                    "ig_user_id": str(ig_acct["id"]),
                    "username": str(ig_acct.get("username", "")),
                    "account_type": "BUSINESS",
                    "flavor": "facebook_login",
                }
    except InstagramAuthError:
        raise
    except InstagramPublishError as exc:
        last_err = exc

    # 3. Fallback: try graph.instagram.com/me in case token format doesn't start with IG
    try:
        return _try_ig_login()
    except InstagramAuthError:
        raise
    except InstagramPublishError as exc:
        last_err = exc

    raise InstagramPublishError(
        "No se encontró ninguna cuenta de Instagram Profesional (Empresa o Creador) vinculada a este token. "
        "Verificá que la app tenga permisos de publicación y tu cuenta de Instagram aceptada, o cargá el Secret IG_USER_ID."
        + (f" Detalle: {last_err}" if last_err else "")
    )


def get_publishing_limit(api_base: str, token: str, ig_user_id: str) -> dict[str, Any]:
    try:
        data = _meta_get(
            f"{api_base}/{ig_user_id}/content_publishing_limit",
            token,
            {"fields": "config,quota_usage"},
        )
        rows = data.get("data", [])
        if rows and isinstance(rows[0], dict):
            return rows[0]
        return data
    except Exception:
        return {}


def parse_scheduled_datetime(day_date_str: str, suggested_hour: str) -> dt.datetime:
    d = dt.date.fromisoformat(day_date_str)
    m = re.search(r"(\d{1,2}):(\d{2})", str(suggested_hour or ""))
    hour = int(m.group(1)) if m else 10
    minute = int(m.group(2)) if m else 30
    hour = max(0, min(23, hour))
    minute = max(0, min(59, minute))
    return dt.datetime(d.year, d.month, d.day, hour, minute, tzinfo=ARG_TZ)


def _is_item_approved(review: dict[str, Any], item: dict[str, Any]) -> bool:
    if review.get("status") == "CONFIRMED":
        return True
    fmt = item.get("format", "post")
    if fmt == "post" and review.get("posts_status") == "CONFIRMED":
        return True
    if fmt == "story" and review.get("stories_status") == "CONFIRMED":
        return True
    return False


def _has_any_approval(review: dict[str, Any]) -> bool:
    return (
        review.get("status") == "CONFIRMED"
        or review.get("posts_status") == "CONFIRMED"
        or review.get("stories_status") == "CONFIRMED"
    )


def find_due_items(
    review: dict[str, Any],
    now: dt.datetime | None = None,
) -> list[tuple[dict[str, Any], dict[str, Any], dt.datetime]]:
    """Return due unpublished items strictly only if approved (status, posts_status, or stories_status == CONFIRMED)."""
    if not _has_any_approval(review):
        return []

    now_arg = (now or dt.datetime.now(ARG_TZ)).astimezone(ARG_TZ)
    not_before_raw = review.get("publish_not_before")
    if not_before_raw:
        try:
            not_before_dt = dt.datetime.fromisoformat(str(not_before_raw)).astimezone(ARG_TZ)
            if now_arg < not_before_dt:
                return []
        except ValueError:
            pass

    cutoff = now_arg - dt.timedelta(days=7)
    due: list[tuple[dict[str, Any], dict[str, Any], dt.datetime]] = []

    for day in review.get("plan", {}).get("days", []):
        fallback_date = str(day.get("date", ""))
        for item in day.get("items", []):
            if not _is_item_approved(review, item):
                continue
            if item.get("published_at") or item.get("publish_failed") or item.get("deferred_to_next_week"):
                continue
            eff_date = str(item.get("scheduled_date") or fallback_date)
            if not eff_date:
                continue
            eff_hour = str(item.get("scheduled_hour") or item.get("suggested_hour", "10:30 hs"))
            sched = parse_scheduled_datetime(eff_date, eff_hour)
            if cutoff <= sched <= now_arg:
                due.append((day, item, sched))

    due.sort(key=lambda t: (t[2], int(t[1].get("piece_number", t[1].get("slot", 0)))))
    return due


def convert_png_to_jpeg(png_path: Path, jpeg_path: Path) -> Path:
    """Convert rendered PNG to sRGB baseline JPEG under 7.5 MB (Meta Instagram API requires JPEG)."""
    from PIL import Image

    jpeg_path.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(png_path) as im:
        if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
            bg = Image.new("RGB", im.size, (255, 255, 255))
            rgba = im.convert("RGBA")
            bg.paste(rgba, mask=rgba.split()[-1])
            rgb = bg
        else:
            rgb = im.convert("RGB")

        rgb.save(jpeg_path, format="JPEG", quality=95, optimize=True, subsampling=0)
        if jpeg_path.stat().st_size > 7_500_000:
            rgb.save(jpeg_path, format="JPEG", quality=88, optimize=True)
    return jpeg_path


class TempPublicImageStage:
    """Temporarily host a JPEG at a public HTTPS URL so Meta servers can fetch it, then clean up."""

    def __init__(self, jpeg_path: Path, backend: Any = None, fallback_drive_parent_id: str | None = None) -> None:
        self.jpeg_path = jpeg_path
        self.backend = backend
        self.fallback_drive_parent_id = fallback_drive_parent_id
        self._gh_auth_url: str | None = None
        self._drive_temp_file_id: str | None = None
        self.public_url: str = ""

    def _detect_repo_slug(self) -> str:
        env_repo = os.environ.get("GITHUB_REPOSITORY", "").strip()
        if env_repo:
            return env_repo
        proc = subprocess.run(
            ["git", "remote", "get-url", "origin"],
            cwd=str(ROOT_DIR),
            capture_output=True,
            text=True,
        )
        remote = proc.stdout.strip()
        m = re.search(r"github\.com[:/]([^/]+/[^/.]+?)(?:\.git)?$", remote)
        return m.group(1) if m else ""

    def _wait_public_ready(self, url: str) -> bool:
        for _ in range(6):
            try:
                r = requests.head(url, allow_redirects=True, timeout=15)
                if r.status_code == 200:
                    return True
            except requests.RequestException:
                pass
            time.sleep(2)
        return False

    def _stage_via_github_branch(self) -> str | None:
        gh_token = os.environ.get("GITHUB_TOKEN", "").strip()
        repo_slug = self._detect_repo_slug()
        if not gh_token or not repo_slug:
            return None

        auth_url = f"https://x-access-token:{gh_token}@github.com/{repo_slug}.git"
        ext = self.jpeg_path.suffix.lower() or ".jpg"
        staged_name = f"kalu_{uuid.uuid4().hex[:12]}{ext}"

        try:
            with tempfile.TemporaryDirectory(prefix="kalu_ig_stage_") as tmp:
                tmp_dir = Path(tmp)
                shutil.copy2(self.jpeg_path, tmp_dir / staged_name)
                subprocess.run(["git", "init", "-b", "ig-publish-staging"], cwd=tmp_dir, check=True, capture_output=True)
                subprocess.run(["git", "config", "user.name", "KALU Bot"], cwd=tmp_dir, check=True, capture_output=True)
                subprocess.run(
                    ["git", "config", "user.email", "actions@users.noreply.github.com"],
                    cwd=tmp_dir,
                    check=True,
                    capture_output=True,
                )
                subprocess.run(["git", "add", staged_name], cwd=tmp_dir, check=True, capture_output=True)
                subprocess.run(
                    ["git", "commit", "-m", f"temp: stage {staged_name}"],
                    cwd=tmp_dir,
                    check=True,
                    capture_output=True,
                )
                push_proc = subprocess.run(
                    ["git", "push", "--force", auth_url, "HEAD:refs/heads/ig-publish-staging"],
                    cwd=tmp_dir,
                    capture_output=True,
                    text=True,
                )
                if push_proc.returncode != 0:
                    err_clean = _sanitize_error_text(push_proc.stderr, gh_token)
                    print(f"Aviso staging GitHub branch: {err_clean}")
                    return None
                sha_proc = subprocess.run(
                    ["git", "rev-parse", "HEAD"],
                    cwd=tmp_dir,
                    check=True,
                    capture_output=True,
                    text=True,
                )
                sha = sha_proc.stdout.strip()
        except Exception as exc:
            print(f"Aviso staging GitHub branch: {_sanitize_error_text(str(exc), gh_token)}")
            return None

        self._gh_auth_url = auth_url
        raw_url = f"https://raw.githubusercontent.com/{repo_slug}/{sha}/{staged_name}"
        if self._wait_public_ready(raw_url):
            return raw_url

        # Repo may be private — clean up branch right away and fall back to Drive
        self._cleanup_github_branch()
        return None

    def _cleanup_github_branch(self) -> None:
        if not self._gh_auth_url:
            return
        try:
            subprocess.run(
                ["git", "push", self._gh_auth_url, ":refs/heads/ig-publish-staging"],
                cwd=str(ROOT_DIR),
                capture_output=True,
                timeout=30,
            )
        except Exception:
            pass
        finally:
            self._gh_auth_url = None

    def __enter__(self) -> str:
        url = self._stage_via_github_branch()
        if url:
            self.public_url = url
            return url

        if self.backend is not None and self.fallback_drive_parent_id:
            fid, drive_url = self.backend.create_temp_public_file(self.jpeg_path, self.fallback_drive_parent_id)
            self._drive_temp_file_id = fid
            if self._wait_public_ready(drive_url):
                self.public_url = drive_url
                return drive_url
            raise InstagramPublishError("La imagen temporal en Drive no quedó accesible públicamente para Meta.")

        raise InstagramPublishError("No hay backend público disponible para entregar la imagen JPEG a Meta.")

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self._cleanup_github_branch()
        if self._drive_temp_file_id and self.backend is not None:
            try:
                self.backend.delete_file(self._drive_temp_file_id)
            except Exception:
                pass


def build_post_caption(product: dict[str, Any]) -> str:
    sys.path.insert(0, str(ROOT_DIR / "src"))
    from renderer import load_brand_config
    from vision_extractor import _strip_forbidden
    from weekly_planner import _default_caption

    full = _strip_forbidden(_default_caption(product, load_brand_config()))
    return full[:2200]


def publish_image_to_instagram(
    api_base: str,
    ig_user_id: str,
    token: str,
    image_url: str,
    fmt: str,
    caption: str = "",
) -> dict[str, Any]:
    """Two-step container publish on Meta Graph API with FINISHED polling and duplicate-safe reconciliation."""
    if fmt == "story":
        payload: dict[str, Any] = {
            "media_type": "STORIES",
            "image_url": image_url,
        }
    else:
        payload = {
            "image_url": image_url,
            "caption": caption[:2200],
        }

    created = _meta_post(f"{api_base}/{ig_user_id}/media", token, payload, timeout=60)
    container_id = str(created.get("id", "")).strip()
    if not container_id:
        raise InstagramPublishError(f"Meta /media no devolvió container ID: {created}")

    # Poll until FINISHED (or PUBLISHED)
    for _ in range(15):
        time.sleep(3)
        st = _meta_get(f"{api_base}/{container_id}", token, {"fields": "status_code,status"})
        status_code = str(st.get("status_code", "")).upper()
        if status_code == "FINISHED" or status_code == "":
            break
        if status_code == "PUBLISHED":
            return {"media_id": container_id, "container_id": container_id, "permalink": None}
        if status_code in ("ERROR", "EXPIRED"):
            raise InstagramPublishError(
                f"Contenedor {container_id} terminó en estado {status_code}: {st.get('status', '')}"
            )
    else:
        raise InstagramPublishError(f"Contenedor {container_id} no finalizó a tiempo tras 45s.")

    # Step 2: publish container with reconciliation on transient error/timeout
    pub_resp: dict[str, Any] | None = None
    try:
        pub_resp = _meta_post(
            f"{api_base}/{ig_user_id}/media_publish",
            token,
            {"creation_id": container_id},
            timeout=60,
        )
    except InstagramAuthError:
        raise
    except (requests.RequestException, InstagramPublishError) as first_exc:
        # Reconcile before retrying to avoid duplicate posts on false-failures
        try:
            st = _meta_get(f"{api_base}/{container_id}", token, {"fields": "status_code"})
            if str(st.get("status_code", "")).upper() == "PUBLISHED":
                return {"media_id": container_id, "container_id": container_id, "permalink": None}
        except InstagramAuthError:
            raise
        except Exception:
            pass
        time.sleep(5)
        try:
            pub_resp = _meta_post(
                f"{api_base}/{ig_user_id}/media_publish",
                token,
                {"creation_id": container_id},
                timeout=60,
            )
        except Exception:
            raise first_exc

    media_id = str((pub_resp or {}).get("id", "")).strip() or container_id
    permalink = None
    try:
        info = _meta_get(f"{api_base}/{media_id}", token, {"fields": "permalink"})
        permalink = info.get("permalink")
    except Exception:
        pass

    return {
        "media_id": media_id,
        "container_id": container_id,
        "permalink": permalink,
    }


TempPublicMediaStage = TempPublicImageStage


def publish_reel_to_instagram(
    api_base: str,
    ig_user_id: str,
    token: str,
    video_url: str,
    caption: str = "",
    thumb_offset: int = 2000,
) -> dict[str, Any]:
    """Two-step Meta Graph API container publish for Instagram Reels (MP4 H.264 + AAC)."""
    payload: dict[str, Any] = {
        "media_type": "REELS",
        "video_url": video_url,
        "caption": caption[:2200],
        "share_to_feed": True,
        "thumb_offset": int(thumb_offset),
    }

    created = _meta_post(f"{api_base}/{ig_user_id}/media", token, payload, timeout=60)
    container_id = str(created.get("id", "")).strip()
    if not container_id:
        raise InstagramPublishError(f"Meta /media (REELS) no devolvió container ID: {created}")

    # Video containers take 30s-3m on Meta servers; poll every 10s up to 24 times
    for _ in range(24):
        time.sleep(10)
        st = _meta_get(f"{api_base}/{container_id}", token, {"fields": "status_code,status"})
        status_code = str(st.get("status_code", "")).upper()
        if status_code == "FINISHED" or status_code == "":
            break
        if status_code == "PUBLISHED":
            return {"media_id": container_id, "container_id": container_id, "permalink": None}
        if status_code in ("ERROR", "EXPIRED"):
            raise InstagramPublishError(
                f"Contenedor Reel {container_id} terminó en estado {status_code}: {st.get('status', '')}"
            )
    else:
        raise InstagramPublishError(f"Contenedor Reel {container_id} no finalizó a tiempo tras 4 min.")

    pub_resp: dict[str, Any] | None = None
    try:
        pub_resp = _meta_post(
            f"{api_base}/{ig_user_id}/media_publish",
            token,
            {"creation_id": container_id},
            timeout=60,
        )
    except InstagramAuthError:
        raise
    except (requests.RequestException, InstagramPublishError) as first_exc:
        try:
            st = _meta_get(f"{api_base}/{container_id}", token, {"fields": "status_code"})
            if str(st.get("status_code", "")).upper() == "PUBLISHED":
                return {"media_id": container_id, "container_id": container_id, "permalink": None}
        except InstagramAuthError:
            raise
        except Exception:
            pass
        time.sleep(5)
        try:
            pub_resp = _meta_post(
                f"{api_base}/{ig_user_id}/media_publish",
                token,
                {"creation_id": container_id},
                timeout=60,
            )
        except Exception:
            raise first_exc

    media_id = str((pub_resp or {}).get("id", "")).strip() or container_id
    permalink = None
    try:
        info = _meta_get(f"{api_base}/{media_id}", token, {"fields": "permalink"})
        permalink = info.get("permalink")
    except Exception:
        pass

    return {
        "media_id": media_id,
        "container_id": container_id,
        "permalink": permalink,
    }


def _notify_discord(embed: dict[str, Any], channel_id: str | None = None) -> None:
    sys.path.insert(0, str(ROOT_DIR / "src"))
    from notifier import post_discord_bot_message

    cid = channel_id or os.environ.get("DISCORD_CHANNEL_ID", "").strip() or None
    try:
        post_discord_bot_message(cid, embed)
    except Exception as exc:
        print(f"Aviso: no se pudo enviar notificación a Discord: {exc}")


def _archive_published_in_drive(
    backend: Any,
    week_folder: str,
    day_folder: str,
    drive_file_id: str | None,
) -> None:
    if not backend or not drive_file_id:
        return
    sys.path.insert(0, str(ROOT_DIR / "src"))
    from drive_sync import load_drive_folders

    folders_cfg = load_drive_folders()
    pub_root_id = folders_cfg["folders"]["03_Hechos_y_Publicados"]["id"]
    pub_week_id = backend.ensure_subfolder(pub_root_id, week_folder)
    pub_day_id = backend.ensure_subfolder(pub_week_id, day_folder)
    backend.move_file(drive_file_id, pub_day_id)


def _ensure_local_png(backend: Any, week_folder: str, day_folder: str, item: dict[str, Any]) -> Path:
    filename = str(item["filename"])
    for base_name in ("out_weekly", "out_dry_run"):
        candidate = ROOT_DIR / base_name / week_folder / day_folder / filename
        if candidate.exists():
            return candidate

    dest = ROOT_DIR / "out_weekly" / week_folder / day_folder / filename
    drive_fid = item.get("drive_file_id")
    if backend is not None and drive_fid:
        backend.download_file(str(drive_fid), dest)
        return dest

    # Last resort: re-render locally from catalog cutout if available
    prod = item.get("product", {})
    cutout_rel = prod.get("cutout_path")
    if cutout_rel and (ROOT_DIR / cutout_rel).exists():
        sys.path.insert(0, str(ROOT_DIR / "src"))
        from renderer import render_batch

        render_batch(
            [
                {
                    "product": prod,
                    "variant": item.get("variant", "C"),
                    "format": item.get("format", "post"),
                    "cutout_path": ROOT_DIR / cutout_rel,
                    "output_path": dest,
                }
            ]
        )
        return dest

    raise InstagramPublishError(f"No se encontró la imagen aprobada {filename} ni en Drive ni en disco.")


def _count_progress(review: dict[str, Any]) -> tuple[int, int]:
    total = 0
    done = 0
    for d in review.get("plan", {}).get("days", []):
        for it in d.get("items", []):
            if it.get("deferred_to_next_week"):
                continue
            total += 1
            if it.get("published_at"):
                done += 1
    return done, total


def _all_items_settled(review: dict[str, Any]) -> bool:
    for d in review.get("plan", {}).get("days", []):
        for it in d.get("items", []):
            if it.get("deferred_to_next_week"):
                continue
            if not it.get("published_at") and not it.get("publish_failed"):
                return False
    return True


def find_due_reels(
    reels_rev: dict[str, Any],
    now: dt.datetime | None = None,
) -> list[tuple[dict[str, Any], dt.datetime]]:
    if reels_rev.get("status") != "CONFIRMED":
        return []
    now_arg = (now or dt.datetime.now(ARG_TZ)).astimezone(ARG_TZ)
    not_before_raw = reels_rev.get("publish_not_before")
    if not_before_raw:
        try:
            not_before_dt = dt.datetime.fromisoformat(str(not_before_raw)).astimezone(ARG_TZ)
            if now_arg < not_before_dt:
                return []
        except ValueError:
            pass
    cutoff = now_arg - dt.timedelta(days=7)
    due: list[tuple[dict[str, Any], dt.datetime]] = []
    for reel in reels_rev.get("plan", {}).get("reels", []):
        if reel.get("published_at") or reel.get("publish_failed") or reel.get("deferred_to_next_week"):
            continue
        eff_date = str(reel.get("scheduled_date") or reel.get("date", ""))
        if not eff_date:
            continue
        eff_hour = str(reel.get("scheduled_hour") or reel.get("suggested_hour", "18:30 hs"))
        sched = parse_scheduled_datetime(eff_date, eff_hour)
        if cutoff <= sched <= now_arg:
            due.append((reel, sched))
    due.sort(key=lambda t: (t[1], int(t[0].get("piece_number", 0))))
    return due


def run_check_only() -> str:
    token = os.environ.get("IG_ACCESS_TOKEN", "").strip()
    if not token:
        print("ACTION=NOT_CONFIGURED")
        return "NOT_CONFIGURED"

    posts_due = False
    if PENDING_REVIEW_PATH.exists():
        review = _load_json(PENDING_REVIEW_PATH)
        if _has_any_approval(review) and find_due_items(review):
            posts_due = True

    reels_due = False
    if PENDING_REELS_PATH.exists():
        reels_rev = _load_json(PENDING_REELS_PATH)
        if reels_rev.get("status") == "CONFIRMED" and find_due_reels(reels_rev):
            reels_due = True

    action = "DUE" if (posts_due or reels_due) else "NONE"
    print(f"ACTION={action}")
    return action


def run_test_connection() -> None:
    token = os.environ.get("IG_ACCESS_TOKEN", "").strip()
    if not token:
        raise SystemExit(
            "Falta el Secret IG_ACCESS_TOKEN en GitHub Settings → Secrets and variables → Actions. "
            "Seguí docs/CONECTAR_INSTAGRAM.md para generarlo."
        )
    acct = resolve_instagram_account(token)
    limit = get_publishing_limit(acct["api_base"], token, acct["ig_user_id"])
    quota_used = limit.get("quota_usage", "?")
    quota_total = (limit.get("config") or {}).get("quota_total", "50/100")

    username = acct.get("username") or acct["ig_user_id"]
    print(
        f"Instagram conectado OK: @{username} | ID={acct['ig_user_id']} | "
        f"Tipo={acct.get('account_type') or 'BUSINESS'} | Modo={acct['flavor']} | "
        f"Cuota 24h: {quota_used}/{quota_total}"
    )

    _notify_discord(
        {
            "title": f"✅ Instagram conectado correctamente — @{username}",
            "color": 0x22C55E,
            "description": (
                f"La conexión oficial con Meta funcionó sin errores (no se publicó ninguna imagen de prueba).\n\n"
                f"• **Cuenta:** @{username} (`{acct['ig_user_id']}`)\n"
                f"• **Modo API:** `{acct['flavor']}`\n"
                f"• **Uso últimos 24h:** `{quota_used}` / `{quota_total}`\n\n"
                "Todo lo que apruebes acá con `APROBAR` o ✅ se publicará automáticamente en sus días y horarios."
            ),
            "footer": {"text": "Ferretería KALU · Test de conexión Instagram"},
        }
    )


def publish_items(
    drive_mode: str = "api",
    piece_number: int | None = None,
    force_unapproved: bool = False,
) -> int:
    token = os.environ.get("IG_ACCESS_TOKEN", "").strip()
    if not token:
        print("ACTION=NOT_CONFIGURED (falta IG_ACCESS_TOKEN)")
        return 0

    if not PENDING_REVIEW_PATH.exists():
        print("No hay semana activa en state/pending_review.json.")
        return 0

    review = _load_json(PENDING_REVIEW_PATH)
    status = review.get("status")
    channel_id = review.get("discord_channel_id")

    if piece_number is not None:
        if status != "CONFIRMED" and not force_unapproved:
            raise SystemExit(
                f"La semana está en estado '{status}'. Por seguridad no se publica en Instagram sin APROBAR en Discord."
            )
        targets: list[tuple[dict[str, Any], dict[str, Any], dt.datetime]] = []
        for day in review.get("plan", {}).get("days", []):
            for it in day.get("items", []):
                if int(it.get("piece_number", 0)) == int(piece_number):
                    sched = parse_scheduled_datetime(day["date"], str(it.get("suggested_hour", "10:30 hs")))
                    targets.append((day, it, sched))
        if not targets:
            raise SystemExit(f"No se encontró la pieza #{piece_number} en la semana actual.")
        if targets[0][1].get("published_at"):
            print(f"La pieza #{piece_number} ya fue publicada el {targets[0][1]['published_at']}.")
            return 0
    else:
        if not _has_any_approval(review):
            print(f"Semana en estado '{status}' (requiere CONFIRMED). Sin publicaciones.")
            return 0
        targets = find_due_items(review)[:MAX_ITEMS_PER_RUN]
        if not targets:
            print("No hay piezas vencidas para publicar en este horario.")
            return 0

    sys.path.insert(0, str(ROOT_DIR / "src"))
    from drive_sync import get_backend

    backend = get_backend(drive_mode)
    try:
        acct = resolve_instagram_account(token)
    except InstagramAuthError as auth_exc:
        _notify_discord(
            {
                "title": "🔑 Token de Instagram vencido o inválido",
                "color": 0xEF4444,
                "description": (
                    "Instagram rechazó la credencial (`code=190` / `401`). Ninguna pieza perdió su turno.\n\n"
                    "**Cómo renovarlo:** entrá a Meta for Developers → *Generate token* (ver `docs/CONECTAR_INSTAGRAM.md`) "
                    "y actualizá el Secret **`IG_ACCESS_TOKEN`** en GitHub.\n\n"
                    f"Detalle: `{str(auth_exc)[:240]}`"
                ),
                "footer": {"text": "Ferretería KALU · Alerta de token Instagram"},
            },
            channel_id=channel_id,
        )
        raise

    week_folder = str(review["week_folder"])
    published_count = 0

    for day, item, _ in targets:
        num = int(item.get("piece_number", item.get("slot", 0)))
        fmt = str(item.get("format", "post"))
        prod = item.get("product", {})
        fmt_label = "Historia 9:16" if fmt == "story" else "Post 4:5"

        try:
            png_path = _ensure_local_png(backend, week_folder, str(day["day_folder"]), item)
            tmp_jpeg = ROOT_DIR / ".tmp_ig_upload" / f"{Path(item['filename']).stem}.jpg"
            convert_png_to_jpeg(png_path, tmp_jpeg)
            caption = build_post_caption(prod) if fmt == "post" else ""

            with TempPublicImageStage(
                tmp_jpeg,
                backend=backend,
                fallback_drive_parent_id=str(review.get("week_folder_id", "")),
            ) as public_url:
                res = publish_image_to_instagram(
                    acct["api_base"],
                    acct["ig_user_id"],
                    token,
                    public_url,
                    fmt=fmt,
                    caption=caption,
                )

            now_iso = dt.datetime.now(ARG_TZ).isoformat()
            item["published_at"] = now_iso
            item["ig_media_id"] = res["media_id"]
            if res.get("permalink"):
                item["ig_permalink"] = res["permalink"]
            item.pop("last_publish_error", None)

            # Move approved image in Drive from 02_Pendientes -> 03_Hechos_y_Publicados
            try:
                _archive_published_in_drive(
                    backend,
                    week_folder,
                    str(day["day_folder"]),
                    item.get("drive_file_id"),
                )
            except Exception as mv_exc:
                print(f"Aviso al mover #{num} a 03_Hechos_y_Publicados: {mv_exc}")

            # Save immediately after each piece so partial success is never lost
            _save_json(PENDING_REVIEW_PATH, review)
            published_count += 1

            done, total = _count_progress(review)
            eff_date = str(item.get("scheduled_date") or day["date"])
            eff_hour = str(item.get("scheduled_hour") or item.get("suggested_hour", ""))
            link_line = f"\n[🔗 Ver publicación en Instagram]({res['permalink']})" if res.get("permalink") else ""
            _notify_discord(
                {
                    "title": f"📸 Publicado en Instagram — #{num} ({fmt_label})",
                    "color": 0x22C55E,
                    "url": res.get("permalink") or review.get("pending_url"),
                    "description": (
                        f"**{prod.get('brand', '')} — {prod.get('title', '')}**\n"
                        f"📅 {eff_date} · ⏰ {eff_hour}\n"
                        f"📁 Archivo movido en Drive a `03_Hechos_y_Publicados`.\n"
                        f"📊 Progreso semanal: **{done}/{total}** piezas.{link_line}"
                    ),
                    "footer": {"text": "Ferretería KALU · Publicación automática Instagram"},
                },
                channel_id=channel_id,
            )

        except InstagramAuthError as auth_exc:
            _notify_discord(
                {
                    "title": "🔑 Token de Instagram vencido o sin permisos",
                    "color": 0xEF4444,
                    "description": (
                        "Instagram rechazó la sesión mientras publicaba. Regenerá **`IG_ACCESS_TOKEN`** en Meta for Developers "
                        "y actualizalo en GitHub Secrets.\n\n"
                        f"Detalle: `{str(auth_exc)[:240]}`"
                    ),
                    "footer": {"text": "Ferretería KALU · Alerta de token Instagram"},
                },
                channel_id=channel_id,
            )
            raise

        except Exception as item_exc:
            attempts = int(item.get("publish_attempts", 0)) + 1
            item["publish_attempts"] = attempts
            item["last_publish_error"] = _sanitize_error_text(str(item_exc), token)[:400]
            if attempts >= MAX_PUBLISH_ATTEMPTS:
                item["publish_failed"] = True
                _notify_discord(
                    {
                        "title": f"⚠️ Error al publicar #{num} ({fmt_label}) tras {attempts} intentos",
                        "color": 0xF59E0B,
                        "url": review.get("pending_url"),
                        "description": (
                            f"**{prod.get('brand', '')} — {prod.get('title', '')}**\n"
                            "La salté para no trabar el resto de la semana. Podés subirla manual desde Drive o reintentar.\n\n"
                            f"Detalle: `{item['last_publish_error'][:250]}`"
                        ),
                        "footer": {"text": "Ferretería KALU · Aviso de publicación"},
                    },
                    channel_id=channel_id,
                )
            _save_json(PENDING_REVIEW_PATH, review)
            print(f"Error publicando pieza #{num} (intento {attempts}/{MAX_PUBLISH_ATTEMPTS}): {item['last_publish_error']}")

    if published_count > 0 and _all_items_settled(review):
        review["status"] = "PUBLISHED"
        review["published_completed_at"] = dt.datetime.now(ARG_TZ).isoformat()
        _save_json(PENDING_REVIEW_PATH, review)
        done, total = _count_progress(review)
        _notify_discord(
            {
                "title": f"🎉 Semana completa publicada en Instagram ({done}/{total})",
                "color": 0xFF6100,
                "url": review.get("pending_url"),
                "description": (
                    f"Finalizaron todas las publicaciones de **{week_folder}**.\n"
                    "El próximo **domingo a las 12:00 hs** se genera automáticamente la nueva semana."
                ),
                "footer": {"text": "Ferretería KALU · Semana completada"},
            },
            channel_id=channel_id,
        )

    return published_count


def publish_reels(
    drive_mode: str = "api",
    reel_number: int | None = None,
    force_unapproved: bool = False,
) -> int:
    token = os.environ.get("IG_ACCESS_TOKEN", "").strip()
    if not token:
        print("ACTION=NOT_CONFIGURED (falta IG_ACCESS_TOKEN)")
        return 0
    if not PENDING_REELS_PATH.exists():
        print("No hay Reels activos en state/pending_reels.json.")
        return 0

    reels_rev = _load_json(PENDING_REELS_PATH)
    status = reels_rev.get("status")
    channel_id = reels_rev.get("discord_channel_id")

    if reel_number is not None:
        if status != "CONFIRMED" and not force_unapproved:
            raise SystemExit(
                f"Los Reels están en estado '{status}'. Por seguridad no se publican sin APROBAR REELS en Discord."
            )
        targets = [
            (r, parse_scheduled_datetime(r.get("scheduled_date") or r["date"], r.get("scheduled_hour") or r["suggested_hour"]))
            for r in reels_rev.get("plan", {}).get("reels", [])
            if int(r.get("piece_number", 0)) == int(reel_number)
        ]
        if not targets:
            raise SystemExit(f"No se encontró el Reel #{reel_number} en state/pending_reels.json.")
        if targets[0][0].get("published_at"):
            print(f"El Reel #{reel_number} ya fue publicado.")
            return 0
    else:
        if status != "CONFIRMED":
            print(f"Reels en estado '{status}' (requiere CONFIRMED). Sin publicaciones.")
            return 0
        targets = find_due_reels(reels_rev)[:1]
        if not targets:
            print("No hay Reels vencidos para publicar en este horario.")
            return 0

    sys.path.insert(0, str(ROOT_DIR / "src"))
    from drive_sync import get_backend
    from vision_extractor import _strip_forbidden

    backend = get_backend(drive_mode)
    acct = resolve_instagram_account(token)
    week_folder = str(reels_rev["week_folder"])
    published = 0

    for reel, _ in targets:
        num = int(reel["piece_number"])
        script = reel.get("script", {})
        try:
            local_mp4 = ROOT_DIR / "out_reels" / week_folder / reel["filename"]
            if not local_mp4.exists():
                fid = reel.get("drive_file_id")
                if not fid:
                    raise InstagramPublishError(f"Falta drive_file_id para el Reel #{num}.")
                backend.download_file(str(fid), local_mp4)

            caption = _strip_forbidden(
                f"{script.get('caption_ig', '')}\n\n{' '.join(script.get('hashtags', []))}".strip()
            )[:2200]

            with TempPublicMediaStage(
                local_mp4,
                backend=backend,
                fallback_drive_parent_id=str(reels_rev.get("reels_folder_id") or reels_rev.get("week_folder_id") or ""),
            ) as video_url:
                res = publish_reel_to_instagram(
                    acct["api_base"],
                    acct["ig_user_id"],
                    token,
                    video_url,
                    caption=caption,
                )

            now_iso = dt.datetime.now(ARG_TZ).isoformat()
            reel["published_at"] = now_iso
            reel["ig_media_id"] = res["media_id"]
            if res.get("permalink"):
                reel["ig_permalink"] = res["permalink"]
            reel.pop("last_publish_error", None)

            try:
                _archive_published_in_drive(
                    backend,
                    week_folder,
                    "Reels_Animados",
                    reel.get("drive_file_id"),
                )
            except Exception as mv_exc:
                print(f"Aviso al mover Reel #{num} a 03_Hechos_y_Publicados: {mv_exc}")

            _save_json(PENDING_REELS_PATH, reels_rev)
            published += 1

            link_line = f"\n[🔗 Ver Reel en Instagram]({res['permalink']})" if res.get("permalink") else ""
            _notify_discord(
                {
                    "title": f"🎬 Reel publicado en Instagram — #{num}",
                    "color": 0x22C55E,
                    "url": res.get("permalink") or reels_rev.get("pending_url"),
                    "description": (
                        f"**{reel['theme_label']}** · {reel['product'].get('brand', '')} — {reel['product'].get('title', '')}\n"
                        f"📅 {reel.get('scheduled_date') or reel['date']} · ⏰ {reel.get('scheduled_hour') or reel['suggested_hour']}\n"
                        f"📁 Archivo movido en Drive a `03_Hechos_y_Publicados`.{link_line}"
                    ),
                    "footer": {"text": "Ferretería KALU · Publicación automática Reels"},
                },
                channel_id=channel_id,
            )
        except InstagramAuthError:
            raise
        except Exception as exc:
            attempts = int(reel.get("publish_attempts", 0)) + 1
            reel["publish_attempts"] = attempts
            reel["last_publish_error"] = _sanitize_error_text(str(exc), token)[:400]
            if attempts >= MAX_PUBLISH_ATTEMPTS:
                reel["publish_failed"] = True
            _save_json(PENDING_REELS_PATH, reels_rev)
            print(f"Error publicando Reel #{num}: {reel['last_publish_error']}")

    all_reels = [r for r in reels_rev.get("plan", {}).get("reels", []) if not r.get("deferred_to_next_week")]
    if published > 0 and all(r.get("published_at") or r.get("publish_failed") for r in all_reels):
        reels_rev["status"] = "PUBLISHED"
        reels_rev["published_completed_at"] = dt.datetime.now(ARG_TZ).isoformat()
        _save_json(PENDING_REELS_PATH, reels_rev)

    return published


def main() -> None:
    parser = argparse.ArgumentParser(description="Ferretería KALU Instagram Auto-Publisher")
    parser.add_argument("--check-only", action="store_true", help="Fast gate outputting ACTION=...")
    parser.add_argument("--test-connection", action="store_true", help="Validate IG token without posting")
    parser.add_argument("--publish-due", action="store_true", help="Publish up to 2 due approved items & due Reels")
    parser.add_argument("--publish-piece", type=int, default=None, help="Publish one specific Post/Story piece #N")
    parser.add_argument("--publish-reel", type=int, default=None, help="Publish one specific Reel #N")
    parser.add_argument("--force-unapproved", action="store_true", help="Allow manual publish even if not CONFIRMED")
    parser.add_argument("--drive-mode", choices=["api", "cli"], default="api")
    args = parser.parse_args()

    if args.check_only:
        run_check_only()
    elif args.test_connection:
        run_test_connection()
    elif args.publish_piece is not None:
        publish_items(
            drive_mode=args.drive_mode,
            piece_number=args.publish_piece,
            force_unapproved=args.force_unapproved,
        )
    elif args.publish_reel is not None:
        publish_reels(
            drive_mode=args.drive_mode,
            reel_number=args.publish_reel,
            force_unapproved=args.force_unapproved,
        )
    elif args.publish_due:
        publish_items(drive_mode=args.drive_mode)
        publish_reels(drive_mode=args.drive_mode)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
