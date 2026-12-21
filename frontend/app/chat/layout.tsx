import Link from "next/link";
import type { ReactNode } from "react";

export default function ChatLayout({ children }: { children: ReactNode }) {
  return (
    <main className="site-shell">
      <header className="topbar">
        <Link className="brand" href="/" aria-label="Sulaiman DawaKhana home">
          <span className="brand-mark" aria-hidden="true">✳</span>
          <span className="brand-name">Sulaiman DawaKhana</span>
        </Link>
        <nav className="nav-links" aria-label="Main navigation">
          <Link href="/">Home</Link>
          <Link className="nav-cta" href="/chat" aria-label="New conversation">New<span className="cta-extra"> conversation</span> <span aria-hidden="true">＋</span></Link>
        </nav>
      </header>
      {children}
      <footer className="chat-footer">For information and decision support. Not a medical diagnosis.</footer>
    </main>
  );
}
