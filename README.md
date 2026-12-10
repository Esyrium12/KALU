# Ferretería KALU — Automatización Semanal de Instagram

Sistema automatizado para generar **posts (4:5 · 1080×1350)** e **historias (9:16 · 1080×1920)** de Instagram cada **domingo a las 12:00 hs (Argentina)** para **Ferretería KALU**, procesando fotos nuevas desde Google Drive, quitando fondos automáticamente y armando el calendario de **lunes a viernes (1 a 3 publicaciones por día)** sin precios (solo producto + características).

## Estructura del Repositorio

- `brand/` — Logo oficial (`logo_kalu.png`), paleta exacta (`brand_config.json`), fuentes `Montserrat` y los IDs de las 3 carpetas de Google Drive (`drive_folders.json`).
- `templates/` — Plantillas HTML/CSS listas para Post 4:5 e Historia 9:16 con zonas seguras de Instagram:
  - `variant_c_ficha_tecnica.html` — **Modelo C (Catálogo / Ficha Técnica): formato oficial activo** para todos los Posts y Historias, con tipografía ampliada de alta legibilidad.
  - (`variant_a_diagonal.html`, `variant_b_dark_taller.html`, `variant_d_story_impacto.html` quedan archivadas como referencia).
- `src/` — Pipeline completo en Python:
  - `vision_extractor.py` — Detecta 1 o múltiples productos por foto con Gemini Vision (ignora códigos manuscritos y carteles de terceros).
  - `bg_remover.py` — Recorta cada producto y elimina el fondo con `rembg` (`isnet-general-use`).
  - `renderer.py` — Renderiza las placas PNG en 1080×1350 y 1080×1920 con Playwright Chromium.
  - `weekly_planner.py` — Arma el cronograma Lun–Vie (1 a 3/día) alternando Post 4:5 e Historia 9:16 con el Modelo C, priorizando productos nuevos, luego cola y por último reciclaje de los más antiguos.
  - `drive_sync.py` — Sincroniza con Google Drive (`01_Nuevos_Productos`, `02_Pendientes`, `03_Hechos_y_Publicados`, `04_Fotos_Local_Reels`).
  - `notifier.py` — Avisa por **Discord** (canal principal) con grilla visual numerada para Posts/Historias y collage/links para Reels animados.
  - `discord_review.py` — Loop bidireccional en Discord para confirmar (`APROBAR` / `APROBAR REELS` / ✅) o pedir cambios (`CORREGIR #N: ...` / `CORREGIR REEL #N: ...`).
  - `instagram_publisher.py` — Publicador automático oficial en Instagram (Posts 4:5, Historias 9:16 y Reels MP4 9:16), habilitado **solo tras aprobar en Discord**.
  - `run_weekly_reels.py`, `reel_planner.py`, `reel_renderer.py`, `tts_engine.py`, `sfx_music.py`, `video_providers.py` — Motor híbrido Opción C de Reels animados verticales (`1080×1920`, `>= 30s`, personaje cómico masculino KALU + ElevenLabs / `es-AR-TomasNeural`).
- `.github/workflows/weekly_instagram.yml` — Ejecución automática de Posts e Historias todos los domingos **12:00 hs Argentina (`cron: '0 15 * * 0'`)**.
- `.github/workflows/weekly_reels.yml` — Generación semanal de 3 Reels animados todos los sábados **03:00 AM Argentina (`cron: '0 6 * * 6'`)**.
- `.github/workflows/discord_review.yml` — Revisa confirmaciones y pedidos de corrección en Discord cada 20 minutos (Posts, Historias y Reels).
- `.github/workflows/instagram_publish.yml` — Publica automáticamente en Instagram de lunes a viernes lo ya confirmado y archiva en `03_Hechos_y_Publicados`.
- `docs/PASO_A_PASO_SETUP.md` — Guía paso a paso para activar Drive, Gemini y Discord en GitHub Secrets.
- `docs/CONECTAR_INSTAGRAM.md` — Guía paso a paso para conectar tu cuenta profesional de Instagram (`IG_ACCESS_TOKEN`) y probar sin publicar.
- `docs/REELS_ANIMADOS.md` — Guía del sistema de Reels animados, carpeta `04_Fotos_Local_Reels` y configuración opcional de ElevenLabs.

## Prueba rápida local

```bash
pip install -r requirements.txt
python3 -m playwright install chromium
python3 src/run_weekly.py --dry-run
python3 src/run_weekly_reels.py --dry-run --count 1
```
