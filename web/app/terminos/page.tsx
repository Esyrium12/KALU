import type { Metadata } from "next";
import Link from "next/link";
import { DatosResponsable, PaginaLegal } from "@/components/PaginaLegal";
import { DEFENSA_CONSUMIDOR_URL, RESPONSABLE } from "@/lib/legal";

export const metadata: Metadata = {
  title: "Términos y condiciones",
  description: "Condiciones de uso de la página de Ferretería KALU: precios, stock, ofertas, compras y garantías.",
  alternates: { canonical: "/terminos" },
};

export default function Terminos() {
  return (
    <PaginaLegal titulo="Términos y condiciones">
      <p>
        Estos términos regulan el uso de la página de {RESPONSABLE.fantasia}. Al usarla aceptás estas condiciones. Si no
        estás de acuerdo, no la uses.
      </p>

      <h2>1. Quiénes somos</h2>
      <DatosResponsable />

      <h2>2. Qué es esta página</h2>
      <p>
        Es un catálogo para consultar productos, precios, stock y ofertas del local. <strong>No vendemos por la página</strong>:
        las compras se hacen en el local o se coordinan por WhatsApp.
      </p>

      <h2>3. Precios, stock y fotos</h2>
      <ul>
        <li>Los precios están en pesos argentinos y se actualizan en tiempo real desde nuestro sistema de gestión.</li>
        <li>
          El stock que ves es el disponible en ese momento y puede agotarse por ventas en el local. Te lo confirmamos al
          momento de la compra.
        </li>
        <li>
          Si un precio aparece con un error evidente (por ejemplo, un dígito de menos), te avisamos antes de concretar la venta
          y podés decidir si seguís o no.
        </li>
        <li>Las fotos son ilustrativas: el color o el envase pueden variar según el lote del fabricante.</li>
      </ul>

      <h2>4. Ofertas y promociones</h2>
      <p>
        Cada oferta indica su vigencia o condiciones. Si no dice otra cosa, vale mientras se muestre en la página y hasta
        agotar stock.
      </p>

      <h2>5. Compras coordinadas a distancia</h2>
      <p>
        Si acordás una compra por WhatsApp u otro medio a distancia, tenés derecho a revocarla dentro de los 10 días corridos
        desde que recibís el producto o se celebra el contrato (lo último que ocurra), sin costo ni explicación, como
        establece el artículo 34 de la Ley 24.240 de Defensa del Consumidor. Para arrepentirte escribinos a{" "}
        <a href={`mailto:${RESPONSABLE.correo}`}>{RESPONSABLE.correo}</a> o por WhatsApp al {RESPONSABLE.whatsapp}. El
        producto se devuelve en el mismo estado en que lo recibiste.
      </p>

      <h2>6. Garantía</h2>
      <p>
        Los productos tienen la garantía legal de la Ley 24.240 y, cuando corresponda, la garantía del fabricante. Para
        hacerla valer acercate al local con el comprobante de compra.
      </p>

      <h2>7. Asistente con IA</h2>
      <p>
        Kal, el asistente, da recomendaciones automáticas y orientativas a partir del catálogo. Puede equivocarse: antes de
        comprar o de hacer un trabajo, confirmá con nuestro personal. Para trabajos de electricidad, gas o estructuras,
        consultá siempre con un profesional matriculado. Es opcional y se usa solo si lo activás (ver{" "}
        <Link href="/privacidad#asistente">Privacidad</Link>).
      </p>

      <h2>8. Uso correcto de la página</h2>
      <ul>
        <li>No intentes dañar, sobrecargar o acceder sin permiso a la página o a nuestros sistemas.</li>
        <li>No copies el catálogo de forma masiva ni automatizada para fines comerciales.</li>
        <li>No uses el asistente ni la suscripción para enviar contenido ilegal, ofensivo o datos de otras personas.</li>
      </ul>

      <h2>9. Propiedad intelectual</h2>
      <p>
        La marca {RESPONSABLE.fantasia}, el logo, Dieguito y los textos y diseños de la página son nuestros o los usamos con
        permiso. Las marcas y fotos de productos pertenecen a sus fabricantes. No podés usarlos sin autorización.
      </p>

      <h2>10. Enlaces a otros sitios</h2>
      <p>
        La página tiene enlaces a WhatsApp, redes sociales, Google Maps y SELLARA. Esos sitios tienen sus propias condiciones
        y no somos responsables de su contenido.
      </p>

      <h2>11. Disponibilidad</h2>
      <p>
        Hacemos lo posible para que la página funcione siempre, pero puede tener cortes por mantenimiento o fallas de
        terceros. Podemos cambiar o dar de baja secciones sin aviso.
      </p>

      <h2>12. Privacidad y cookies</h2>
      <p>
        El uso de tus datos se explica en la <Link href="/privacidad">Política de privacidad</Link> y en la{" "}
        <Link href="/cookies">Política de cookies</Link>.
      </p>

      <h2>13. Defensa del consumidor</h2>
      <p>
        Ante cualquier problema escribinos primero: queremos resolverlo. También podés hacer tu reclamo ante la autoridad de
        Defensa del Consumidor:{" "}
        <a href={DEFENSA_CONSUMIDOR_URL} target="_blank" rel="noopener noreferrer">
          Defensa de las y los consumidores. Para reclamos ingrese aquí
        </a>
        .
      </p>

      <h2>14. Cambios y ley aplicable</h2>
      <p>
        Podemos actualizar estos términos; la versión vigente es la publicada acá con su fecha. Se rigen por las leyes de la
        República Argentina. En caso de conflicto con un consumidor, son competentes los tribunales que correspondan según la
        Ley 24.240.
      </p>
    </PaginaLegal>
  );
}
