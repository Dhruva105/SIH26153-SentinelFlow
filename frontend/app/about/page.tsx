import { ArrowUpRight, Code2, GraduationCap, ShieldCheck, UserRound, Workflow } from "lucide-react";

const stack = ["Python", "Pandas", "NumPy", "Scikit-learn", "LightGBM", "FastAPI", "Next.js", "React", "TypeScript", "Recharts", "Docker", "Pytest"];

export default function AboutPage() {
  return (
    <div className="content-page">
      <div className="page-head"><div><div className="eyebrow">PROJECT / SIH 2026</div><h1>Built as a research system.</h1><p>Problem context, scope and technical implementation for the individual SIH project.</p></div><span className="pill pill-neutral">SIH26153</span></div>
      <section className="about-hero panel">
        <div className="about-stamp"><ShieldCheck size={30} /><span>NETWORK<br />INTELLIGENCE</span></div>
        <div><div className="eyebrow">OFFICIAL PROBLEM STATEMENT</div><h2>Network Attack Progression Classification</h2><p>Classify network flows as benign or attack types and use evolving traffic patterns to flag likely progression of an ongoing attack.</p></div>
      </section>
      <div className="two-col-content about-grid">
        <section className="panel detail-panel"><div className="eyebrow">PROJECT OWNER</div><div className="profile-row"><div className="profile-avatar">DP</div><div><h2>Dhruv Pal</h2><p>Individual project · Section K3P24RD</p></div></div><div className="info-row"><GraduationCap size={16} /><span>Lovely Professional University, Punjab, India</span></div><div className="info-row"><UserRound size={16} /><span>Department of Computer Science and Engineering</span></div><div className="info-row"><Code2 size={16} /><span>INT396 · SIH 2026</span></div></section>
        <section className="panel detail-panel"><div className="eyebrow">PROJECT SCOPE</div><h2>What this prototype does</h2><ul className="check-list"><li><ShieldCheck size={15} /> Multiclass prediction for 15 observed labels</li><li><ShieldCheck size={15} /> Batch CSV classification and confidence scoring</li><li><ShieldCheck size={15} /> Model performance and class diagnostics</li><li><ShieldCheck size={15} /> Timestamp-aware window aggregation when available</li><li><ShieldCheck size={15} /> Documented limitations and repeatable training</li></ul></section>
      </div>
      <section className="section-block">
        <div className="section-intro compact-intro"><div className="eyebrow">TECHNOLOGY</div><h2>Tools used in the build</h2></div>
        <div className="tech-chip-grid">{stack.map((item) => <span key={item}>{item}</span>)}</div>
      </section>
      <section className="project-ethics panel"><Workflow size={19} /><div><b>Research integrity</b><p>This is an offline benchmark prototype, not a deployed security operations centre. No live packet capture, live alert streaming, future-stage prediction or independent cross-dataset validation is claimed.</p></div></section>
    </div>
  );
}
