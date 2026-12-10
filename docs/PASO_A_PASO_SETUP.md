# Guía Paso a Paso: Cómo activar la automatización 100% autónoma (Domingos 12:00 hs Argentina)

Tu flujo ya está armado en este repositorio y en Google Drive. Para que **cada domingo a las 12:00 hs (Argentina)** GitHub ejecute todo solo — aunque tengas la computadora apagada — solo falta cargar **3 Secrets (una única vez)** en **GitHub Secrets**:

1. `GEMINI_API_KEY`
2. `GDRIVE_OAUTH_JSON`
3. `DISCORD_WEBHOOK_URL`

Entrá en `Esyrium12/KALU` → **Settings** → **Secrets and variables** → **Actions** → **New repository secret** para cargar cada uno.

---

## Punto 1 — `GEMINI_API_KEY` (para leer productos en fotos nuevas y redactar copys)

1. Entrá a [Google AI Studio](https://aistudio.google.com/apikey) con tu cuenta de Google.
2. Hacé clic en **Create API key** (tiene nivel gratuito).
3. Copiá la clave y pegala en GitHub como el Secret `GEMINI_API_KEY`.

---

## Punto 2 — `GDRIVE_OAUTH_JSON` (para que GitHub lea y suba imágenes a tu Google Drive)

> **¿Por qué OAuth personal y no Service Account?**
> En cuentas gratuitas de Google Drive (`@gmail.com`), Google bloquea que las *Service Accounts* suban archivos nuevos (`storageQuotaExceeded`). Con un **Cliente OAuth personal** de tu propia cuenta, GitHub sube las imágenes directamente a tu Drive sin ningún límite ni bloqueo.

### Paso 2.1 — Crear el cliente OAuth en Google Cloud Console
1. Entrá a [Google Cloud Console](https://console.cloud.google.com/) con tu cuenta de Google donde está la carpeta de Drive.
2. Arriba a la izquierda, hacé clic en el selector de proyecto → **Proyecto nuevo** (ej. `KALU-Instagram`) → **Crear**.
3. En el menú lateral (☰) → **APIs y servicios → Biblioteca**: buscá **Google Drive API** y hacé clic en **Habilitar**.
4. Configurá la pantalla de consentimiento (para que el token **no venza cada 7 días**):
   - En el menú → **APIs y servicios → Pantalla de consentimiento de OAuth** (o **Google Auth Platform → Público objetivo / Audience**).
   - Elegí **Externo (External)** y completá nombre de la app (`KALU Bot`) y tu correo.
   - En **Público objetivo / Audience**, hacé clic en **Publicar aplicación (Publish app)** para sacarla de modo *Prueba* (si queda en Prueba, Google vence el token cada 7 días; publicada no vence aunque sea solo para vos).
5. Creá las credenciales:
   - Andá a **APIs y servicios → Credenciales** (o **Google Auth Platform → Clientes**).
   - Clic en **+ Crear credenciales → ID de cliente de OAuth**.
   - En *Tipo de aplicación*, elegí **App de escritorio (Desktop app)**, poné un nombre (ej. `KALU Desktop`) y creala.
   - Hacé clic en **Descargar JSON** y guardalo en tu compu como `client_secret.json` dentro de la carpeta del repo `KALU`.

### Paso 2.2 — Generar el token final (`GDRIVE_OAUTH_JSON`) una sola vez
En tu computadora, dentro de la carpeta del repositorio `KALU`, ejecutá:

```bash
pip install google-auth-oauthlib
python scripts/generar_token_drive.py client_secret.json
```

1. Se abrirá el navegador para iniciar sesión en tu Google.
2. Si aparece la pantalla *"Google no verificó esta aplicación"*, es normal porque la creaste vos mismo: tocá **Configuración avanzada → Ir a KALU Bot (no seguro)** y aceptá el permiso de Google Drive.
3. El script crea el archivo **`gdrive_oauth_token.json`** en tu carpeta (ya está ignorado en `.gitignore` para no subirse nunca a GitHub).
4. Abrí `gdrive_oauth_token.json` con el Bloc de Notas, copiá **todo su contenido** (`{ "token": ..., "refresh_token": ..., "client_id": ..., "client_secret": ... }`) y guardalo en GitHub Secrets como **`GDRIVE_OAUTH_JSON`**.

---

## Punto 3 — `DISCORD_WEBHOOK_URL` (aviso automático cada domingo por Discord)

1. Abrí **Discord** y entrá al servidor y canal de texto donde querés recibir el aviso (ej. un servidor privado tuyo o canal `#instagram-kalu`).
2. Tocá el ícono de **engranaje (Editar canal ⚙️)** al lado del nombre del canal.
3. Entrá en **Integraciones → Webhooks → Nuevo Webhook**.
4. Ponéle nombre (ej. `KALU Instagram`) y hacé clic en **Copiar URL del Webhook** (tiene forma `https://discord.com/api/webhooks/...`).
5. Guardá esa URL en GitHub Secrets como **`DISCORD_WEBHOOK_URL`**.

---

## Paso opcional — Activar confirmación y correcciones bidireccionales en Discord (`APROBAR` / `CORREGIR #N`)

El Webhook del Punto 3 sirve para que el sistema **te avise y te mande la grilla visual (`preview_semana.png`)**. Nada se publica solo en Instagram sin tu confirmación.

Si querés poder responder directamente en el mismo canal de Discord **`APROBAR`** (o reaccionar ✅) para dejar la semana confirmada, o escribir **`CORREGIR #2: cambiar el título a ...`** para que el bot regenere esa placa, la actualice en Drive y te la reenvíe a Discord (100% gratis en GitHub Actions), agregá estos 2 Secrets extra:

1. Entrá a [Discord Developer Portal](https://discord.com/developers/applications) → **New Application** (ej. `KALU Bot`) → **Create**.
2. En el menú izquierdo tocá **Bot**:
   - Activá **Message Content Intent** (en *Privileged Gateway Intents*) → **Save Changes**.
   - Tocá **Reset Token** → **Copy** → guardalo en GitHub Secrets como **`DISCORD_BOT_TOKEN`**.
3. En el menú izquierdo tocá **OAuth2 → URL Generator**:
   - En *Scopes* marcá **`bot`**.
   - En *Bot Permissions* marcá **`View Channels`**, **`Send Messages`**, **`Embed Links`**, **`Attach Files`**, **`Read Message History`** y **`Add Reactions`**.
   - Copiá la URL generada abajo, abrila en el navegador e invitá el bot a tu servidor de Discord.
4. En Discord, activá **Modo Desarrollador** (Ajustes de usuario → Avanzado → Modo Desarrollador), hacé clic derecho en el canal donde llegan los avisos → **Copiar ID del canal** y guardalo en GitHub Secrets como **`DISCORD_CHANNEL_ID`**.

Listo: cada 20 minutos GitHub revisa si confirmaste o pediste algún cambio en ese canal y actúa automáticamente.

---

## Probar todo con 1 clic antes del próximo domingo

1. *(Opcional)* Subí 1 o 2 fotos de prueba a **`01_Nuevos_Productos`** en Google Drive.
2. En GitHub `Esyrium12/KALU` → pestaña **Actions** → **Generador Semanal Instagram KALU** → **Run workflow** (con `dry_run = false`).
3. En ~1–2 minutos te llega a Discord la tarjeta de **Revisión Pendiente** con la grilla numerada (`#1`, `#2`, ...) y el link directo a **`02_Pendientes`**.

A partir de ahí, **todos los domingos a las 12:00 hs de Argentina** se ejecuta solo.

---

## Siguiente paso: Conectar publicación automática en Instagram

Una vez que recibas la grilla en Discord y quieras que tras responder **`APROBAR`** / ✅ el sistema publique solo en tu cuenta de Instagram (lunes a viernes, Posts e Historias) y mueva los archivos a **`03_Hechos_y_Publicados`**, seguí la guía dedicada:

👉 [**`docs/CONECTAR_INSTAGRAM.md`**](CONECTAR_INSTAGRAM.md)

