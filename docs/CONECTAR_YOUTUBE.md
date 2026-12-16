# Cómo conectar el canal de YouTube de Ferretería KALU (YouTube Data API v3)

Para que GitHub Actions suba automáticamente 1 Short por día (Lunes a Viernes) al canal de YouTube de la ferretería, necesitás configurar **3 Secrets** en GitHub:
- `YOUTUBE_CLIENT_ID`
- `YOUTUBE_CLIENT_SECRET`
- `YOUTUBE_REFRESH_TOKEN`

---

## Paso 1: Activar YouTube Data API v3 en Google Cloud
1. Entrá a [Google Cloud Console](https://console.cloud.google.com/) con la misma cuenta de Google que administra el canal de YouTube (o creá un proyecto llamado `KALU-YouTube`).
2. Andá a **APIs y servicios → Biblioteca**, buscá **YouTube Data API v3** y hacé clic en **Habilitar**.

## Paso 2: Configurar Pantalla de Consentimiento OAuth y Credenciales
1. Andá a **APIs y servicios → Pantalla de consentimiento de OAuth**:
   - Tipo de usuario: **Externo** (si es cuenta Gmail común).
   - En **Usuarios de prueba (Test users)**, agregá el email dueño del canal de YouTube de Ferretería KALU.
   - En **Permisos (Scopes)**, agregá `https://www.googleapis.com/auth/youtube.upload`.
   - *(Tip: si querés que el Refresh Token no expire a los 7 días, podés pasar la app a "En producción" o usar un proyecto interno; en modo Prueba el token dura 7 días hasta publicar la app).*
2. Andá a **APIs y servicios → Credenciales → + Crear credenciales → ID de cliente de OAuth**:
   - Tipo de aplicación: **Aplicación web**.
   - En **URIs de redireccionamiento autorizados**, agregá:
     `https://developers.google.com/oauthplayground`
3. Copiá el **Client ID** (`YOUTUBE_CLIENT_ID`) y el **Client Secret** (`YOUTUBE_CLIENT_SECRET`).

## Paso 3: Obtener el Refresh Token (`YOUTUBE_REFRESH_TOKEN`)
1. Abrí [Google OAuth 2.0 Playground](https://developers.google.com/oauthplayground/).
2. Hacé clic en el ícono de engranaje (⚙️ arriba a la derecha):
   - Marcá **Use your own OAuth credentials**.
   - Pegá tu **OAuth Client ID** y **OAuth Client Secret**.
3. En la columna izquierda, buscá **YouTube Data API v3** y marcá:
   `https://www.googleapis.com/auth/youtube.upload`
4. Hacé clic en **Authorize APIs**, iniciá sesión con la cuenta del **canal de YouTube de Ferretería KALU** y aceptá el permiso.
5. Hacé clic en **Exchange authorization code for tokens** y copiá el **Refresh token** (`YOUTUBE_REFRESH_TOKEN`).

## Paso 4: Cargar los 3 Secrets en GitHub
En tu repositorio `Esyrium12/KALU` → **Settings → Secrets and variables → Actions → New repository secret**:
1. `YOUTUBE_CLIENT_ID`
2. `YOUTUBE_CLIENT_SECRET`
3. `YOUTUBE_REFRESH_TOKEN`

¡Listo! Cada **viernes a las 12:00 hs (ARG)** se generan los 5 Shorts (Lunes a Viernes) en `02_Pendientes/.../YouTube_Shorts` y, una vez confirmados (`status: CONFIRMED`), el publicador sube 1 por día automáticamente al canal.

---

## Próximas mejoras recomendadas (Monetización y variedad)
- **Variar plantillas visuales:** alternar y sumar nuevos estilos visuales / layouts en los Shorts para evitar que YouTube los considere contenido repetitivo al evaluar monetización.
- **Formato inmersivo opcional (máx. 1 o 2 videos/semana):** usar el formato de simulación animada en tiempo real (`render_prueba_video.py`) solo cuando cuadre mejor con el tema (máximo 1–2 por semana, no como modelo predeterminado).
- **Incorporar fotos y clips reales del local:** mezclar fotos/videos reales del mostrador, herramientas en mano y stock de Ferretería KALU (por ejemplo desde `04_Fotos_Local_Reels`) junto con los animados.
