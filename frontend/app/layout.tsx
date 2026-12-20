import type { Metadata, Viewport } from "next";
import { Geist } from "next/font/google";
import Link from "next/link";
import "./globals.css";

const sans = Geist({ variable: "--font-sans", subsets: ["latin"] });

export const metadata: Metadata = {
  title: { default: "E-Shop", template: "%s | E-Shop" },
  description: "A demo store where every product description is checked against the product's own data.",
};

export const viewport: Viewport = { themeColor: "#0b5d46", colorScheme: "light" };

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className={sans.variable}>
      <body>
        <header className="site-header">
          <div className="wrap">
            <Link href="/" className="brand"><span aria-hidden="true">🛒</span> E-Shop</Link>
            <nav>
              <Link href="/">Shop</Link>
              <Link href="/admin">Admin</Link>
              <a className="button" href="/architecture.html" target="_blank" aria-label="Architecture diagram (opens in a new tab)">Architecture</a>
            </nav>
          </div>
        </header>
        <main className="wrap">{children}</main>
      </body>
    </html>
  );
}
