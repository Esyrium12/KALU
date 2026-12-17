"""Weekly YouTube Shorts pipeline for Ferretería KALU (every Friday -> 5 Shorts Mon-Fri)."""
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

from drive_sync import get_backend, load_drive_folders
from notifier import build_reels_preview_collage, post_discord_bot_message
from immersive_video import render_immersive_video
from renderer import load_brand_config
from weekly_planner import ARG_TZ, next_monday_arg
from youtube_shorts_planner import (
    adapt_short_script_for_platform,
    build_five_sample_shorts_specs,
    generate_short_script,
    pick_weekly_shorts_slots,
)

PENDING_SHORTS_PATH = ROOT_DIR / "state" / "pending_shorts.json"
SHORTS_HISTORY_PATH = ROOT_DIR / "state" / "shorts_history.json"
PENDING_REELS_PATH = ROOT_DIR / "state" / "pending_reels.json"
REELS_HISTORY_PATH = ROOT_DIR / "state" / "reels_history.json"


def _load_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def _save_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _send_shorts_discord_notification(
    shorts_plan: dict[str, Any],
    folder_url: str,
    preview_path: Path | None,
    title_prefix: str = "🎬 YouTube Shorts listos para revisar",
) -> dict[str, Any]:
    token = os.environ.get("DISCORD_BOT_TOKEN", "").strip()
    channel_id = os.environ.get("DISCORD_CHANNEL_ID", "").strip()
    if not token or not channel_id:
        return {"sent": [], "discord_message_id": None, "discord_channel_id": None}

    lines = []
    for sh in shorts_plan["shorts"]:
        yt_title = sh.get("script", {}).get("youtube_title") or sh["product"]["title"]
        url = sh.get("drive_file_url") or folder_url
        lines.append(
            f"• **Video #{sh['piece_number']} ({sh['day_label']} · {sh['theme_label']} · {sh['duration_sec']:.1f}s)**\n"
            f"  {yt_title} · [▶️ Ver MP4 en Drive]({url})"
        )
    embed = {
        "title": f"{title_prefix} ({shorts_plan['week_folder']})",
        "url": folder_url,
        "color": 0xFF0000,
        "description": (
            "Se generaron **5 YouTube Shorts** (Lunes a Viernes, 1 por día):\n\n"
            + "\n".join(lines)
            + f"\n\n[📂 Abrir YouTube_Shorts en Drive]({folder_url})"
        )[:3950],
        "footer": {"text": "Ferretería KALU · YouTube Shorts (1080x1920)"},
    }
    resp = post_discord_bot_message(
        channel_id,
        embed,
        attachment_paths=[preview_path] if preview_path and preview_path.exists() else None,
        bot_token=token,
    )
    return {
        "sent": ["discord_bot"],
        "discord_message_id": resp.get("id"),
        "discord_channel_id": channel_id,
    }


def run_shorts_pipeline(
    drive_mode: str = "api",
    dry_run: bool = False,
    skip_notify: bool = False,
    force: bool = False,
    samples_only: bool = False,
    sample_index: int = 0,
    both_platforms: bool = False,
    re_render_current: bool = False,
    target_monday_str: str = "",
    next_week: bool = False,
) -> dict[str, Any]:
    target_monday = dt.date.fromisoformat(target_monday_str.strip()) if target_monday_str.strip() else next_monday_arg()
    shorts_state_path = (ROOT_DIR / "state" / "next_week_shorts.json") if next_week else PENDING_SHORTS_PATH
    reels_state_path = (ROOT_DIR / "state" / "next_week_reels.json") if next_week else PENDING_REELS_PATH
    target_week = (
        "Muestras_YouTube_Shorts"
        if samples_only
        else f"Shorts_{target_monday.isoformat()}_al_{(target_monday + dt.timedelta(days=4)).isoformat()}"
    )

    if not samples_only and not dry_run and not force and not re_render_current and shorts_state_path.exists():
        existing = _load_json(shorts_state_path, {})
        if existing.get("week_folder") == target_week and existing.get("status") in (
            "PENDING_REVIEW",
            "CONFIRMED",
            "PUBLISHED",
        ):
            return {
                "skipped": True,
                "week_folder": target_week,
                "existing_status": existing.get("status"),
                "reason": f"Los videos de {target_week} ya existen en estado {existing.get('status')}.",
            }

    brand_cfg = load_brand_config()
    folders_cfg = load_drive_folders()
    history = _load_json(SHORTS_HISTORY_PATH, {"recent_product_ids": [], "generated_weeks": []})

    if samples_only:
        specs = build_five_sample_shorts_specs()
        if 1 <= sample_index <= len(specs):
            specs = [specs[sample_index - 1]]
        shorts_plan = {
            "week_folder": "Muestras_YouTube_Shorts",
            "monday": target_monday.isoformat(),
            "friday": (target_monday + dt.timedelta(days=4)).isoformat(),
            "total_pieces": len(specs),
            "shorts": specs,
        }
    elif re_render_current and shorts_state_path.exists() and _load_json(shorts_state_path, {}).get("plan", {}).get("shorts"):
        shorts_plan = _load_json(shorts_state_path, {})["plan"]
    else:
        shorts_plan = pick_weekly_shorts_slots(
            monday=target_monday,
            recent_ids=history.get("recent_product_ids", []),
        )

    target_week_ig = f"Semana_{shorts_plan['monday']}_al_{shorts_plan['friday']}"
    out_root = ROOT_DIR / ("out_dry_run_shorts" if dry_run else "out_shorts") / shorts_plan["week_folder"]
    out_root.mkdir(parents=True, exist_ok=True)

    base_scripts: list[dict[str, Any]] = []
    for sh in shorts_plan["shorts"]:
        if re_render_current and sh.get("published_at"):
            base_scripts.append(sh.get("script") or {})
            continue
        raw_sc = (
            sh.get("script")
            if (samples_only or (re_render_current and sh.get("script")))
            else generate_short_script(sh["theme"], sh["product"])
        )
        base_scripts.append(raw_sc)
        yt_script = adapt_short_script_for_platform(raw_sc, sh["product"], "youtube_shorts")
        out_mp4 = out_root / sh["filename"]
        out_cover = out_root / sh["cover_filename"]

        res = render_immersive_video(
            script=yt_script,
            product=sh["product"],
            output_mp4=out_mp4,
            cover_jpg=out_cover,
        )
        if float(res["duration_sec"]) < 30.0:
            raise RuntimeError(f"Short #{sh['piece_number']} quedó debajo de 30s ({res['duration_sec']}s)")

        sh["script"] = yt_script
        sh["mp4_path"] = str(out_mp4)
        sh["cover_path"] = str(out_cover)
        sh["duration_sec"] = res["duration_sec"]
        sh["size_bytes"] = res["size_bytes"]
        sh["tts_providers"] = res.get("tts_providers", [])

    lines_md = [f"# Ferretería KALU — {shorts_plan['week_folder']}\n"]
    for sh in shorts_plan["shorts"]:
        sc = sh["script"]
        lines_md.append(
            f"## Short #{sh['piece_number']} — {sh['day_label']} ({sh['theme_label']})\n"
            f"- **Título YouTube**: {sc.get('youtube_title', '')}\n"
            f"- **Producto**: {sh['product']['brand']} — {sh['product']['title']}\n"
            f"- **Descripción**:\n{sc.get('youtube_description', '')}\n"
        )
    (out_root / "shorts_guiones_semana.md").write_text("\n".join(lines_md), encoding="utf-8")
    collage_shorts = [s for s in shorts_plan["shorts"] if s.get("cover_path") and Path(s["cover_path"]).exists()]
    preview_path = build_reels_preview_collage(collage_shorts or shorts_plan["shorts"], out_root / "preview_shorts_semana.png")

    folder_url = folders_cfg["folders"]["02_Pendientes"]["url"]
    ig_folder_url = folder_url
    notify_meta: dict[str, Any] = {"sent": [], "discord_message_id": None, "discord_channel_id": None}
    ig_summary: list[dict[str, Any]] = []

    if not dry_run:
        backend = get_backend(drive_mode)
        pending_parent_id = folders_cfg["folders"]["02_Pendientes"]["id"]
        if samples_only:
            shorts_folder_id = backend.ensure_subfolder(pending_parent_id, "Muestras_YouTube_Shorts")
        else:
            week_fid = backend.ensure_subfolder(pending_parent_id, target_week_ig)
            shorts_folder_id = backend.ensure_subfolder(week_fid, "YouTube_Shorts")
        folder_url = backend.get_web_url(shorts_folder_id)

        keep_names = {"shorts_guiones_semana.md", "preview_shorts_semana.png"}
        for sh in shorts_plan["shorts"]:
            keep_names.add(sh.get("filename") or Path(sh["mp4_path"]).name)
            keep_names.add(sh.get("cover_filename") or Path(sh["cover_path"]).name)
        if sample_index == 0:
            try:
                for item in backend.list_files(shorts_folder_id):
                    ename = str(item.get("name") or "")
                    if (ename.startswith("short_") or ename.startswith("muestra_short_")) and ename not in keep_names:
                        backend.delete_file(str(item.get("id") or ""))
            except Exception as exc:
                print(f"Aviso limpieza previa YouTube_Shorts ({exc})")

        backend.upload_file(out_root / "shorts_guiones_semana.md", shorts_folder_id)
        backend.upload_file(preview_path, shorts_folder_id)

        for sh in shorts_plan["shorts"]:
            if sh.get("mp4_path") and Path(sh["mp4_path"]).exists():
                fid = backend.upload_file(Path(sh["mp4_path"]), shorts_folder_id)
                sh["drive_file_id"] = fid
                sh["drive_file_url"] = f"https://drive.google.com/file/d/{fid}/view"
            if sh.get("cover_path") and Path(sh["cover_path"]).exists():
                backend.upload_file(Path(sh["cover_path"]), shorts_folder_id)

        if not skip_notify:
            title_prefix = "🎬 Muestras YouTube Shorts (5 formatos)" if samples_only else "🎬 YouTube Shorts semanales"
            notify_meta = _send_shorts_discord_notification(shorts_plan, folder_url, preview_path, title_prefix=title_prefix)

        for sh in shorts_plan["shorts"]:
            sh.pop("mp4_path", None)
            sh.pop("cover_path", None)

        if not samples_only:
            now_iso = dt.datetime.now(ARG_TZ).isoformat()
            for sh in shorts_plan["shorts"]:
                history.setdefault("recent_product_ids", []).append(sh["product_id"])
            history["recent_product_ids"] = history["recent_product_ids"][-15:]
            if shorts_plan["week_folder"] not in history.get("generated_weeks", []):
                history.setdefault("generated_weeks", []).append(shorts_plan["week_folder"])
            _save_json(SHORTS_HISTORY_PATH, history)
            _save_json(
                shorts_state_path,
                {
                    "status": "PENDING_REVIEW",
                    "created_at": now_iso,
                    "week_folder": shorts_plan["week_folder"],
                    "shorts_folder_id": shorts_folder_id,
                    "pending_url": folder_url,
                    "review_message_id": notify_meta.get("discord_message_id"),
                    "discord_channel_id": notify_meta.get("discord_channel_id"),
                    "plan": shorts_plan,
                },
            )

        # Adapted Instagram Reels (same 5 videos/genres, with local store + phone + location + website CTA)
        if both_platforms:
            from notifier import send_reels_notifications
            from reel_planner import format_reels_plan_documents

            ig_out_root = ROOT_DIR / "out_reels" / target_week_ig
            ig_out_root.mkdir(parents=True, exist_ok=True)
            existing_ig_by_num = {}
            if re_render_current and reels_state_path.exists():
                for er in _load_json(reels_state_path, {}).get("plan", {}).get("reels", []):
                    existing_ig_by_num[int(er.get("piece_number", 0))] = er
            ig_reels: list[dict[str, Any]] = []
            for sh, base_sc in zip(shorts_plan["shorts"], base_scripts):
                prev_ig = existing_ig_by_num.get(int(sh["piece_number"]))
                if re_render_current and prev_ig and prev_ig.get("published_at"):
                    ig_reels.append(prev_ig)
                    continue
                ig_sc = adapt_short_script_for_platform(base_sc, sh["product"], "instagram")
                ig_fname = f"reel_{sh['piece_number']:02d}_{sh['theme_id']}_{sh['product_id']}.mp4"
                ig_cov = f"reel_{sh['piece_number']:02d}_{sh['theme_id']}_portada.jpg"
                ig_mp4 = ig_out_root / ig_fname
                ig_cover_p = ig_out_root / ig_cov
                ig_res = render_immersive_video(
                    script=ig_sc,
                    product=sh["product"],
                    output_mp4=ig_mp4,
                    cover_jpg=ig_cover_p,
                )
                ig_reels.append(
                    {
                        "piece_number": sh["piece_number"],
                        "reel_number": sh["piece_number"],
                        "day_folder": f"{sh['piece_number']:02d}_{sh['day_label']}",
                        "day_label": sh["day_label"],
                        "date": sh["date"],
                        "suggested_hour": "12:30 hs",
                        "theme_id": sh["theme_id"],
                        "theme_label": sh["theme_label"],
                        "theme": sh["theme"],
                        "product_id": sh["product_id"],
                        "product": sh["product"],
                        "filename": ig_fname,
                        "cover_filename": ig_cov,
                        "script": ig_sc,
                        "mp4_path": str(ig_mp4),
                        "cover_path": str(ig_cover_p),
                        "duration_sec": ig_res["duration_sec"],
                        "size_bytes": ig_res["size_bytes"],
                        "tts_providers": ig_res.get("tts_providers", []),
                    }
                )

            ig_plan = {
                "week_folder": target_week_ig,
                "monday": shorts_plan["monday"],
                "friday": shorts_plan["friday"],
                "total_pieces": len(ig_reels),
                "reels": ig_reels,
            }
            md_doc, txt_doc = format_reels_plan_documents(ig_plan, brand_cfg)
            (ig_out_root / "reels_guiones_semana.md").write_text(md_doc, encoding="utf-8")
            (ig_out_root / "reels_guiones_semana.txt").write_text(txt_doc, encoding="utf-8")
            collage_reels = [r for r in ig_reels if r.get("cover_path") and Path(r["cover_path"]).exists()]
            ig_preview = build_reels_preview_collage(collage_reels or ig_reels, ig_out_root / "preview_reels_semana.png")

            ig_week_fid = backend.ensure_subfolder(pending_parent_id, target_week_ig)
            ig_reels_fid = backend.ensure_subfolder(ig_week_fid, "Reels_Animados")
            ig_folder_url = backend.get_web_url(ig_reels_fid)

            ig_keep = {
                "reels_guiones_semana.md",
                "reels_guiones_semana.txt",
                "preview_reels_semana.png",
                *[r["filename"] for r in ig_reels],
                *[r["cover_filename"] for r in ig_reels],
            }
            try:
                for item in backend.list_files(ig_reels_fid):
                    ename = str(item.get("name") or "")
                    if (ename.startswith("reel_") and (ename.endswith(".mp4") or ename.endswith("_portada.jpg"))) and ename not in ig_keep:
                        backend.delete_file(str(item.get("id") or ""))
            except Exception as exc:
                print(f"Aviso limpieza previa Reels_Animados ({exc})")

            backend.upload_file(ig_out_root / "reels_guiones_semana.md", ig_reels_fid)
            backend.upload_file(ig_out_root / "reels_guiones_semana.txt", ig_reels_fid)
            backend.upload_file(ig_preview, ig_reels_fid)

            for r in ig_reels:
                if r.get("mp4_path") and Path(r["mp4_path"]).exists():
                    rfid = backend.upload_file(Path(r["mp4_path"]), ig_reels_fid)
                    r["drive_file_id"] = rfid
                    r["drive_file_url"] = f"https://drive.google.com/file/d/{rfid}/view"
                if r.get("cover_path") and Path(r["cover_path"]).exists():
                    backend.upload_file(Path(r["cover_path"]), ig_reels_fid)
                ig_summary.append(
                    {
                        "piece_number": r["piece_number"],
                        "day": r["day_label"],
                        "theme": r["theme_label"],
                        "duration_sec": r["duration_sec"],
                        "drive_file_url": r.get("drive_file_url"),
                    }
                )

            ig_notify = {"sent": [], "discord_message_id": None, "discord_channel_id": None}
            if not skip_notify:
                ig_notify = send_reels_notifications(ig_plan, ig_folder_url, ig_preview)

            for r in ig_reels:
                r.pop("mp4_path", None)
                r.pop("cover_path", None)

            if not samples_only:
                now_iso = dt.datetime.now(ARG_TZ).isoformat()
                _save_json(
                    reels_state_path,
                    {
                        "status": "PENDING_REVIEW",
                        "created_at": now_iso,
                        "confirmed_at": None,
                        "week_folder": target_week_ig,
                        "week_folder_id": ig_week_fid,
                        "reels_folder_id": ig_reels_fid,
                        "pending_url": ig_folder_url,
                        "review_message_id": ig_notify.get("discord_message_id"),
                        "last_checked_message_id": ig_notify.get("discord_message_id"),
                        "discord_channel_id": ig_notify.get("discord_channel_id"),
                        "plan": ig_plan,
                    },
                )

    return {
        "week_folder": shorts_plan["week_folder"],
        "total_pieces": shorts_plan["total_pieces"],
        "folder_url": folder_url,
        "ig_folder_url": ig_folder_url if both_platforms else None,
        "shorts": [
            {
                "piece_number": sh["piece_number"],
                "day": sh["day_label"],
                "theme": sh["theme_label"],
                "product": sh["product"]["title"],
                "duration_sec": sh["duration_sec"],
                "tts_providers": sh["tts_providers"],
                "drive_file_url": sh.get("drive_file_url"),
            }
            for sh in shorts_plan["shorts"]
        ],
        "instagram_reels": ig_summary if both_platforms else None,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Ferretería KALU Weekly YouTube Shorts Generator")
    parser.add_argument("--drive-mode", choices=["api", "cli"], default="api")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--skip-notify", action="store_true")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--samples", action="store_true")
    parser.add_argument("--sample-index", type=int, default=0)
    parser.add_argument("--both-platforms", action="store_true")
    parser.add_argument("--re-render-current", action="store_true")
    parser.add_argument("--monday", default="")
    parser.add_argument("--next-week", action="store_true")
    args = parser.parse_args()
    res = run_shorts_pipeline(
        drive_mode=args.drive_mode,
        dry_run=args.dry_run,
        skip_notify=args.skip_notify,
        force=args.force,
        samples_only=args.samples,
        sample_index=args.sample_index,
        both_platforms=args.both_platforms,
        re_render_current=args.re_render_current,
        target_monday_str=args.monday,
        next_week=args.next_week,
    )
    print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
