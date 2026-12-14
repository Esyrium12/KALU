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
  ];
}
