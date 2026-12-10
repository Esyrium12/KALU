---
name: kalu-instagram-weekly
description: Automatiza la generación semanal de posts (4:5) e historias (9:16) de Instagram para Ferretería KALU a partir de fotos en Google Drive, quitando el fondo de productos, evitando duplicados, variando estilos y notificando al dueño cada domingo 12:00 ART.
---

# Ferretería KALU — Skill Semanal de Instagram

## Reglas de Marca Obligatorias
- **Marca:** Ferretería KALU (WhatsApp `3751-345909`, slogan *"Tu consulta no molesta"*).
- **CTA oficial:** `CONSEGUILO EN FERRETERÍA KALU` (nunca escribir "CONCIGUELO").
- **Colores:** Naranja `#FF6100` / `#FD6303`, Gris oscuro `#181B22`, Dorado `#F5C518` / `#D5AF22`, Blanco `#FFFFFF`.
- **Contenido:** Solo producto + características técnicas y usos en español argentino (`vos`). **Nunca incluir precios**.
- **Higiene visual en fotos de góndola:** Si una foto contiene múltiples productos, recortar cada producto/línea por separado y eliminar ganchos metálicos/blancos, códigos manuscritos internos (`6/1077`, `6/1395`), carteles de matafuegos o stickers de distribuidores externos (`@fyh.distribuciones`, `3743457881`).

## Flujo de las 3 Carpetas en Google Drive (`brand/drive_folders.json`)
1. `01_Nuevos_Productos`: Bandeja de entrada. Todo archivo ya registrado en `state/catalog.json` (`processed_drive_files` / `processed_sha256`) se ignora y se mueve a archivo.
2. `02_Pendientes`: Se crea `Semana_YYYY-MM-DD_al_YYYY-MM-DD/` con subcarpetas `01_Lunes` .. `05_Viernes` y `copys_y_plan_semanal.txt` + `.md`.
3. `03_Hechos_y_Publicados/Originales_Procesados`: Aquí se mueven los originales ya procesados para limpiar `01_Nuevos_Productos`.

## Cadencia y Rotación
- **Horario objetivo:** Domingos 12:00 hs Argentina (`America/Argentina/Buenos_Aires`, `cron: 0 15 * * 0`).
- **Días:** Lunes a Viernes, de **1 a 3 piezas por día** alternando Post Feed (1080×1350) e Historia (1080×1920) y las 4 variantes (`A` Diagonal, `B` Dark Taller, `C` Ficha Técnica, `D` Historia Impacto).
- **Prioridad:** (1) Nuevos productos de `01_Nuevos_Productos`, (2) productos en cola extraídos de fotos anteriores, (3) reciclado de ejemplos base y productos más antiguos cambiando la variante de plantilla.

## Ejecución manual o desde Antigravity
- Con el CLI preautenticado de Antigravity: `python3 src/run_weekly.py --drive-mode cli`
- Modo simulación local sin tocar Drive: `python3 src/run_weekly.py --dry-run`
- Producción (GitHub Actions): `python3 src/run_weekly.py --drive-mode api`
