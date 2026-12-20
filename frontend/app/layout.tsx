import type { Metadata } from "next";
import { Source_Serif_4 } from "next/font/google";
import "./globals.css";

// Serif headings: the product writes formal complaint letters, and the page
// should read like one. Body text stays on the system sans for legibility.
const serif = Source_Serif_4({
  variable: "--font-serif",
  subsets: ["latin"],
  weight: ["600", "700"],
});

export const metadata: Metadata = {
  title: "Wapas: what a company owes you when your refund is late",
  description:
    "Free checker for Indian consumers. See the legal deadlines for an online shopping refund or a failed UPI or card payment, the compensation you're owed, and what to do next.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en-IN" className={serif.variable}>
      <body>{children}</body>
    </html>
  );
}
