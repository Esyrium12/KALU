"""Google Drive synchronization for Ferretería KALU (supports both Drive API v3 and Antigravity gdrive CLI)."""
from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
DRIVE_CFG_PATH = ROOT_DIR / "brand" / "drive_folders.json"

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp"}


def load_drive_folders() -> dict[str, Any]:
    with open(DRIVE_CFG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def _extract_id(output: str) -> str:
    txt = output.strip()
    if txt.startswith("{"):
        try:
            data = json.loads(txt)
            if isinstance(data, dict) and data.get("id"):
                return str(data["id"])
        except json.JSONDecodeError:
            pass
    m = re.search(r"\(ID:\s*([A-Za-z0-9_-]+)\)", txt)
    if m:
        return m.group(1)
    m = re.search(r"([A-Za-z0-9_-]{15,})", txt)
    return m.group(1) if m else ""


class DriveCliBackend:
    """Uses the Antigravity pre-authenticated `gdrive` CLI."""

    def _run(self, args: list[str]) -> str:
        proc = subprocess.run(
            ["gdrive", *args],
            capture_output=True,
            text=True,
            check=True,
        )
        return proc.stdout

    def list_files(self, folder_id: str) -> list[dict[str, Any]]:
        raw = self._run(["readonly", "ls", folder_id, "--max", "200", "--json"])
        items = json.loads(raw) if raw.strip() else []
        return [
            {
                "id": it.get("id"),
                "name": it.get("name"),
                "mimeType": it.get("mimeType", ""),
            }
            for it in items
            if it.get("id")
        ]

    def download_file(self, file_id: str, dest: Path) -> Path:
        dest.parent.mkdir(parents=True, exist_ok=True)
        self._run(["readonly", "download", file_id, "--out", str(dest)])
        return dest

    def ensure_subfolder(self, parent_id: str, name: str) -> str:
        existing = self.list_files(parent_id)
        for it in existing:
            if it["name"] == name and it["mimeType"] == "application/vnd.google-apps.folder":
                return it["id"]
        out = self._run(["mutate", "mkdir", name, "--parent", parent_id])
        return _extract_id(out)

    def upload_file(self, local_path: Path, parent_id: str) -> str:
        out = self._run(["mutate", "upload", str(local_path), "--parent", parent_id])
        return _extract_id(out)

    def move_file(self, file_id: str, new_parent_id: str) -> None:
        self._run(["mutate", "mv", file_id, new_parent_id])

    def get_web_url(self, item_id: str) -> str:
        return self._run(["readonly", "url", item_id]).strip()

    def create_temp_public_file(self, local_path: Path, parent_id: str) -> tuple[str, str]:
        raise NotImplementedError("La publicación temporal por URL pública requiere --drive-mode api.")

    def delete_file(self, file_id: str) -> None:
        return None


class DriveApiBackend:
    """Uses official Google Drive API v3 with OAuth token JSON or Service Account JSON (ideal for GitHub Actions)."""

    def __init__(self) -> None:
        from google.auth.transport.requests import Request
        from google.oauth2 import service_account
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build

        scopes = ["https://www.googleapis.com/auth/drive"]
        oauth_json = os.environ.get("GDRIVE_OAUTH_JSON", "").strip()
        sa_json = os.environ.get("GDRIVE_SERVICE_ACCOUNT_JSON", "").strip()

        if oauth_json:
            info = json.loads(oauth_json)
            creds = Credentials.from_authorized_user_info(info, scopes=scopes)
            if not creds.valid and creds.refresh_token:
                creds.refresh(Request())
        elif sa_json:
            info = json.loads(sa_json)
            creds = service_account.Credentials.from_service_account_info(info, scopes=scopes)
        else:
            raise RuntimeError(
                "Falta GDRIVE_OAUTH_JSON o GDRIVE_SERVICE_ACCOUNT_JSON en las variables/Secrets."
            )

        self.service = build("drive", "v3", credentials=creds, cache_discovery=False)

    def list_files(self, folder_id: str) -> list[dict[str, Any]]:
        results = []
        page_token = None
        query = f"'{folder_id}' in parents and trashed = false"
        while True:
            resp = (
                self.service.files()
                .list(
                    q=query,
                    fields="nextPageToken, files(id, name, mimeType, md5Checksum)",
                    pageSize=100,
                    pageToken=page_token,
                )
                .execute()
            )
            results.extend(resp.get("files", []))
            page_token = resp.get("nextPageToken")
            if not page_token:
                break
        return results

    def download_file(self, file_id: str, dest: Path) -> Path:
        from googleapiclient.http import MediaIoBaseDownload

        dest.parent.mkdir(parents=True, exist_ok=True)
        request = self.service.files().get_media(fileId=file_id)
        with open(dest, "wb") as fh:
            downloader = MediaIoBaseDownload(fh, request)
            done = False
            while not done:
                _, done = downloader.next_chunk()
        return dest

    def ensure_subfolder(self, parent_id: str, name: str) -> str:
        safe_name = name.replace("'", "\\'")
        query = (
            f"'{parent_id}' in parents and trashed = false "
            f"and mimeType = 'application/vnd.google-apps.folder' "
            f"and name = '{safe_name}'"
        )
        resp = self.service.files().list(q=query, fields="files(id, name)").execute()
        files = resp.get("files", [])
        if files:
            return files[0]["id"]
        meta = {
            "name": name,
            "mimeType": "application/vnd.google-apps.folder",
            "parents": [parent_id],
        }
        created = self.service.files().create(body=meta, fields="id").execute()
        return created["id"]

    def upload_file(self, local_path: Path, parent_id: str) -> str:
        from googleapiclient.http import MediaFileUpload

        ext = local_path.suffix.lower()
        mime = (
            "image/png"
            if ext == ".png"
            else (
                "image/jpeg"
                if ext in (".jpg", ".jpeg")
                else (
                    "video/mp4"
                    if ext == ".mp4"
                    else ("text/markdown" if ext == ".md" else "text/plain")
                )
            )
        )
        safe_name = local_path.name.replace("'", "\\'")
        query = (
            f"'{parent_id}' in parents and trashed = false "
            f"and name = '{safe_name}'"
        )
        existing = self.service.files().list(q=query, fields="files(id)").execute().get("files", [])
        media = MediaFileUpload(str(local_path), mimetype=mime, resumable=True)
        if existing:
            file_id = existing[0]["id"]
            updated = self.service.files().update(fileId=file_id, media_body=media, fields="id").execute()
            return updated["id"]
        meta = {"name": local_path.name, "parents": [parent_id]}
        created = self.service.files().create(body=meta, media_body=media, fields="id").execute()
        return created["id"]

    def move_file(self, file_id: str, new_parent_id: str) -> None:
        meta = self.service.files().get(fileId=file_id, fields="parents").execute()
        prev_parents = ",".join(meta.get("parents", []))
        self.service.files().update(
            fileId=file_id,
            addParents=new_parent_id,
            removeParents=prev_parents,
            fields="id, parents",
        ).execute()

    def get_web_url(self, item_id: str) -> str:
        return f"https://drive.google.com/drive/folders/{item_id}"

    def create_temp_public_file(self, local_path: Path, parent_id: str) -> tuple[str, str]:
        from googleapiclient.http import MediaFileUpload

        ext = local_path.suffix.lower()
        mime = "video/mp4" if ext == ".mp4" else ("image/jpeg" if ext in (".jpg", ".jpeg") else "image/png")
        media = MediaFileUpload(str(local_path), mimetype=mime, resumable=True)
        meta = {"name": local_path.name, "parents": [parent_id]}
        created = self.service.files().create(body=meta, media_body=media, fields="id").execute()
        file_id = created["id"]
        self.service.permissions().create(
            fileId=file_id,
            body={"type": "anyone", "role": "reader"},
            fields="id",
        ).execute()
        if ext == ".mp4":
            return file_id, f"https://drive.usercontent.google.com/download?id={file_id}&export=download&confirm=t"
        return file_id, f"https://lh3.googleusercontent.com/d/{file_id}=s2048"

    def delete_file(self, file_id: str) -> None:
        if file_id:
            self.service.files().delete(fileId=file_id).execute()


def get_backend(mode: str = "api") -> DriveCliBackend | DriveApiBackend:
    if mode == "cli":
        return DriveCliBackend()
    if mode == "api":
        return DriveApiBackend()
    raise ValueError(f"Unsupported drive mode: {mode}")


def is_image_item(item: dict[str, Any]) -> bool:
    name = str(item.get("name", "")).lower()
    mime = str(item.get("mimeType", "")).lower()
    if mime == "application/vnd.google-apps.folder":
        return False
    return mime.startswith("image/") or Path(name).suffix in IMAGE_EXTS
