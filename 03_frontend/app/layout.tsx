import type { Metadata, Viewport } from "next";
import localFont from "next/font/local";

import { AppShell } from "@/components/layout/app-shell";
import { ModoLeituraBanner } from "@/components/modo-leitura-banner";
import { SwRegister } from "@/components/sw-register";
import { ThemeProvider } from "@/components/theme-provider";
import { cn, withBasePath } from "@/lib/utils";

import "./globals.css";

/*
 * Tipografia "Prancha Técnica":
 * - Archivo (variável, eixo `wdth`): títulos e rótulos de seção, usada expandida.
 * - IBM Plex Sans: texto corrido e interface.
 * - IBM Plex Mono: dados — KPIs, nº de contrato, códigos, datas (tabular-nums).
 *
 * Os arquivos ficam no repositório (`app/fonts`, subconjunto latin, licença OFL): com
 * `next/font/google` o build baixava as fontes e quebrava quando o Google respondia diferente.
 */
const archivo = localFont({
  src: "./fonts/archivo-latin.woff2",
  weight: "100 900",
  declarations: [{ prop: "font-stretch", value: "62% 125%" }],
  variable: "--font-display",
  display: "swap",
});

const plexSans = localFont({
  src: "./fonts/ibm-plex-sans-latin.woff2",
  weight: "100 700",
  variable: "--font-sans",
  display: "swap",
});

const plexMono = localFont({
  src: [
    { path: "./fonts/ibm-plex-mono-latin-400.woff2", weight: "400" },
    { path: "./fonts/ibm-plex-mono-latin-500.woff2", weight: "500" },
    { path: "./fonts/ibm-plex-mono-latin-600.woff2", weight: "600" },
  ],
  variable: "--font-mono",
  display: "swap",
});

export const metadata: Metadata = {
  title: {
    default: "Garra Perícias e Avaliações · Laudos Técnicos",
    template: "%s · Garra Perícias e Avaliações",
  },
  description:
    "Sistema de automação de relatórios de inspeção predial (RFO, LTIP, vistorias cautelares) da Garra Perícias e Avaliações.",
  manifest: withBasePath("/manifest.json"),
  icons: {
    icon: withBasePath("/icon.svg"),
  },
  appleWebApp: {
    capable: true,
    statusBarStyle: "default",
    title: "Garra Perícias",
  },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: [
    { media: "(prefers-color-scheme: light)", color: "#F3F0E8" },
    { media: "(prefers-color-scheme: dark)", color: "#0E1114" },
  ],
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html
      lang="pt-BR"
      className={cn(archivo.variable, plexSans.variable, plexMono.variable)}
      suppressHydrationWarning
    >
      <body className="font-sans antialiased">
        <SwRegister />
        <ThemeProvider attribute="class" defaultTheme="system" enableSystem disableTransitionOnChange>
          <AppShell>{children}</AppShell>
          <ModoLeituraBanner />
        </ThemeProvider>
      </body>
    </html>
  );
}
