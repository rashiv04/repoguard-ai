import Link from "next/link";
import {
  ShieldCheck,
  ArrowUpRight,
  GitBranch,
  ScanLine,
  Code2,
} from "lucide-react";
export default function Home() {
  return (
    <div className="landing">
      <nav>
        <Link className="brand" href="/">
          <ShieldCheck />
          RepoGuard <span className="accent">AI</span>
        </Link>
        <Link href="/login">Sign in ↗</Link>
      </nav>
      <section className="hero">
        <div className="eyebrow">
          <span className="dot" /> REPOSITORY SECURITY, WITH EVIDENCE
        </div>
        <h1>
          Understand the risk.
          <br />
          <span>Ship with clarity.</span>
        </h1>
        <p>
          Turn your repository into a reviewable security audit.
          <br />
          Real scanning engines. Contextual AI. Coverage you can inspect.
        </p>
        <div className="actions">
          <Link className="button" href="/register">
            Start your workspace <ArrowUpRight size={18} />
          </Link>
          <Link className="button secondary" href="/login">
            Open dashboard
          </Link>
        </div>
        <div className="terminal">
          <div className="terminal-head">
            <span>◉ ◉ ◉</span> THE AUDIT PIPELINE
          </div>
          <div className="pipeline">
            <div>
              <GitBranch />
              <b>01 / Ingest</b>
              <p>
                Git checkout or secure ZIP
                <br />
                Commit-aware file inventory
              </p>
            </div>
            <div>
              <ScanLine />
              <b>02 / Inspect</b>
              <p>
                Semgrep · Gitleaks · OSV
                <br />
                Explicit status and limitations
              </p>
            </div>
            <div>
              <Code2 />
              <b>03 / Remediate</b>
              <p>
                Sanitized AI context
                <br />
                Reviewable suggestions
              </p>
            </div>
          </div>
          <footer>
            <span className="dot" /> Source stays untrusted. Evidence stays
            traceable.
          </footer>
        </div>
      </section>
      <footer className="landing-footer">
        REPOGUARD AI / PROFESSIONAL{" "}
        <span>Built for a careful second look.</span>
      </footer>
    </div>
  );
}
