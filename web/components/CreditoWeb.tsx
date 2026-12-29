import { DESARROLLADOR, MARCA } from "@/lib/config";
import { enlaceWhatsapp, numeroWhatsapp } from "@/lib/filtros";
import { IconoWhatsapp } from "./Iconos";

const MENSAJE = `Hola, vi la web de ${MARCA.brand_name} y quiero una página web.`;
const CORREO = `mailto:${DESARROLLADOR.correo}?subject=${encodeURIComponent("Quiero mi página web")}&body=${encodeURIComponent(MENSAJE)}`;

/** Crédito del desarrollador, con contacto directo para quien quiera su propia web. */
export function CreditoWeb({ ancho = "max-w-7xl" }: { ancho?: string }) {
  const numero = numeroWhatsapp(DESARROLLADOR.whatsapp);
  return (
    <div className="border-t border-white/10 text-xs">
      {/* El margen derecho deja libre el botón flotante de WhatsApp. */}
      <div className={`mx-auto ${ancho} py-4 pr-20 pl-4`}>
        <p>
          Desarrollado por <strong className="font-black text-white">{DESARROLLADOR.nombre}</strong>
        </p>
        <div className="mt-1 flex flex-wrap items-center gap-x-4">
          <span className="font-bold text-white">¿Querés tu propia página web? Escribinos:</span>
          {numero ? (
            <a
              href={enlaceWhatsapp(numero, MENSAJE)}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex min-h-11 items-center gap-1.5 underline underline-offset-4 hover:text-white"
            >
              <IconoWhatsapp className="text-whatsapp size-4" /> WhatsApp {DESARROLLADOR.whatsapp}
            </a>
          ) : null}
          <a href={CORREO} className="inline-flex min-h-11 items-center underline underline-offset-4 hover:text-white">
            {DESARROLLADOR.correo}
          </a>
        </div>
      </div>
    </div>
  );
}
