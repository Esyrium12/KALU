import marca from "./marca.json";

/** Dirección de SELLARA y slug de la tienda (SELLARA → Tienda web). Se pueden cambiar con variables de entorno. */
export const SELLARA_URL = (process.env.NEXT_PUBLIC_SELLARA_URL ?? "https://sellara.obsidianedgestudio.com").replace(/\/+$/, "");
export const TIENDA_SLUG = process.env.NEXT_PUBLIC_TIENDA_SLUG ?? "kalu";
export const SITIO_URL = (process.env.NEXT_PUBLIC_SITIO_URL ?? "https://ferreteriakalu.com.ar").replace(/\/+$/, "");

export const API_TIENDA = `${SELLARA_URL}/api/tienda/${encodeURIComponent(TIENDA_SLUG)}`;

/** Cada cuánto se pregunta si algo cambió en SELLARA. */
export const INTERVALO_VERSION_MS = 10_000;

/** Datos de marca de `brand/brand_config.json` (los mismos que usa el resto del repo). */
export const MARCA = marca;

/** Enlace a Google Maps con la dirección del local (abre la app de Maps en el celular). */
export const enlaceMaps = (direccion: string) =>
  `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(`${MARCA.brand_name}, ${direccion}`)}`;
export const MAPS_URL = enlaceMaps(MARCA.address);

/** Nombre del asistente si SELLARA no manda uno. */
export const ASISTENTE_NOMBRE = "Kal";

/** Quien desarrolla la web: crédito y contacto del pie. */
export const DESARROLLADOR = {
  nombre: "Obsidian Edge Studio",
  correo: "contacto@obsidianedgestudio.com",
  whatsapp: "3751 59-3647",
} as const;
