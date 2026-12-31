# Revisión FASE-1, ronda 1

- **Entrega:** `docs/entregas/FASE-1.md`, commit `1880c98`.
- **Revisó:** Claude, el 2026-12-31. Revisión documental: no hay video que medir.
- **Resultado: APROBADO, con 10 ajustes.** Van como primer commit de la fase 2. No hace falta otra ronda.

## Qué se comprobó
- Marca, colores, tipografía y contacto coinciden con `brand/brand_config.json`.
- Zona segura, 30 fps, −14 LUFS, escena de 4 s, 70 % de acciones y cierres coinciden con `AGENTS.md` y el plan de cuentas.
- Solo se tocaron los dos archivos permitidos.
- Está bien haber avisado que faltaban las referencias en lugar de inventarlas.

## Antes de seguir
Las referencias están en `KALU-otra-PC.zip`, que se extrae en `C:\`. Tiene que existir `C:\Estudio\LEEME-KALU.md`. Leer completos `kalu.md`, `calidad-video.md` y `estilo.md`. **Si no están, frenar y avisar.**

## Ajustes obligatorios en `docs/estilo/guia-maestra.md`

| # | Sección | Qué falta o choca | Cómo queda |
|---|---|---|---|
| 1 | §4 | El gancho no tiene largo, tamaño ni permanencia. | Máximo **7 palabras y 2 líneas**, letra de **90 px o más**, visible desde el cuadro 0 hasta pasados los 3 s. Primera frase de la voz: máximo 10 palabras en 2,5 s o menos. |
| 2 | Nueva | Falta el estilo visual. | **2D plano vectorial**, 2 o 3 tonos por pieza, sin contorno negro grueso. Fondo en degradé `#181B22` a `#101218` con polvo al 10 %. Línea de piso. Un solo objeto protagonista, visto de costado. |
| 3 | §3 | «Mínimo 648 px de ancho o 1152 px de alto» deja pasar un objeto chico. | **60 % o más del alto** en los primeros 3 s (1152 px). Si el objeto es apaisado, 60 % o más del ancho y centrado. Después, 45 a 55 % del alto. Reemplaza al «35–40 %». |
| 4 | §1 y nueva | Faltan los tamaños de texto. | Subtítulos de **76 px**, Montserrat Black, mayúsculas, máximo 3 palabras. Título de **64 px** (mínimo 52), una línea, máximo 4 palabras. Datos de **40 px**. Etiqueta de escena de **36 px**. |
| 5 | §1 | No dice qué color de texto va sobre cada fondo. El blanco sobre naranja da un contraste de 3,0 y sobre dorado, 1,6. | Sobre naranja o dorado, texto **`#101218`** (6,2 y 11,5). Palabra clave en caja `#FF6100` con esquinas de 8 px. Datos: verde `#1FA34A`, rojo `#E53935`, azul `#3FA9F5`. |
| 6 | §4 | Faltan transiciones y animación de textos. | Texto: desliza 20 px y aparece en 8 cuadros. Palabra activa: escala 1,08. Definir tipo y duración en cuadros de cada transición, y el zoom de cámara. **Máximo 3 destellos por segundo.** |
| 7 | §4 | «Acción real» no está definida, y el «primer movimiento» acepta que algo rote o escale. | Cuentan perforar, cortar, enroscar, aflojarse, gotear o romperse. **No cuentan** aparecer, brillar ni girar en el lugar. Nada queda quieto más de 1 s. Cada efecto explica lo que dice la voz. |
| 8 | §2 y §4 | Falta la estructura del guion. | 30 a 40 s, **90 a 120 palabras**, 7 a 10 escenas. Orden: gancho, problema, por qué, consecuencia, solución, secreto de taller y cierre. Voseo, tono de vecino experto, unas 2,7 palabras por segundo. |
| 9 | §4 | Los sonidos no están asignados. | Whoosh en cambio de escena, tic en dato, chispazo con chispas, siseo con calor, golpe con sello y pop con tilde. |
| 10 | Nueva | Falta la lista de lo que no se copia. | De otros creadores se toma el ritmo y la estructura. No se copian guiones, personajes, música, logos ni imágenes. |

**Si hay choque:** la marca manda en colores (`#FF6100`, no `#FF6A1A`). La zona `x: 140–940`, `y: 230–1520` manda sobre los márgenes de 60 px de `kalu.md`. En los primeros 3 s manda el 60 %, y en los cierres, la versión por plataforma de §5.

El «Vigencia» de la guía vale recién con estos ajustes hechos.

## Para la fase 2
1. Rama `ag/kalu-fase-2`, creada **desde `ag/kalu-estilo`**, para que incluya la guía y esta revisión.
2. Generador nuevo en Remotion y un video: **«¿Por qué se te afloja el tarugo?»**, con voz Edge.
3. `fuentes.md` con 5 a 8 fuentes **abiertas y leídas**, con enlace que responda. Un dato sin fuente no va.
4. Guion gráfico en tabla antes de renderizar: tiempo, objeto, acción, qué cambia en pantalla, cámara y transición.
5. Prueba de 5 s y una imagen fija por escena en una sola hoja. Las escenas se tienen que distinguir sin leer el texto.
6. Pasada propia: anotar los 3 peores problemas de la hoja y corregirlos antes del render completo.
7. Exportar en `yuv420p`, con las dos versiones de cierre. `publicar=false`.
8. GitHub Actions no está disponible por ahora. Dejar el mismo comando listo y anotar «Actions: sin probar».
9. No borrar el generador viejo. Entregar `docs/entregas/FASE-2.md` y frenar.
