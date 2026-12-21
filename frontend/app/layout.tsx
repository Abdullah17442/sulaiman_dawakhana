import type { Metadata } from "next";
import type { ReactNode } from "react";
import "./globals.css";

export const metadata: Metadata = {
  title: {
    default: "Sulaiman DawaKhana | Health agent",
    template: "%s | Sulaiman DawaKhana",
  },
  description:
    "A health information agent with model results presented as decision support.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
