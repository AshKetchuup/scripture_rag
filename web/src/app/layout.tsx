import type { Metadata, Viewport } from "next";
import { Cormorant_Garamond, Inter } from "next/font/google";
import Header from "@/components/Header";
import "./globals.css";

const display = Cormorant_Garamond({
  subsets: ["latin"],
  weight: ["300", "400", "500", "600"],
  variable: "--font-display",
  display: "swap",
});

const body = Inter({
  subsets: ["latin"],
  variable: "--font-body",
  display: "swap",
});

export const metadata: Metadata = {
  title: "Jnana: explore Eastern wisdom",
  description: "Ask questions about the Bhagavad Gita. Each answer cites the verse and the commentator.",
  openGraph: {
    title: "Jnana: explore Eastern wisdom",
    description: "Ask questions about the Bhagavad Gita. Each answer cites the verse and the commentator.",
    type: "website",
  },
};

// viewport-fit=cover lets `env(safe-area-inset-*)` report the real insets on notched phones;
// without it the composer's bottom padding and the header's top padding are always 0.
export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  viewportFit: "cover",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${display.variable} ${body.variable}`}>
      <body className="flex min-h-dvh flex-col pl-[env(safe-area-inset-left)] pr-[env(safe-area-inset-right)] font-sans antialiased">
        <Header />
        {children}
      </body>
    </html>
  );
}
