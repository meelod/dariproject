import "@fontsource/ibm-plex-sans/400.css";
import "@fontsource/ibm-plex-sans/500.css";
import "@fontsource/ibm-plex-sans/600.css";
import "@fontsource/ibm-plex-mono/400.css";
import "@fontsource/noto-naskh-arabic/400.css";
import "@fontsource/noto-naskh-arabic/600.css";
import "./globals.css";
import type { Metadata } from "next";
import type { ReactNode } from "react";
import { Footer, Header } from "@/components/Chrome";
import { LangProvider } from "@/lib/i18n";

export const metadata: Metadata = {
  title: { default: "DariKit and DariAccess", template: "%s | DariKit and DariAccess" },
  description:
    "Does AI help people equally well in Dari? The same tasks in English, Afghan Dari, Iranian Persian and Romanized Dari. Research in progress.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" dir="ltr">
      <body>
        <LangProvider>
          <a className="skip" href="#main">
            Skip to content
          </a>
          <Header />
          <main id="main" className="wrap">
            {children}
          </main>
          <Footer />
        </LangProvider>
      </body>
    </html>
  );
}
