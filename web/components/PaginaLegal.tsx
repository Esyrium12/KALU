import Link from "next/link";
import { ACTUALIZADO, DEFENSA_CONSUMIDOR_URL, RESPONSABLE } from "@/lib/legal";
import { CreditoWeb } from "./CreditoWeb";
import { BotonConfigurarCookies } from "./AvisoCookies";

/** Estructura común de Términos, Privacidad y Cookies. */
export function PaginaLegal({ titulo, children }: { titulo: string; children: React.ReactNode }) {
  return (
    <div className="flex min-h-dvh flex-col">
      <header className="bg-oscuro text-white">
        <div className="mx-auto flex max-w-3xl items-center justify-between gap-4 px-4 py-4">
          <Link href="/" className="flex items-center gap-2 font-black">
            {/* eslint-disable-next-line @next/next/no-img-element -- logo */}
            <img src="/img/logo.webp" alt="" className="size-9 rounded-full bg-white object-contain" />
            <span>
              Ferretería <span className="text-naranja">KALU</span>
            </span>
          </Link>
          <Link href="/" className="text-sm font-bold underline-offset-4 hover:underline">
            ← Volver a la tienda
          </Link>
        </div>
      </header>
      <main className="mx-auto w-full max-w-3xl flex-1 px-4 py-10">
        <h1 className="text-3xl font-black">{titulo}</h1>
        <p className="text-gris mt-1 text-sm">Última actualización: {ACTUALIZADO}</p>
        <article className="legal mt-8">{children}</article>
      </main>
      <PieLegal />
    </div>
  );
}

/** Pie con los enlaces legales y el responsable. */
export function PieLegal({ ancho = "max-w-3xl" }: { ancho?: string }) {
  return (
    <footer className="bg-oscuro-profundo text-xs text-white/80">
      <nav aria-label="Legales" className={`mx-auto flex ${ancho} flex-wrap gap-x-4 gap-y-1 px-4 py-4`}>
        <Link href="/terminos" className="hover:text-white hover:underline">
          Términos y condiciones
        </Link>
        <Link href="/privacidad" className="hover:text-white hover:underline">
          Privacidad
        </Link>
        <Link href="/cookies" className="hover:text-white hover:underline">
          Cookies
        </Link>
        <BotonConfigurarCookies className="hover:text-white" />
        <a href={DEFENSA_CONSUMIDOR_URL} target="_blank" rel="noopener noreferrer" className="hover:text-white hover:underline">
          Defensa de las y los consumidores. Para reclamos ingrese aquí
        </a>
      </nav>
      <p className={`mx-auto ${ancho} px-4 pb-4`}>
        {RESPONSABLE.fantasia} · {RESPONSABLE.nombre} · CUIT {RESPONSABLE.cuit}
      </p>
      <CreditoWeb ancho={ancho} />
    </footer>
  );
}

/** Bloque con los datos del responsable. */
export function DatosResponsable() {
  return (
    <ul>
      <li>
        <strong>Titular:</strong> {RESPONSABLE.nombre}
      </li>
      <li>
        <strong>CUIT:</strong> {RESPONSABLE.cuit}
      </li>
      <li>
        <strong>Nombre comercial:</strong> {RESPONSABLE.fantasia}
      </li>
      <li>
        <strong>Domicilio:</strong> {RESPONSABLE.domicilio}
      </li>
      <li>
        <strong>Correo:</strong> <a href={`mailto:${RESPONSABLE.correo}`}>{RESPONSABLE.correo}</a>
      </li>
      <li>
        <strong>WhatsApp:</strong> {RESPONSABLE.whatsapp}
      </li>
    </ul>
  );
}
