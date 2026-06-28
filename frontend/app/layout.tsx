import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Patient Intake Agent | Bilingual Urdu/English",
  description:
    "Secure bilingual medical intake processing — Urdu transcription to structured English clinical reports.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className="min-h-screen font-sans">{children}</body>
    </html>
  );
}
