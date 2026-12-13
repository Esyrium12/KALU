"""Main orchestrator for Ferretería KALU Saturday 03:00 AM animated Reels generator."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "src"))

from drive_sync import get_backend, is_image_item, load_drive_folders
from notifier import build_reels_preview_collage, send_reels_notifications
from reel_planner import (
    build_five_model_showcase_specs,
    format_reels_plan_documents,
    generate_reel_script,
    pick_weekly_reel_slots,
)
from renderer import load_brand_config
from video_providers import render_reel_with_provider
from weekly_planner import ARG_TZ, next_monday_arg

STATE_PATH = ROOT_DIR / "state" / "catalog.json"
PENDING_REELS_PATH = ROOT_DIR / "state" / "pending_reels.json"
REELS_HISTORY_PATH = ROOT_DIR / "state" / "reels_history.json"
BACKGROUNDS_DIR = ROOT_DIR / "assets" / "backgrounds"


def _load_json(path: Path, default: Any = None) -> Any:
    if not path.exists():
        return default if default is not None else {}
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _save_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def sync_store_backgrounds(backend: Any, folders_cfg: dict[str, Any]) -> list[Path]:
    """Download interior store photos uploaded to Drive 04_Fotos_Local_Reels into assets/backgrounds."""
    bg_folder = folders_cfg["folders"].get("04_Fotos_Local_Reels", {}).get("id")
    if not bg_folder:
        return []

    BACKGROUNDS_DIR.mkdir(parents=True, exist_ok=True)
    from PIL import Image, ImageOps

    synced: list[Path] = []
    active_names: set[str] = set()
    for item in backend.list_files(bg_folder):
        if not is_image_item(item):
            continue
        fid = str(item["id"])
        dest_name = f"store_{fid}.jpg"
        active_names.add(dest_name)
        dest_jpg = BACKGROUNDS_DIR / dest_name
        if dest_jpg.exists():
            synced.append(dest_jpg)
            continue
        tmp_raw = ROOT_DIR / ".tmp_reels" / f"raw_bg_{fid}"
        backend.download_file(fid, tmp_raw)
        with Image.open(tmp_raw) as im:
            rgb = ImageOps.exif_transpose(im).convert("RGB")
            scale = max(1080 / rgb.width, 1920 / rgb.height)
            resized = rgb.resize((int(round(rgb.width * scale)), int(round(rgb.height * scale))), Image.Resampling.LANCZOS)
            left = (resized.width - 1080) // 2
            top = (resized.height - 1920) // 2
            resized.crop((left, top, left + 1080, top + 1920)).save(dest_jpg, format="JPEG", quality=86, optimize=True)
        tmp_raw.unlink(missing_ok=True)
        synced.append(dest_jpg)

    for existing in BACKGROUNDS_DIR.glob("store_*.jpg"):
        if existing.name not in active_names:
            existing.unlink(missing_ok=True)

    return synced


def run_reels_pipeline(
    drive_mode: str = "api",
    dry_run: bool = False,
    skip_notify: bool = False,
    force: bool = False,
    count: int = 3,
    showcase_model: str = "",
    re_render_current: bool = False,
) -> dict[str, Any]:
    showcase_key = (showcase_model or "").strip().lower()
    target_monday = next_monday_arg()
    target_week = f"Semana_{target_monday.isoformat()}_al_{(target_monday + dt.timedelta(days=4)).isoformat()}"

    if not showcase_key and not dry_run and not force and not re_render_current and PENDING_REELS_PATH.exists():
        existing = _load_json(PENDING_REELS_PATH, {})
        if existing.get("week_folder") == target_week and existing.get("status") in (
            "PENDING_REVIEW",
            "CONFIRMED",
            "PUBLISHED",
        ):
            return {
                "skipped": True,
                "week_folder": target_week,
                "existing_status": existing.get("status"),
                "reason": f"Los Reels de {target_week} ya existen en estado {existing.get('status')}. Usá --force para regenerar.",
            }

    brand_cfg = load_brand_config()
    folders_cfg = load_drive_folders()
    catalog_state = _load_json(STATE_PATH, {"products": []})
    history = _load_json(REELS_HISTORY_PATH, {"recent_themes": [], "generated_weeks": []})

    if showcase_key:
        specs = build_five_model_showcase_specs(catalog_state.get("products", []))
        spec_by_model = {
            str(s.get("script", {}).get("visual_model", "")).strip().lower(): s
            for s in specs
        }
        if showcase_key == "all":
            selected_specs = specs
            folder_tag = "Showcase_all"
        else:
            req_keys = [k.strip().lower() for k in showcase_key.split(",") if k.strip()]
            unknown = [k for k in req_keys if k not in spec_by_model]
            if not req_keys or unknown:
                raise ValueError(
                    f"Modelo showcase desconocido '{showcase_key}'. Opciones: ['all', {', '.join(spec_by_model.keys())}]"
                )
            selected_specs = [spec_by_model[k] for k in req_keys]
            folder_tag = f"Showcase_{req_keys[0]}" if len(req_keys) == 1 else "Showcase_custom"

        out_root = ROOT_DIR / ("out_dry_run" if dry_run else "out_reels") / folder_tag
        out_root.mkdir(parents=True, exist_ok=True)

        rendered_items: list[dict[str, Any]] = []
        last_mp4 = ""
        last_cover = ""
        for idx_s, match in enumerate(selected_specs):
            out_mp4 = out_root / match["filename"]
            out_cover = out_root / match["cover_filename"]
            render_res = render_reel_with_provider(
                script=match["script"],
                product=match["product"],
                output_mp4=out_mp4,
                cover_jpg=out_cover,
                seed=idx_s,
            )
            if float(render_res["duration_sec"]) < 30.0:
                raise RuntimeError(
                    f"Showcase '{match['script'].get('visual_model')}' quedó debajo de 30s ({render_res['duration_sec']}s)"
                )
            last_mp4 = str(out_mp4)
            last_cover = str(out_cover)
            rendered_items.append(
                {
                    "visual_model": match["script"].get("visual_model"),
                    "label": match.get("label"),
                    "filename": match["filename"],
                    "cover_filename": match["cover_filename"],
                    "duration_sec": render_res["duration_sec"],
                    "size_bytes": render_res["size_bytes"],
                    "tts_providers": render_res.get("tts_providers", []),
                    "closing_pause_sec": render_res.get("closing_pause_sec"),
                    "closing_start_sec": render_res.get("closing_start_sec"),
                }
            )

        summary: dict[str, Any] = {
            "showcase_model": showcase_key,
            "total_pieces": len(rendered_items),
            "output_root": str(out_root),
            "reels": rendered_items,
        }
        if len(rendered_items) == 1:
            one = rendered_items[0]
            summary.update(
                {
                    "label": one["label"],
                    "visual_model": one["visual_model"],
                    "filename": one["filename"],
                    "cover_filename": one["cover_filename"],
                    "mp4_path": last_mp4,
                    "cover_path": last_cover,
                    "duration_sec": one["duration_sec"],
                    "size_bytes": one["size_bytes"],
                    "tts_providers": one["tts_providers"],
                    "closing_pause_sec": one["closing_pause_sec"],
                    "closing_start_sec": one["closing_start_sec"],
                }
            )
        return summary

    backend = None
    if not dry_run:
        backend = get_backend(drive_mode)
        sync_store_backgrounds(backend, folders_cfg)

    existing_pending = _load_json(PENDING_REELS_PATH, {}) if (re_render_current and PENDING_REELS_PATH.exists()) else {}
    if re_render_current and existing_pending.get("plan", {}).get("reels"):
        reels_plan = existing_pending["plan"]
    else:
        reels_plan = pick_weekly_reel_slots(
            catalog_state.get("products", []),
            history_themes=history.get("recent_themes", []),
            monday=target_monday,
            count=max(1, min(3, count)),
        )

    out_root = ROOT_DIR / ("out_dry_run" if dry_run else "out_reels") / reels_plan["week_folder"]
    out_root.mkdir(parents=True, exist_ok=True)

    from reel_planner import _normalize_script
    from scene_generator import ensure_product_action_scenes

    bg_mode = os.environ.get("REEL_BG_MODE", "studio").strip().lower()
    studio_bgs = (
        sorted(list(BACKGROUNDS_DIR.glob("studio_*.jpg")) + list(BACKGROUNDS_DIR.glob("default_*.jpg")))
        if BACKGROUNDS_DIR.exists()
        else []
    )
    user_bgs = sorted(p for p in BACKGROUNDS_DIR.glob("store_*.jpg")) if BACKGROUNDS_DIR.exists() else []
    bg_pool = (user_bgs or studio_bgs) if bg_mode == "store_photos" else (studio_bgs or user_bgs)
    week_offset = (int(target_monday.strftime("%W")) * 3) % len(bg_pool) if bg_pool else 0

    for idx, reel in enumerate(reels_plan["reels"]):
        if re_render_current and reel.get("script"):
            script = _normalize_script(reel["script"], reel["theme"], reel["product"])
        else:
            script = generate_reel_script(reel["theme"], reel["product"])
            scene_paths = ensure_product_action_scenes(reel["product"], script)
            for sc, spath in zip(script.get("scenes", []), scene_paths):
                if spath is not None and not sc.get("scene_image"):
                    sc["scene_image"] = str(spath)
        out_mp4 = out_root / reel["filename"]
        out_cover = out_root / reel["cover_filename"]
        bg_choice = bg_pool[(week_offset + idx) % len(bg_pool)] if bg_pool else None

        render_res = render_reel_with_provider(
            script=script,
            product=reel["product"],
            output_mp4=out_mp4,
            cover_jpg=out_cover,
            background_path=bg_choice,
            seed=idx + int(target_monday.strftime("%W")),
        )
        if float(render_res["duration_sec"]) < 30.0:
            raise RuntimeError(f"Reel #{reel['piece_number']} quedó debajo de 30s ({render_res['duration_sec']}s)")

        reel["script"] = script
        reel["mp4_path"] = str(out_mp4)
        reel["cover_path"] = str(out_cover)
        reel["duration_sec"] = render_res["duration_sec"]
        reel["size_bytes"] = render_res["size_bytes"]
        reel["tts_providers"] = render_res.get("tts_providers", [])
        reel["background_used"] = bg_choice.name if bg_choice else "solid"

    md_doc, txt_doc = format_reels_plan_documents(reels_plan, brand_cfg)
    (out_root / "reels_guiones_semana.md").write_text(md_doc, encoding="utf-8")
    (out_root / "reels_guiones_semana.txt").write_text(txt_doc, encoding="utf-8")
    preview_path = build_reels_preview_collage(reels_plan["reels"], out_root / "preview_reels_semana.png")

    reels_folder_url = folders_cfg["folders"]["02_Pendientes"]["url"]
    notify_meta: dict[str, Any] = {"sent": [], "discord_message_id": None, "discord_channel_id": None}

    if not dry_run and backend is not None:
        pending_parent_id = folders_cfg["folders"]["02_Pendientes"]["id"]
        week_folder_id = backend.ensure_subfolder(pending_parent_id, reels_plan["week_folder"])
        reels_folder_id = backend.ensure_subfolder(week_folder_id, "Reels_Animados")
        reels_folder_url = backend.get_web_url(reels_folder_id)

        keep_names = {
            "reels_guiones_semana.md",
            "reels_guiones_semana.txt",
            "preview_reels_semana.png",
        }
        for reel in reels_plan["reels"]:
            keep_names.add(Path(reel["mp4_path"]).name)
            keep_names.add(Path(reel["cover_path"]).name)
        try:
            for existing_item in backend.list_files(reels_folder_id):
                ename = str(existing_item.get("name") or "")
                if (ename.startswith("reel_") and (ename.endswith(".mp4") or ename.endswith("_portada.jpg"))) and ename not in keep_names:
                    backend.delete_file(str(existing_item.get("id") or ""))
        except Exception as exc:
            print(f"Aviso limpieza previa Reels_Animados ({exc})")

        backend.upload_file(out_root / "reels_guiones_semana.md", reels_folder_id)
        backend.upload_file(out_root / "reels_guiones_semana.txt", reels_folder_id)
        backend.upload_file(preview_path, reels_folder_id)

        for reel in reels_plan["reels"]:
            fid = backend.upload_file(Path(reel["mp4_path"]), reels_folder_id)
            reel["drive_file_id"] = fid
            reel["drive_file_url"] = f"https://drive.google.com/file/d/{fid}/view"
            backend.upload_file(Path(reel["cover_path"]), reels_folder_id)

        now_iso = dt.datetime.now(ARG_TZ).isoformat()
        by_id = {p["id"]: p for p in catalog_state.get("products", [])}
        for reel in reels_plan["reels"]:
            p = by_id.get(reel["product_id"])
            if p:
                p["reel_times_used"] = int(p.get("reel_times_used", 0)) + 1
            history.setdefault("recent_themes", []).append(reel["theme_id"])
        history["recent_themes"] = history["recent_themes"][-21:]
        if reels_plan["week_folder"] not in history.get("generated_weeks", []):
            history.setdefault("generated_weeks", []).append(reels_plan["week_folder"])

        _save_json(STATE_PATH, catalog_state)
        _save_json(REELS_HISTORY_PATH, history)

        if not skip_notify:
            notify_meta = send_reels_notifications(reels_plan, reels_folder_url, preview_path)

        # Strip temporary large local paths before persisting state/pending_reels.json
        for reel in reels_plan["reels"]:
            reel.pop("mp4_path", None)
            reel.pop("cover_path", None)

        _save_json(
            PENDING_REELS_PATH,
            {
                "status": "PENDING_REVIEW",
                "created_at": now_iso,
                "confirmed_at": None,
                "week_folder": reels_plan["week_folder"],
                "week_folder_id": week_folder_id,
                "reels_folder_id": reels_folder_id,
                "pending_url": reels_folder_url,
                "review_message_id": notify_meta.get("discord_message_id"),
                "last_checked_message_id": notify_meta.get("discord_message_id"),
                "discord_channel_id": notify_meta.get("discord_channel_id"),
                "plan": reels_plan,
            },
        )

    return {
        "week_folder": reels_plan["week_folder"],
        "total_pieces": reels_plan["total_pieces"],
        "reels": [
            {
                "piece_number": r["piece_number"],
                "theme": r["theme_label"],
                "duration_sec": r["duration_sec"],
                "size_bytes": r["size_bytes"],
                "filename": r["filename"],
                "background_used": r.get("background_used"),
                "tts_providers": r.get("tts_providers"),
            }
            for r in reels_plan["reels"]
        ],
        "preview_collage": str(preview_path),
        "output_root": str(out_root),
        "reels_folder_url": reels_folder_url,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Ferretería KALU Weekly Animated Reels Generator")
    parser.add_argument("--drive-mode", choices=["api", "cli"], default="api")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--skip-notify", action="store_true")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--count", type=int, default=3)
    parser.add_argument("--showcase-model", default="")
    parser.add_argument("--re-render-current", action="store_true")
    args = parser.parse_args()

    res = run_reels_pipeline(
        drive_mode=args.drive_mode,
        dry_run=args.dry_run,
        skip_notify=args.skip_notify,
        force=args.force,
        count=args.count,
        showcase_model=args.showcase_model,
        re_render_current=args.re_render_current,
    )
    print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
