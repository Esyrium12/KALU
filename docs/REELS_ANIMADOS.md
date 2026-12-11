# Reels Animados Automáticos — Ferretería KALU

Sistema **híbrido Opción C** para generar y publicar automáticamente **3 Instagram Reels animados verticales por semana** (`1080×1920`, H.264 MP4 + audio AAC, **mínimo 30 segundos cada uno**, sin precios ni signos `$`).

---

## 1. Qué produce todas las semanas

- **Frecuencia:** 3 Reels por semana programados para **Lunes, Miércoles y Viernes a las 18:30 hs (ARG)**.
- **Generación anticipada (cuida tu cuota):** corre todos los **sábados a las 03:00 AM Argentina** (`cron: '0 6 * * 6'` en [`.github/workflows/weekly_reels.yml`](../.github/workflows/weekly_reels.yml)).
- **Personaje y escenario adaptado (`REEL_BG_MODE=studio`):** empleado rubio de ojos celestes estilo Pixar 3D de Ferretería KALU dentro de un taller/ferretería estilizado en 3D. Cuando existe caché en `assets/scenes/<producto_id>/scene_01..06.jpg`, el personaje agarra y usa la herramienta en escena completa 9:16 con movimientos de cámara (`push_in`, `pull_back`, `pan_right`, `pan_left`, `action_shake`), *crossfades* de `0,35s`, partículas 24fps en vivo (`sparks`, `impact_glow`, `motes`), música de fondo con *ducking* automático, SFX realistas (`grinder`, `clank`, `whoosh`, `pop`, `ding`, `rimshot`) y subtítulos karaoke palabra por palabra.
- **Rotación automática de 7 temáticas:**
  1. Muestra de funcionamiento del producto
  2. Dato curioso de ferretería
  3. Personaje en el taller/local de Ferretería KALU
  4. Cómo se usa paso a paso
  5. Situación graciosa del mostrador
  6. Chiste ferretero
  7. Mito vs Realidad / Tip profesional

---

## 2. Escenario 3D vs Fotos del interior de tu ferretería (`04_Fotos_Local_Reels`)

- **Por defecto (`REEL_BG_MODE=studio`, recomendado):** usa el taller/local estilizado 3D optimizado para Reels y, para productos con escenas en `assets/scenes/<producto_id>/`, el personaje interactúa y usa la herramienta en cuadro completo.
- **Modo fotos reales de tu local (`REEL_BG_MODE=store_photos`):** si en algún momento querés volver a los fondos reales del local para el modo de respaldo:
  1. Abrí la carpeta **`04_Fotos_Local_Reels`** en Google Drive:  
     https://drive.google.com/drive/folders/13KEvHYzgXb9CIKr6_YI5SH97WQZPvrer
  2. Subí fotos nítidas en **vertical (o buena resolución)** de Ferretería KALU (JPG o PNG).
  3. Configurá la variable de GitHub Actions `REEL_BG_MODE=store_photos` en **Settings → Secrets and variables → Actions → Variables**.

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

## 5. Escalado automático y opciones con facturación (`Gemini Image` / `Gemini Omni`)

1. **Modo actual (`$0/mes`, `VIDEO_PROVIDER=animated_storyboard`):**
   - Render local 1080×1920 con escenas 3D de acción cacheadas en `assets/scenes/`, cámara animada 24fps, *crossfades*, VFX en vivo (`sparks`, `impact_glow`, `motes`), SFX de taller y voz argentina `es-AR-TomasNeural`.
2. **Escenas 3D automáticas para productos nuevos (~`$0.23 USD` por Reel nuevo, una sola vez por producto):**
   - Configurá la variable de Actions **`ENABLE_GEMINI_SCENE_GEN=true`** con facturación activa en tu `GEMINI_API_KEY`.
   - `src/scene_generator.py` genera las 6 escenas 3D (`gemini-2.5-flash-image`, ~`$0.039 USD/imagen`) tomando como referencia la foto recortada del producto nuevo y el personaje KALU, y las guarda en `assets/scenes/<producto_id>/scene_01..06.jpg` para reutilizarlas gratis en futuros Reels.
3. **Clips de video 100% continuos con IA (`VIDEO_PROVIDER=gemini_omni`):**
   - Usa **`gemini-omni-1.2-flash`** mediante Google Interactions API (nivel pago ~`$0.07 USD/seg`, reemplazo oficial del antiguo Veo 3.1 Preview), o créditos pagos en InVideo. Si no hay facturación o saldo disponible, vuelve automáticamente a `animated_storyboard` (`$0/mes`).
