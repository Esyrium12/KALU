#!/usr/bin/env node
/**
 * Comando único de render para PC (Windows) y GitHub Actions (Ubuntu).
 * Uso:
 *   node scripts/render.mjs --episodio episodios/FER-0001
 *   node scripts/render.mjs --episodio episodios/FER-0001 --preview 5
 *   node scripts/render.mjs --episodio episodios/FER-0001 --stills
 *   node scripts/render.mjs --episodio episodios/FER-0001 --platform instagram
 */
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT = path.resolve(__dirname, "..");
const REMOTION_DIR = path.join(ROOT, "remotion");
const IS_WIN = process.platform === "win32";
const PYTHON = process.env.PYTHON_BIN || "python";

function parseArgs(argv) {
  const args = {
    episodio: "",
    preview: 0,
    stills: false,
    platform: "both",
  };
  for (let i = 2; i < argv.length; i++) {
    const a = argv[i];
    if (a === "--episodio" && argv[i + 1]) {
      args.episodio = argv[++i];
    } else if (a === "--preview" && argv[i + 1]) {
      args.preview = Number(argv[++i]) || 5;
    } else if (a === "--stills") {
      args.stills = true;
    } else if (a === "--platform" && argv[i + 1]) {
      args.platform = argv[++i];
    }
  }
  if (!args.episodio) {
    console.error("Uso: node scripts/render.mjs --episodio <ruta>");
    process.exit(1);
  }
  return args;
}

function run(cmd, cmdArgs, cwd = ROOT) {
  execFileSync(cmd, cmdArgs, {
    cwd,
    stdio: "inherit",
    shell: IS_WIN && (cmd.endsWith(".cmd") || cmd === "npx"),
  });
}

function findBrowserExecutable() {
  if (process.env.REMOTION_BROWSER_EXECUTABLE) {
    return process.env.REMOTION_BROWSER_EXECUTABLE;
  }
  if (!IS_WIN) return null;

  const candidates = [
    "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
    "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
  ];
  const pwRoot = path.join(process.env.LOCALAPPDATA || "", "ms-playwright");
  if (fs.existsSync(pwRoot)) {
    const dirs = fs
      .readdirSync(pwRoot)
      .filter((d) => d.startsWith("chromium-"))
      .sort()
      .reverse();
    for (const d of dirs) {
      candidates.unshift(path.join(pwRoot, d, "chrome-win64", "chrome.exe"));
    }
  }
  return candidates.find((p) => fs.existsSync(p)) || null;
}

const BROWSER_EXE = findBrowserExecutable();

function remotionCli(subArgs) {
  const npxCmd = IS_WIN ? "npx.cmd" : "npx";
  const extra = BROWSER_EXE ? [`--browser-executable=${BROWSER_EXE}`] : [];
  run(npxCmd, ["remotion", ...subArgs, ...extra], REMOTION_DIR);
}

function main() {
  const opts = parseArgs(process.argv);
  const epDir = path.resolve(ROOT, opts.episodio);
  const epJsonPath = path.join(epDir, "episodio.json");
  if (!fs.existsSync(epJsonPath)) {
    console.error(`No existe ${epJsonPath}`);
    process.exit(1);
  }

  // 1. Generar SFX deterministas si faltan
  if (!fs.existsSync(path.join(REMOTION_DIR, "public/sfx/whoosh.wav"))) {
    run(PYTHON, [path.join(ROOT, "scripts/sfx_gen.py")]);
  }

  // 2. Generar voz Edge TTS y tiempos por palabra
  run(PYTHON, [
    path.join(ROOT, "scripts/tts_edge.py"),
    "--episodio",
    epDir,
    "--platform",
    opts.platform,
  ]);

  // 3. Mezclar audio a -14 LUFS
  run(PYTHON, [
    path.join(ROOT, "scripts/mix_audio.py"),
    "--episodio",
    epDir,
    "--platform",
    opts.platform,
  ]);

  const epData = JSON.parse(fs.readFileSync(epJsonPath, "utf8"));
  const platforms =
    opts.platform === "both" ? ["instagram", "youtube"] : [opts.platform];

  const buildDir = path.join(epDir, "build");
  fs.mkdirSync(buildDir, { recursive: true });

  // Stills por escena + primeros 3s (sobre instagram)
  if (opts.stills) {
    const tiemposIg = JSON.parse(
      fs.readFileSync(path.join(epDir, "tiempos_instagram.json"), "utf8")
    );
    const propsFile = path.join(buildDir, "props_instagram.json");
    fs.writeFileSync(
      propsFile,
      JSON.stringify({ episodio: epData, tiempos: tiemposIg, platform: "instagram" })
    );

    const frameFiles = [];
    for (const esc of tiemposIg.escenas) {
      const midFrame = Math.min(
        esc.endFrame - 1,
        Math.round(esc.startFrame + (esc.endFrame - esc.startFrame) * 0.55)
      );
      const outPng = path.join(buildDir, `escena_${esc.n}.png`);
      remotionCli([
        "still",
        "src/index.ts",
        "Episodio",
        outPng,
        `--frame=${midFrame}`,
        `--props=${propsFile}`,
      ]);
      frameFiles.push(outPng);
    }
    const cierreMid = Math.round(
      tiemposIg.cierre.startFrame +
        (tiemposIg.cierre.endFrame - tiemposIg.cierre.startFrame) * 0.5
    );
    const cierrePng = path.join(buildDir, "escena_8_cierre.png");
    remotionCli([
      "still",
      "src/index.ts",
      "Episodio",
      cierrePng,
      `--frame=${cierreMid}`,
      `--props=${propsFile}`,
    ]);
    frameFiles.push(cierrePng);

    // Primeros 3 s: 0.3 s (f9), 1.5 s (f45), 2.8 s (f84)
    const p3Frames = [9, 45, 84];
    const p3Files = [];
    for (const f of p3Frames) {
      const pPng = path.join(buildDir, `p3_${f}.png`);
      remotionCli([
        "still",
        "src/index.ts",
        "Episodio",
        pPng,
        `--frame=${f}`,
        `--props=${propsFile}`,
      ]);
      p3Files.push(pPng);
    }
    run("ffmpeg", [
      "-y",
      "-v",
      "error",
      ...p3Files.flatMap((p) => ["-i", p]),
      "-filter_complex",
      "hstack=inputs=3,scale=1620:-1",
      path.join(buildDir, "primeros3s.png"),
    ]);

    // Hoja de contacto 3x3 con hasta 9 escenas
    const nStills = frameFiles.length;
    const cols = nStills <= 8 ? 4 : 3;
    const layoutCoords = frameFiles.map((_, idx) => {
      const c = idx % cols;
      const r = Math.floor(idx / cols);
      const xExpr = c === 0 ? "0" : Array.from({ length: c }, (__, k) => `w${k}`).join("+");
      const yExpr = r === 0 ? "0" : Array.from({ length: r }, (__, k) => `h${k * cols}`).join("+");
      return `${xExpr}_${yExpr}`;
    });
    run("ffmpeg", [
      "-y",
      "-v",
      "error",
      ...frameFiles.flatMap((p) => ["-i", p]),
      "-filter_complex",
      `xstack=inputs=${nStills}:layout=${layoutCoords.join("|")},scale=1920:-1`,
      path.join(buildDir, "hoja_escenas.png"),
    ]);
    // Hoja de escenas SIN TEXTOS (para verificar que ninguna escena se confunda)
    const propsNoTextFile = path.join(buildDir, "props_instagram_notext.json");
    fs.writeFileSync(
      propsNoTextFile,
      JSON.stringify({ episodio: epData, tiempos: tiemposIg, platform: "instagram", noText: true })
    );
    const noTextFiles = [];
    for (const esc of tiemposIg.escenas) {
      const f =
        esc.n === 5
          ? Math.min(esc.endFrame - 1, esc.startFrame + 24)
          : Math.min(esc.endFrame - 1, Math.round(esc.startFrame + (esc.endFrame - esc.startFrame) * 0.55));
      const outPng = path.join(buildDir, `notext_${esc.n}.png`);
      remotionCli([
        "still",
        "src/index.ts",
        "Episodio",
        outPng,
        `--frame=${f}`,
        `--props=${propsNoTextFile}`,
      ]);
      noTextFiles.push(outPng);
    }
    noTextFiles.push(cierrePng);
    run("ffmpeg", [
      "-y",
      "-v",
      "error",
      ...noTextFiles.flatMap((p) => ["-i", p]),
      "-filter_complex",
      `xstack=inputs=${noTextFiles.length}:layout=${layoutCoords.join("|")},scale=1920:-1`,
      path.join(buildDir, "hoja_escenas_sin_textos.png"),
    ]);

    console.log("Stills generados: build/primeros3s.png, build/hoja_escenas.png y build/hoja_escenas_sin_textos.png");
  }

  for (const plat of platforms) {
    const tiempos = JSON.parse(
      fs.readFileSync(path.join(epDir, `tiempos_${plat}.json`), "utf8")
    );
    const propsFile = path.join(buildDir, `props_${plat}.json`);
    fs.writeFileSync(
      propsFile,
      JSON.stringify({ episodio: epData, tiempos, platform: plat })
    );

    const silentMp4 = path.join(buildDir, `video_${plat}_silent.mp4`);
    const renderArgs = [
      "render",
      "src/index.ts",
      "Episodio",
      silentMp4,
      `--props=${propsFile}`,
      "--codec=h264",
      "--pixel-format=yuv420p",
    ];
    if (opts.preview > 0) {
      const maxF = Math.min(tiempos.totalFrames - 1, Math.round(opts.preview * 30) - 1);
      renderArgs.push(`--frames=0-${maxF}`);
    }

    const t0 = Date.now();
    remotionCli(renderArgs);
    const elapsed = ((Date.now() - t0) / 1000).toFixed(1);

    const outName = opts.preview > 0 ? `preview_${opts.preview}s_${plat}.mp4` : `final_${plat}.mp4`;
    const outMp4 = path.join(epDir, outName);
    const audioPath = path.join(epDir, `audio_final_${plat}.m4a`);

    const muxArgs = [
      "-y",
      "-v",
      "error",
      "-i",
      silentMp4,
      "-i",
      audioPath,
      "-map",
      "0:v:0",
      "-map",
      "1:a:0",
      "-vf",
      "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
      "-c:v",
      "libx264",
      "-pix_fmt",
      "yuv420p",
      "-colorspace",
      "bt709",
      "-color_primaries",
      "bt709",
      "-color_trc",
      "bt709",
      "-color_range",
      "tv",
      "-c:a",
      "copy",
      "-shortest",
      "-movflags",
      "+faststart",
      outMp4,
    ];
    run("ffmpeg", muxArgs);
    console.log(`[${plat}] Renderizado ${outName} en ${elapsed}s`);
  }
}

main();
