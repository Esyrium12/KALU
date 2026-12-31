# Guía Maestra de Estilo — Ferretería KALU

> **Vigencia:** Aprobada con los 10 ajustes de `docs/revisiones/FASE-1-r1.md` aplicados — Rama `ag/kalu-fase-2` (2026-12-31).  
> **Fuentes:** `AGENTS.md`, `docs/plan-cuentas-automatizadas.md`, `brand/brand_config.json`, `docs/ESTRATEGIA_INSTAGRAM.md`, `docs/REELS_ANIMADOS.md`, `docs/revisiones/FASE-1-r1.md`, y referencias de `OES-Studio-skill` (`kalu.md`, `calidad-video.md`, `estilo.md`).
>
> **Reglas de desempate (si hay choque entre documentos):**
> - Colores de marca: manda `brand/brand_config.json` (`#FF6100`, no `#FF6A1A`).
> - Zona segura: manda `x: 140–940`, `y: 230–1520` sobre los márgenes de `60 px` de `kalu.md`.
> - Primeros `3 s`: manda el `≥ 60 %` de tamaño del protagonista.
> - Cierres: manda la versión diferenciada por plataforma de la §6 (`final_instagram.mp4` y `final_youtube.mp4`), con duración `≤ 4,0 s`.

---

## 1. Identidad de marca, colores, contraste y tipografía

| Parámetro | Valor oficial | Fuente |
|---|---|---|
| Nombre | Ferretería KALU (`@ferreteria.kalu`) | `brand/brand_config.json` |
| Ubicación | Eldorado, Misiones, Argentina | `brand/brand_config.json` |
| Lema | «Tu consulta no molesta» | `brand/brand_config.json` |
| CTA principal | `CONSEGUILO EN FERRETERÍA KALU` / `Lo tenés en KALU` | `brand/brand_config.json`, `kalu.md` |
| WhatsApp | `3751-345909` | `brand/brand_config.json` |
| Precios | **Prohibidos** (`no_price_specs_only`, sin signos `$`) | `brand/brand_config.json`, `AGENTS.md` |
| Datos técnicos | Solo con fuente verificada en `fuentes.md` | `AGENTS.md`, `calidad-video.md` §E |

### Paleta de colores y contraste (`brand/brand_config.json` + ajuste #5)
- **Fondo:** degradé vertical de `#181B22` a `#101218` con partículas de polvo al `10 %` de opacidad.
- **Línea de piso:** `#8A8F98`, `3 px` de grosor, en `y = 1150 px`.
- **Naranja marca:** `#FF6100` (logo: `#FD6303`).
- **Dorado acento:** `#F5C518` (atenuado: `#D5AF22`).
- **Contraste obligatorio sobre naranja o dorado:** usar texto oscuro **`#101218`** (relación de contraste `6,2:1` sobre `#FF6100` y `11,5:1` sobre `#F5C518`). Nunca blanco sobre naranja o dorado.
- **Palabra clave en subtítulos:** caja `#FF6100` con esquinas redondeadas de `8 px` y texto `#101218`.
- **Badges de datos:**
  - Positivo: verde `#1FA34A`
  - Negativo / alerta: rojo `#E53935`
  - Dato técnico: azul con borde `#3FA9F5`
- **Texto principal sobre fondo oscuro:** `#FFFFFF` o `#F5F6F8`.

### Tipografía y tamaños (`brand/fonts/` + ajuste #4)
- Familia única: **Montserrat** (`Black`, `ExtraBold`, `Bold`, `SemiBold`, `Medium`).
- Sin emojis de color en renderers 2D; texto limpio de alto contraste.

| Elemento | Tamaño | Peso / estilo | Reglas |
|---|---|---|---|
| **Texto gancho (0–3 s)** | **`≥ 90 px`** | Montserrat Black, mayúsculas | Máx. `7` palabras y `2` líneas; visible desde cuadro `0` hasta pasados los `3,0 s` |
| **Subtítulos** | **`76 px`** | Montserrat Black, mayúsculas | Máx. `3` palabras por línea (hasta `2` líneas); `y ≈ 1320–1450 px` |
| **Título de escena** | **`64 px`** (mín. `52 px`) | Montserrat Black, mayúsculas | **1 sola línea**, máx. `4` palabras |
| **Datos / Badges** | **`40 px`** | Montserrat Bold, mayúsculas | Dentro de zona segura |
| **Etiqueta de escena** | **`36 px`** | Montserrat Bold, mayúsculas | Sobre caja `#FF6100` con texto `#101218` |
| **Logo** | Círculo **`110 px`** | Arriba a la derecha | Dentro de zona segura (`x ≤ 940`, `y ≥ 230`) |

### Términos prohibidos
- Nunca incluir: `fyh.distribuciones`, `3743457881`, `conciguelo`, `compustos`, precios ni números de teléfono personales.

---

## 2. Estilo visual (ajuste #2)

- **Técnica:** **2D plano vectorial (SVG)**, `2` a `3` tonos por pieza (base, sombra, brillo), sin contorno negro grueso. Metales en gris con franjas de brillo; cobre/dorado/bronce según material real.
- **Composición base:** un solo objeto protagonista centrado, visto de costado (perfil o corte transversal técnico), apoyado o actuando respecto a la línea de piso (`y = 1150 px`) o la superficie/pared correspondiente.
- **Sentido:** cada elemento visual que aparece debe explicar lo que dice la voz en ese momento. Prohibidas las formas decorativas vacías.

---

## 3. Especificaciones técnicas de video y audio

| Métrica | Valor obligatorio | Tolerancia / detalle |
|---|---|---|
| Resolución | `1080 × 1920` px | Vertical `9:16` |
| Velocidad de cuadros | **`30 fps` nativos** | **Prohibido** renderizar a 24 fps y duplicar cuadros |
| Códec de video | `H.264` (`yuv420p`) en `.mp4` | Compatible con Instagram Reels y YouTube Shorts |
| Códec de audio | `AAC` (`44100 Hz` o `48000 Hz`) | Estéreo o mono consistente |
| Duración total | **`30` a `40 s`** | Mínimo `30,0 s` (objetivo `30–40 s`) |
| Sonoridad integrada | **`-14,0 LUFS`** | Tolerancia `± 1,0 LUFS` (`-15,0` a `-13,0 LUFS`) |
| Pico verdadero (True Peak) | **`≤ -1,0 dBTP`** | Medido con `ffmpeg` (`ebur128`) |
| Nivel de música de fondo | `-12 dB` a `-22 dB` debajo de la voz | Con ducking automático al hablar |

### Voz y guion (ajuste #8)
- **Extensión del guion:** **`90` a `120` palabras**, **`7` a `10` escenas**, ritmo de locución **`~2,7 palabras/s`**.
- **Estructura narrativa (en orden):**
  1. **Gancho** (`0–3 s`)
  2. **Problema**
  3. **Por qué (física / mecánica)**
  4. **Consecuencia**
  5. **Solución**
  6. **Secreto de taller**
  7. **Cierre** (`≤ 4,0 s`)
- **Tono:** español rioplatense con **voseo**, tono de vecino experto, claro y directo.
- **Voz en borradores / Fase 2:** Edge TTS `es-AR-TomasNeural` (gratis). ElevenLabs solo en Aprobación 2 con autorización del Owner.
- **WhatsApp hablado:** característica dígito por dígito (`3-7-5-1`) y resto en pares (`34 59 09`).

---

## 4. Zona segura y encuadre en pantalla (`1080 × 1920`)

Todo texto, subtítulo, placa, badge, tarjeta o logo debe quedar íntegramente dentro de la zona segura:

| Eje | Rango seguro (px) | Márgenes reservados | Ancho / alto útil |
|---|---|---|---|
| **X (horizontal)** | `140` a `940` | `140 px` izq. / `140 px` der. | `800 px` |
| **Y (vertical)** | `230` a `1520` | `230 px` sup. / `400 px` inf. | `1290 px` |

### Tamaño del protagonista (ajuste #3)
- **Primeros `3,0 s`:** el protagonista debe ocupar **`≥ 60 %` del alto** de la pantalla (`≥ 1152 px`). Si el objeto es apaisado (horizontal), debe ocupar **`≥ 60 %` del ancho** (`≥ 648 px`) y estar centrado.
- **Después de los `3,0 s`:** el protagonista ocupa **`45 %` a `55 %` del alto** (`864` a `1056 px`), centrado en la zona útil y sin superponerse con título, logo ni subtítulos.

---

## 5. Ritmo, acción real, transiciones y sonido

| Regla | Número exacto | Criterio de verificación |
|---|---|---|
| **Gancho visual y verbal** | Cuadro `0` hasta `> 3,0 s` | Texto `≥ 90 px`, máx. `7` palabras y `2` líneas. Primera frase de voz: **máx. `10` palabras en `≤ 2,5 s`** (palabra clave antes de `1,5 s`). |
| **Primer movimiento real** | **`< 0,5 s`** (`t < 0,50 s`) | Acción física real (no cuenta aparecer, brillar ni girar en el lugar). |
| **Primer corte de plano** | **`< 3,5 s`** (`t < 3,50 s`) | Cambio visual claro dentro de la regla de los 3 s. |
| **Duración media de plano** | `1,8 s` a `2,2 s` | Ritmo dinámico continuo. |
| **Duración máxima de escena** | **`≤ 4,0 s`** | **Ninguna** escena (ni intro ni cierre) puede superar `4,0 s`. |
| **Quietud máxima** | **`≤ 1,0 s`** | Ninguna imagen ni objeto queda quieto más de `1` segundo. |
| **Tomas con acción real** | **`≥ 70 %` de las tomas** | Cuentan: perforar, cortar, enroscar, aflojarse, expandirse, gotear, romperse, agrietarse. **No cuentan:** aparecer, brillar, titilar ni girar en el lugar. |

### Transiciones, animaciones y destellos (ajuste #6)
- **Entrada de textos del HUD:** desliza `20 px` y aparece (opacity `0 → 1`) en **`8` cuadros** (`~0,27 s` a `30 fps`).
- **Palabra activa del subtítulo:** escala **`1,08`** con resalte `#FF6100` (solo en las palabras definidas en `resaltar`).
- **Transiciones entre escenas (a `30 fps`):**
  - Corte seco: `0` cuadros (para impacto inmediato).
  - Barrido / deslizamiento lateral o vertical: `6` cuadros (`0,20 s`).
  - Zoom de transición: `8` cuadros (`0,27 s`).
  - Destello breve de acento: `4` cuadros (`0,13 s`).
- **Zoom de cámara:** desplazamiento suave continuo (`1,00 → 1,06` o `1,06 → 1,00`) durante `1,5` a `2,0 s` (`45` a `60` cuadros), sin saltos bruscos.
- **Límite de destellos:** **máximo `3` destellos por segundo**.

### Asignación de sonidos (SFX) (ajuste #9)
| Evento visual | Sonido asignado |
|---|---|
| Cambio de escena / transición | `whoosh` |
| Aparición de dato o `badge` | `tic` |
| Efecto `chispas` | `chispazo` |
| Efecto `calor` o `humo` | `siseo` |
| Efecto `sello` (MITO / REALIDAD / ALERTA) | `golpe` |
| Efecto `check` (tilde) o entrada de subtítulo | `pop` |

---

## 6. Formatos, agenda, cierres y qué NO se copia

### Frecuencia y horarios unificados
- **Posts e Historias:** lunes a viernes, `08:00 hs ARG`.
- **Instagram Reels:** 3 por semana a las `12:30 hs ARG` (lun: Dato curioso, mié: Paso a paso, vie: Mito vs Realidad).
- **YouTube Shorts:** 5 por semana, lunes a viernes a las `12:30 hs ARG`.

### Cierres diferenciados (`≤ 4,0 s`, dos exportaciones)
Durante la tarjeta de cierre (centrada, `85 %` del ancho dentro de zona segura, botones `≥ 44 px`), los subtítulos se ocultan:
1. **`final_instagram.mp4`:** Pregunta A/B en pantalla + CTA «Seguinos + escribinos por WhatsApp (`3751-345909`) · Lo tenés en KALU» + pausa breve + «¡¡Te esperamos!!».
2. **`final_youtube.mp4`:** Pregunta A/B en pantalla + CTA «Dale like, compartí y suscribite · Lo tenés en KALU».

### Qué NO se copia (ajuste #10)
De otros creadores y referencias se toma únicamente el **ritmo**, la **estructura** y la **claridad pedagógica**. **Nunca** se copian guiones, personajes, música con derechos, logos ni imágenes ajenas.

---

## 7. Protocolo de medición obligatoria (`ffmpeg` / `ffprobe`)

Antes de entregar cualquier video, ejecutar y registrar las mediciones reales:
1. **Resolución, FPS y formato de píxeles (`1080×1920`, `30 fps`, `yuv420p`):**
   ```powershell
   ffprobe -v error -select_streams v:0 -show_entries stream=width,height,r_frame_rate,avg_frame_rate,pix_fmt,duration -of default=noprint_wrappers=1 <video.mp4>
   ```
2. **Sonoridad (`-14 ± 1 LUFS`, pico `≤ -1,0 dBTP`):**
   ```powershell
   ffmpeg -i <video.mp4> -af ebur128=peak=true -f null -
   ```
3. **Inspección visual:** generar `primeros3s.png` (`0,3 s`, `1,5 s`, `2,8 s`) y hoja de contacto con 1 cuadro fijo por escena para verificar zona segura (`x: 140..940`, `y: 230..1520`), protagonista (`≥ 60 %` en 0–3 s) y distinción visual entre escenas.
