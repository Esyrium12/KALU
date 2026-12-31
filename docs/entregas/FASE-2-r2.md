# Entrega — Fase 2, Ronda 2 (`ag/kalu-fase-2`)

> En respuesta a [`docs/revisiones/FASE-2-r1-owner.md`](../revisiones/FASE-2-r1-owner.md) y [`docs/revisiones/FASE-2-r1.md`](../revisiones/FASE-2-r1.md).

## 1. Posiciones y superposiciones (pedido del Owner)

- **Franjas estrictas sin cruces:** en ningún cuadro (incluyendo entradas, salidas y transiciones) se cruzan `logo` (`y: 230..340`), `gancho` (`y: 348..545`, `frame <= 98`), `header` (`y: 230..385`, `frame > 98`), `dibujo` (`y: 568..1150` durante gancho / `y: 455..1125` después), `badge` (`y: 1165..1265`), `subtitulo` (`y: 1295..1495`) ni `cierre` (`y: 430..1080`). [`scripts/qa.mjs`](../../scripts/qa.mjs) verifica los 913 / 909 cuadros uno por uno y falla si hay cualquier cruce o salida de zona segura (`x: 140..940`, `y: 230..1520`).
- **Punto 13:** sin título de escena mientras está el gancho (`frame <= 98`); la escena 2 entra desplazada hacia abajo (`y: 570`) hasta que el gancho desaparece.
- **Punto 7:** etiqueta azul de escena 7 (`HUECO: TARUGO UNIVERSAL`) en una sola línea, a `≥ 30 px` arriba del subtítulo (`badge` max `y: 1265`, `subtitulo` `y: 1295`).
- **Punto 9:** en escena 5, la mecha centrada (`y = 340 px` del contenedor) abre el agujero al avanzar y el tarugo entra en ese mismo eje (`y = 340 px`).
- **Punto 11:** en escena 8, las aletas del tarugo (`scale 1.24`, `expand = 1`) presionan directamente contra las paredes superior e inferior del ladrillo.
- **Punto 5:** 5 composiciones distintas usando todo el alto útil hasta `y = 1495`: pared completa con estante inclinado, detalle de agujero a pantalla llena, corte + lupa real `2,2×`, lado a lado `8 MM = 8 MM`, y ladrillo hueco con 4 cámaras cerámicas.

## 2. Lo que frenaba la publicación (puntos 1, 2, 3, 4, 6 y 8)

- **Punto 1 y 14:** [`episodios/FER-0001/fuentes.md`](../../episodios/FER-0001/fuentes.md) reescrito con 5 fuentes sobre tarugos plásticos (`HTTP 200`) y tabla frase por frase con oración textual corta. Escena 7 respaldada por fischer DuoPower en ladrillo hueco.
- **Punto 2:** [`Subtitulos.tsx`](../../remotion/src/hud/Subtitulos.tsx) toma solo palabras de la escena activa, corta en puntuación y no separa «no» de su verbo ni números de su unidad.
- **Punto 3:** [`scripts/render.mjs`](../../scripts/render.mjs) une el audio con `-c:a copy` sin recomprimir; pico medido sobre el MP4 final: **`-1,3 dBFS`** (IG) y **`-1,4 dBFS`** (YT).
- **Punto 4:** exportación en `yuv420p` rango limitado (`tv`) BT.709.
- **Punto 6:** escena 7 dibuja ladrillo hueco con 4 cámaras cerámicas y tabiques (`LadrilloHuecoSVG`).
- **Punto 8:** tarjeta A/B del cierre alterna foco activo entre A y B con pulso continuo (`maxFreeze = 0 s`).

## 3. El resto (puntos 10, 12 y 15)

- **Punto 10:** lupa de escena 3 con `<clipPath>` y vista ampliada `2,2×` real de ladrillo, polvo y tarugo.
- **Punto 12:** escena 6 dice «soplá» y muestra pera sopladora expulsando el polvo.
- **Punto 15:** [`scripts/qa.mjs`](../../scripts/qa.mjs) valida video, audio final, `freezedetect`, escenas `≤ 4,0 s`, superposición cuadro por cuadro, URLs de `fuentes.md` y guarda mediciones + `SHA256` en [`qa_instagram.json`](../../episodios/FER-0001/qa_instagram.json) y [`qa_youtube.json`](../../episodios/FER-0001/qa_youtube.json).

## Hoja con una imagen por escena y primeros 3 s

- **Hoja de las 9 escenas:** ![Hoja de escenas FER-0001](../../episodios/FER-0001/build/hoja_escenas.png)
- **Primeros 3 segundos (`0,3 s · 1,5 s · 2,8 s`):** ![Primeros 3 segundos FER-0001](../../episodios/FER-0001/build/primeros3s.png)

## Mediciones reales sobre los MP4 finales (`scripts/qa.mjs`)

| Métrica | `final_instagram.mp4` | `final_youtube.mp4` | Criterio |
|---|---|---|---|
| `SHA256` | `6a50018bbbfc1709d5f0ecc55b336f7862a93d9661273a371f016861319b91d8` | `01a9559c21efc65ba7e7ed826e5f34145f392d29f134dd047a5fb194404bca3f` | Trazabilidad ✅ |
| Resolución | `1080×1920` | `1080×1920` | `1080×1920` ✅ |
| FPS | `30/1` (`30 fps` nativos) | `30/1` (`30 fps` nativos) | `30 fps` ✅ |
| Formato de píxel | `yuv420p` (`tv/bt709`) | `yuv420p` (`tv/bt709`) | `yuv420p` BT.709 limitado ✅ |
| Duración total | `30,43 s` (`913` cuadros) | `30,30 s` (`909` cuadros) | `30–40 s` ✅ |
| Sonoridad integrada | `-14,7 LUFS` | `-14,7 LUFS` | `-14 ± 1 LUFS` ✅ |
| Pico verdadero (MP4 final) | `-1,3 dBFS` | `-1,4 dBFS` | `≤ -1,0 dBTP` ✅ |
| Máx. imagen quieta (`freezedetect`) | `0 s` | `0 s` | `< 1,0 s` ✅ |
| Superposición de cajas | `0` cruces en `913` cuadros | `0` cruces en `909` cuadros | `0` cruces ✅ |
| Escenas (s) | `2,70 · 3,45 · 3,44 · 3,43 · 3,95 · 3,13 · 3,33 · 3,82 · cierre 3,19` | `2,70 · 3,45 · 3,44 · 3,43 · 3,95 · 3,13 · 3,33 · 3,82 · cierre 3,06` | Todas `≤ 4,0 s` ✅ |
| URLs en `fuentes.md` | `5 / 5` HTTP `200` | `5 / 5` HTTP `200` | Todas activas ✅ |

## Comandos exactos para probarlo
```powershell
node scripts/render.mjs --episodio episodios/FER-0001 --stills --platform both
node scripts/qa.mjs --episodio episodios/FER-0001 --platform both
```

- **Actions: sin probar** (GitHub Actions no está disponible en esta etapa).
- `publicar=false`. El generador viejo en `src/` permanece intacto.

Hecha por: Antigravity
