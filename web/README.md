# Tienda web de Ferretería KALU

Página pública con todos los productos de KALU, **en tiempo real desde SELLARA**: fotos, precios, stock, ofertas,
eventos, filtros, WhatsApp y el asistente Dieguito.

## Cómo funciona

- Lee `GET {SELLARA}/api/tienda/{slug}` (lista blanca de datos públicos, sin costos ni datos internos).
- Cada 10 s pregunta `GET {SELLARA}/api/tienda/{slug}/version`; si algo cambió en SELLARA (producto, precio, stock,
  foto, rubro, clasificación, promo, evento o configuración) baja el catálogo y la página se actualiza sola.
- Sin stock: «Agotado» y sin precio. Stock = suma de todos los depósitos (preparado para mostrar por sucursal).
- Todo producto activo aparece solo. Para ocultar algo: SELLARA → **Tienda web** (productos, rubros o clasificaciones).
- Insignias: automáticas (Nuevo, Reingreso, Poco stock, Más buscado, % Descuento, Promo) y manuales en SELLARA
  (Oferta con Dieguito, Destacado).
- Asistente: `POST {SELLARA}/api/tienda/{slug}/asistente`. Usa la IA configurada en SELLARA; sin IA, busca productos
  igual y deriva a WhatsApp.

## Nombres

| En la web  | En SELLARA     |
| ---------- | -------------- |
| Sub-rubro  | Rubro          |
| Categoría  | Clasificación  |

## Desarrollo

```bash
cd web
pnpm install
cp .env.example .env.local   # ajustar si hace falta
pnpm dev                     # http://localhost:3000
pnpm lint && pnpm typecheck && pnpm test && pnpm build
```

## Publicar en Vercel

1. Nuevo proyecto en Vercel desde este repo, **Root Directory: `web`** (framework Next.js).
2. Variables: `NEXT_PUBLIC_SELLARA_URL`, `NEXT_PUBLIC_TIENDA_SLUG` (`kalu`), `NEXT_PUBLIC_SITIO_URL`.
3. En SELLARA → Tienda web: dirección `kalu`, marcar **Publicada**.

Colores, logo, fuentes (Montserrat) y Dieguito salen de `brand/` y `assets/mascot/` de este repo.

## Cookies, privacidad y términos

- Aviso abajo con **Aceptar / Rechazar / Configurar** (mismo peso). Hasta decidir no se guarda nada ni se cargan
  estadísticas; la tienda se ve igual.
- Categorías: Necesarias (siempre), Estadísticas (Vercel Analytics + contador «Más buscado»), Asistente con IA.
- La elección vive en `localStorage` (`kalu-consentimiento`), vence a los 12 meses o al subir `VERSION_CONSENTIMIENTO`
  en `lib/consentimiento.ts` (subila si cambian las categorías o los proveedores).
- Páginas: `/terminos`, `/privacidad`, `/cookies`. Datos del responsable en `lib/legal.ts`.
