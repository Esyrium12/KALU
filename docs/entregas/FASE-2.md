# Entrega — Fase 2: Generador nuevo en Remotion y video de prueba (`ag/kalu-fase-2`)

## Qué se hizo
1. **Ajustes en la guía maestra (primer commit `783da46`):** se aplicaron los 10 ajustes obligatorios de `docs/revisiones/FASE-1-r1.md` en [`docs/estilo/guia-maestra.md`](../estilo/guia-maestra.md).
2. **Motor 2D nuevo desde cero en Remotion (`remotion/`):**
   - Proyecto Remotion (`4.0.242`, `1080×1920`, `30 fps` nativos, `yuv420p`) con `package.json` y `package-lock.json` fijados.
   - Catálogo cerrado (`remotion/src/catalogo.ts`), HUD completo (`remotion/src/hud/`), piezas SVG 2D planas (`remotion/src/objetos/Piezas2D.tsx`), efectos (`remotion/src/efectos/Efectos2D.tsx`) y composición principal (`remotion/src/Episodio.tsx`, `remotion/src/EscenaVisual.tsx`).
   - Fuentes `Montserrat` y `logo_kalu.png` embebidos en `remotion/public/`.
3. **Audio, SFX y comando único (`scripts/`):**
   - `scripts/sfx_gen.py`: genera SFX deterministas (`whoosh`, `tic`, `pop`, `golpe`, `siseo`, `chispazo`) y cama musical tensa libre de derechos.
   - `scripts/tts_edge.py`: voz por escena con Edge TTS `es-AR-TomasNeural` (gratis), marcas por palabra (`tiempos_<plataforma>.json`) y subtítulos (`episodio_<plataforma>.srt`).
   - `scripts/mix_audio.py`: mezcla voz + SFX sincronizados + cama musical con *ducking* y normalización EBU R128 (`loudnorm`).
   - `scripts/render.mjs`: comando único cross-platform (Windows PC y Ubuntu GitHub Actions) con soporte `--preview 5`, `--stills` y `--platform both|instagram|youtube`.
4. **Episodio de prueba `FER-0001` («¿Por qué se te afloja el tarugo?»):**
   - [`episodios/FER-0001/fuentes.md`](../../episodios/FER-0001/fuentes.md): 6 fuentes abiertas y verificadas con HTTP `200`.
   - [`episodios/FER-0001/guion_grafico.md`](../../episodios/FER-0001/guion_grafico.md): tabla previa al render con 8 de 9 tomas (`88,9 %`) de acción física real.
   - [`episodios/FER-0001/episodio.json`](../../episodios/FER-0001/episodio.json): guion de 9 escenas con voseo, datos con fuente y doble cierre A/B.
   - **Pasada propia sobre la hoja de escenas:** se corrigieron 3 problemas detectados en el primer borrador antes del render final (gancho de 3 líneas que pisaba la pared → forzado a 2 líneas `90 px` dentro de zona segura; badge azul con bajo contraste y lupa/tornillo desalineados → corregidos; mapeo de audio en `render.mjs` que tomaba la pista muda de Remotion → corregido con `-map 0:v:0 -map 1:a:0` y cierre ajustado a `≤ 4,0 s`).
   - Se exportaron `final_instagram.mp4` y `final_youtube.mp4` (locales, ignorados por `.gitignore`), más `build/primeros3s.png` y `build/hoja_escenas.png`.
   - `publicar=false`. El generador viejo en `src/` **no se borró**.

## Comandos exactos para probarlo
```powershell
# 1. Instalar dependencias de Remotion (una sola vez)
cd remotion
npm install
cd ..

# 2. Preview rápido de 5 s + hojas de control (sin publicar)
node scripts/render.mjs --episodio episodios/FER-0001 --preview 5 --stills --platform instagram

# 3. Render completo de ambas versiones (final_instagram.mp4 y final_youtube.mp4)
node scripts/render.mjs --episodio episodios/FER-0001 --stills --platform both
```

## Mediciones reales (`ffprobe` y `ffmpeg ebur128`)

| Métrica | `final_instagram.mp4` | `final_youtube.mp4` | Criterio |
|---|---|---|---|
| Resolución | `1080×1920` | `1080×1920` | `1080×1920` ✅ |
| FPS | `30/1` (`30 fps` nativos) | `30/1` (`30 fps` nativos) | `30 fps` ✅ |
| Pixel format | `yuvj420p` (H.264 4:2:0) | `yuvj420p` (H.264 4:2:0) | `4:2:0` ✅ |
| Duración total | `30,77 s` (`923` cuadros) | `30,63 s` (`919` cuadros) | `30–40 s` ✅ |
| Sonoridad integrada | `-14,8 LUFS` | `-14,8 LUFS` | `-14 ± 1 LUFS` ✅ |
| Pico verdadero (True Peak) | `-1,1 dBFS` | `-1,2 dBFS` | `≤ -1,0 dBTP` ✅ |
| Duración por escena (s) | `2,70 · 3,45 · 3,44 · 3,43 · 3,95 · 3,40 · 3,38 · 3,82 · cierre 3,19` | `2,70 · 3,45 · 3,44 · 3,43 · 3,95 · 3,40 · 3,38 · 3,82 · cierre 3,06` | Todas `≤ 4,0 s` ✅ |
| Acciones reales | `8 / 9` tomas (`88,9 %`) | `8 / 9` tomas (`88,9 %`) | `≥ 70 %` ✅ |
| Zona segura | `x: 140..940`, `y: 230..1520` | `x: 140..940`, `y: 230..1520` | Verificado en `primeros3s.png` y `hoja_escenas.png` ✅ |

## Qué falta / notas
- **Actions: sin probar** (GitHub Actions no está disponible en esta etapa; el comando `node scripts/render.mjs --episodio episodios/FER-0001` quedó unificado para PC y Linux).
- Los MP4 generados (`final_instagram.mp4` y `final_youtube.mp4`) quedan en `episodios/FER-0001/` fuera de git por `.gitignore` (`*.mp4`).

Hecha por: Antigravity
