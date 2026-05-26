import type { Metadata } from "next";
import localFont from "next/font/local";
import "./globals.css";

const geistSans = localFont({
  src: "./fonts/GeistVF.woff",
  variable: "--font-geist-sans",
  weight: "100 900",
});
const geistMono = localFont({
  src: "./fonts/GeistMonoVF.woff",
  variable: "--font-geist-mono",
  weight: "100 900",
});

export const metadata: Metadata = {
  title: "Research Paper Helper — AI Multi-Agent",
  description: "AI-powered multi-agent research paper generation system",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className={`${geistSans.variable} ${geistMono.variable} antialiased min-h-screen`}
        style={{ fontFamily: "var(--font-geist-sans), system-ui, sans-serif" }}>
        <nav className="fixed top-0 left-0 right-0 z-50 bg-white/90 backdrop-blur-md border-b border-blue-100 shadow-sm">
          <div className="max-w-7xl mx-auto px-6 h-14 flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="w-8 h-8 rounded-lg hero-gradient flex items-center justify-center shadow-sm">
                <span className="text-white text-sm">📄</span>
              </div>
              <span className="font-bold text-lg text-gray-900 tracking-tight">ResearchAI</span>
              <span className="hidden sm:inline-flex items-center gap-1 text-xs font-medium bg-blue-50 text-blue-600 border border-blue-200 rounded-full px-2.5 py-0.5">
                <span className="w-1.5 h-1.5 rounded-full bg-blue-500 animate-pulse inline-block" />
                Multi-Agent
              </span>
            </div>
            <div className="flex items-center gap-4 text-sm text-gray-500">
              <span className="hidden md:block">Powered by Claude Opus</span>
              <a href="/" className="text-blue-600 font-medium hover:text-blue-700">New Research</a>
            </div>
          </div>
        </nav>
        <main className="pt-14 min-h-screen">{children}</main>
      </body>
    </html>
  );
}
