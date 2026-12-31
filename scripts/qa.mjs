#!/usr/bin/env node
/**
 * QA automático del MP4 final (Corrección #15 de FASE-2-r1.md).
 * Falla (exit 1) si:
 * - pix_fmt != yuv420p o resolución != 1080x1920 o fps != 30
 * - audio integrado fuera de -14 ± 1 LUFS o True Peak > -1.0 dBTP
 * - alguna escena (o cierre) dura > 4.0 s
 * - hay imagen quieta >= 1.05 s (freezedetect)
 * - hay textos superpuestos en diseño o subtítulos cruzando escenas
 * - alguna URL de fuentes.md no responde HTTP 200
 *
 * Escribe mediciones + SHA256 del MP4 final en episodios/<id>/qa_<platform>.json
 */
import { execFileSync } from "node:child_process";
import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT = path.resolve(__dirname, "..");

function parseArgs(argv) {
  const args = { episodio: "", platform: "both" };
  for (let i = 2; i < argv.length; i++) {
    if (argv[i] === "--episodio" && argv[i + 1]) args.episodio = argv[++i];
    if (argv[i] === "--platform" && argv[i + 1]) args.platform = argv[++i];
  }
  if (!args.episodio) {
    console.error("Uso: node scripts/qa.mjs --episodio episodios/FER-0001 [--platform both|instagram|youtube]");
    process.exit(1);
  }
  return args;
}

function sha256File(filePath) {
  const h = crypto.createHash("sha256");
  h.update(fs.readFileSync(filePath));
  return h.digest("hex");
}

function probeVideo(mp4Path) {
  const out = execFileSync(
    "ffprobe",
    [
      "-v",
      "error",
      "-select_streams",
      "v:0",
      "-show_entries",
      "stream=width,height,r_frame_rate,avg_frame_rate,pix_fmt,color_range,color_space,nb_frames,duration",
      "-of",
      "json",
      mp4Path,
    ],
    { encoding: "utf8" }
  );
  const parsed = JSON.parse(out);
  return parsed.streams[0];
}

function measureAudioEbur128(mp4Path) {
  let stderr = "";
  try {
    execFileSync("ffmpeg", ["-i", mp4Path, "-af", "ebur128=peak=true", "-f", "null", "-"], {
      encoding: "utf8",
      stdio: ["ignore", "pipe", "pipe"],
    });
  } catch (err) {
    stderr = err.stderr || "";
  }
  // ffmpeg escribe stats en stderr aun con exit 0; usar spawnSync-like via execFileSync siempre retorna stdout, pero ebur128 va a stderr:
  return stderr;
}

async function runFfmpegStderr(args) {
  const { spawnSync } = await import("node:child_process");
  const res = spawnSync("ffmpeg", args, { encoding: "utf8" });
  return res.stderr || "";
}

async function checkUrls(fuentesPath) {
  const txt = fs.readFileSync(fuentesPath, "utf8");
  const urls = [...new Set(txt.match(/https?:\/\/[^\s)]+/g) || [])];
  const results = [];
  for (const url of urls) {
    try {
      const resp = await fetch(url, { method: "GET", redirect: "follow" });
      results.push({ url, status: resp.status, ok: resp.ok });
    } catch (e) {
      results.push({ url, status: 0, ok: false, error: String(e) });
    }
  }
  return results;
}

async function main() {
  const opts = parseArgs(process.argv);
  const epDir = path.resolve(ROOT, opts.episodio);
  const fuentesPath = path.join(epDir, "fuentes.md");
  const epPath = path.join(epDir, "episodio.json");
  const ep = JSON.parse(fs.readFileSync(epPath, "utf8"));

  console.log("Verificando URLs en fuentes.md...");
  const urlChecks = await checkUrls(fuentesPath);

  const platforms = opts.platform === "both" ? ["instagram", "youtube"] : [opts.platform];
  let hasError = false;

  for (const u of urlChecks) {
    if (!u.ok) {
      console.error(`FAIL URL caída: ${u.url} (status ${u.status})`);
      hasError = true;
    }
  }

  for (const plat of platforms) {
    const mp4Path = path.join(epDir, `final_${plat}.mp4`);
    const tiemposPath = path.join(epDir, `tiempos_${plat}.json`);
    if (!fs.existsSync(mp4Path)) {
      console.error(`FAIL falta ${mp4Path}`);
      hasError = true;
      continue;
    }

    const v = probeVideo(mp4Path);
    const ebuStderr = await runFfmpegStderr([
      "-i",
      mp4Path,
      "-af",
      "ebur128=peak=true",
      "-f",
      "null",
      "-",
    ]);

    const iMatches = [...ebuStderr.matchAll(/I:\s*(-?\d+(?:\.\d+)?)\s*LUFS/g)];
    const pMatches = [...ebuStderr.matchAll(/Peak:\s*(-?\d+(?:\.\d+)?)\s*dBFS/g)];
    const lufs = iMatches.length ? Number(iMatches[iMatches.length - 1][1]) : -99;
    const peak = pMatches.length ? Number(pMatches[pMatches.length - 1][1]) : 0;

    // Detectar imagen quieta >= 1.05 s
    const freezeStderr = await runFfmpegStderr([
      "-i",
      mp4Path,
      "-vf",
      "freezedetect=n=0.0005:d=1.05",
      "-f",
      "null",
      "-",
    ]);
    const freezeMatches = [...freezeStderr.matchAll(/freeze_duration:\s*(\d+(?:\.\d+)?)/g)];
    const maxFreeze = freezeMatches.length
      ? Math.max(...freezeMatches.map((m) => Number(m[1])))
      : 0;

    const tiempos = JSON.parse(fs.readFileSync(tiemposPath, "utf8"));
    const sceneDurs = [...tiempos.escenas, tiempos.cierre].map((e) => ({
      n: e.n,
      dur: Number((e.endSec - e.startSec).toFixed(2)),
    }));
    const over4s = sceneDurs.filter((s) => s.dur > 4.0);

    // Verificar separación badge vs subtítulo y gancho
    const textOverlaps = [];
    for (const esc of ep.escenas) {
      if (esc.badge && esc.badge.texto.length > 36) {
        textOverlaps.push(`Escena ${esc.n}: badge demasiado largo (${esc.badge.texto.length})`);
      }
    }

    // Chequeo cuadro por cuadro (0..totalFrames-1) de franjas y no-superposición
    const rectsIntersect = (a, b) =>
      a.x1 < b.x2 && a.x2 > b.x1 && a.y1 < b.y2 && a.y2 > b.y1;

    const totalF = tiempos.totalFrames;
    for (let f = 0; f < totalF; f++) {
      const inCierre = f >= tiempos.cierre.startFrame;
      const inGancho = f <= 98;
      const escIdx = tiempos.escenas.findIndex((e) => f >= e.startFrame && f < e.endFrame);
      const escT = tiempos.escenas[escIdx >= 0 ? escIdx : tiempos.escenas.length - 1];
      const escSpec = ep.escenas[escIdx >= 0 ? escIdx : ep.escenas.length - 1];
      const sceneF = inCierre ? f - tiempos.cierre.startFrame : f - escT.startFrame;

      const boxes = [
        { name: "logo", x1: 830, y1: 230, x2: 940, y2: 340, isText: false },
      ];
      if (inGancho) {
        boxes.push({ name: "gancho", x1: 140, y1: 348, x2: 940, y2: 545, isText: true });
      } else {
        const dy = sceneF < 8 ? 20 * (1 - sceneF / 8) : 0;
        boxes.push({ name: "header", x1: 140, y1: 230 + dy, x2: 810, y2: 365 + dy, isText: true });
      }

      if (!inCierre) {
        const n = escSpec.n;
        if (n === 1) {
          boxes.push({ name: "dibujo", x1: 100, y1: 568, x2: 980, y2: 1128, isText: false });
        } else if (n === 2 && inGancho) {
          boxes.push({ name: "dibujo", x1: 60, y1: 570, x2: 1020, y2: 1150, isText: false });
        } else {
          boxes.push({ name: "dibujo", x1: 60, y1: 455, x2: 1020, y2: 1125, isText: false });
        }

        const trigF = Math.min(18, Math.max(6, escT.disparoFrame - escT.startFrame));
        if (escSpec.badge && sceneF >= trigF) {
          const bDy = sceneF - trigF < 8 ? 20 * (1 - (sceneF - trigF) / 8) : 0;
          boxes.push({ name: "badge", x1: 140, y1: 1165 + bDy, x2: 940, y2: 1245 + bDy, isText: true });
        }

        if (escT.palabras.some((p) => f >= p.startFrame && f <= p.endFrame + 4)) {
          boxes.push({ name: "subtitulo", x1: 140, y1: 1295, x2: 940, y2: 1495, isText: true });
        }
      } else {
        boxes.push({ name: "cierre", x1: 150, y1: 430, x2: 930, y2: 1080, isText: true });
      }

      for (const b of boxes) {
        if (b.isText && (b.x1 < 140 || b.x2 > 940 || b.y1 < 230 || b.y2 > 1520)) {
          textOverlaps.push(`Frame ${f}: ${b.name} fuera de zona segura`);
          break;
        }
      }
      for (let i = 0; i < boxes.length; i++) {
        for (let j = i + 1; j < boxes.length; j++) {
          if (rectsIntersect(boxes[i], boxes[j])) {
            textOverlaps.push(`Frame ${f}: ${boxes[i].name} se cruza con ${boxes[j].name}`);
            break;
          }
        }
        if (textOverlaps.length >= 5) break;
      }
      if (textOverlaps.length >= 5) break;
    }

    const sha256 = sha256File(mp4Path);
    const errors = [];

    if (v.width !== 1080 || v.height !== 1920) errors.push(`Resolución ${v.width}x${v.height}`);
    if (v.r_frame_rate !== "30/1") errors.push(`FPS ${v.r_frame_rate}`);
    if (v.pix_fmt !== "yuv420p") errors.push(`pix_fmt ${v.pix_fmt} (debe ser yuv420p)`);
    if (lufs < -15.0 || lufs > -13.0) errors.push(`LUFS ${lufs} fuera de [-15, -13]`);
    if (peak > -1.0) errors.push(`True Peak ${peak} dBFS > -1.0`);
    if (over4s.length > 0) errors.push(`Escenas > 4.0s: ${JSON.stringify(over4s)}`);
    if (tiempos.totalDurationSec < 30.0 || tiempos.totalDurationSec > 40.0) {
      errors.push(`Duración total ${tiempos.totalDurationSec}s fuera de [30, 40]`);
    }
    if (maxFreeze >= 1.05) errors.push(`Imagen quieta detectada (${maxFreeze}s >= 1.05s)`);
    if (textOverlaps.length > 0) errors.push(...textOverlaps);

    const report = {
      episodio: ep.id,
      platform: plat,
      archivo: path.basename(mp4Path),
      sha256,
      video: {
        width: v.width,
        height: v.height,
        fps: v.r_frame_rate,
        pix_fmt: v.pix_fmt,
        color_range: v.color_range,
        color_space: v.color_space,
        duration: Number(v.duration),
        nb_frames: Number(v.nb_frames),
      },
      audio: { lufs, truePeakDbfs: peak },
      maxFreezeSec: maxFreeze,
      sceneDurations: sceneDurs,
      urls: urlChecks,
      passed: errors.length === 0 && urlChecks.every((u) => u.ok),
      errors,
    };

    const qaOut = path.join(epDir, `qa_${plat}.json`);
    fs.writeFileSync(qaOut, JSON.stringify(report, null, 2));

    console.log(`\n=== QA [${plat}] ===`);
    console.log(`SHA256: ${sha256}`);
    console.log(`Video: ${v.width}x${v.height} @ ${v.r_frame_rate}, ${v.pix_fmt} (${v.color_range}/${v.color_space}), ${v.duration}s`);
    console.log(`Audio: ${lufs} LUFS, Peak ${peak} dBFS`);
    console.log(`Max freeze: ${maxFreeze}s`);
    if (errors.length > 0) {
      console.error("FAIL:", errors.join(" | "));
      hasError = true;
    } else {
      console.log("PASS ✅");
    }
  }

  if (hasError) process.exit(1);
}

main();
