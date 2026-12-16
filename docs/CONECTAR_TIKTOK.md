# Cómo crear y automatizar TikTok para Ferretería KALU

Con esta guía conectás la cuenta de **TikTok** de Ferretería KALU al mismo flujo semanal 100% automático que ya usás en Instagram Reels y YouTube Shorts (sin generar videos aparte: publica el mismo MP4 aprobado a las `12:30 hs` AR).

---

## Paso 1 — Crear la cuenta de TikTok de la ferretería
1. Descargá TikTok (o entrá a [tiktok.com](https://www.tiktok.com/)) y registrate con el **email oficial de Ferretería KALU** (o vinculalo al Gmail del canal de YouTube).
2. En **Editar perfil**:
   - **Nombre:** `Ferretería KALU`
   - **Usuario:** `@ferreteriakalu` (o `@ferrekalu`)
   - **Foto de perfil:** subí el logo oficial (`youtube_logo_oficial.png` / `brand/logo_kalu.png`).
   - **Bio:**
     ```text
     🔧 Herramientas, insumos y consejos para obra y hogar
     📍 Eldorado, Misiones · 💬 WA 3751-345909
     👇 Catálogo online: ferreteriakalu.com.ar
     ```
   - *(Opcional: pasá la cuenta a **Cuenta de Empresa → Comercio minorista / Hogar y bricolaje** para habilitar el enlace clicable a `https://ferreteriakalu.com.ar`).*

---

## Paso 2 — Crear la App en TikTok for Developers (Content Posting API)
1. Entrá a [TikTok for Developers](https://developers.tiktok.com/) e iniciá sesión con la cuenta de TikTok de KALU.
2. Andá a **Manage apps → + Connect an app**:
   - **App name:** `KALU Auto Publisher`
   - **Category:** `Tools` / `Business`
3. Dentro de la app, agregá el producto **Content Posting API** y **Login Kit**:
   - En **Redirect URI**, agregá: `https://developers.google.com/oauthplayground` (o una URL de callback simple que te damos al autorizar).
   - En **Scopes**, seleccioná:
     - `user.info.basic`
     - `video.upload`
     - `video.publish` *(solo si vas a pedir auditoría para publicación directa; mientras está sin auditar, `video.upload` envía el video directo a tu bandeja de borradores de TikTok para publicar en 1 toque).*
4. Copiá el **Client Key** (`TIKTOK_CLIENT_KEY`) y el **Client Secret** (`TIKTOK_CLIENT_SECRET`).

---

## Paso 3 — Obtener el `TIKTOK_REFRESH_TOKEN` y cargar Secrets en GitHub
1. Autorizá la app con tu cuenta `@ferreteriakalu` para obtener el `code` OAuth2 y canjealo por `refresh_token`.
2. Cargá los **3 Secrets** en `Esyrium12/KALU` → **Settings → Secrets and variables → Actions**:
   - `TIKTOK_CLIENT_KEY`
   - `TIKTOK_CLIENT_SECRET`
   - `TIKTOK_REFRESH_TOKEN`

---

## Paso 4 — Activación en el flujo automático (100% igual a KALU)
Apenas tengas esos 3 Secrets cargados, avisame y agrego:
- `src/tiktok_publisher.py` (sube el MP4 aprobado del día usando Content Posting API).
- `.github/workflows/publish_tiktok.yml` (disparado a las `12:30 hs` AR junto con Reels y Shorts, con un job más en `cron-job.org`).
- Comando `A/T` (`apruebo tiktok`) opcional en Discord si querés aprobarlo por separado, o incluido en `A/R` / `APROBAR`.

> **Importante sobre TikTok sin auditoría:** Mientras tu app en TikTok for Developers está en modo Sandbox / sin revisión comercial aprobada, TikTok permite subir videos como **Borrador (Inbox)** y te llega una notificación al celular para tocar "Publicar" en 1 segundo. Para publicación directa 100% automática en público (`DIRECT_POST`), TikTok pide enviar un video corto mostrando cómo funciona tu integración en la revisión de la app.
