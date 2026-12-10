# Conectar Instagram para Publicación Automática (Ferretería KALU)

Con esta guía conectás la cuenta oficial de **Ferretería KALU** para que, **después de que vos confirmes en Discord** (`APROBAR` o ✅), el sistema publique solo cada **Post (4:5)** e **Historia (9:16)** de lunes a viernes en su horario, mueva el archivo a **`03_Hechos_y_Publicados`** en Google Drive y te mande el enlace por Discord.

> 🔒 **Regla de seguridad:** si todavía no aprobaste la semana en Discord, **no se publica nada** aunque el publicador automático corra.

---

## Requisito previo (1 minuto en la app de Instagram)

La API oficial de Meta solo permite publicar en cuentas **Profesionales** (y **para publicar Historias 9:16** por API requiere tipo **Empresa / Business**, que es gratuita):

1. En Instagram (app del celular) → **Configuración y actividad → Tipo de cuenta y herramientas → Cambiar a cuenta profesional**.
2. Elegí **Empresa (Business)** y categoría **Ferretería** / **Tienda de herramientas**.
3. Asegurate de que la cuenta sea **Pública**.

---

## Paso 1 — Crear la app gratuita en Meta for Developers

No necesitás pagar nada ni pasar por *App Review* porque la app se usa únicamente para publicar en **tu propia cuenta**.

1. Entrá a [Meta for Developers](https://developers.facebook.com/apps) e iniciá sesión con tu cuenta de Facebook/Meta.
2. Tocá **Crear app (Create App)**.
3. Completá nombre (ej. `KALU Instagram Auto`), tu email y tocá **Siguiente**.
4. En casos de uso elegí **Otro (Other)** → **Siguiente** *(o directamente **Administrar mensajería y contenido en Instagram / Manage messaging & content on Instagram** si te aparece)*.
5. Si elegiste *Otro*, seleccioná tipo **Empresa (Business)** → **Crear app**.

---

## Paso 2 — Generar el token de acceso (`IG_ACCESS_TOKEN`)

Según qué versión del panel te muestre Meta en el menú izquierdo, seguí la opción que veas (el sistema de KALU detecta automáticamente cualquiera de las dos):

### Opción A — Panel clásico: *Instagram → API setup with Instagram login*
1. En el menú izquierdo tocá **Instagram** (si no aparece, clic en **Agregar producto** → buscá **Instagram** → **Configurar**).
2. Entrá en **API setup with Instagram login** *(o **Business login settings**)*.
3. En **App Roles → Roles** (menú izquierdo), tocá **Add People → Instagram Tester**, escribí el `@usuario` de tu ferretería y enviale la invitación.
4. En una pestaña nueva abrí [instagram.com](https://www.instagram.com/) logueado con la cuenta de **Ferretería KALU**:
   - **Configuración → Permisos de sitios web → Apps y sitios web → Invitaciones de prueba (Tester Invites)** → **Aceptar**.
5. Volvé a Meta for Developers → **API setup with Instagram login**:
   - En el paso 1 (*Permissions*), asegurate de tener activados **`instagram_business_basic`** y **`instagram_business_content_publish`**.
   - En el paso **Generate access tokens**, tocá **Generate token** al lado de tu cuenta, iniciá sesión en Instagram si lo pide, aceptá los permisos y **copiá el token** *(empieza con `IG...`)*.

### Opción B — Panel nuevo 2026: *Use cases → Manage messaging & content on Instagram → API setup with Unified login*
*(Aparece si tu app pertenece a un Portafolio Empresarial / Business Portfolio).*
1. Entrá a **Use cases → Manage messaging & content on Instagram → Customize → API setup with Unified login**.
2. En **Generate access tokens**, tocá **Add account** para invitar tu cuenta como **Instagram Tester** y aceptá la invitación en [instagram.com](https://www.instagram.com/) (*Configuración → Permisos de sitios web → Apps y sitios web → Invitaciones de prueba*).
3. Verificá que la configuración tenga **`instagram_basic`** e **`instagram_content_publish`**.
4. Tocá **Generate token**, completá el login y **copiá el token** (se muestra una sola vez).

---

## Paso 3 — Cargar el Secret en GitHub (1 solo dato)

1. Andá en GitHub a **`Esyrium12/KALU`** → **Settings → Secrets and variables → Actions → New repository secret**.
2. Nombre exacto: **`IG_ACCESS_TOKEN`**
3. Pegá el token que copiaste de Meta y tocá **Add secret**.

*(No hace falta cargar el ID de Instagram por separado: el bot lo detecta automáticamente desde el token).*

---

## Paso 4 — Probar la conexión SIN publicar nada

1. En GitHub → **`Esyrium12/KALU`** → pestaña **Actions**.
2. Seleccioná el workflow **`Publicador Automático Instagram KALU`**.
3. Tocá **Run workflow** y dejá **`mode = test_connection`** → **Run workflow**.
4. En ~15 segundos:
   - Se verifica que el token y los permisos funcionen.
   - **NO sube ninguna foto ni historia a tu Instagram.**
   - Te manda un mensaje verde a **Discord**: `✅ Instagram conectado correctamente — @tu_cuenta`.

---

## Cómo funciona después en automático

1. **Domingo 12:00 hs ARG:** se generan las placas y llega la grilla a Discord (**Revisión Pendiente**).
2. **Vos revisás:** respondés **`APROBAR`** (o reaccionás ✅) — o pedís cambios con `CORREGIR #N: ...`.
3. **Lunes a Viernes (10:30, 15:30, 19:30 hs ARG):** el publicador sube automáticamente cada Post (con su copy + hashtags sin precios) e Historia aprobada a tu Instagram, mueve el archivo en Google Drive a **`03_Hechos_y_Publicados`** y te avisa en Discord con el link directo.

> **Importante:** los tokens generados desde el panel de Meta duran **60 días**. Si alguna vez caduca, el bot te manda una alerta roja automática a Discord (`🔑 Token de Instagram vencido`) sin perder ni repetir ninguna publicación; solo repetís el botón **Generate token** y actualizás `IG_ACCESS_TOKEN` en GitHub Secrets.
