import { describe, expect, it } from "vitest";
import { leerGuardado, VERSION_CONSENTIMIENTO } from "./consentimiento";

const ahora = new Date("2026-12-15T12:00:00Z");
const guardado = (extra: Record<string, unknown> = {}) =>
  JSON.stringify({ version: VERSION_CONSENTIMIENTO, fecha: "2026-12-01T00:00:00Z", estadisticas: true, asistente: false, ...extra });

describe("leerGuardado", () => {
  it("sin nada guardado: no decidió", () => {
    expect(leerGuardado(null, ahora)).toBeNull();
  });
  it("lee una elección válida", () => {
    expect(leerGuardado(guardado(), ahora)).toMatchObject({ estadisticas: true, asistente: false });
  });
  it("vencida a los 12 meses: vuelve a preguntar", () => {
    expect(leerGuardado(guardado({ fecha: "2025-12-01T00:00:00Z" }), ahora)).toBeNull();
  });
  it("otra versión de la política: vuelve a preguntar", () => {
    expect(leerGuardado(guardado({ version: VERSION_CONSENTIMIENTO + 1 }), ahora)).toBeNull();
  });
  it("datos rotos o incompletos: vuelve a preguntar", () => {
    expect(leerGuardado("{no es json", ahora)).toBeNull();
    expect(leerGuardado(guardado({ estadisticas: "si" }), ahora)).toBeNull();
    expect(leerGuardado(guardado({ fecha: "ayer" }), ahora)).toBeNull();
  });
});
