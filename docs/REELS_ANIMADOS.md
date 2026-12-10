# Reels Animados Automáticos — Ferretería KALU

Sistema **híbrido Opción C** para generar y publicar automáticamente **3 Instagram Reels animados verticales por semana** (`1080×1920`, H.264 MP4 + audio AAC, **mínimo 30 segundos cada uno**, sin precios ni signos `$`).

---

## 1. Qué produce todas las semanas

- **Frecuencia:** 3 Reels por semana programados para **Lunes, Miércoles y Viernes a las 18:30 hs (ARG)**.
- **Generación anticipada (cuida tu cuota):** corre todos los **sábados a las 03:00 AM Argentina** (`cron: '0 6 * * 6'` en [`.github/workflows/weekly_reels.yml`](../.github/workflows/weekly_reels.yml)).
- **Personaje y estilo:** empleado cómico masculino estilo KALU con 6 poses expresivas (`assets/mascot/`), animaciones fluidas, caja de luz del producto sin fondo, música de fondo con *ducking* automático, efectos de sonido (`whoosh`, `pop`, `ding`, `rimshot`) y subtítulos karaoke palabra por palabra.
- **Rotación automática de 7 temáticas:**
  1. Muestra de funcionamiento del producto
  2. Dato curioso de ferretería
  3. Personaje en el interior de Ferretería KALU
  4. Cómo se usa paso a paso
  5. Situación graciosa del mostrador
  6. Chiste ferretero
  7. Mito vs Realidad / Tip profesional

---

## 2. Fotos del interior de tu ferretería (`04_Fotos_Local_Reels`)

Para que el personaje aparezca dentro de tu local real en vez de los fondos base:

1. Abrí la carpeta **`04_Fotos_Local_Reels`** en Google Drive:  
   https://drive.google.com/drive/folders/13KEvHYzgXb9CIKr6_YI5SH97WQZPvrer
2. Subí fotos nítidas en **vertical (o buena resolución)** del mostrador, estanterías o pasillos de Ferretería KALU (JPG o PNG).
3. El sistema detecta y sincroniza automáticamente esas fotos cada sábado y las usa como escenario real. Mientras no subas fotos propias, usa 2 escenarios estilo ferretería KALU incluidos en `assets/backgrounds/`.

También podés ver muestras renderizadas en **`Muestras_Reels_Animados`**:  
https://drive.google.com/drive/folders/1ry-pDFYz9xRMF7hExIQpIlXGByaNu2iH

---

## 3. Voz masculina: ElevenLabs (opcional) + respaldo gratuito argentino

En `src/tts_engine.py`:
- **Modo gratuito por defecto (`$0/mes`):** si todavía no cargaste tu clave de ElevenLabs —o si se agota el cupo mensual del plan gratuito—, usa automáticamente **Edge TTS** con voz masculina argentina natural (**`es-AR-TomasNeural`**) y sincronización exacta por palabra.
- **Activar ElevenLabs (cuando quieras):**
  1. Entrá a GitHub → tu repo `KALU` → **Settings → Secrets and variables → Actions**.
  2. Creá el secret **`ELEVENLABS_API_KEY`** con tu API key de ElevenLabs.
  3. *(Opcional)* Creá **`ELEVENLABS_VOICE_ID`** si elegís una voz masculina específica de tu cuenta (por defecto usa una voz masculina multilingüe clara).
  4. Si más adelante pasás a un plan pago de ElevenLabs, **no tenés que tocar el código**: el sistema ya toma `eleven_multilingual_v2` con *timestamps* palabra por palabra automáticamente.

---

## 4. Aprobación por Discord y publicación en Instagram

**Nada se publica sin tu confirmación.**

1. Cada sábado a las 03:00 AM, el bot sube los 3 MP4 y sus portadas a **`02_Pendientes / Semana_... / Reels_Animados`** en Drive y manda el collage + links para ver y escuchar cada video + descripción IG en tu canal de **Discord**.
2. Para confirmar: escribí **`APROBAR REELS`** o reaccioná con **✅** sobre ese mensaje en Discord.
3. Para pedir ajustes: escribí **`CORREGIR REEL #N: qué querés cambiar`** (ej.: `CORREGIR REEL #2: hacé el remate más corto y mencioná el cepillo`).
4. **Regla si aprobás tarde (lunes a viernes):**
   - Si aprobás **antes de las 12:00 hs ARG**, el primer Reel del día sale **ese mismo día desde las 14:30 hs** y el resto mantiene sus horarios.
   - Si aprobás **desde las 12:00 hs en adelante**, arranca el **día hábil siguiente**.

---

## 5. Escalado futuro a IA de video (`Opción C`)

`src/video_providers.py` deja listo un conector configurable por Secret (`VIDEO_PROVIDER`):
- `animated_mascot` *(actual, `$0/mes`)*: render local 1080×1920 con mascota KALU, fotos de tu local, voz ElevenLabs/EdgeTTS y cero costo de GPU.
- `veo` *(opcional a futuro)*: permite sumar generación de clips con Google Veo si algún día cargás `VIDEO_PROVIDER=veo` y `VEO_API_KEY`.
