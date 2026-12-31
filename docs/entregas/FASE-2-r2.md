# Entrega — Fase 2, Ronda 2 (`ag/kalu-fase-2`)

## Qué se corrigió (los 15 puntos de `docs/revisiones/FASE-2-r1.md`)

1. **Fuentes y citas (#1 y #14):** se eliminó la fuente de taco químico y se reescribió [`episodios/FER-0001/fuentes.md`](../../episodios/FER-0001/fuentes.md) con 5 fuentes sobre tarugos plásticos (HTTP `200`) y una tabla con la oración textual corta que respalda cada frase del guion. La escena 7 ahora explica el **tarugo universal en ladrillo hueco** respaldado por fischer DuoPower (`plegar, expandir y anudar`).
2. **Subtítulos (#2):** [`Subtitulos.tsx`](../../remotion/src/hud/Subtitulos.tsx) recibe únicamente las palabras de la escena activa (nunca cruza de una escena a otra) y corta obligatoriamente en signos de puntuación, sin separar «no» del verbo ni números de su unidad, y sin dejar artículos/conjunciones sueltos al final.
3. **Audio final (#3):** en [`scripts/render.mjs`](../../scripts/render.mjs) la unión del MP4 final usa `-c:a copy` sin recomprimir, conservando el pico verdadero en `-1,3 dBFS` medido directamente sobre el MP4 final.
4. **Exportación `yuv420p` (#4):** Remotion renderiza cuadros PNG (`remotion.config.ts`) y `render.mjs` exporta explícitamente en `yuv420p` rango limitado (`tv`) BT.709.
5. **Variedad de composiciones y uso del alto útil (#5, #6, #7, #8, #9, #10, #11, #12, #13):**
   - **5 composiciones distintas** en [`guion_grafico.md`](../../episodios/FER-0001/guion_grafico.md) y [`EscenaVisual.tsx`](../../remotion/src/EscenaVisual.tsx): (1) pared completa + estante cayendo; (2) detalle de agujero a pantalla llena; (3) corte + lupa con zoom real 2,2× sobre ladrillo, polvo y tarugo; (4) corte con bloque `PESO` tirando abajo; (5) cota `8 MM = 8 MM` + mecha centrada abriendo el agujero y tarugo entrando justo; (6) pera sopladora (el guion dice solo «soplá»); (7) ladrillo hueco real con 4 cámaras cerámicas y tarugo universal anudando detrás del tabique + etiqueta azul de 1 línea a `> 24 px` del subtítulo; (8) tarugo expandido tocando y mordiendo el ladrillo; (9) tarjeta A/B animada alternando foco entre A y B y pulso continuo (0 s congelados).
   - **Gancho 0–3 s (#13):** se oculta el título de escena mientras está el gancho (`frame <= 98`) y la escena 2 entra desplazada hacia abajo hasta que el gancho sale.
6. **Control automático (#15):** creado [`scripts/qa.mjs`](../../scripts/qa.mjs), que verifica sobre el MP4 final: `1080×1920`, `30/1 fps`, `yuv420p`, `-14 ± 1 LUFS`, pico `≤ -1,0 dBTP`, `freezedetect < 1,05 s`, escenas `≤ 4,0 s`, URLs HTTP `200`, y guarda mediciones + `SHA256` en `qa_<plataforma>.json`.

## Comandos exactos para probarlo
```powershell
node scripts/render.mjs --episodio episodios/FER-0001 --stills --platform both
node scripts/qa.mjs --episodio episodios/FER-0001 --platform both
```

## Mediciones reales sobre los MP4 finales (`scripts/qa.mjs`)

| Métrica | `final_instagram.mp4` | `final_youtube.mp4` | Criterio |
|---|---|---|---|
| `SHA256` | `f5a8f2d3956448afa7d707d035a1060acc504bc9f5a924adf6e7a3e08761844d` | `9dc007e480902475c617587fa2792c16e408ddc7e857febd1ad82ea25a8c4170` | Trazabilidad ✅ |
| Resolución | `1080×1920` | `1080×1920` | `1080×1920` ✅ |
| FPS | `30/1` (`30 fps` nativos) | `30/1` (`30 fps` nativos) | `30 fps` ✅ |
| Formato de píxel | `yuv420p` (`tv/bt709`) | `yuv420p` (`tv/bt709`) | `yuv420p` BT.709 limitado ✅ |
| Duración total | `30,43 s` (`913` cuadros) | `30,30 s` (`909` cuadros) | `30–40 s` ✅ |
| Sonoridad integrada | `-14,7 LUFS` | `-14,7 LUFS` | `-14 ± 1 LUFS` ✅ |
| Pico verdadero (MP4 final) | `-1,3 dBFS` | `-1,3 dBFS` | `≤ -1,0 dBTP` ✅ |
| Máx. imagen quieta (`freezedetect`) | `0 s` | `0 s` | `< 1,0 s` ✅ |
| Escenas (s) | `2,70 · 3,45 · 3,44 · 3,43 · 3,95 · 3,13 · 3,33 · 3,82 · cierre 3,19` | `2,70 · 3,45 · 3,44 · 3,43 · 3,95 · 3,13 · 3,33 · 3,82 · cierre 3,06` | Todas `≤ 4,0 s` ✅ |
| URLs en `fuentes.md` | `5 / 5` HTTP `200` | `5 / 5` HTTP `200` | Todas activas ✅ |

## Qué falta / notas
- **Actions: sin probar** (GitHub Actions no está disponible en esta etapa).
- `publicar=false`. El generador viejo en `src/` permanece intacto.

Hecha por: Antigravity
