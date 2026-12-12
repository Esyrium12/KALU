import { SELLARA_URL, TIENDA_SLUG } from "@/lib/config";

/**
 * Franja del pie que muestra que la tienda está vinculada a SELLARA (sistema de gestión del comercio) y la promociona.
 * El enlace lleva a la portada de SELLARA con UTM para medir de qué tienda llegan.
 */
export function PromoSellara() {
  const enlace = `${SELLARA_URL}/?utm_source=tienda-web&utm_medium=pie&utm_campaign=${encodeURIComponent(TIENDA_SLUG)}`;
  return (
    <div className="border-t border-white/10">
      <a
        href={enlace}
        target="_blank"
        rel="noopener"
        className="group mx-auto flex max-w-7xl flex-col gap-1 px-4 py-4 text-xs sm:flex-row sm:items-center sm:justify-between"
      >
        <span>
          Tienda conectada a <strong className="font-black tracking-wide text-white">SELLARA</strong>: cada venta, precio y
          stock del local se ve acá al instante.
        </span>
        <span className="text-acento font-bold group-hover:text-white">
          ¿Tenés un comercio? Gestión + tienda web en tiempo real. Conocé SELLARA →
        </span>
      </a>
    </div>
  );
}
