import { afterEach, describe, expect, it, vi } from "vitest";
import { cargarTienda } from "./datos";

describe("catálogo para el primer render", () => {
  afterEach(() => vi.unstubAllGlobals());

  it("no usa la caché de datos: con más de 2 MB quedaba clavada en una copia vieja", async () => {
    const pedir = vi.fn().mockResolvedValue(new Response(JSON.stringify({ version: "nueva" })));
    vi.stubGlobal("fetch", pedir);
    expect((await cargarTienda())?.version).toBe("nueva");
    expect(pedir.mock.calls[0]![1]).toMatchObject({ cache: "no-store" });
    expect(pedir.mock.calls[0]![1]).not.toHaveProperty("next");
  });

  it("si SELLARA no responde, devuelve null", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new Error("corte")));
    expect(await cargarTienda()).toBeNull();
  });
});
