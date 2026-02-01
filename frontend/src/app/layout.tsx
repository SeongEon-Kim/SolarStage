import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import Link from "next/link";
import "./globals.css";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: "SolarStage",
  description: "강의계획서 비교 & 마감 집중 주간 분석",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="ko">
      <body
        className={`${geistSans.variable} ${geistMono.variable} antialiased`}
      >
        <nav className="border-b border-surface-light px-6 py-3 flex items-center gap-6">
          <Link href="/" className="text-lg font-bold text-accent">
            SolarStage
          </Link>
          <Link href="/compare" className="text-sm hover:text-accent transition-colors">
            Compare
          </Link>
          <Link href="/deadline" className="text-sm hover:text-accent transition-colors">
            Deadline Peak
          </Link>
        </nav>
        <main className="max-w-6xl mx-auto px-6 py-8">{children}</main>
      </body>
    </html>
  );
}
