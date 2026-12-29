import type { Metadata } from "next";
import Link from "next/link";
import { DatosResponsable, PaginaLegal } from "@/components/PaginaLegal";
import { RESPONSABLE } from "@/lib/legal";

export const metadata: Metadata = {
  title: "Política de privacidad",
  description: "Qué datos trata Ferretería KALU en su página, para qué, con quién y cómo ejercer tus derechos.",
  alternates: { canonical: "/privacidad" },
};

export default function Privacidad() {
  return (
    <PaginaLegal titulo="Política de privacidad">
      <p>
        En {RESPONSABLE.fantasia} cuidamos tus datos personales según la Ley 25.326 de Protección de los Datos Personales y
        su reglamentación. Acá te contamos qué datos tratamos cuando usás esta página, para qué y qué derechos tenés.
      </p>

      <h2>1. Responsable</h2>
      <DatosResponsable />

      <h2>2. Qué datos tratamos y para qué</h2>
      <h3>Navegación (necesario)</h3>
      <p>
        Para mostrarte la página, los productos, precios y stock al día, nuestros servidores reciben datos técnicos que
        envía cualquier navegador (dirección IP, tipo de navegador y la página pedida). Se usan solo para que la página
        funcione y para protegerla de abusos. No los usamos para identificarte ni para publicidad.
      </p>
      <h3>Búsquedas</h3>
      <p>
        Cuando buscás un producto, el texto de la búsqueda se envía a nuestro sistema para sugerirte productos. Tu dirección
        IP se usa por poco tiempo para limitar pedidos abusivos.
      </p>
      <h3 id="estadisticas">Estadísticas (solo con tu permiso)</h3>
      <p>
        Si lo aceptás, medimos visitas con Vercel Web Analytics (sin cookies, con datos agregados y sin seguimiento entre
        sitios) y contamos cuántas veces se abre cada producto para mostrar los «Más buscados». Ese contador guarda solo el
        producto y el día: no guarda quién lo miró.
      </p>
      <h3 id="asistente">Asistente con IA (solo con tu permiso)</h3>
      <p>
        Si activás a Kal, el asistente, lo que le escribís se envía a nuestro sistema de gestión y a un proveedor de
        inteligencia artificial para responderte con productos de la tienda. No guardamos la conversación. Tu dirección IP
        se usa por poco tiempo para limitar pedidos abusivos. Te pedimos que no escribas datos personales en el chat.
      </p>
      <h3 id="correo">Novedades por correo (si te suscribís)</h3>
      <p>
        Si dejás tu correo para recibir ofertas y novedades, lo guardamos para enviártelas. Primero te llega un correo para
        confirmar (doble confirmación) y cada envío trae un enlace para darte de baja. También podés pedir la baja
        escribiéndonos.
      </p>
      <h3>WhatsApp, redes sociales y Google Maps</h3>
      <p>
        Si tocás esos enlaces, salís de esta página y pasás a servicios de terceros (Meta, Google, TikTok), que tratan tus
        datos según sus propias políticas. Lo que nos escribas por WhatsApp lo usamos solo para responder tu consulta.
      </p>

      <h2>3. Base legal</h2>
      <p>
        Tratamos tus datos con tu consentimiento (estadísticas, asistente y correo) o porque son necesarios para darte el
        servicio que pedís (ver la página y buscar productos). Podés retirar tu consentimiento cuando quieras desde{" "}
        <Link href="/cookies">Configurar cookies</Link> o dándote de baja del correo, sin que eso afecte lo hecho antes.
      </p>

      <h2>4. Con quién compartimos datos</h2>
      <p>No vendemos ni cedemos tus datos. Para que la página funcione trabajamos con estos proveedores, que los tratan solo por cuenta nuestra:</p>
      <ul>
        <li>
          <strong>Vercel Inc.</strong>: aloja la página y, con tu permiso, mide visitas.
        </li>
        <li>
          <strong>SELLARA</strong> (sistema de gestión del comercio) y su infraestructura (Supabase): catálogo, fotos,
          búsquedas, asistente y lista de correo.
        </li>
        <li>
          <strong>Proveedor de inteligencia artificial</strong>: solo si usás el asistente.
        </li>
        <li>
          <strong>Proveedor de envío de correos</strong>: solo si te suscribís.
        </li>
      </ul>
      <p>
        Algunos de estos proveedores tienen servidores fuera de la Argentina. En ese caso la transferencia se hace con las
        garantías que exige la Ley 25.326 y su reglamentación.
      </p>

      <h2>5. Cuánto tiempo los guardamos</h2>
      <ul>
        <li>Correo de novedades: hasta que te des de baja.</li>
        <li>Datos técnicos y de límite de pedidos: el tiempo mínimo necesario por seguridad.</li>
        <li>Conversaciones con el asistente: no se guardan.</li>
        <li>Tu elección de cookies: 12 meses en tu navegador; después te volvemos a preguntar.</li>
      </ul>

      <h2>6. Tus derechos</h2>
      <p>
        Podés pedir acceso, rectificación, actualización o supresión de tus datos, y retirar tu consentimiento, escribiendo a{" "}
        <a href={`mailto:${RESPONSABLE.correo}`}>{RESPONSABLE.correo}</a>. Respondemos los pedidos de acceso dentro de los 10
        días corridos y los de rectificación o supresión dentro de los 5 días hábiles, como indica la ley.
      </p>
      <p className="destacado">
        El titular de los datos personales tiene la facultad de ejercer el derecho de acceso a los mismos en forma gratuita a
        intervalos no inferiores a seis meses, salvo que se acredite un interés legítimo al efecto conforme lo establecido en
        el artículo 14, inciso 3 de la Ley N° 25.326. La AGENCIA DE ACCESO A LA INFORMACIÓN PÚBLICA, en su carácter de Órgano
        de Control de la Ley N° 25.326, tiene la atribución de atender las denuncias y reclamos que interpongan quienes
        resulten afectados en sus derechos por incumplimiento de las normas vigentes en materia de protección de datos
        personales.
      </p>

      <h2>7. Seguridad</h2>
      <p>
        La página funciona con conexión cifrada (HTTPS) y solo publica datos de productos. Los datos internos del comercio no
        se exponen.
      </p>

      <h2>8. Menores de edad</h2>
      <p>
        La página no está pensada para menores. Si sos menor, pedí a un adulto responsable que te acompañe antes de usar el
        asistente o suscribirte.
      </p>

      <h2>9. Cambios</h2>
      <p>
        Si cambiamos esta política, publicamos la nueva versión acá con su fecha. Si el cambio afecta lo que aceptaste, te
        volvemos a pedir permiso.
      </p>
    </PaginaLegal>
  );
}
