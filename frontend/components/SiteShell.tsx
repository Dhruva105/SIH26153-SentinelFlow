"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Activity, ArrowUpRight, BookOpen, ChevronDown, CircleHelp, Command, FileText, Gauge, Github, Layers3, ShieldCheck, Workflow } from "lucide-react";
import { Brand } from "@/components/Brand";

const primary = [
  { href: "/dashboard", label: "Overview", icon: Gauge },
  { href: "/dashboard#analyzer", label: "Traffic analyzer", icon: Activity },
  { href: "/dashboard#alerts", label: "Alert queue", icon: ShieldCheck },
  { href: "/dashboard#model", label: "Model analytics", icon: Layers3 },
];
const secondary = [
  { href: "/methodology", label: "Methodology", icon: Workflow },
  { href: "/research", label: "Research notes", icon: BookOpen },
  { href: "/about", label: "Project details", icon: FileText },
];

export function SiteShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const isDashboard = pathname.startsWith("/dashboard");
  return (
    <div className={isDashboard ? "app-shell in-product" : "app-shell"}>
      <aside className="sidebar">
        <div className="sidebar-top">
          <Brand />
          <div className="workspace-switch">
            <span className="workspace-symbol">S</span>
            <span><b>SIH26153</b><small>Research workspace</small></span>
            <ChevronDown size={14} className="muted-icon" />
          </div>
          <div className="nav-group-label">WORKSPACE</div>
          <nav className="side-nav" aria-label="Workspace">
            {primary.map(({ href, label, icon: Icon }) => (
              <Link key={label} href={href} className={`side-link ${pathname === href || (href === "/dashboard" && pathname === "/dashboard") ? "active" : ""}`}>
                <Icon size={17} /><span>{label}</span>
                {label === "Alert queue" && <span className="nav-dot" />}
              </Link>
            ))}
          </nav>
          <div className="nav-group-label nav-space">PROJECT</div>
          <nav className="side-nav" aria-label="Project">
            {secondary.map(({ href, label, icon: Icon }) => (
              <Link key={href} href={href} className={`side-link ${pathname === href ? "active" : ""}`}>
                <Icon size={17} /><span>{label}</span>
              </Link>
            ))}
          </nav>
        </div>
        <div className="sidebar-bottom">
          <div className="help-panel">
            <div className="help-icon"><CircleHelp size={15} /></div>
            <div><b>Research prototype</b><small>Offline benchmark data</small></div>
            <ArrowUpRight size={14} />
          </div>
          <a href="https://github.com/Dhruva105" target="_blank" rel="noreferrer" className="side-link side-github">
            <Github size={16} /><span>GitHub profile</span><ArrowUpRight size={13} />
          </a>
          <div className="user-mini">
            <div className="avatar">DP</div>
            <div className="user-meta"><b>Dhruv Pal</b><small>Project researcher</small></div>
            <span className="online-indicator" title="Workspace local" />
          </div>
        </div>
      </aside>
      <div className="main-column">
        <header className="topbar">
          <div className="crumbs"><span>SIH 2026</span><span className="crumb-divider">/</span><b>{isDashboard ? "Security overview" : pathname.split("/")[1] || "Home"}</b></div>
          <div className="topbar-actions">
            <span className="environment-pill"><span className="status-pulse" /> Research environment</span>
            <span className="key-hint"><Command size={11} /> K</span>
            <div className="topbar-avatar">DP</div>
          </div>
        </header>
        <main>{children}</main>
        <footer className="app-footer">
          <span>SentinelFlow <i>·</i> SIH26153</span>
          <span>Research prototype · CIC-IDS2017</span>
        </footer>
      </div>
    </div>
  );
}
