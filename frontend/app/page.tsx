import Link from "next/link";
import { ArrowRight, ArrowUpRight, Activity, Radar, ShieldCheck, Network, ScanSearch, ChartNoAxesCombined, FileText, Clock3 } from "lucide-react";

const capabilities = [
  { icon: ScanSearch, number: "01", title: "Flow-level classification", body: "Map numeric flow statistics to a benign or attack-family label using a persisted multiclass model." },
  { icon: ChartNoAxesCombined, number: "02", title: "Evidence-first analytics", body: "Explore the measured holdout metrics, class-wise scores, feature importance and source-data profile." },
  { icon: Clock3, number: "03", title: "Conditional temporal analysis", body: "Aggregate predicted flows into time windows only when the incoming file contains parseable timestamps." },
];

export default function HomePage() {
  return (
    <div className="marketing-page">
      <section className="hero-block">
        <div className="hero-copy">
          <div className="eyebrow hero-eyebrow"><span className="status-pulse" /> NETWORK INTELLIGENCE / SIH 2026</div>
          <h1>Read the signal.<br /><span>Classify the threat.</span></h1>
          <p className="hero-lede">A research-built network flow classifier that turns traffic features into interpretable attack labels, backed by measured experiments rather than dashboard theatre.</p>
          <div className="hero-actions">
            <Link href="/dashboard" className="button button-primary button-large">Open security workspace <ArrowRight size={16} /></Link>
            <Link href="/methodology" className="text-link">Explore methodology <ArrowUpRight size={15} /></Link>
          </div>
          <div className="hero-meta">
            <span><i /> CIC-IDS2017</span><span><i /> 15 observed labels</span><span><i /> 77 model features</span>
          </div>
        </div>
        <div className="hero-visual" aria-label="Illustration of network flows passing through a classifier">
          <div className="visual-topline"><span>FLOW ROUTING / 01</span><span className="visual-live"><i /> MODEL INCLUDED</span></div>
          <div className="network-canvas">
            <div className="network-grid" />
            <svg className="network-svg" viewBox="0 0 620 380" fill="none" aria-hidden="true">
              <path d="M38 78 C150 78 165 150 260 150 S390 90 560 92" stroke="#547b66" strokeWidth="1.4" />
              <path d="M38 186 C140 186 173 186 260 186 S405 260 560 263" stroke="#547b66" strokeWidth="1.4" />
              <path d="M38 290 C130 290 176 216 260 216 S405 155 560 150" stroke="#547b66" strokeWidth="1.4" />
              <path d="M260 150 L260 216" stroke="#547b66" strokeWidth="1.4" />
              <path d="M260 186 C310 186 320 186 360 186" stroke="#84bd98" strokeWidth="1.8" strokeDasharray="5 7" />
              <circle cx="38" cy="78" r="5" fill="#91cfa3" /><circle cx="38" cy="186" r="5" fill="#d69c59" /><circle cx="38" cy="290" r="5" fill="#91cfa3" />
              <circle cx="260" cy="150" r="4" fill="#91cfa3" /><circle cx="260" cy="186" r="5" fill="#91cfa3" /><circle cx="260" cy="216" r="4" fill="#91cfa3" />
              <circle cx="560" cy="92" r="5" fill="#91cfa3" /><circle cx="560" cy="150" r="5" fill="#d69c59" /><circle cx="560" cy="263" r="5" fill="#91cfa3" />
              <circle cx="360" cy="186" r="28" fill="#16231c" stroke="#77ad89" strokeWidth="1.4" /><circle cx="360" cy="186" r="18" fill="#1e3327" stroke="#3f674e" />
              <path d="M354 187 l5 5 9 -11" stroke="#a4d2b1" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
              <circle cx="150" cy="78" r="2.5" fill="#b9d6c2" /><circle cx="174" cy="186" r="2.5" fill="#d6a46e" /><circle cx="194" cy="253" r="2.5" fill="#b9d6c2" />
            </svg>
            <div className="node-label node-source">INBOUND FLOWS <small>78 statistical fields</small></div>
            <div className="node-label node-classifier">CLASSIFIER <small>LightGBM / multiclass</small></div>
            <div className="node-label node-output">LABEL + CONFIDENCE <small>15 observed classes</small></div>
            <div className="flow-tag tag-benign"><span /> BENIGN</div>
            <div className="flow-tag tag-port"><span /> PORTSCAN</div>
            <div className="flow-tag tag-ddos"><span /> DDOS</div>
          </div>
          <div className="visual-footer"><span>PIPELINE STATUS <b>READY</b></span><span>LOCAL MODEL ARTIFACT <b>3.1 MB</b></span></div>
        </div>
      </section>

      <section className="proof-strip">
        <div><small>MODEL SELECTED</small><b>LightGBM</b><span>Best macro-F1 of tested baselines</span></div>
        <div><small>HOLDOUT ACCURACY</small><b>98.41%</b><span>Stratified record-level test split</span></div>
        <div><small>MACRO F1</small><b>0.9424</b><span>Unweighted class average</span></div>
        <div><small>TRAINED ON</small><b>48,060</b><span>Stratified working sample</span></div>
      </section>

      <section className="section-block capability-block">
        <div className="section-intro"><div className="eyebrow">THE SYSTEM</div><h2>Signal over spectacle.</h2><p>One focused workflow: inspect network-flow data, classify activity, and understand what the available evidence can support.</p></div>
        <div className="capability-grid">
          {capabilities.map(({ icon: Icon, number, title, body }) => <article className="capability-card" key={number}>
            <div className="capability-top"><span>{number}</span><Icon size={19} /></div><h3>{title}</h3><p>{body}</p>
          </article>)}
        </div>
      </section>

      <section className="research-callout">
        <div className="callout-symbol"><Radar size={25} /></div>
        <div><div className="eyebrow">RESEARCH BOUNDARY</div><h2>A classifier is not a crystal ball.</h2><p>The supplied CIC-IDS2017 CSV export has no timestamp or flow identifier. The current experiment evaluates flow classification; chronological attack progression remains an explicit, unvalidated extension.</p></div>
        <Link href="/research" className="text-link">Read limitations <ArrowUpRight size={15} /></Link>
      </section>

      <section className="bottom-cta"><div><div className="eyebrow">SIH26153 / INDIVIDUAL PROJECT</div><h2>Move from dataset to decision.</h2><p>Explore the evidence, run a batch analysis, and review the implementation choices.</p></div><Link href="/dashboard" className="button button-primary">Enter workspace <ArrowRight size={16} /></Link></section>
    </div>
  );
}
