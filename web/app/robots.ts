import type { MetadataRoute } from "next";

const CANONICAL_URL = "https://ferreteriakalu.com.ar";

export default function robots(): MetadataRoute.Robots {
  return {
    rules: {
      userAgent: "*",
      allow: "/",
    },
    sitemap: `${CANONICAL_URL}/sitemap.xml`,
  };
}
