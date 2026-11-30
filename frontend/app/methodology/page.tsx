import Link from "next/link";
import { ArrowUpRight, CheckCircle2, Database, GitBranch, Layers3, SlidersHorizontal, Tags, TimerReset, Workflow } from "lucide-react";

const stages = [
  ["01", "Source ingestion", "Eight daily CIC-IDS2017 flow CSVs are read in chunks. The original files remain unchanged."],
  ["02", "Schema validation", "Column names are trimmed, 78 numeric attributes are identified, and the target label is normalised."],
  ["03", "Data cleaning", "Infinite values become missing values. A median imputer is fitted on training data only."],
  ["04", "Chunk-capped sampling", "A deterministic per-class cap limits the training workload while retaining every observed minority record."],
  ["05", "Model comparison", "Decision Tree, Extra Trees and LightGBM are fitted on the same stratified training partition."],
  ["06", "Flow inference", "The selected LightGBM pipeline aligns incoming columns, imputes missing values and returns a class, confidence and severity."],
];

export default function MethodologyPage() {
  return (
    <div className="content-page">
      <div className="page-head">
        <div><div className="eyebrow">METHOD / IMPLEMENTATION</div><h1>How the signal is processed.</h1><p>A reproducible flow-classification pipeline, with explicit boundaries around what the available data can prove.</p></div>
        <Link href="/dashboard" className="button button-subtle">Open workspace <ArrowUpRight size={14} /></Link>
      </div>
      <section className="method-hero panel">
        <div className="method-hero-copy"><div className="eyebrow">END-TO-END PIPELINE</div><h2>From flow statistics<br />to a labelled decision.</h2><p>Each record is represented by numeric flow features. The classifier estimates one of the 15 labels observed in the supplied benchmark export.</p><div className="pill-row"><span className="pill pill-green">Supervised multiclass</span><span className="pill pill-neutral">LightGBM selected</span><span className="pill pill-neutral">77 predictors</span></div></div>
        <div className="method-visual">
          <div className="method-node"><Database size={17} /><span>Daily CSVs<small>2.83M records</small></span></div>
          <div className="method-connector" />
          <div className="method-node"><SlidersHorizontal size={17} /><span>Preprocessing<small>77 numeric fields</small></span></div>
          <div className="method-connector" />
          <div className="method-node selected"><Layers3 size={17} /><span>LightGBM<small>15 classes</small></span></div>
          <div className="method-connector" />
          <div className="method-node"><Tags size={17} /><span>Prediction<small>Label + confidence</small></span></div>
        </div>
      </section>
      <section className="section-block">
        <div className="section-intro compact-intro"><div className="eyebrow">PROCESS</div><h2>Six stages, one data contract.</h2><p>The feature schema is shared by training and inference to avoid transformation drift.</p></div>
        <div className="process-grid">{stages.map(([n,t,b]) => <article className="process-card" key={n}><span className="process-number">{n}</span><div><h3>{t}</h3><p>{b}</p></div></article>)}</div>
      </section>
      <section className="two-col-content">
        <article className="panel detail-panel"><div className="eyebrow">TRAINING PROTOCOL</div><h2>What was actually evaluated</h2>
          <ul className="check-list"><li><CheckCircle2 size={15} /> 80/20 stratified record-level holdout</li><li><CheckCircle2 size={15} /> Random state fixed at 42</li><li><CheckCircle2 size={15} /> 48,060 rows retained in the training sample</li><li><CheckCircle2 size={15} /> 38,448 training rows and 9,612 test rows</li><li><CheckCircle2 size={15} /> Macro F1, weighted F1, accuracy and per-class metrics</li></ul>
        </article>
        <article className="panel detail-panel warning-panel"><div className="eyebrow">TEMPORAL EXTENSION</div><h2>Not evaluated on this export</h2>
          <p>The current daily CSVs contain neither timestamps nor flow identifiers. This means the data cannot support chronological splitting or observed attack-transition analysis.</p>
          <p>The API includes a timestamp-aware aggregation path for future timestamp-bearing files. It groups observed classifications into fixed windows and does not forecast a future stage.</p>
          <span className="status-tag pending">Requires timestamp-bearing flows</span>
        </article>
      </section>
      <section className="section-block imbalance-block">
        <div className="section-intro compact-intro"><div className="eyebrow">MODEL CHOICE</div><h2>Three candidates, same holdout.</h2><p>The comparison favoured LightGBM on the macro-F1 measure, which weights each class equally.</p></div>
        <div className="model-choice-grid">
          <div className="model-choice"><b>Decision Tree</b><strong>0.9271</strong><small>Macro F1</small><span>Single-tree baseline</span></div>
          <div className="model-choice"><b>Extra Trees</b><strong>0.9165</strong><small>Macro F1</small><span>Randomised tree ensemble</span></div>
          <div className="model-choice chosen"><i>SELECTED</i><b>LightGBM</b><strong>0.9424</strong><small>Macro F1</small><span>Gradient-boosted trees</span></div>
        </div>
      </section>
    </div>
  );
}
