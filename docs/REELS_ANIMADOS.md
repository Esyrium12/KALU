# Reels Animados Automáticos — Ferretería KALU

Sistema **híbrido Opción C** para generar y publicar automáticamente **3 Instagram Reels animados verticales por semana** (`1080×1920`, H.264 MP4 + audio AAC, **mínimo 30 segundos cada uno**, sin precios ni signos `$`).

---

## 1. Qué produce todas las semanas

- **Frecuencia:** 3 Reels por semana programados para **Lunes, Miércoles y Viernes a las 18:30 hs (ARG)**.
- **Generación anticipada (cuida tu cuota):** corre todos los **sábados a las 03:00 AM Argentina** (`cron: '0 6 * * 6'` en [`.github/workflows/weekly_reels.yml`](../.github/workflows/weekly_reels.yml)).
- **Personaje, modelos visuales y escenario (`src/reel_models.py` + `src/reel_renderer.py`):**
  - **5 modelos motion-graphics 24fps diferenciados por temática:**
    1. `blueprint_curioso` *(Dato curioso)*: plano técnico animado con ondas 60Hz, carrera de milisegundos, circuito con fuga y corte de disyuntor.
    2. `tutorial_cards` *(Paso a paso)*: editorial claro con barra de pasos, transportador de ángulo animado, pasada sobre pared y checklist.
    3. `sketch_chat` *(Situación graciosa · doble voz)*: conversación animada estilo chat de mostrador con foto borrosa, ecualizador *clac-clac* y tarjeta de producto.
    4. `comic_strip` *(Chiste ferretero)*: historieta Pop-Art con rayos rotativos, viñetas, líneas de velocidad y explosión `¡JAJA!` con voz KALU.
    5. `mito_realidad` *(Mito vs Realidad)*: pantalla dividida, sello animado **`MITO FALSO`**, radar de sensor de movimiento y barras comparativas de consumo.
  - **Taller 3D de acción (`REEL_BG_MODE=studio`):** empleado rubio de ojos celestes estilo Pixar 3D con escenas cacheadas en `assets/scenes/<producto_id>/scene_01..06.jpg`, cámara animada, chispas 24fps y SFX reales (`grinder`, `clank`, `zap`, `stamp`, `msg`, `boing`, `rimshot`).
- **Cierre automático de cada Reel:** luego del CTA final con WhatsApp `3751-345909`, el video hace una **pausa exacta de `1` segundo** en la tarjeta final y remata con **"¡¡Te esperamos!!"** en audio y pantalla.
- **Modo muestras (`showcase_model`):** desde GitHub Actions o `python src/run_weekly_reels.py --dry-run --showcase-model all` podés regenerar los 5 modelos de muestra juntos o uno específico (`blueprint_curioso`, `tutorial_cards`, `sketch_chat`, `comic_strip`, `mito_realidad`).
- **Rotación automática de 7 temáticas:**
  1. Muestra de funcionamiento del producto (`action_3d`)
  2. Dato curioso de ferretería (`blueprint_curioso`)
  3. Personaje en el taller/local de Ferretería KALU (`action_3d`)
  4. Cómo se usa paso a paso (`tutorial_cards`)
  5. Situación graciosa del mostrador (`sketch_chat`)
  6. Chiste ferretero (`comic_strip`)
  7. Mito vs Realidad / Tip profesional (`mito_realidad`)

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

## 3. Voz masculina y diálogos doble voz (`ElevenLabs` + respaldo gratuito Rioplatense)

En `src/tts_engine.py`:
- **Modo gratuito por defecto (`$0/mes`):** usa **Edge TTS** con perfiles por personaje:
  - Empleado KALU / Narrador: **`es-AR-TomasNeural`** (español argentino masculino).
  - Cliente en sketches (`speaker="cliente"`): **`es-UY-MateoNeural`** (segunda voz masculina rioplatense bien diferenciada, con respaldo automático a `es-AR-TomasNeural` grave).
- **Activar ElevenLabs (cuando quieras):**
  1. Entrá a GitHub → tu repo `KALU` → **Settings → Secrets and variables → Actions**.
  2. Creá el secret **`ELEVENLABS_API_KEY`** con tu API key de ElevenLabs.
  3. El ID de voz masculino de Ferretería KALU (**`kIyh6OkdYnM02DNUILKo`**) ya viene configurado por defecto en `src/tts_engine.py` *(podés sobrescribirlo opcionalmente con el secret `ELEVENLABS_VOICE_ID`)*.
  4. Si más adelante pasás a un plan pago de ElevenLabs, **no tenés que tocar el código**: el sistema ya toma `eleven_multilingual_v2` con *timestamps* palabra por palabra automáticamente para la voz principal y el remate **"¡Te esperamos!"**.
- **Pronunciación del WhatsApp (`3751-345909`):** el motor de voz pronuncia automáticamente la característica por dígitos sueltos (`3-7-5-1`) y el número en pares (`34 59 09`), manteniendo los subtítulos compactos (`3-7-5-1 34 59 09`).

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
