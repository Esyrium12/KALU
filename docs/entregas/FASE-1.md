# Entrega — Fase 1: Guía maestra de estilo (`ag/kalu-estilo`)

## Qué se hizo
- Se creó la rama `ag/kalu-estilo` partiendo de `estudio`.
- Se creó [`docs/estilo/guia-maestra.md`](../estilo/guia-maestra.md) con todas las especificaciones numéricas de marca, video, audio, zona segura, ritmo, movimiento, cierres por plataforma y protocolo de medición con `ffmpeg`/`ffprobe`.
- Se consolidaron las reglas de `AGENTS.md`, `docs/plan-cuentas-automatizadas.md`, `brand/brand_config.json`, `docs/ESTRATEGIA_INSTAGRAM.md` y `docs/REELS_ANIMADOS.md`.

## Comandos para verificar
```powershell
git status -sb
git log -n 2 --oneline
```
Para revisar la guía:
```powershell
Get-Content docs/estilo/guia-maestra.md
```

## Mediciones
- No aplica medición de video/audio en esta fase (es un entregable documental de especificaciones previas al generador de la Fase 2).

## Qué falta / notas
- Las rutas externas citadas en `AGENTS.md` (`C:\Estudio\OES-Studio-skill\plugin\skills\oes-canales\references\...` y `C:\Estudio\referencias\videos-2026-12-29\analisis.md`) no existen en esta máquina, por lo que no pudieron leerse; si contienen detalles adicionales no presentes en `docs/plan-cuentas-automatizadas.md`, conviene revisarlos antes de iniciar la Fase 2.
- Queda pendiente la revisión de esta guía antes de pasar al Paso 2 (generador nuevo a 30 fps y video de prueba en rama `ag/kalu-fase-2`).

Hecha por: Antigravity
