import { describe, expect, it } from "vitest";
import { filtrarLista, ordenarLista, siguienteOrden, type OrdenLista } from "./lista";
import type { ProductoTienda } from "./tipos";

const p = (codigo: string, extra: Partial<ProductoTienda> = {}): ProductoTienda => ({
  id: codigo,
  codigo,
  nombre: `Producto ${codigo}`,
  descripcion: null,
  marca: null,
  unidad: "unidad",
  rubroId: null,
  clasificacionId: null,
  precio: 1000,
  oferta: null,
  nivel: "hay",
  stock: 1,
  fotos: [],
  insignias: [],
  creadoAt: "2026-01-01T00:00:00.000Z",
  reingresoAt: null,
  popularidad: 0,
  ...extra,
});

const productos = [
  p("10", { precio: 300, rubroId: "r1", cambioPrecio: { anterior: 200, pct: 50, sube: true, at: "2026-12-28T00:00:00Z" } }),
  p("9", { precio: 100, cambioPrecio: { anterior: 200, pct: -50, sube: false, at: "2026-12-27T00:00:00Z" } }),
  p("100", { precio: null }),
];
const rubros = new Map([["r1", "Bulonería"]]);
const ids = (o: OrdenLista) => ordenarLista(productos, o, rubros).map((x) => x.id);

describe("lista de precios", () => {
  it("ordena códigos como números y deja los vacíos al final en los dos sentidos", () => {
    expect(ids({ columna: "codigo", asc: true })).toEqual(["9", "10", "100"]);
    expect(ids({ columna: "precio", asc: true })).toEqual(["9", "10", "100"]);
    expect(ids({ columna: "precio", asc: false })).toEqual(["10", "9", "100"]);
    expect(ids({ columna: "cambio", asc: false })).toEqual(["10", "9", "100"]);
  });

  it("filtra por texto, rubro y sentido del cambio", () => {
    const filtrar = (f: Partial<Parameters<typeof filtrarLista>[1]>) =>
      filtrarLista(productos, { q: "", rubro: null, cambio: "todos", ...f }).map((x) => x.id);
    expect(filtrar({ cambio: "subieron" })).toEqual(["10"]);
    expect(filtrar({ cambio: "bajaron" })).toEqual(["9"]);
    expect(filtrar({ rubro: "r1" })).toEqual(["10"]);
    expect(filtrar({ q: "producto 100" })).toEqual(["100"]);
  });

  it("tocar la misma columna invierte", () => {
    expect(siguienteOrden({ columna: "nombre", asc: true }, "nombre")).toEqual({ columna: "nombre", asc: false });
    expect(siguienteOrden({ columna: "nombre", asc: true }, "cambio")).toEqual({ columna: "cambio", asc: false });
  });
});
