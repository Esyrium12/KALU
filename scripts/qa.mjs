#!/usr/bin/env node
/**
 * QA automático del MP4 final (Corrección #15 de FASE-2-r1.md + Punto 1 de FASE-2-r2.md).
 * Mide cajas REALES en el DOM renderizado con Chromium (`getBoundingClientRect()`),
 * verifica audio, formato de píxel, freezedetect, duración de escenas y URLs.
 */
import { execFileSync, spawnSync } from "node:child_process";
import crypto from "node:crypto";
import fs from "node:fs";
import http from "node:http";
import { createRequire } from "node:module";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT = path.resolve(__dirname, "..");
const REMOTION_DIR = path.join(ROOT, "remotion");
const IS_WIN = process.platform === "win32";
const require = createRequire(import.meta.url);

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

function findBrowserExecutable() {
  if (process.env.REMOTION_BROWSER_EXECUTABLE) return process.env.REMOTION_BROWSER_EXECUTABLE;
  if (!IS_WIN) return undefined;
  const candidates = [
    "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
    "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
  ];
  const pwRoot = path.join(process.env.LOCALAPPDATA || "", "ms-playwright");
  if (fs.existsSync(pwRoot)) {
    const dirs = fs.readdirSync(pwRoot).filter((d) => d.startsWith("chromium-")).sort().reverse();
    for (const d of dirs) candidates.unshift(path.join(pwRoot, d, "chrome-win64", "chrome.exe"));
  }
  return candidates.find((p) => fs.existsSync(p));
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
      "-v", "error",
      "-select_streams", "v:0",
      "-show_entries", "stream=width,height,r_frame_rate,avg_frame_rate,pix_fmt,color_range,color_space,nb_frames,duration",
      "-of", "json",
      mp4Path,
    ],
    { encoding: "utf8" }
  );
  return JSON.parse(out).streams[0];
}

function runFfmpegStderr(args) {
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

function startStaticServer(dir) {
  const mime = {
    ".html": "text/html",
    ".js": "application/javascript",
    ".css": "text/css",
    ".json": "application/json",
    ".png": "image/png",
    ".ttf": "font/ttf",
    ".wav": "audio/wav",
  };
  return new Promise((resolve) => {
    const server = http.createServer((req, res) => {
      const cleanUrl = (req.url || "/").split("?")[0];
      let filePath = path.join(dir, cleanUrl === "/" ? "index.html" : cleanUrl);
      if (!fs.existsSync(filePath) || fs.statSync(filePath).isDirectory()) {
        res.statusCode = 404;
        res.end("Not found");
        return;
      }
      const ext = path.extname(filePath);
      res.setHeader("Content-Type", mime[ext] || "application/octet-stream");
      fs.createReadStream(filePath).pipe(res);
    });
    server.listen(0, "127.0.0.1", () => {
      const addr = server.address();
      resolve({ server, port: addr.port });
    });
  });
}

async function measureDomOverlaps(bundleDir, epData, tiemposByPlatform) {
  const { openBrowser } = require(path.join(REMOTION_DIR, "node_modules/@remotion/renderer"));
  const { server, port } = await startStaticServer(bundleDir);
  const browserExecutable = findBrowserExecutable();
  const browser = await openBrowser("chrome", { browserExecutable });

  const overlapsByPlat = {};
  try {
    const page = await browser.newPage();
    page.sourceMapGetter = () => null;
    await page.setViewport({ width: 1080, height: 1920, deviceScaleFactor: 1 });
    await page.goto({
      url: `http://127.0.0.1:${port}/index.html?qa=1`,
      timeout: 15000,
      options: { waitUntil: "load" },
    });
    for (let t = 0; t < 40; t++) {
      const ready = await page.evaluate(() => typeof window.__qaSetState === "function");
      if (ready) break;
      await new Promise((r) => setTimeout(r, 150));
    }

    const rectsIntersect = (a, b) =>
      a.left < b.right && a.right > b.left && a.top < b.bottom && a.bottom > b.top;

    for (const [plat, tiempos] of Object.entries(tiemposByPlatform)) {
      const keyFrames = new Set([0, 9, 45, 84, 95, 98, 99]);
      for (const esc of [...tiempos.escenas, tiempos.cierre]) {
        keyFrames.add(esc.startFrame);
        keyFrames.add(Math.min(esc.endFrame - 1, esc.startFrame + 4));
        keyFrames.add(Math.round(esc.startFrame + (esc.endFrame - esc.startFrame) * 0.55));
        keyFrames.add(Math.max(esc.startFrame, esc.endFrame - 2));
        for (const p of esc.palabras || []) {
          keyFrames.add(Math.min(esc.endFrame - 1, p.startFrame + 1));
        }
      }

      const errors = [];
      const sortedFrames = [...keyFrames].sort((a, b) => a - b);

      for (const f of sortedFrames) {
        if (f < 0 || f >= tiempos.totalFrames) continue;
        const boxes = await page.evaluate(
          ({ frame, episodio, tiemposArg, platform }) => {
            window.__qaSetState(frame, { episodio, tiempos: tiemposArg, platform });
            return new Promise((resolve) => {
              requestAnimationFrame(() => {
                requestAnimationFrame(() => {
                  const els = [...document.querySelectorAll("[data-qa]")];
                  const measured = els.map((el) => {
                    const r = el.getBoundingClientRect();
                    return {
                      name: el.getAttribute("data-qa"),
                      left: Math.round(r.left),
                      top: Math.round(r.top),
                      right: Math.round(r.right),
                      bottom: Math.round(r.bottom),
                      width: Math.round(r.width),
                      height: Math.round(r.height),
                    };
                  });
                  resolve(measured);
                });
              });
            });
          },
          { frame: f, episodio: epData, tiemposArg: tiempos, platform: plat }
        );

        const textNames = new Set(["gancho", "header", "badge", "subtitulo", "cierre"]);
        for (const b of boxes) {
          if (b.width <= 0 || b.height <= 0) continue;
          if (textNames.has(b.name)) {
            if (b.left < 140 || b.right > 940 || b.top < 230 || b.bottom > 1520) {
              errors.push(
                `Frame ${f}: [${b.name}] fuera de zona segura (${b.left},${b.top})-(${b.right},${b.bottom})`
              );
            }
          }
        }

        for (let i = 0; i < boxes.length; i++) {
          for (let j = i + 1; j < boxes.length; j++) {
            const a = boxes[i];
            const b = boxes[j];
            if (a.width <= 0 || a.height <= 0 || b.width <= 0 || b.height <= 0) continue;
            if (rectsIntersect(a, b)) {
              errors.push(
                `Frame ${f}: [${a.name}] (${a.left},${a.top}-${a.right},${a.bottom}) se cruza con [${b.name}] (${b.left},${b.top}-${b.right},${b.bottom})`
              );
            }
          }
        }
        if (errors.length >= 5) break;
      }

      overlapsByPlat[plat] = { checkedFrames: sortedFrames.length, errors };
    }
  } finally {
    await browser.close();
    server.close();
  }
  return overlapsByPlat;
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

  console.log("Compilando bundle Remotion y midiendo getBoundingClientRect() reales en Chromium...");
  const { bundle } = require(path.join(REMOTION_DIR, "node_modules/@remotion/bundler"));
  const bundleDir = await bundle({
    entryPoint: path.join(REMOTION_DIR, "src/index.ts"),
    webpackOverride: (cfg) => cfg,
  });

  const tiemposByPlat = {};
  for (const plat of platforms) {
    tiemposByPlat[plat] = JSON.parse(
      fs.readFileSync(path.join(epDir, `tiempos_${plat}.json`), "utf8")
    );
  }
  const domResults = await measureDomOverlaps(bundleDir, ep, tiemposByPlat);

  for (const plat of platforms) {
    const mp4Path = path.join(epDir, `final_${plat}.mp4`);
    if (!fs.existsSync(mp4Path)) {
      console.error(`FAIL falta ${mp4Path}`);
      hasError = true;
      continue;
    }

    const v = probeVideo(mp4Path);
    const ebuStderr = runFfmpegStderr([
      "-i", mp4Path,
      "-af", "ebur128=peak=true",
      "-f", "null", "-",
    ]);
    const iMatches = [...ebuStderr.matchAll(/I:\s*(-?\d+(?:\.\d+)?)\s*LUFS/g)];
    const pMatches = [...ebuStderr.matchAll(/Peak:\s*(-?\d+(?:\.\d+)?)\s*dBFS/g)];
    const lufs = iMatches.length ? Number(iMatches[iMatches.length - 1][1]) : -99;
    const peak = pMatches.length ? Number(pMatches[pMatches.length - 1][1]) : 0;

    const freezeStderr = runFfmpegStderr([
      "-i", mp4Path,
      "-vf", "freezedetect=n=0.0005:d=1.05",
      "-f", "null", "-",
    ]);
    const freezeMatches = [...freezeStderr.matchAll(/freeze_duration:\s*(\d+(?:\.\d+)?)/g)];
    const maxFreeze = freezeMatches.length
      ? Math.max(...freezeMatches.map((m) => Number(m[1])))
      : 0;

    const tiempos = tiemposByPlat[plat];
    const sceneDurs = [...tiempos.escenas, tiempos.cierre].map((e) => ({
      n: e.n,
      dur: Number((e.endSec - e.startSec).toFixed(2)),
    }));
    const over4s = sceneDurs.filter((s) => s.dur > 4.0);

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
    errors.push(...domResults[plat].errors);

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
      domCheckedFrames: domResults[plat].checkedFrames,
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
    console.log(`Max freeze: ${maxFreeze}s | DOM frames medidos: ${domResults[plat].checkedFrames}`);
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
