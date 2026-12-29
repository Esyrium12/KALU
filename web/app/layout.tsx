import type { Metadata, Viewport } from "next";
import localFont from "next/font/local";
import { AvisoCookies } from "@/components/AvisoCookies";
import { MARCA, SITIO_URL } from "@/lib/config";
import "./globals.css";

const montserrat = localFont({
  src: [
    { path: "./fonts/Montserrat-Medium.ttf", weight: "500" },
    { path: "./fonts/Montserrat-SemiBold.ttf", weight: "600" },
    { path: "./fonts/Montserrat-Bold.ttf", weight: "700" },
    { path: "./fonts/Montserrat-ExtraBold.ttf", weight: "800" },
    { path: "./fonts/Montserrat-Black.ttf", weight: "900" },
  ],
  variable: "--font-montserrat",
  display: "swap",
});

const descripcion = `${MARCA.brand_name} en ${MARCA.location}. Mirá productos, precios, stock y ofertas en tiempo real. ${MARCA.slogan}.`;

export const metadata: Metadata = {
  metadataBase: new URL(SITIO_URL),
  title: { default: `${MARCA.brand_name} · Productos y ofertas`, template: `%s · ${MARCA.brand_name}` },
  description: descripcion,
  openGraph: {
    title: MARCA.brand_name,
    description: descripcion,
    url: SITIO_URL,
    locale: "es_AR",
    type: "website",
    images: [{ url: "/img/logo-512.png", width: 512, height: 512 }],
  },
  icons: {
    icon: [
      { url: "/img/logo-192.png", sizes: "192x192", type: "image/png" },
      { url: "/img/logo-512.png", sizes: "512x512", type: "image/png" },
    ],
    shortcut: "/img/logo-192.png",
    apple: "/img/logo-192.png",
  },
};

export const viewport: Viewport = { themeColor: "#181B22", width: "device-width", initialScale: 1 };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="es-AR" className={montserrat.variable}>
      <body className="min-h-dvh font-sans">
        {children}
        <AvisoCookies />
      </body>
    </html>
  );
}
