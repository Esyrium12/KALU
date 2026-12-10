# Guía Paso a Paso: Cómo activar la automatización 100% autónoma (Domingos 12:00 hs Argentina)

Tu flujo ya está armado en este repositorio y en Google Drive. Para que **cada domingo a las 12:00 hs (Argentina)** GitHub ejecute todo solo — aunque tengas la computadora apagada — solo falta cargar **3 credenciales (una única vez)** en **GitHub Secrets**.

---

## 1. Tus 3 carpetas en Google Drive (ya creadas)

Dentro de **Ferreteria KALU - Instagram** (`https://drive.google.com/drive/folders/1nDNFE76EZ_9LjpcaMa4O7evmLRpTN4EF`):

1. **`01_Nuevos_Productos`** → Acá subís las fotos nuevas de tus productos. Cuando el sistema termina, las mueve automáticamente a `03_Hechos_y_Publicados/Originales_Procesados` para no repetirlas.
2. **`02_Pendientes`** → Acá aparece cada domingo una carpeta `Semana_YYYY-MM-DD_al_YYYY-MM-DD` ordenada de `01_Lunes` a `05_Viernes`, con todas las imágenes listas y un archivo `copys_y_plan_semanal.txt` para copiar/pegar en Instagram.
3. **`03_Hechos_y_Publicados`** → Archivo histórico de originales ya usados y semanas que vayas moviendo después de publicar.

---

## 2. Cargar Secrets en GitHub (una sola vez)

Entrá en tu repositorio `Esyrium12/KALU` → **Settings** → **Secrets and variables** → **Actions** → **New repository secret** y agregá:

### A) `GEMINI_API_KEY` (para leer productos en fotos nuevas y redactar características/copys)
1. Entrá a [Google AI Studio](https://aistudio.google.com/apikey).
2. Hacé clic en **Create API key** (tiene nivel gratuito generoso).
3. Pegá la clave en el Secret llamado `GEMINI_API_KEY`.

### B) `GDRIVE_SERVICE_ACCOUNT_JSON` (para que GitHub lea y escriba en tus 3 carpetas de Drive)
1. Entrá a [Google Cloud Console](https://console.cloud.google.com/) y creá o elegí un proyecto.
2. En **APIs y Servicios → Biblioteca**, activá **Google Drive API**.
3. En **IAM y administración → Cuentas de servicio**, creá una cuenta (ej. `kalu-instagram-bot`), entrá en **Claves → Agregar clave → JSON** y descargá el archivo `.json`.
4. Abrí ese archivo `.json` con el Bloc de Notas, copiá **todo su contenido** y guardalo en GitHub como el Secret `GDRIVE_SERVICE_ACCOUNT_JSON`.
5. **Muy importante:** En Google Drive, hacé clic derecho sobre la carpeta **`Ferreteria KALU - Instagram` → Compartir** y compartila como **Editor** con el correo `...@...gserviceaccount.com` que figura dentro del JSON (`client_email`).

*(Alternativa: si preferís usar OAuth personal en lugar de Service Account, podés cargar `GDRIVE_OAUTH_JSON`.)*

### C) Aviso cuando esté listo (elegí Gmail o Telegram)

**Opción 1 — Gmail (recomendada):**
1. Activá la verificación en 2 pasos en tu cuenta Google y creá una **Contraseña de aplicación** en [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords).
2. Agregá estos 3 Secrets en GitHub:
   - `GMAIL_USER`: tu correo Gmail desde el que se envía (ej. `ferreteriakalu@gmail.com`)
   - `GMAIL_APP_PASSWORD`: la contraseña de 16 caracteres generada arriba
   - `NOTIFY_EMAIL`: el correo donde querés recibir el aviso del domingo

**Opción 2 — Telegram Bot (opcional):**
- `TELEGRAM_BOT_TOKEN` (de `@BotFather`) y `TELEGRAM_CHAT_ID`.

---

## 3. Probar con 1 clic antes del próximo domingo

1. Subí 1 o 2 fotos de prueba a `01_Nuevos_Productos`.
2. Andá a `Esyrium12/KALU` → pestaña **Actions** → **Generador Semanal Instagram KALU** → **Run workflow** (con `dry_run = false`).
3. En ~1 minuto te llega el aviso y ves tu semana completa dentro de `02_Pendientes`.

A partir de ahí, **todos los domingos a las 12:00 hs de Argentina** se ejecuta solo.

---

## 4. Tips rápidos para tus fotos de productos

- Si subís una foto de **góndola con muchos productos**, tratá de que sea lo más nítida y de frente posible; el sistema detecta cada producto y los recorta por separado.
- Para herramientas o empaques oscuros (como cajas/cartones azul oscuro sobre tablero azul), si podés apoyar el producto sobre un mostrador claro o cartulina blanca/gris, el recorte de fondo sale de estudio en 1 segundo.
- Si querés publicar sin subir fotos nuevas una semana, el sistema completa automáticamente los días con productos que quedaron en cola o reciclando los más antiguos con una plantilla distinta.
