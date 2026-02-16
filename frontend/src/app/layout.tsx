import type { Metadata } from "next";
import {
  ClerkProvider,
  SignInButton,
  SignUpButton,
  SignedIn,
  SignedOut,
  UserButton,
} from "@clerk/nextjs";
import { Geist, Geist_Mono } from "next/font/google";
import "../styles/globals.css";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: "MarketIQ",
  description: "MarketIQ Analyzer",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <ClerkProvider>
      <html lang="fr" className="h-full">
        <body
          className={[
            "min-h-screen bg-slate-100 text-slate-900 antialiased",
            geistSans.variable,
            geistMono.variable,
          ].join(" ")}
        >
          {/* Top bar */}
          <header className="sticky top-0 z-50 w-full border-b border-slate-200 bg-white/80 backdrop-blur">
            <div className="mx-auto max-w-6xl px-4 sm:px-6">
              <div className="flex h-16 items-center justify-between">
                {/* Brand */}
                <div className="flex items-center gap-2">
                  <div className="h-9 w-9 rounded-xl bg-blue-600 text-white grid place-items-center font-bold">
                    M
                  </div>
                  <div className="leading-tight">
                    <div className="font-bold text-slate-900">MarketIQ</div>
                    <div className="text-xs text-slate-500">Analyzer</div>
                  </div>
                </div>

                {/* Auth */}
                <div className="flex items-center gap-3">
                  <SignedOut>
                    <SignInButton mode="redirect">
                      <button className="h-10 rounded-full border border-slate-200 bg-white px-4 text-sm font-medium text-slate-900 hover:bg-slate-50 transition">
                        Se connecter
                      </button>
                    </SignInButton>

                    <SignUpButton mode="redirect">
                      <button className="h-10 rounded-full bg-blue-600 px-4 text-sm font-medium text-white hover:bg-blue-700 transition">
                        Créer un compte
                      </button>
                    </SignUpButton>
                  </SignedOut>

                  <SignedIn>
                    <UserButton afterSignOutUrl="/" />
                  </SignedIn>
                </div>
              </div>
            </div>
          </header>

          {/* Page content */}
          <main className="mx-auto max-w-6xl px-4 sm:px-6 py-8">
            {children}
          </main>

          {/* Footer (optionnel) */}
          <footer className="border-t border-slate-200 bg-white">
            <div className="mx-auto max-w-6xl px-4 sm:px-6 py-6 text-sm text-slate-500">
              © {new Date().getFullYear()} MarketIQ — Tous droits réservés.
            </div>
          </footer>
        </body>
      </html>
    </ClerkProvider>
  );
}
