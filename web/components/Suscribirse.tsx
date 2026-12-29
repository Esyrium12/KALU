"use client";

import { useState } from "react";
import Link from "next/link";
import { API_TIENDA } from "@/lib/config";

/** Novedades por correo: deja el correo y le llega un mail para confirmar (doble confirmación en SELLARA). */
export function Suscribirse() {
  const [email, setEmail] = useState("");
  const [estado, setEstado] = useState<"listo" | "enviando" | "ok" | "error">(
    "listo",
  );
  const [error, setError] = useState("");

  const enviar = async (e: React.FormEvent) => {
    e.preventDefault();
    setEstado("enviando");
    try {
      const r = await fetch(`${API_TIENDA}/suscribir`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, enlaceWeb: true }),
      });
      if (!r.ok) {
        const j = (await r.json().catch(() => null)) as {
          error?: string;
        } | null;
        setError(j?.error ?? "No se pudo anotar el correo. Probá de nuevo.");
        setEstado("error");
        return;
      }
      setEstado("ok");
    } catch {
      setError("Sin conexión. Probá de nuevo.");
      setEstado("error");
    }
  };

  if (estado === "ok") {
    return (
      <p className="text-sm" role="status">
        ¡Listo! Te mandamos un correo a{" "}
        <strong className="text-white">{email}</strong>: abrilo y tocá
        «Tocá acá para confirmar». Si no lo ves, mirá en spam.
      </p>
    );
  }

  return (
    <form onSubmit={enviar} className="space-y-2">
      <label
        htmlFor="suscribir-email"
        className="block text-sm font-bold text-white"
      >
        Recibí ofertas y novedades por correo
      </label>
      <div className="flex gap-2">
        <input
          id="suscribir-email"
          type="email"
          required
          autoComplete="email"
          maxLength={254}
          placeholder="tu@correo.com"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          className="min-w-0 flex-1 rounded-lg bg-white px-3 py-2 text-sm text-neutral-900"
        />
        <button
          type="submit"
          disabled={estado === "enviando"}
          className="bg-naranja rounded-lg px-4 py-2 text-sm font-bold text-white disabled:opacity-60"
        >
          {estado === "enviando" ? "Enviando…" : "Suscribirme"}
        </button>
      </div>
      {estado === "error" ? (
        <p className="text-sm text-red-300" role="alert">
          {error}
        </p>
      ) : (
        <p className="text-xs text-white/60">
          Te llega un correo para confirmar. Te podés dar de baja cuando
          quieras. Al suscribirte aceptás la{" "}
          <Link href="/privacidad#correo" className="underline underline-offset-2 hover:text-white">
            Política de privacidad
          </Link>
          .
        </p>
      )}
    </form>
  );
}
