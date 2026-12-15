"""Main entrypoint for Ferretería KALU automated weekly Instagram content generator."""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "src"))

from bg_remover import CutoutQualityError, remove_background_from_file
from drive_sync import get_backend, is_image_item, load_drive_folders
from notifier import build_preview_collage, post_discord_bot_message, send_notifications
from renderer import load_brand_config, render_batch
from vision_extractor import extract_products_from_image
from weekly_planner import ARG_TZ, build_weekly_plan, format_plan_documents, next_monday_arg

STATE_PATH = ROOT_DIR / "state" / "catalog.json"
PENDING_REVIEW_PATH = ROOT_DIR / "state" / "pending_review.json"
CUTOUTS_DIR = ROOT_DIR / "assets" / "cutouts"
ORIGINALS_TMP_DIR = ROOT_DIR / ".tmp_originals"


def load_state() -> dict[str, Any]:
    if not STATE_PATH.exists():
        return {"processed_drive_files": [], "processed_sha256": [], "products": []}
    with open(STATE_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def save_state(state: dict[str, Any]) -> None:
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(STATE_PATH, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2, ensure_ascii=False)


def save_pending_review(review_data: dict[str, Any]) -> None:
    PENDING_REVIEW_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(PENDING_REVIEW_PATH, "w", encoding="utf-8") as f:
        json.dump(review_data, f, indent=2, ensure_ascii=False)


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def unique_product_id(base_id: str, existing_ids: set[str]) -> str:
    candidate = base_id
    idx = 2
    while candidate in existing_ids:
        candidate = f"{base_id}_{idx}"
        idx += 1
    existing_ids.add(candidate)
    return candidate


def ingest_new_drive_photos(
    backend: Any,
    folders_cfg: dict[str, Any],
    state: dict[str, Any],
) -> tuple[set[str], list[tuple[str, str]]]:
    new_folder_id = folders_cfg["folders"]["01_Nuevos_Productos"]["id"]

    seen_ids = set(state.get("processed_drive_files", []))
    seen_hashes = set(state.get("processed_sha256", []))
    existing_prod_ids = {p["id"] for p in state.get("products", [])}
    newly_added_prod_ids: set[str] = set()
    files_to_archive: list[tuple[str, str]] = []

    items = backend.list_files(new_folder_id)
    for item in items:
        if not is_image_item(item):
            continue
        fid = item["id"]
        fname = item["name"]

        if fid in seen_ids:
            files_to_archive.append((fid, fname))
            continue

        local_orig = ORIGINALS_TMP_DIR / f"{fid}_{fname}"
        backend.download_file(fid, local_orig)
        digest = file_sha256(local_orig)

        if digest in seen_hashes:
            seen_ids.add(fid)
            files_to_archive.append((fid, fname))
            continue

        extracted = extract_products_from_image(local_orig)
        now_iso = dt.datetime.now(ARG_TZ).isoformat()
        for prod in extracted:
            pid = unique_product_id(prod["id"], existing_prod_ids)
            cutout_rel = Path("assets/cutouts") / f"{pid}.png"
            cutout_abs = ROOT_DIR / cutout_rel
            try:
                remove_background_from_file(
                    local_orig,
                    cutout_abs,
                    bbox=prod.get("bbox"),
                    studio_recreate=False,
                    product_hint=f"{prod.get('brand', '')} {prod.get('title', '')}".strip(),
                )
            except CutoutQualityError as q_exc:
                state.setdefault("needs_better_photo", []).append(
                    {
                        "id": pid,
                        "brand": prod.get("brand", ""),
                        "title": prod.get("title", ""),
                        "source_filename": fname,
                        "reason": str(q_exc),
                        "flagged_at": now_iso,
                    }
                )
                continue

            state["products"].append(
                {
                    "id": pid,
                    "brand": prod["brand"],
                    "title": prod["title"],
                    "subtitle": prod["subtitle"],
                    "bullets": prod["bullets"],
                    "caption_ig": prod.get("caption_ig", ""),
                    "hashtags": prod.get("hashtags", []),
                    "cutout_path": str(cutout_rel),
                    "source_drive_file_id": fid,
                    "source_filename": fname,
                    "added_at": now_iso,
                    "times_used": 0,
                    "last_used_at": None,
                    "last_variant": None,
                }
            )
            newly_added_prod_ids.add(pid)

        seen_ids.add(fid)
        seen_hashes.add(digest)
        files_to_archive.append((fid, fname))

    state["processed_drive_files"] = sorted(seen_ids)
    state["processed_sha256"] = sorted(seen_hashes)
    return newly_added_prod_ids, files_to_archive


def run_pipeline(drive_mode: str, dry_run: bool, skip_notify: bool, force: bool = False) -> dict[str, Any]:
    if not dry_run and not force and PENDING_REVIEW_PATH.exists():
        target_monday = next_monday_arg()
        target_week = f"Semana_{target_monday.isoformat()}_al_{(target_monday + dt.timedelta(days=4)).isoformat()}"
        with open(PENDING_REVIEW_PATH, "r", encoding="utf-8") as f:
            existing = json.load(f)
        if existing.get("week_folder") == target_week and existing.get("status") in (
            "PENDING_REVIEW",
            "CONFIRMED",
            "PUBLISHED",
        ):
            return {
                "skipped": True,
                "week_folder": target_week,
                "existing_status": existing.get("status"),
                "reason": (
                    f"La semana {target_week} ya existe en estado {existing.get('status')}. "
                    "Usá --force para regenerarla."
                ),
            }

    brand_cfg = load_brand_config()
    folders_cfg = load_drive_folders()
    state = load_state()

    newly_added: set[str] = set()
    files_to_archive: list[tuple[str, str]] = []
    moved_files: list[str] = []
    backend = None

    if not dry_run:
        backend = get_backend(drive_mode)
        prev_bad_count = len(state.get("needs_better_photo", []))
        newly_added, files_to_archive = ingest_new_drive_photos(backend, folders_cfg, state)
        new_bad = state.get("needs_better_photo", [])[prev_bad_count:]
        if new_bad and not skip_notify:
            import os
            tok = os.environ.get("DISCORD_BOT_TOKEN", "").strip()
            ch = os.environ.get("DISCORD_CHANNEL_ID", "").strip()
            if tok and ch:
                lines = [
                    f"• **{b.get('brand', '')} — {b.get('title', '')}** (`{b.get('source_filename', '')}`): {b.get('reason', 'recorte imperfecto')}"
                    for b in new_bad
                ]
                post_discord_bot_message(
                    ch,
                    {
                        "title": "📸 Productos saltados — Necesitan una foto mejor",
                        "color": 0xF5C518,
                        "description": (
                            "Estos productos quedaron con desperfectos al quitar el fondo, así que los salté "
                            "para no inventar otro producto ni arruinar la imagen. Sacales una foto más limpia "
                            "(sin ganchos, precintos ni objetos detrás) y subilas a `01_Nuevos_Productos`:\n\n"
                            + "\n".join(lines)
                        )[:4000],
                    },
                    bot_token=tok,
                )

    plan = build_weekly_plan(state["products"], new_product_ids=newly_added)
    md_doc, txt_doc = format_plan_documents(plan, brand_cfg)

    output_root = ROOT_DIR / ("out_dry_run" if dry_run else "out_weekly") / plan["week_folder"]
    output_root.mkdir(parents=True, exist_ok=True)
    (output_root / "copys_y_plan_semanal.md").write_text(md_doc, encoding="utf-8")
    (output_root / "copys_y_plan_semanal.txt").write_text(txt_doc, encoding="utf-8")

    render_jobs: list[dict[str, Any]] = []
    collage_items: list[dict[str, Any]] = []
    for day in plan["days"]:
        for item in day["items"]:
            prod = item["product"]
            out_png = output_root / day["day_folder"] / item["filename"]
            render_jobs.append(
                {
                    "product": prod,
                    "variant": item["variant"],
                    "format": item["format"],
                    "cutout_path": ROOT_DIR / prod["cutout_path"],
                    "output_path": out_png,
                }
            )
            collage_items.append(
                {
                    "piece_number": item["piece_number"],
                    "day_label": day["day_label"],
                    "format": item["format"],
                    "path": out_png,
                }
            )

    rendered = render_batch(render_jobs)
    preview_path = build_preview_collage(collage_items, output_root / "preview_semana.png")

    pending_url = folders_cfg["folders"]["02_Pendientes"]["url"]
    notify_meta: dict[str, Any] = {"sent": [], "discord_message_id": None, "discord_channel_id": None}

    if not dry_run and backend is not None:
        pending_parent_id = folders_cfg["folders"]["02_Pendientes"]["id"]
        week_folder_id = backend.ensure_subfolder(pending_parent_id, plan["week_folder"])
        pending_url = backend.get_web_url(week_folder_id)

        backend.upload_file(output_root / "copys_y_plan_semanal.md", week_folder_id)
        backend.upload_file(output_root / "copys_y_plan_semanal.txt", week_folder_id)
        backend.upload_file(preview_path, week_folder_id)

        day_folder_ids: dict[str, str] = {}
        for day in plan["days"]:
            day_folder_id = backend.ensure_subfolder(week_folder_id, day["day_folder"])
            day_folder_ids[day["day_folder"]] = day_folder_id
            for item in day["items"]:
                local_png = output_root / day["day_folder"] / item["filename"]
                fid = backend.upload_file(local_png, day_folder_id)
                item["drive_file_id"] = fid

        # Update catalog usage stats ONLY on non-dry runs
        now_iso = dt.datetime.now(ARG_TZ).isoformat()
        by_id = {p["id"]: p for p in state["products"]}
        for day in plan["days"]:
            for item in day["items"]:
                p = by_id.get(item["product_id"])
                if p:
                    p["times_used"] = int(p.get("times_used", 0)) + 1
                    p["last_used_at"] = now_iso
                    p["last_variant"] = item["variant"]
        save_state(state)

        # Archive processed originals ONLY after renders, uploads, and state save succeeded
        archive_folder_id = folders_cfg["folders"]["03_Hechos_y_Publicados_Originales"]["id"]
        for fid, fname in files_to_archive:
            backend.move_file(fid, archive_folder_id)
            moved_files.append(fname)

        if not skip_notify:
            notify_meta = send_notifications(
                plan,
                pending_url,
                mode=drive_mode,
                preview_image_path=preview_path,
            )

        save_pending_review(
            {
                "status": "PENDING_REVIEW",
                "created_at": now_iso,
                "confirmed_at": None,
                "week_folder": plan["week_folder"],
                "week_folder_id": week_folder_id,
                "pending_url": pending_url,
                "day_folder_ids": day_folder_ids,
                "review_message_id": notify_meta.get("discord_message_id"),
                "last_checked_message_id": notify_meta.get("discord_message_id"),
                "discord_channel_id": notify_meta.get("discord_channel_id"),
                "plan": plan,
            }
        )

    return {
        "week_folder": plan["week_folder"],
        "total_pieces": plan["total_pieces"],
        "rendered_count": len(rendered),
        "preview_collage": str(preview_path),
        "new_products_ingested": sorted(newly_added),
        "originals_moved": moved_files,
        "output_root": str(output_root),
        "pending_url": pending_url,
        "notifications": notify_meta,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Ferretería KALU Weekly Instagram Generator")
    parser.add_argument("--drive-mode", choices=["api", "cli"], default="api")
    parser.add_argument("--dry-run", action="store_true", help="Plan and render locally without Drive or state changes.")
    parser.add_argument("--skip-notify", action="store_true", help="Do not send notifications.")
    parser.add_argument("--force", action="store_true", help="Regenerate even if the target week already exists.")
    args = parser.parse_args()

    summary = run_pipeline(
        drive_mode=args.drive_mode,
        dry_run=args.dry_run,
        skip_notify=args.skip_notify,
        force=args.force,
    )
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
