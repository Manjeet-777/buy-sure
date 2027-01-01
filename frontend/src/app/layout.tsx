import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "BuySure — India-First Multi-Marketplace Product Intelligence",
  description:
    "Authorized, explainable product intelligence across Indian e-commerce marketplaces.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-[#F8FAFC] font-sans text-[#0F172A] antialiased">
        {children}
      </body>
    </html>
  );
}
