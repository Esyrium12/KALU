import type { Metadata } from "next";
import Link from "next/link";
import { BotonConfigurarCookies } from "@/components/AvisoCookies";
import { PaginaLegal } from "@/components/PaginaLegal";
import { RESPONSABLE } from "@/lib/legal";

export const metadata: Metadata = {
  title: "Política de cookies",
  description: "Qué cookies y almacenamiento usa la página de Ferretería KALU y cómo cambiar tu elección.",
  alternates: { canonical: "/cookies" },
};

export default function Cookies() {
  return (
    <PaginaLegal titulo="Política de cookies">
      <p>
        Las cookies y el almacenamiento local son pequeños datos que una página guarda en tu navegador. En{" "}
        {RESPONSABLE.fantasia} usamos lo mínimo y <strong>nada opcional se activa hasta que lo aceptes</strong>.
      </p>
      <p>
        <BotonConfigurarCookies className="bg-naranja rounded-full px-4 py-2 text-sm font-extrabold text-white no-underline hover:no-underline" />
      </p>

      <h2>Qué pasa antes de que elijas</h2>
      <p>
        La página se ve y funciona igual, pero no guardamos nada en tu navegador, no medimos visitas, no contamos los
        productos que mirás y el asistente con IA queda apagado.
      </p>

      <h2>Categorías</h2>
      <h3>Necesarias (siempre activas)</h3>
      <p>Hacen funcionar la página y recuerdan tu elección. No identifican a nadie.</p>
      <h3>Estadísticas (opcionales)</h3>
      <p>Miden visitas de forma anónima y cuentan qué productos se abren más para mostrar los «Más buscados».</p>
      <h3>Asistente con IA (opcional)</h3>
      <p>
        Permite usar a Kal. Lo que le escribís se envía a nuestro sistema y a un proveedor de inteligencia artificial. Ver{" "}
        <Link href="/privacidad#asistente">Privacidad</Link>.
      </p>

      <h2>Detalle</h2>
      <div className="overflow-x-auto">
        <table>
          <thead>
            <tr>
              <th>Nombre</th>
              <th>Tipo</th>
              <th>Para qué</th>
              <th>Categoría</th>
              <th>Duración</th>
              <th>De quién</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td>kalu-consentimiento</td>
              <td>Almacenamiento local</td>
              <td>Recordar qué aceptaste o rechazaste</td>
              <td>Necesaria</td>
              <td>12 meses</td>
              <td>{RESPONSABLE.fantasia}</td>
            </tr>
            <tr>
              <td>Vercel Web Analytics</td>
              <td>Script, sin cookies</td>
              <td>Contar visitas y páginas vistas de forma agregada</td>
              <td>Estadísticas</td>
              <td>No guarda nada en tu navegador</td>
              <td>Vercel Inc.</td>
            </tr>
            <tr>
              <td>Contador «Más buscado»</td>
              <td>Aviso al servidor, sin cookies</td>
              <td>Sumar una vista al producto que abrís (solo producto y día)</td>
              <td>Estadísticas</td>
              <td>No guarda nada en tu navegador</td>
              <td>{RESPONSABLE.fantasia} (SELLARA)</td>
            </tr>
            <tr>
              <td>Asistente Kal</td>
              <td>Envío de mensajes, sin cookies</td>
              <td>Responder tus consultas con productos de la tienda</td>
              <td>Asistente con IA</td>
              <td>No guarda nada en tu navegador; la conversación no se guarda</td>
              <td>{RESPONSABLE.fantasia} (SELLARA) y proveedor de IA</td>
            </tr>
          </tbody>
        </table>
      </div>
      <p>
        No usamos cookies de publicidad, ni píxeles de redes sociales, ni seguimiento entre sitios. Si algún día sumamos una,
        la vas a ver acá y te vamos a pedir permiso de nuevo.
      </p>

      <h2>Cómo cambiar tu elección</h2>
      <ul>
        <li>
          Desde <strong>«Configurar cookies»</strong> al pie de cualquier página.
        </li>
        <li>Borrando los datos del sitio en la configuración de tu navegador: te volvemos a preguntar.</li>
        <li>Tu elección vence a los 12 meses y te volvemos a preguntar.</li>
      </ul>

      <h2>Consultas</h2>
      <p>
        Escribinos a <a href={`mailto:${RESPONSABLE.correo}`}>{RESPONSABLE.correo}</a>. Más información en la{" "}
        <Link href="/privacidad">Política de privacidad</Link>.
      </p>
    </PaginaLegal>
  );
}
