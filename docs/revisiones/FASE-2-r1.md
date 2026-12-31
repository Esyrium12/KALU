# Revisión FASE-2, ronda 1

- **Entrega:** `docs/entregas/FASE-2.md`, commit `e382801`.
- **Revisó:** Claude, el 2026-12-31. Los dos videos se renderizaron en otra PC con el comando de la entrega y se midieron. El de Instagram se miró cada medio segundo. Las 6 fuentes se abrieron. La voz y la música no se juzgaron de oído.
- **Resultado: CORRECCIONES.** El motor funciona y el estilo es el pedido. Fallan un dato, los subtítulos, el audio final y la variedad de escenas.

## Qué está bien
- El comando único funciona en otra PC, y los tiempos por palabra salieron idénticos. TypeScript sin errores.
- 1080×1920, 30 fps, 30,77 y 30,63 s, −14,8 LUFS. Ninguna escena pasa de 4 s.
- Los 10 ajustes de la guía van en el primer commit. El generador viejo sigue intacto.
- Marca, colores, contraste y tamaño de texto correctos. El gancho se entiende sin sonido.
- Fuentes reales. La medida de mecha y de tornillo para el tarugo de 8 está respaldada (fuentes 3 y 5).

## Correcciones que frenan

| # | Dónde | Problema | Cómo queda |
|---|---|---|---|
| 1 | Escena 7 y `fuentes.md` | **Cita falsa.** La fuente 5 no dice «ladrillo hueco sin percutor»: para hormigón, ladrillo y cerámica indica widia **con taladro percutor**. La fuente 2 tampoco habla de percusión en ladrillo hueco. | Buscar una fuente de fabricante que lo diga y citar la oración, o cambiar la escena. La fuente 5 sí respalda esto: en ladrillo hueco va un tarugo universal o uno largo que trabe en las paredes del ladrillo. |
| 2 | Subtítulos | Los bloques **mezclan el final de una frase con el comienzo de la siguiente**: «QUEDA FLOJO ADEMÁS», «LA PARED SIN», «PESO USÁ MECHA», «TABIQUE ELEGÍ TORNILLO». Además, «no expande» se parte y en pantalla se lee «EXPANDE Y TERMINA», que dice lo contrario. | Cortar siempre en el fin de escena y en cada signo de puntuación. No separar «no» de su verbo ni un número de su unidad. No dejar palabras sueltas como «EL» o «Y» al final. |
| 3 | Audio final | El pico del MP4 da **−0,1 dBFS** (Instagram) y **−0,5 dBFS** (YouTube) en esta PC; el máximo es −1,0. La mezcla sale bien (−1,2), pero `render.mjs` la vuelve a comprimir al unirla con el video. | En la unión, `-c:a copy`. Medir el pico sobre el **MP4 final**. |
| 4 | Exportación | Sale en `yuvj420p` (rango completo). La revisión anterior pedía `yuv420p` y la tabla lo marca con ✅. | `yuv420p`, rango limitado, BT.709. Un criterio que no se cumple no lleva ✅. |
| 5 | Escenas 1 a 8 | Las 8 son la misma pared, en el mismo lugar y del mismo tamaño. Sin leer, casi no se distinguen. La tercera parte de abajo queda vacía. | Mínimo 4 composiciones distintas: pared completa con el estante, detalle del agujero a pantalla llena, tarugo y mecha lado a lado con su medida, y pared en corte. Usar el alto útil hasta `y: 1520`. |
| 6 | Escena 7 | Dice «ladrillo hueco» y dibuja un **ladrillo macizo**. | Dibujar las cámaras huecas y sus tabiques. |
| 7 | Escena 7 | La etiqueta azul ocupa dos líneas y el subtítulo la pisa. | Una línea y separación de 24 px o más. |
| 8 | Cierre (desde 27,8 s) | La imagen queda **congelada unos 3 s**. El máximo es 1 s. | Movimiento con sentido: resaltar A y B cuando se los nombra, o el tarugo que queda firme. |

## Correcciones menores

| # | Dónde | Problema | Cómo queda |
|---|---|---|---|
| 9 | Escena 5 | La mecha entra corrida, encima del ladrillo, y el agujero ya está hecho. No se ve que mecha y tarugo miden lo mismo. | Mecha centrada que abre el agujero al avanzar. Después entra el tarugo, justo. |
| 10 | Escena 3 | La lupa no amplía nada y la capa de polvo casi no se ve. | Dentro de la lupa, el detalle agrandado: ladrillo, polvo y tarugo. |
| 11 | Escena 8 | El tarugo se abre, pero no llega a tocar la pared. | Las aletas aprietan contra el ladrillo. |
| 12 | Escena 6 | La voz dice «soplá y cepillá» y no hay cepillo. | Mostrar el cepillo, o decir solo «soplá». |
| 13 | De 0 a 3 s | «SE SALE SOLO» queda pegado al gancho. A los 2,7 s el gancho tapa la pared de la escena 2. | Sin título de escena mientras está el gancho. La escena 2 entra más abajo hasta que se va. |
| 14 | Fuente 1 | Habla de anclaje **químico**, no de tarugo plástico. | Para la capa de polvo, usar las fuentes 4 y 6, que hablan de tarugos. |
| 15 | Control | No hay un control automático. | `scripts/qa.mjs` que falle por pico, formato de píxel, imagen quieta más de 1 s, escena de más de 4 s, textos superpuestos o URL caída. Que escriba las mediciones y el SHA256 del MP4 final. |

## Cómo seguir
1. Misma rama, `ag/kalu-fase-2`.
2. Primero `fuentes.md`: una tabla con cada frase del guion y la oración textual corta que la respalda.
3. Después, el guion gráfico con las composiciones nuevas, y una hoja con una imagen por escena. **Tapá los textos: si dos escenas se confunden, se corrigen.**
4. Render de los dos videos, `docs/entregas/FASE-2-r2.md`, y frenar.

Es la primera de dos rondas como máximo. `publicar=false`. No borrar el generador viejo.
