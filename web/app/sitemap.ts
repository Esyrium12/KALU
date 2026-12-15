import type { MetadataRoute } from "next";

const CANONICAL_URL = "https://ferreteriakalu.com.ar";

export default function sitemap(): MetadataRoute.Sitemap {
  return [
    {
      url: CANONICAL_URL,
      lastModified: new Date(),
      changeFrequency: "daily",
      priority: 1,
    },
    ...["/terminos", "/privacidad", "/cookies"].map((ruta) => ({
      url: `${CANONICAL_URL}${ruta}`,
      lastModified: new Date("2026-12-15"),
      changeFrequency: "yearly" as const,
      priority: 0.2,
    })),
  ];
}
