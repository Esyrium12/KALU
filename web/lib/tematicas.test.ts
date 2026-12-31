import { describe, expect, it } from "vitest";
import { DECORACIONES, tematicaVisible } from "./tematicas";

describe("temáticas por fecha", () => {
  it("muestra la de hoy con el saludo que manda SELLARA", () => {
    const t = tematicaVisible({ id: "navidad", grupo: "fiestas", saludo: "¡Felices fiestas!" }, null);
    expect(t).toMatchObject({ id: "navidad", saludo: "¡Felices fiestas!", efecto: "caer" });
  });

  it("la vista previa manda, y una inventada se ignora", () => {
    expect(tematicaVisible(null, "primavera")?.id).toBe("primavera");
    expect(tematicaVisible(null, "toString")).toBeNull();
    expect(tematicaVisible(undefined, "<b>")).toBeNull();
  });

  it("una temática nueva sin dibujo muestra solo el saludo", () => {
    expect(tematicaVisible({ id: "nueva", grupo: "fiestas", saludo: "Hola" }, null)).toMatchObject({ motivos: [], saludo: "Hola" });
  });

  it("los días de respeto no llevan adornos ni animación", () => {
    for (const id of ["memoria", "malvinas", "mujer"]) {
      expect(DECORACIONES[id]!.motivos).toEqual([]);
      expect(DECORACIONES[id]!.efecto).toBeUndefined();
    }
  });
});
