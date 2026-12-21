import Link from "next/link";

const features = [
  {
    icon: "⌕",
    title: "Ask health questions",
    description: "Have a guided conversation and ask follow-up questions in one place.",
  },
  {
    icon: "▧",
    title: "Review model results",
    description: "Review image model results and the guidance available for each output.",
  },
  {
    icon: "♡",
    title: "Understand the limits",
    description: "Results are decision support. They do not replace assessment by a healthcare professional.",
  },
];

function PulseIllustration() {
  return (
    <svg className="pulse-line" viewBox="0 0 320 90" fill="none" aria-hidden="true">
      <path d="M4 48h78l22-2 16-25 22 56 22-46 15 18 20-1h117" stroke="currentColor" strokeWidth="5" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export default function HomePage() {
  return (
    <main className="site-shell">
      <header className="topbar">
        <Link className="brand" href="/" aria-label="Sulaiman DawaKhana home">
          <span className="brand-mark" aria-hidden="true">✳</span>
          <span className="brand-name">Sulaiman DawaKhana</span>
        </Link>
        <nav className="nav-links" aria-label="Main navigation">
          <a href="#how-it-works">How it works</a>
          <a href="#about">About</a>
          <Link className="nav-cta" href="/chat" aria-label="Start a conversation">Start<span className="cta-extra"> a conversation</span> <span aria-hidden="true">↗</span></Link>
        </nav>
      </header>

      <section className="hero">
        <div>
          <span className="eyebrow">Thoughtful health information</span>
          <h1>Clarity for your health, <span>one question</span> at a time.</h1>
          <p className="hero-copy">
            Explore COVID-19 questions and understand available model results with a calm, guided agent.
          </p>
          <div className="hero-actions">
            <Link className="button-primary" href="/chat">Start a conversation <span aria-hidden="true">→</span></Link>
            <a className="button-secondary" href="#how-it-works">Learn how it works</a>
          </div>
          <div className="trust-row">
            <span className="trust-icon" aria-hidden="true">✓</span>
            <span>No account required · Start in a few seconds</span>
          </div>
        </div>

        <div className="hero-visual" aria-label="Illustration of a health result summary">
          <div className="orb" />
          <article className="health-card">
            <div className="card-topline"><span>Health overview</span><span><i className="status-dot" />Ready to help</span></div>
            <div className="pulse-art"><PulseIllustration /></div>
            <h3>A little more understanding</h3>
            <p>Ask a question, explore a result, or get help finding the right next step.</p>
            <div className="result-pill"><span>Agent status</span><strong>Here to help</strong></div>
          </article>
          <div className="floating-note"><span aria-hidden="true">✦</span><span>Clear, considered guidance</span></div>
        </div>
      </section>

      <section className="section" id="how-it-works">
        <div className="section-heading">
          <div><span className="eyebrow">A little more clarity</span><h2>Support that starts with a question</h2></div>
          <p>Explore information in a simple conversation, with model outputs kept distinct from clinical advice.</p>
        </div>
        <div className="feature-grid">
          {features.map((feature) => (
            <article className="feature-card" key={feature.title}>
              <span className="feature-icon" aria-hidden="true">{feature.icon}</span>
              <h3>{feature.title}</h3>
              <p>{feature.description}</p>
            </article>
          ))}
        </div>
      </section>

      <footer className="site-footer" id="about">
        <span>© {new Date().getFullYear()} Sulaiman DawaKhana</span>
        <span>For information and decision support. Not a medical diagnosis.</span>
      </footer>
    </main>
  );
}
