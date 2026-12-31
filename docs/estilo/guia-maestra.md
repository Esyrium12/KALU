# Guía Maestra de Estilo — Ferretería KALU

> **Vigencia:** Paso 1 — Rama `ag/kalu-estilo` (2026-12-31).  
> **Fuentes internas consultadas:** `AGENTS.md`, `docs/plan-cuentas-automatizadas.md`, `brand/brand_config.json`, `docs/ESTRATEGIA_INSTAGRAM.md`, `docs/REELS_ANIMADOS.md`.  
> **Nota sobre referencias externas:** las rutas externas indicadas en `AGENTS.md` (`C:\Estudio\OES-Studio-skill\...` y `C:\Estudio\referencias\...`) no están presentes en esta máquina; esta guía consolida todos los parámetros numéricos vigentes en el repositorio y en `AGENTS.md`.

---

## 1. Identidad de marca y reglas editoriales

| Parámetro | Valor oficial | Fuente |
|---|---|---|
| Nombre | Ferretería KALU (`@ferreteria.kalu`) | `brand/brand_config.json` |
| Ubicación | Eldorado, Misiones, Argentina | `brand/brand_config.json` |
| Lema | «Tu consulta no molesta» | `brand/brand_config.json` |
| CTA principal | `CONSEGUILO EN FERRETERÍA KALU` | `brand/brand_config.json` |
| WhatsApp | `3751-345909` | `brand/brand_config.json` |
| Precios | **Prohibidos** (`no_price_specs_only`, sin signos `$`) | `brand/brand_config.json`, `AGENTS.md` |
| Datos técnicos | Solo con fuente verificada en `fuentes.md` | `AGENTS.md`, `docs/plan-cuentas-automatizadas.md` |

### Paleta de colores (`brand/brand_config.json`)
- Naranja principal: `#FF6100` (naranja logo: `#FD6303`)
- Fondo oscuro principal: `#181B22` (fondo profundo: `#101218`)
- Dorado acento / destacados: `#F5C518` (atenuado: `#D5AF22`)
- Blanco texto: `#FFFFFF` | Blanco suave: `#F5F6F8`

### Tipografía (`brand/fonts/`)
- Familia única: **Montserrat** (`Montserrat-Black.ttf`, `Montserrat-ExtraBold.ttf`, `Montserrat-Bold.ttf`, `Montserrat-SemiBold.ttf`, `Montserrat-Medium.ttf`).
- Sin emojis de color en renderers 2D/Pillow; usar texto limpio de alto contraste con borde o sombra sutil.

### Términos prohibidos
- Nunca incluir: `fyh.distribuciones`, `3743457881`, `conciguelo`, `compustos`, precios ni números de teléfono personales.

---

## 2. Especificaciones técnicas de video y audio

| Métrica | Valor obligatorio | Tolerancia / detalle |
|---|---|---|
| Resolución | `1080 × 1920` px | Vertical `9:16` |
| Velocidad de cuadros | `30 fps` nativos | **Prohibido** renderizar a 24 fps y duplicar cuadros |
| Códec de video | `H.264` (`yuv420p`) en `.mp4` | Compatible con Instagram Reels y YouTube Shorts |
| Códec de audio | `AAC` (`44100 Hz` o `48000 Hz`) | Estéreo o mono consistente |
| Duración total (Reels) | `≥ 30,0 s` (objetivo `30–45 s`) | Mínimo técnico actual: `31,0 s` |
| Sonoridad integrada | `-14,0 LUFS` | Tolerancia `± 1,0 LUFS` (`-15,0` a `-13,0 LUFS`) |
| Pico verdadero (True Peak) | `≤ -1,0 dBTP` | Medido con `ffmpeg` (`ebur128`) |
| Nivel de música de fondo | `-12 dB` a `-22 dB` debajo de la voz | Nunca tapar la locución |

### Voz y pronunciación
- **Borradores / Aprobación 1 (gratis):** Edge TTS `es-AR-TomasNeural` (narrador / empleado KALU) y `es-UY-MateoNeural` (cliente en diálogos).
- **Aprobación 2:** ElevenLabs únicamente con autorización explícita del Owner.
- **WhatsApp hablado:** característica dígito por dígito (`3-7-5-1`) y resto en pares (`34 59 09`).

---

## 3. Zona segura y encuadre en pantalla (`1080 × 1920`)

Todo texto, subtítulo, placa, badge o logo debe quedar íntegramente dentro de la zona segura para evitar recortes o superposición con la interfaz de Instagram y YouTube:

| Eje | Rango seguro (px) | Márgenes reservados | Ancho / alto útil |
|---|---|---|---|
| **X (horizontal)** | `140` a `940` | `140 px` izq. / `140 px` der. | `800 px` |
| **Y (vertical)** | `230` a `1520` | `230 px` sup. / `400 px` inf. | `1290 px` |

### Tamaño del protagonista
- **Primeros `3,0 s`:** el protagonista (herramienta, producto o personaje KALU) debe ocupar **`≥ 60 %` de la pantalla** (mínimo `~648 px` de ancho o `~1152 px` de alto equivalente en área visual dominante).
- **Resto del video:** mantener presencia clara y centrada en la zona útil; nunca reducir el producto a menos del `35–40 %` ni taparlo con subtítulos.

---

## 4. Ritmo, gancho y movimiento

| Regla | Número exacto | Criterio de verificación |
|---|---|---|
| Texto gancho inicial | Desde cuadro `0` (`t = 0,00 s`) | Visible en el primer frame, máx. 2 líneas dentro de `x: 140..940`, `y: 230..1520` |
| Primer movimiento | Antes de `0,5 s` (`t < 0,50 s`) | Algo entra, escala, rota o acciona antes del medio segundo |
| Primer corte de plano | Antes de `3,5 s` (`t < 3,50 s`) | Cambio visual claro dentro de la regla de los 3 segundos |
| Duración media de plano | `1,8 s` a `2,2 s` | Ritmo dinámico continuo |
| Duración máxima de escena | **`≤ 4,0 s`** | **Ninguna** escena (ni intro ni cierre) puede superar los `4,0 s` |
| Tomas con acción real | **`≥ 70 %` de las tomas** | Demostración real de herramienta/producto o acción física; evitar diapositivas quietas |
| Subtítulos dinámicos | `1` a `3` palabras por bloque | Sincronizados a la voz, efecto *pop* al entrar, dentro de zona segura (`y ≈ 1150..1450`) |
| Efectos sonoros (SFX) | En cada corte o acento visual | Golpe (*hit*) o *whoosh* breve en transiciones |

---

## 5. Formatos, agenda y cierres por plataforma

### Frecuencia y horarios unificados
- **Posts e Historias:** lunes a viernes, `08:00 hs ARG` (flujo actual se mantiene sin cambios).
- **Instagram Reels:** 3 por semana a las `12:30 hs ARG`:
  - Lunes: Dato curioso (`blueprint_curioso`)
  - Miércoles: Paso a paso (`tutorial_cards`)
  - Viernes: Mito vs Realidad (`mito_realidad`)
- **YouTube Shorts:** 5 por semana, lunes a viernes a las `12:30 hs ARG`.

### Cierres diferenciados (dos exportaciones por pieza)
Cada video se exporta en dos variantes finales, respetando el límite de `≤ 4,0 s` por escena y la zona segura:
1. **`final_instagram.mp4`:** CTA «Seguí la cuenta + escribinos por WhatsApp (`3751-345909`) o visitá la página» + pausa de `1,0 s` + remate «¡¡Te esperamos!!».
2. **`final_youtube.mp4`:** CTA «Dale like, compartí, suscribite y comentá» + cierre de marca KALU.

---

## 6. Protocolo de medición obligatoria (`ffmpeg` / `ffprobe`)

Antes de dar por terminado cualquier video de prueba (Paso 2 en adelante), se deben ejecutar y registrar las mediciones reales:

1. **Stream de video (`1080×1920`, `30 fps`):**
   ```powershell
   ffprobe -v error -select_streams v:0 -show_entries stream=width,height,r_frame_rate,avg_frame_rate,duration -of default=noprint_wrappers=1 <video.mp4>
   ```
2. **Sonoridad (`-14 ± 1 LUFS`, pico `≤ -1,0 dBTP`):**
   ```powershell
   ffmpeg -i <video.mp4> -af ebur128=peak=true -f null -
   ```
3. **Inspección de cuadros y zona segura:** extraer al menos `t=0.0`, `t=0.4`, `t=1.5`, `t=3.0` y cierre para verificar visualmente el texto gancho, el movimiento `< 0,5 s`, el protagonista `≥ 60 %` y los márgenes `x: 140..940`, `y: 230..1520`.
