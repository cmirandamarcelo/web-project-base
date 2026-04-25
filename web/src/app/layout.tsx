import type { Metadata } from "next";
import "./globals.css";
import { Geist } from "next/font/google";
import { Toaster } from "@/components/ui/sonner";

const geist = Geist({ subsets: ["latin"], variable: "--font-sans" });

export const metadata: Metadata = {
  title: "Kern CRM",
  description: "Gestão operacional Kern Produções",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="pt-BR" className={`font-sans ${geist.variable}`}>
      <body>
        {children}
        <Toaster />
      </body>
    </html>
  );
}
