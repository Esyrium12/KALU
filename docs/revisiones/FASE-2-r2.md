# Revisión FASE-2, ronda 2

- **Entrega:** `docs/entregas/FASE-2-r2.md`, commit `1996d2a`.
- **Revisó:** Claude, el 2027-01-02. Renderizó los dos videos en otra PC, los midió, miró el de Instagram cuadro por cuadro en una hoja y abrió las fuentes 2 y 5. La voz y la música no se juzgaron de oído.
- **Resultado: MUCHO MEJOR, CON AJUSTES FINALES.** Identidad, colores y tipo de dibujo quedan como están.

## Qué quedó bien
- 1080×1920, 30 fps, `yuv420p` limitado, 30,43 y 30,30 s, −14,7 LUFS, pico −1,2 dBFS. Sin imágenes congeladas.
- Gancho, título y subtítulo ya no se pisan. La mecha y el tarugo comparten eje. Las aletas tocan la pared. El ladrillo hueco es hueco.
- Las medidas de mecha y tornillo del tarugo de 8 están en las fuentes 2 y 5.

## Ajustes que frenan

| # | Dónde | Problema | Cómo queda |
|---|---|---|---|
| 1 | `scripts/qa.mjs`, líneas 186 a 216 | El control de superposiciones compara **coordenadas escritas a mano**, no lo que se dibuja. Da ✅ aunque en pantalla se pisen. | Medir las cajas reales en el render (`getBoundingClientRect` de cada elemento marcado, exportado por cuadro) y comparar esas. Probarlo: correr un texto a propósito tiene que hacerlo fallar. |
| 2 | Escenas 3, 4, 5, 6 y 8 | La entrega dice 5 composiciones distintas, pero siguen siendo la misma pared a la izquierda, del mismo tamaño, con una pieza a la derecha. Sin textos se confunden. | Escena 3: el agujero a pantalla llena con el polvo en primer plano. Escena 5: mecha y tarugo **uno sobre otro, grandes, con una cota de 8 mm que mide a los dos**, y después entran. Escena 6: mirar el agujero de frente mientras sale el polvo. Las 4 y 8 pueden seguir en corte. |
| 3 | Escena 7 | El tarugo es una mancha naranja que parece una llama. No se ve cómo traba. | Dibujar el tarugo gris con sus aletas abiertas detrás del tabique, apretando contra él. |
| 4 | Subtítulos | Siguen uniendo frases a través de una coma: «NÚMERO TARUGO», «OCHO MECHA». «REAL NO EXPANDE» junta dos ideas. Quedan restos: «CEDIENDO CON / EL». | Cortar en coma y en dos puntos, y nunca terminar en artículo o preposición: «TARUGO OCHO» · «MECHA DE OCHO MILÍMETROS» · «SIN FRICCIÓN REAL» · «NO EXPANDE» · «CON EL PESO». |
| 5 | Escena 5 | «8 MM = 8 MM» se parte en dos líneas y repite la etiqueta de abajo. | Sacarla: la reemplaza la cota del punto 2. |
| 6 | Escena 2 y `fuentes.md` | «O movés el taladro» no tiene respaldo, y la oración atribuida a la fuente 5 no está en esa página. | Voz: «Si la mecha es más grande que el tarugo, gira y nunca ajusta.» La respalda la fuente 5, «Los errores más comunes», punto 1. Corregir la tabla y volver a comprobar todas las citas. |

## Ajustes menores

| # | Dónde | Cómo queda |
|---|---|---|
| 7 | Escena 1 | La pared queda pegada al gancho y cruza la línea del piso. Dejar 24 px de aire y terminar la pared en la línea. |
| 8 | Escena 4 | Sumar la fuente 5, punto 2 de errores, para «termina cediendo con el peso». |
| 9 | Repo | `qa_*.json` se reescribe en cada render con otro SHA256: dejarlo solo en la entrega o fuera del control de versiones. |

## Cómo seguir
1. Misma rama. Primero la hoja de escenas **sin textos**: si dos se confunden, se corrigen antes de renderizar.
2. Render de los dos videos, `qa.mjs` en verde y prueba de que falla cuando debe.
3. Entregar `docs/entregas/FASE-2-r3.md` y frenar. Lo mira el Owner y decide.

`publicar=false`. No borrar el generador viejo.
