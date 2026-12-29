import type { NextConfig } from "next";
import { API_TIENDA } from "./lib/config";

const config: NextConfig = {
  poweredByHeader: false,
  images: { unoptimized: true },
  // El enlace para confirmar la suscripción es de este dominio (igual que el remitente) y lo atiende SELLARA.
  async rewrites() {
    return [{ source: "/correo", destination: `${API_TIENDA}/correo` }];
  },
  async headers() {
    return [
      {
        source: "/(.*)",
        headers: [
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
          { key: "X-Frame-Options", value: "SAMEORIGIN" },
        ],
      },
    ];
  },
};

export default config;
