"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  ShieldCheck,
  LayoutDashboard,
  FolderGit2,
  ScanLine,
  Settings,
  ArrowUpRight,
  LogOut,
} from "lucide-react";
import { api } from "./api";
export default function Shell({ children }: { children: React.ReactNode }) {
  const path = usePathname();
  return (
    <div className="workspace">
      <aside>
        <Link href="/" className="brand">
          <ShieldCheck />
          <span>
            RepoGuard<span className="accent"> AI</span>
          </span>
        </Link>
        <div className="edition">PROFESSIONAL / WORKSPACE</div>
        <nav>
          {[
            ["/dashboard", "Overview", LayoutDashboard],
            ["/repositories", "Repositories", FolderGit2],
            ["/history", "Scan history", ScanLine],
            ["/settings", "Settings", Settings],
          ].map(([href, label, Icon]: any) => (
            <Link
              key={href}
              href={href}
              className={path.startsWith(href) ? "active" : ""}
            >
              <Icon size={18} />
              {label}
            </Link>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <span className="dot" /> Evidence-led security
          <p>
            Real engines. Visible coverage.
            <br />
            No invented security scores.
          </p>
          <button
            className="ghost"
            onClick={async () => {
              await api("/auth/logout", { method: "POST" });
              location.href = "/login";
            }}
          >
            <LogOut size={15} /> Sign out
          </button>
        </div>
      </aside>
      <main>
        <header>
          <span>
            WORKSPACE <span className="muted"> / REPOSITORY INTELLIGENCE</span>
          </span>
          <Link href="/repositories/new" className="button small">
            New repository <ArrowUpRight size={15} />
          </Link>
        </header>
        <div className="page">{children}</div>
      </main>
    </div>
  );
}
