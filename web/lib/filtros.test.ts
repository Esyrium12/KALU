import { describe, expect, it } from "vitest";
import {
  aplicarFiltros,
  contarVistas,
  diaMes,
  porcentaje,
  FILTROS_VACIOS,
  filtrosAURL,
  filtrosDesdeURL,
  mensajeProducto,
  numeroWhatsapp,
  precioFinal,
} from "./filtros";
import type { ProductoTienda } from "./tipos";

const p = (id: string, extra: Partial<ProductoTienda> = {}): ProductoTienda => ({
  id,
  codigo: id,
  nombre: `Producto ${id}`,
  descripcion: null,
  marca: null,
  unidad: "unidad",
  rubroId: "r1",
  clasificacionId: "c1",
  precio: 1000,
  oferta: null,
  nivel: "hay",
  stock: 10,
  fotos: [],
  insignias: [],
  creadoAt: "2026-01-01T00:00:00.000Z",
  reingresoAt: null,
  popularidad: 0,
  ...extra,
});

const lista = [
  p("a", { nombre: "Martillo galponero", precio: 5000, insignias: ["nuevo"] }),
  p("b", { nombre: "Taladro percutor", precio: null, nivel: "agotado", stock: 0, insignias: ["agotado"] }),
  p("c", { nombre: "Pinza universal", precio: 3000, oferta: { texto: "-10 %", precioOferta: 2700, llevando: 1 }, insignias: ["descuento"] }),
  p("d", { nombre: "Tornillo madera", precio: 20, clasificacionId: "c2", insignias: ["oferta", "mas_buscado"] }),
];

describe("filtros", () => {
  it("ida y vuelta por la URL", () => {
    const f = { ...FILTROS_VACIOS, q: "martillo", rubro: "r1", min: 100, ver: "ofertas" as const, conStock: true, orden: "precio_asc" as const };
    expect(filtrosDesdeURL(new URLSearchParams(filtrosAURL(f).slice(1)))).toEqual(f);
    expect(filtrosAURL(FILTROS_VACIOS)).toBe("");
    expect(filtrosDesdeURL(new URLSearchParams("ver=cualquiera&orden=x&min=-3")).ver).toBeNull();
  });

  it("precio final usa la oferta directa", () => {
    expect(precioFinal(lista[2]!)).toBe(2700);
    expect(precioFinal(lista[1]!)).toBeNull();
  });

  it("busca sin acentos y por varias palabras", () => {
    expect(aplicarFiltros(lista, { ...FILTROS_VACIOS, q: "MARTÍLLO galp" }).map((x) => x.id)).toEqual(["a"]);
  });

  it("rango de precio deja afuera los agotados", () => {
    expect(aplicarFiltros(lista, { ...FILTROS_VACIOS, min: 1000, max: 4000 }).map((x) => x.id)).toEqual(["c"]);
  });

  it("clasificación, stock y atajos", () => {
    expect(aplicarFiltros(lista, { ...FILTROS_VACIOS, clasificacion: "c2" }).map((x) => x.id)).toEqual(["d"]);
    expect(aplicarFiltros(lista, { ...FILTROS_VACIOS, conStock: true }).map((x) => x.id)).not.toContain("b");
    expect(aplicarFiltros(lista, { ...FILTROS_VACIOS, ver: "ofertas" }).map((x) => x.id).sort()).toEqual(["c", "d"]);
    expect(contarVistas(lista)).toMatchObject({ novedades: 1, ofertas: 2, mas_buscados: 1, destacados: 1 });
  });

  it("los más buscados van antes que cualquier otra insignia, ordenados por cuánto se buscaron", () => {
    const l = [
      p("x", { insignias: ["oferta", "nuevo", "destacado", "descuento"], popularidad: 50 }),
      p("y", { insignias: ["mas_buscado", "oferta"], popularidad: 3 }),
      p("z", { insignias: ["mas_buscado"], popularidad: 9 }),
    ];
    expect(aplicarFiltros(l, FILTROS_VACIOS).map((x) => x.id)).toEqual(["z", "y", "x"]);
  });

  it("destacados primero y agotados al final", () => {
    const ids = aplicarFiltros(lista, FILTROS_VACIOS).map((x) => x.id);
    expect(ids[0]).toBe("d");
    expect(ids.at(-1)).toBe("b");
    expect(aplicarFiltros(lista, { ...FILTROS_VACIOS, orden: "precio_asc" }).map((x) => x.id)).toEqual(["d", "c", "a", "b"]);
  });
});

describe("cambios de precio", () => {
  const cambio = (sube: boolean, at: string) => ({ anterior: 900, pct: sube ? 11.1 : -10, sube, at });
  const conCambios = [
    p("sin"),
    p("sube", { cambioPrecio: cambio(true, "2026-12-20T10:00:00.000Z") }),
    p("baja", { cambioPrecio: cambio(false, "2026-12-27T10:00:00.000Z") }),
    p("agotado", { nivel: "agotado", cambioPrecio: cambio(true, "2026-12-28T10:00:00.000Z") }),
    p("consultar", { precio: null, cambioPrecio: cambio(false, "2026-12-28T10:00:00.000Z") }),
    p("nulo", { cambioPrecio: null }),
  ];
  const ids = (f: Partial<typeof FILTROS_VACIOS>) => aplicarFiltros(conCambios, { ...FILTROS_VACIOS, ...f }).map((x) => x.id);

  it("los enlaces del correo funcionan", () => {
    expect(filtrosDesdeURL(new URLSearchParams("ver=subieron")).ver).toBe("subieron");
    expect(filtrosDesdeURL(new URLSearchParams("ver=bajaron")).ver).toBe("bajaron");
    expect(filtrosDesdeURL(new URLSearchParams("orden=cambio")).orden).toBe("cambio");
  });

  it("subieron y bajaron, sin agotados ni productos sin precio", () => {
    expect(ids({ ver: "subieron" })).toEqual(["sube"]);
    expect(ids({ ver: "bajaron" })).toEqual(["baja"]);
    expect(contarVistas(conCambios)).toMatchObject({ subieron: 1, bajaron: 1 });
  });

  it("últimos cambios primero y sin cambio al final", () => {
    expect(ids({ orden: "cambio" }).slice(0, 2)).toEqual(["baja", "sube"]);
    expect(ids({ orden: "cambio" }).at(-1)).toBe("agotado");
  });

  it("sin los campos nuevos no hay cambios", () => {
    expect(contarVistas(lista)).toMatchObject({ subieron: 0, bajaron: 0 });
  });

  it("porcentaje sin signo y fecha en hora argentina", () => {
    expect(porcentaje(-8.5)).toBe("8,5 %");
    expect(diaMes("2026-12-27T01:00:00.000Z")).toBe("26/12");
  });
});

describe("WhatsApp", () => {
  it("normaliza el número de la marca", () => {
    expect(numeroWhatsapp("3751-345909")).toBe("5493751345909");
    expect(numeroWhatsapp("5493751345909")).toBe("5493751345909");
    expect(numeroWhatsapp("")).toBeNull();
  });

  it("mensaje del producto lleva nombre y código", () => {
    expect(mensajeProducto(lista[0]!, null)).toContain("Martillo galponero (cód. a)");
  });
});
