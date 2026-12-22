# Plan de la cuenta automatizada — Ferretería KALU

> Estado: **borrador para aprobación del Owner** (2026-12-22). No publica nada ni reactiva workflows: las publicaciones siguen **pausadas**.
> Reglas que mandan: `oes-panel/docs/plans/canales-v2.md` y `references/calendario.md` / `kalu.md` de la skill `oes-canales`. Este documento baja esos planes a lo que hay y lo que falta **en este repo**.
> Guía de estilo vigente: `C:\Estudio\referencias\sagas\reels-vidiq-2026-12-20.md` (reels de Sagas; para KALU se toma el ritmo, no la estética) y `docs/ESTRATEGIA_INSTAGRAM.md`. Todavía no existe `docs/estilo/guia-maestra.md` de KALU.

## 1. Cuentas y plataformas
| Cuenta | Plataforma | Estado | Credenciales |
|---|---|---|---|
| Ferretería KALU (`@ferreteria.kalu`, Eldorado, Misiones) | Instagram: posts 4:5, historias 9:16 y Reels | Publicador por Graph API implementado (`src/instagram_publisher.py`) | `IG_ACCESS_TOKEN`, `IG_USER_ID` (secretos de GitHub Actions) |
| Ferretería KALU | YouTube Shorts | Publicador implementado (`src/youtube_publisher.py`) | `YOUTUBE_CLIENT_ID`, `YOUTUBE_CLIENT_SECRET`, `YOUTUBE_REFRESH_TOKEN` |
| Ferretería KALU | TikTok | Guía escrita (`docs/CONECTAR_TIKTOK.md`), **sin publicador** | — |
| Interno | Google Drive (4 carpetas), Gemini (visión y guion) | Activos | `GDRIVE_*`, `GEMINI_API_KEY` |

Marca (de `brand/brand_config.json`): naranja `#FF6100`, oscuro `#181B22`, dorado `#F5C518`; WhatsApp 3751-345909; lema "Tu consulta no molesta"; **sin precios** (solo producto y características).
Las credenciales solo viven en secretos de GitHub Actions o en variables de usuario de Windows; nunca en el repo, logs ni chat.

## 2. Formato y frecuencia
| Pieza | Frecuencia | Formato | Estado |
|---|---|---|---|
| **Posts** | Lun a vie, 1 a 3 por día alternados con historias | 1080x1350 (4:5), Modelo C "Ficha técnica" | Funciona hoy; **no se rehace** |
| **Historias** | Idem | 1080x1920 (9:16) | Funciona hoy; no se rehace |
| **Reels** | 3 por semana: lun (dato curioso), mié (paso a paso), vie (mito vs realidad) | 1080x1920, ≥ 30 s, personaje KALU | **Se rehace desde cero** (decisión del Owner, 2026-12-17) |
| **Shorts** de YouTube | 5 por semana (lun a vie, 12:30) | 1080x1920 | **Se rehace desde cero** |

- Horarios actuales del repo: posts e historias a las 08:00, Reels y Shorts a las 12:30 (el workflow de Reels de hoy menciona 18:30: unificar al fijar la agenda en `config/agenda_kalu.yaml`).
- **Cierre distinto por plataforma:** Instagram, "seguí la cuenta + escribinos por WhatsApp o visitá la página"; YouTube, "dale like, compartí, suscribite y comentá". Se exportan `final_instagram.mp4` y `final_youtube.mp4`.
- Cierre actual de los Reels (CTA con WhatsApp + pausa de 1 s + "¡¡Te esperamos!!") se conserva como base del cierre de Instagram.
- Ritmo objetivo de los videos nuevos (de la guía de referencia): primer corte antes de 3,5 s, plano medio de 1,8 a 2,2 s, subtítulos de 1 a 3 palabras con pop, golpe o whoosh en cada corte, música 12 a 22 dB debajo de la voz, texto gancho desde el cuadro 0 (regla de los primeros 3 s), 70 % de acciones reales de la herramienta o del producto, audio a -14 LUFS.

## 3. Flujo completo
```
idea → guion → render en la PC (respaldo: Actions) → revisión automática → aprobación en el panel → publicación programada
```
| # | Paso | Quién / dónde | Salida |
|---|---|---|---|
| 1 | **Idea** | `weekly_planner.py` / `reel_planner.py` / `youtube_shorts_planner.py`: productos nuevos primero (fotos en Drive `01_Nuevos_Productos` o catálogo web `kalu_web_catalog.py`), luego cola y reciclado. Puntaje de temas ≥ 22/30 (regla K); si ninguno llega, ese día no se produce. | Plan semanal |
| 2 | **Guion** | Gemini en 4 pasos con 5 a 8 fuentes en `fuentes.md`; datos técnicos solo con fuente (regla E); sin precios | JSON de guion + guion gráfico (70 % de acciones) |
| 3 | **Voz** | Edge TTS `es-AR-TomasNeural` por escena (gratis, aprobación 1); ElevenLabs solo en la aprobación 2 (`src/tts_engine.py`) | audio por escena |
| 4 | **Render** | **Principal: la PC** (`python src/run_weekly_reels.py ...`, con ffmpeg y Playwright). Respaldo: GitHub Actions. **KALU es un repo público: sus minutos de Actions no se consumen.** Mismo comando en los dos lados. | MP4 + miniatura + SRT |
| 5 | **Revisión automática** | Revisor IA (Gemini con visión, contexto nuevo): 1080x1920, 30 fps (hoy los reels se hacen a 24 fps: ajustar), -14 LUFS ±1, regla de los 3 s, 70 % de acción, zona segura, subtítulos en sincronía. Máx. 2 rondas. Aprobación atada al hash. | `revision.md` |
| 6 | **Aprobación en el panel** | `/canales` → KALU → Reels / Shorts (doble aprobación: Edge → ElevenLabs) y Posts / Historias (una sola). Hoy la aprobación va por **Discord** (`discord_review.py`); pasa al panel. | `aprobado` |
| 7 | **Publicación programada** | `instagram_publisher.py` y `youtube_publisher.py` solo para lo aprobado, según agenda; archivo en Drive `03_Hechos_y_Publicados` | Pieza publicada |
| 8 | **Métricas** | 24 h y 72 h (Insights / YouTube Analytics), informe semanal | `metricas.csv`, `reglas_aprendidas.md` |

Preparación: jueves a domingo de la semana N para lanzar la N+1 (hoy los posts se generan el domingo 12:00 y los Reels el sábado 03:00).

## 4. Métricas y cómo se ajustan
- Por pieza, a 24 h y 72 h: alcance, vistas, % que se va en los primeros 3 s, tiempo promedio de visualización, guardados, compartidos, comentarios, mensajes por WhatsApp o DM y visitas al perfil. Solo lectura.
- Objetivo de negocio de KALU: **consultas y visitas al local**, no solo vistas. Se registra a mano o por palabra clave ("Vi el video") la cantidad de consultas por semana.
- Reglas de ajuste (a validar con los primeros 10 videos):
  - retención a 3 s < 60 %: se cambia el gancho (de `docs/ESTRATEGIA_INSTAGRAM.md`: primeras 24 h decisivas);
  - guardados y compartidos bajos: más carruseles y fichas;
  - un tipo de reel (dato curioso, paso a paso, mito) con la mitad del promedio durante 3 semanas: se reemplaza;
  - A/B de ganchos con el mismo tema en semanas distintas.
- Informe semanal el domingo y `reglas_aprendidas.md`, que se le pasa a Gemini en cada guion.

## 5. Costos (mensuales, aproximados; verificar)
| Concepto | Costo | Nota |
|---|---|---|
| GitHub Actions | **USD 0** | Repo público: minutos ilimitados en runners estándar. Es el respaldo ideal para KALU. |
| Render en la PC | USD 0 | Luz y desgaste |
| Edge TTS, Playwright, ffmpeg, rembg | USD 0 | |
| ElevenLabs | Opcional | Hoy no está activo en KALU (voz Edge por defecto). Si se usa para la aprobación 2: contar ~3 reels y 5 shorts por semana; evaluar si compensa o si Edge alcanza. |
| Gemini API (visión de productos, guion, Revisor IA) | USD 0 a pocos dólares | Medir en la semana de prueba. |
| Drive | USD 0 | |
| Remoción de fondo | USD 0 | `rembg` local; Canva solo si se mantiene como respaldo |
| Meta Graph API, YouTube Data API | USD 0 | |

Total estimado en régimen: **≈ USD 0 a 10 por mes**.

## 6. Qué está hecho y qué falta en el código
Leyenda: ✅ hecho · 🟡 parcial · ⬜ falta.

| Pieza | Estado | Dónde / comentario |
|---|---|---|
| Posts 4:5 e historias 9:16 (visión Gemini, `rembg`, placas con Playwright, Modelo C) | ✅ | `vision_extractor.py`, `bg_remover.py`, `renderer.py`, `weekly_planner.py`, `templates/variant_c_ficha_tecnica.html` |
| Sincronía con Drive (4 carpetas) | ✅ | `drive_sync.py` |
| Publicación Instagram (posts, historias, reels) | ✅ | `instagram_publisher.py`, workflow `instagram_publish.yml` (**pausado**) |
| Publicación YouTube Shorts | ✅ | `youtube_publisher.py`, `publish_youtube_shorts.yml` (**pausado**) |
| Reels animados (motor 2D propio con personaje, 3 modelos) | 🟡 | `reel_models.py`, `reel_renderer.py`, `scene_animations.py`. Funciona, pero el plan v2 manda **rehacerlo desde cero** y a 24 fps (debe ser 30). |
| Shorts de YouTube | 🟡 | `youtube_shorts_planner.py` (5 temas, 1 por día) |
| Voz: Edge TTS por personaje + ElevenLabs opcional | ✅ | `tts_engine.py`. ⬜ Falta el **audio por escena** con regeneración parcial. |
| Efectos y música | ✅ | `sfx_music.py` |
| Aprobación | 🟡 | Por Discord (`discord_review.py`, workflow cada 5 min). ⬜ Falta pasar al panel. |
| Agente que toma órdenes del panel (HMAC, lease) | ⬜ | **No existe** en KALU. Se copia `herramientas/agente/` y `agente-respaldo.yml` de `oes-redes`. |
| Doble aprobación (Edge → ElevenLabs) y hash de render | ⬜ | |
| Revisor IA con medición de audio y de los 3 s | ⬜ | |
| Puntaje de temas, investigación con fuentes, guion en 4 pasos | ⬜ | |
| Cierre distinto por plataforma | ⬜ | |
| Métricas y reglas aprendidas | ⬜ | |
| Fallback de `rembg` con comparativa | 🟡 | `bg_remover.py` ya usa rembg (`isnet-general-use`); falta la comparación de 3 fotos con Canva pedida en `kalu.md`. |
| Tests | ⬜ | El repo no tiene carpeta de tests. Se agregan con cada fase. |
| Muestra de video con la guía aplicada | 🟡 | Ver `referencias/muestras/kalu-muestra.mp4` y la sección 11. |

## 7. Checklist de lanzamiento (lo que falta configurar)
**Técnico**
- [ ] Fase 1 de la skill: inventario del generador viejo, tag `legado-videos`, rama `estudio` y **OK del Owner antes de borrar**.
- [ ] Motor 2D nuevo (Remotion o el motor actual reescrito) a 30 fps y con el mismo resultado en la PC y en Actions.
- [ ] Agente de órdenes del panel y clave `PANEL_REDES_*`.
- [ ] Audio por escena, doble aprobación e Revisor IA con hash.
- [ ] Reemplazar la aprobación por Discord con la del panel.
- [ ] `config/agenda_kalu.yaml` con horarios unificados (08:00 posts, 12:30 videos).
- [ ] Tests de planner, publicadores y cierre por plataforma.

**Cuentas y credenciales (las hace el Owner)**
- [ ] Verificar que `IG_ACCESS_TOKEN` no esté vencido (los de larga duración duran ~60 días).
- [ ] Verificar el refresh token de YouTube de KALU y el estado de la app de Google (en producción).
- [ ] Confirmar `GEMINI_API_KEY`, `GDRIVE_*` y las carpetas de Drive.
- [ ] Decidir si se usa ElevenLabs en KALU.
- [ ] Revisar el perfil de Instagram (nombre con palabra clave, bio en 4 líneas, destacadas), según `docs/ideas-videos-2026-12.md`.

**Antes del primer lanzamiento**
- [ ] Semana de prueba completa con `publicar=false`.
- [ ] Reactivar los workflows (lo hace el Owner o la sesión `pausa-actions`, **no** este plan).
- [ ] Primera publicación observada por el Owner.

## 8. Riesgos
| # | Riesgo | Efecto | Mitigación |
|---|---|---|---|
| R1 | Token de Instagram vencido | Fallan posts y reels | Alerta a 15 días; guía de renovación en `docs/CONECTAR_INSTAGRAM.md` |
| R2 | Datos técnicos mal dichos (medidas, normas, seguridad eléctrica) | Daño al cliente y a la marca | Fuentes obligatorias; revisión del Owner en la aprobación 1; frases con consejos de seguridad revisadas |
| R3 | Marcas de terceros (Dogo, Sinpar, Tigerlion, Bremen) y fotos del catálogo web | Reclamos de derechos | Usar fotos propias del local; el catálogo web solo con permiso; no insinuar patrocinios |
| R4 | `rembg` o la visión recortan mal un producto | Placa fea | Revisión del Owner; respaldo con Canva |
| R5 | Publicar un precio o un producto sin stock | Mala experiencia | Regla "sin precios" en el publicador; el stock lo confirma el Owner por catálogo |
| R6 | Repo público con datos sensibles | Filtración | `PRIVACY.md`; secretos solo en Actions; revisar que `state/` no tenga IDs privados ni URLs de Drive abiertas (hoy hay URLs en `state/*.json`: evaluar sacarlas) |
| R7 | PC apagada | Atraso | Actions de respaldo (gratis en repo público) |
| R8 | Dos aprobaciones (Discord y panel) en paralelo durante la migración | Confusión o doble publicación | Apagar Discord de KALU cuando el panel esté en producción |
| R9 | Clips de ElevenLabs que cambian el ritmo | Desfase de subtítulos | Escenas se ajustan al audio nuevo; nunca se acelera el audio |
| R10 | Reels a 24 fps | Falla del chequeo técnico | Pasar el render a 30 fps en el motor nuevo |

## 9. Reglas que no se rompen
- Nada se publica sin aprobación del Owner. Sin precios en las piezas.
- Sin interacciones automáticas (likes, comentarios, seguir).
- No se borra el generador viejo sin tag `legado-videos` y OK explícito.
- Posts e historias siguen como hoy hasta nueva orden.

## 10. Próximos pasos propuestos
1. El Owner revisa este plan y la muestra.
2. Antigravity arma `docs/estilo/guia-maestra.md` (rama `ag/kalu-estilo`).
3. Fase 1: inventario, tag y rama `estudio`.
4. Fase 2: motor 2D nuevo y el video del tarugo ("¿Por qué se te afloja el tarugo?") con voz Edge.
5. Fase 3 a 5: agente, doble aprobación, posts e historias conectados, planificación con puntaje.
6. Semana de prueba sin publicar y lanzamiento.

## 11. Muestra de video de esta sesión
Reel "Mito vs Realidad: foco LED con sensor" (modelo `mito_realidad` del motor actual), 46,7 s, 1080x1920.
- **Comando (local, sin publicar ni tocar Drive):** `TTS_FORCE_FREE=true python src/run_weekly_reels.py --dry-run --skip-notify --showcase-model mito_realidad`, en un venv local (`pillow`, `numpy`, `edge-tts`, `playwright`, `tzdata` en Windows).
- **Voz:** Edge TTS `es-AR-TomasNeural` (gratis). Sin ElevenLabs.
- **Ronda 1** (NO APROBADO; creatividad 5, arte 6, movimiento 3, sonido 5, técnica 4): 24 fps, -17,6 LUFS, gancho cortado en el borde y en y 150, foco al ~20 % del ancho, escenas casi quietas (cuadro estático 0 a 12 s, tarjeta final de 9 s), cierre sin "seguinos", subtítulos cortados a media frase.
- **Correcciones aplicadas con ffmpeg (ronda 2):** `fps=30`, `loudnorm` a -14 (queda -14,3 LUFS, pico -1,4 dBFS), gancho de 2 líneas dibujado encima (0 a 3,5 s), pastilla "SEGUINOS" final.
- **Ronda 2** (NO APROBADO; creatividad 6, arte 7, movimiento 4, sonido 7, narrativa 7, técnica 6). Quedan: el título superior se corta en el borde derecho desde ~3 s, foco ~10 % del ancho, una escena de ~14 s casi quieta, cierre sin like, compartir ni comentar.
- **Conclusión:** el motor actual no llega al 70 % de acción real ni a planos de 2 s. Requiere el motor nuevo (Fase 2). Máximo de 2 rondas respetado.
- Los 30 fps de la muestra son duplicación de cuadros sobre un render a 24 fps; el motor nuevo debe renderizar nativo a 30.
- Archivos (fuera de git): `C:\Estudio\referencias\muestras\kalu-muestra.mp4`, `kalu-muestra-hoja.jpg`, `revision-kalu-r1/`, `revision-kalu-r2/`. No se subieron a Drive ni a redes.
