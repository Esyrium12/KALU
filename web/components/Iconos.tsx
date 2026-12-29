/** Íconos chicos en SVG (sin dependencias). Decorativos: `aria-hidden`. */
type P = { className?: string };
const base = (className?: string) => ({
  className: className ?? "size-5",
  viewBox: "0 0 24 24",
  fill: "none",
  stroke: "currentColor",
  strokeWidth: 2,
  strokeLinecap: "round" as const,
  strokeLinejoin: "round" as const,
  "aria-hidden": true,
});

export const IconoInstagram = ({ className }: P) => (
  <svg {...base(className)}>
    <rect x="3" y="3" width="18" height="18" rx="5" />
    <circle cx="12" cy="12" r="4" />
    <circle cx="17.5" cy="6.5" r="0.6" fill="currentColor" />
  </svg>
);

export const IconoFacebook = ({ className }: P) => (
  <svg {...base(className)}>
    <path d="M15 3h-2.5A4.5 4.5 0 0 0 8 7.5V10H5.5v3.5H8V21h3.5v-7.5H14l.5-3.5h-3V8a1 1 0 0 1 1-1H15z" />
  </svg>
);

export const IconoTiktok = ({ className }: P) => (
  <svg {...base(className)}>
    <path d="M14 3v11.5a3.5 3.5 0 1 1-3.5-3.5" />
    <path d="M14 3c.4 2.6 2.2 4.4 5 4.6" />
  </svg>
);

export const IconoBuscar = ({ className }: P) => (
  <svg {...base(className)}>
    <circle cx="11" cy="11" r="7" />
    <path d="m20 20-3.5-3.5" />
  </svg>
);
export const IconoCerrar = ({ className }: P) => (
  <svg {...base(className)}>
    <path d="M18 6 6 18M6 6l12 12" />
  </svg>
);
export const IconoFiltro = ({ className }: P) => (
  <svg {...base(className)}>
    <path d="M4 6h16M7 12h10M10 18h4" />
  </svg>
);
export const IconoEstrella = ({ className }: P) => (
  <svg {...base(className)} fill="currentColor" strokeWidth={1}>
    <path d="m12 3 2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1-4.4-4.3 6.1-.9z" />
  </svg>
);
export const IconoFuego = ({ className }: P) => (
  <svg {...base(className)}>
    <path d="M12 3s5 4.5 5 9.5A5 5 0 0 1 7 12.5C7 10 8.5 8.5 8.5 8.5S9 11 11 11c0-3 1-5.5 1-8Z" />
  </svg>
);
export const IconoFlecha = ({ className }: P) => (
  <svg {...base(className)}>
    <path d="M3 12a9 9 0 0 1 15.5-6.2L21 8M21 3v5h-5" />
  </svg>
);
export const IconoEnviar = ({ className }: P) => (
  <svg {...base(className)}>
    <path d="M22 2 11 13M22 2l-7 20-4-9-9-4z" />
  </svg>
);
export const IconoUbicacion = ({ className }: P) => (
  <svg {...base(className)}>
    <path d="M12 21s7-6.2 7-11.5a7 7 0 1 0-14 0C5 14.8 12 21 12 21Z" />
    <circle cx="12" cy="9.5" r="2.5" />
  </svg>
);
export const IconoSube = ({ className }: P) => (
  <svg className={className ?? "size-3"} viewBox="0 0 12 12" fill="currentColor" aria-hidden>
    <path d="M6 1.5 11.5 10.5H.5z" />
  </svg>
);
export const IconoBaja = ({ className }: P) => (
  <svg className={className ?? "size-3"} viewBox="0 0 12 12" fill="currentColor" aria-hidden>
    <path d="M6 10.5.5 1.5h11z" />
  </svg>
);
export const IconoWhatsapp = ({ className }: P) => (
  <svg className={className ?? "size-5"} viewBox="0 0 24 24" fill="currentColor" aria-hidden>
    <path d="M17.5 14.4c-.3-.1-1.7-.8-2-.9-.3-.1-.5-.1-.7.1-.2.3-.8.9-.9 1.1-.2.2-.3.2-.6.1-.3-.1-1.2-.5-2.3-1.4-.9-.8-1.4-1.7-1.6-2-.2-.3 0-.5.1-.6l.4-.5c.2-.2.2-.3.3-.5.1-.2 0-.4 0-.5l-.9-2.2c-.2-.6-.5-.5-.7-.5h-.6c-.2 0-.5.1-.8.4-.3.3-1 1-1 2.4s1 2.8 1.2 3c.1.2 2 3.1 4.9 4.3.7.3 1.2.5 1.6.6.7.2 1.3.2 1.8.1.6-.1 1.7-.7 1.9-1.4.2-.7.2-1.3.2-1.4-.1-.1-.3-.2-.6-.3ZM12 21.8a9.8 9.8 0 0 1-5-1.4l-.4-.2-3.7 1 1-3.6-.2-.4A9.8 9.8 0 1 1 12 21.8Zm8.4-18.2A11.8 11.8 0 0 0 1.8 17.9L.1 24l6.3-1.7a11.8 11.8 0 0 0 5.6 1.4c6.5 0 11.8-5.3 11.8-11.8 0-3.2-1.2-6.1-3.4-8.3Z" />
  </svg>
);
