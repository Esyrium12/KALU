# KALU

Automatización de redes de Ferretería KALU: genera posts 4:5 e historias 9:16 (domingo 12:00 ART), Reels animados (sábado) y YouTube Shorts. Aprobación por Discord y publicación en Instagram/YouTube.

## Stack
- Python 3.12. Libs (`requirements.txt`): pillow, numpy, playwright, rembg, onnxruntime, requests, google-api-python-client, google-auth, google-auth-oauthlib, python-dotenv, edge-tts.
- Visión con Gemini, render HTML→imagen con Playwright, Drive para fotos, Discord/Telegram/Gmail para avisos.
- Corre en GitHub Actions (`.github/workflows/`, 6 workflows).

## Comandos
- `pip install -r requirements.txt`
- `python3 -m playwright install chromium`
- `python3 src/run_weekly.py --dry-run`
- `python3 src/run_weekly_reels.py --dry-run --count 1`
- `python3 src/run_weekly_shorts.py --dry-run`
- Flags comunes: `--drive-mode api|cli`, `--dry-run`, `--skip-notify`, `--force`.

## Estructura
- `src/`: pipeline (visión, recorte de fondo, render, planificador, Drive, avisos, revisión Discord, publicadores, reels/TTS/música).
- `templates/`: HTML de piezas; activa `variant_c_ficha_tecnica.html`.
- `brand/`: logo, `brand_config.json`, `drive_folders.json`, fuentes.
- `skills/kalu-instagram-weekly/SKILL.md`: reglas de marca (CTA, colores, sin precios).
- `state/`: JSON de estado (catálogo, pendientes, próxima semana, historial).
- `samples/`, `assets/`: muestras y recursos. `scripts/`: utilidades (token de Drive).
- `docs/`: guías de alta (setup, Instagram, YouTube, reels).

## Reglas del proyecto
- Seguir la skill `oes-studio` (equipo de agentes y flujo).
- Planes en `docs/plans/`, decisiones en `docs/decisiones.md`, estado en `docs/estado.md`.
- Secretos solo en GitHub Secrets o `.env` local (nunca en git): `GEMINI_API_KEY`, `GDRIVE_*`, `DISCORD_*`, `TELEGRAM_*`, `GMAIL_*`, `IG_*`, `ELEVENLABS_*`, `YOUTUBE_*`, entre otros.
- Nada se publica sin aprobación en Discord. Sin precios en las piezas.
- Probar siempre con `--dry-run` antes de un cambio que publique.
