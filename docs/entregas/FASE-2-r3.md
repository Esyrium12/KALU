# Entrega — Fase 2, Ronda 3 (`ag/kalu-fase-2`)

> En respuesta a [`docs/revisiones/FASE-2-r2.md`](../revisiones/FASE-2-r2.md). Identidad, colores y estilo de dibujo sin cambios.

## Qué se aplicó (puntos 1 a 9)

1. **Medición real en Chromium (`scripts/qa.mjs`):**
   - [`scripts/qa.mjs`](../../scripts/qa.mjs) compila el bundle de Remotion, lo abre en Chromium headless a `1080×1920`, recorre `135` cuadros clave por plataforma (inicio, entrada, medio, fin de cada escena, gancho y cada palabra de subtítulo) y mide **`getBoundingClientRect()` reales** de cada `[data-qa]` (`logo`, `gancho`, `header`, `dibujo`, `badge`, `subtitulo`, `cierre`).
   - **Prueba de fallo:** se desplazó intencionalmente `Subtitulos` a `top: 1200` y se ejecutó `node scripts/qa.mjs --episodio episodios/FER-0001 --platform instagram`. Falló con código `1`:
     ```text
     FAIL: Frame 99: [badge] (140,1185-940,1253) se cruza con [subtitulo] (140,1200-940,1370)
     ```
   - Luego se restauró `top: 1295` y se re-renderizaron ambos MP4 finales con `qa.mjs` en verde (`PASS ✅`).
2. **Composiciones inconfundibles sin textos (`EscenaVisual.tsx` + `Piezas2D.tsx`):**
   - **Escena 3:** agujero a pantalla llena (`960 px` de ancho) en primer plano con capa gruesa de polvo naranja separando el tarugo de la pared.
   - **Escena 5:** mecha y tarugo grandes uno sobre otro con una cota vertical única de `8 MM` midiendo a ambos; luego entran centrados en el mismo eje (`y = 340 px`).
   - **Escena 6:** vista frontal del agujero (boca circular de frente) mientras la pera sopladora expulsa el polvo.
3. **Escena 7 (`TarugoUniversalSVG`):** tarugo gris (`#8B93A1` / `#AEB6C4`) con aletas abiertas apretando detrás del tabique del ladrillo hueco.
4. **Subtítulos (`tts_edge.py` + `Subtitulos.tsx`):** se preserva la puntuación original (`,`, `:`, `.`, `?`, `!`) en los `WordBoundary` de Edge TTS y `buildSmartChunks` corta en coma y dos puntos, sin dejar artículos/preposiciones sueltos al final ni separar números de su unidad.
5. **Escena 5 sin etiqueta redundante:** se quitó el badge `8 MM = MECHA 8 MM`, reemplazado por la cota de `8 MM`.
6. **Escena 2 y `fuentes.md`:** locución corregida a *«Si la mecha es más grande que el tarugo, gira y nunca ajusta.»*, respaldada por la fuente 5 (`calzavara.ar`, «Los errores más comunes», punto 1) con todas las citas recomprobadas.
7. **Escena 1:** `29 px` de aire entre el gancho (`bottom: 545`) y la pared (`top: 574`), terminando exacto en la línea de piso (`574 + 576 = 1150`).
8. **Escena 4 (`fuentes.md`):** se sumó la fuente 5, «Los errores más comunes», punto 2 (*«Tornillo demasiado finito o corto. El tarugo no se abre y se sale con el peso.»*).
9. **Repo limpio:** `qa_*.json` quitado del control de versiones (`git rm --cached` + `.gitignore`).

## Hojas de control y rutas

- **Hoja sin textos (9 escenas):** [`episodios/FER-0001/build/hoja_escenas_sin_textos.png`](../../episodios/FER-0001/build/hoja_escenas_sin_textos.png)
- **Hoja con textos (9 escenas):** [`episodios/FER-0001/build/hoja_escenas.png`](../../episodios/FER-0001/build/hoja_escenas.png)
- **Primeros 3 segundos (`0,3 s · 1,5 s · 2,8 s`):** [`episodios/FER-0001/build/primeros3s.png`](../../episodios/FER-0001/build/primeros3s.png)
- **Videos finales (locales, fuera de git):**
  - `episodios/FER-0001/final_instagram.mp4`
  - `episodios/FER-0001/final_youtube.mp4`

![Hoja sin textos FER-0001](../../episodios/FER-0001/build/hoja_escenas_sin_textos.png)

## Mediciones reales sobre los MP4 finales (`scripts/qa.mjs`)

| Métrica | `final_instagram.mp4` | `final_youtube.mp4` | Criterio |
|---|---|---|---|
| `SHA256` | `644a0937fa0c015fc38682535e320621f3e8704b617adbd0c717d12a224df2a5` | `28bbf5195e16d470514f3394ff3f98d715168856ae97975864c32feb82ae529a` | Trazabilidad ✅ |
| Resolución | `1080×1920` | `1080×1920` | `1080×1920` ✅ |
| FPS | `30/1` (`30 fps` nativos) | `30/1` (`30 fps` nativos) | `30 fps` ✅ |
| Formato de píxel | `yuv420p` (`tv/bt709`) | `yuv420p` (`tv/bt709`) | `yuv420p` BT.709 limitado ✅ |
| Duración total | `30,63 s` (`919` cuadros) | `30,50 s` (`915` cuadros) | `30–40 s` ✅ |
| Sonoridad integrada | `-14,8 LUFS` | `-14,8 LUFS` | `-14 ± 1 LUFS` ✅ |
| Pico verdadero (MP4 final) | `-1,3 dBFS` | `-1,3 dBFS` | `≤ -1,0 dBTP` ✅ |
| Máx. imagen quieta (`freezedetect`) | `0 s` | `0 s` | `< 1,0 s` ✅ |
| `getBoundingClientRect()` DOM | `0` cruces en `135` cuadros | `0` cruces en `135` cuadros | `0` cruces ✅ |
| Escenas (s) | `2,70 · 3,64 · 3,44 · 3,43 · 3,95 · 3,13 · 3,33 · 3,82 · cierre 3,19` | `2,70 · 3,64 · 3,44 · 3,43 · 3,95 · 3,13 · 3,33 · 3,82 · cierre 3,06` | Todas `≤ 4,0 s` ✅ |
| URLs en `fuentes.md` | `5 / 5` HTTP `200` | `5 / 5` HTTP `200` | Todas activas ✅ |

## Comandos exactos para probarlo
```powershell
node scripts/render.mjs --episodio episodios/FER-0001 --stills --platform both
node scripts/qa.mjs --episodio episodios/FER-0001 --platform both
```

- **Actions: sin probar** (GitHub Actions no está disponible en esta etapa).
- `publicar=false`. El generador viejo en `src/` permanece intacto. Sin servicios pagos.

Hecha por: Antigravity
