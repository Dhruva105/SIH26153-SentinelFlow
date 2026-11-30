import Link from "next/link";
import Image from "next/image";
import { ArrowUpRight, BookOpen, ClipboardList, ExternalLink, FileText, ShieldAlert } from "lucide-react";

const references = [
  { n: "[1]", title: "Toward Generating a New Intrusion Detection Dataset and Intrusion Traffic Characterization", detail: "I. Sharafaldin, A. H. Lashkari, and A. A. Ghorbani, ICISSP, 2018.", doi: "10.5220/0006639801080116", href: "https://doi.org/10.5220/0006639801080116" },
  { n: "[2]", title: "UNSW-NB15: a comprehensive data set for network intrusion detection systems", detail: "N. Moustafa and J. Slay, MilCIS, 2015.", doi: "10.1109/MILCIS.2015.7348942", href: "https://doi.org/10.1109/MILCIS.2015.7348942" },
  { n: "[3]", title: "Troubleshooting an Intrusion Detection Dataset: the CICIDS2017 Case Study", detail: "G. Engelen et al., IEEE Security and Privacy Workshops, 2021.", doi: "10.1109/SPW53761.2021.00009", href: "https://doi.org/10.1109/SPW53761.2021.00009" },
  { n: "[4]", title: "Errors in the CICIDS2017 Dataset and the Significant Differences in Detection Performances It Makes", detail: "M. Lanvin et al., CRiSIS, 2022, published 2023.", doi: "10.1007/978-3-031-31108-6_2", href: "https://doi.org/10.1007/978-3-031-31108-6_2" },
  { n: "[5]", title: "A survey of network-based intrusion detection data sets", detail: "M. Ring et al., Computers & Security, 2019.", doi: "10.1016/j.cose.2019.06.005", href: "https://doi.org/10.1016/j.cose.2019.06.005" },
];

export default function ResearchPage() {
  return (
    <div className="content-page">
      <div className="page-head">
        <div><div className="eyebrow">RESEARCH / EVIDENCE LEDGER</div><h1>Research, without inflated claims.</h1><p>What the current run supports, what remains untested, and the literature informing the work.</p></div>
        <span className="pill pill-warning">Draft for review</span>
      </div>
      <section className="research-summary panel">
        <div className="research-summary-head"><div className="research-icon"><FileText size={20} /></div><div><div className="eyebrow">WORKING PAPER</div><h2>A Reproducible Multiclass Network-Flow Classification Pipeline for CIC-IDS2017</h2><p>Dhruv Pal · Department of Computer Science and Engineering · Lovely Professional University</p></div></div>
        <div className="research-summary-stats"><div><small>SELECTED MODEL</small><b>LightGBM</b></div><div><small>ACCURACY</small><b>98.41%</b></div><div><small>MACRO F1</small><b>0.9424</b></div><div><small>TEST FLOWS</small><b>9,612</b></div></div>
        <div className="research-draft-note"><BookOpen size={15} /><span>The paper is a research draft based on the executed record-level experiment. It is not publication-validated, and the evaluation caveats must remain attached to the reported scores.</span></div>
      </section>
      <section className="section-block">
        <div className="section-intro compact-intro"><div className="eyebrow">RESULTS AT A GLANCE</div><h2>Measured on the uploaded export</h2><p>Three baseline models trained and evaluated on the same deterministic stratified sample.</p></div>
        <div className="paper-results-grid"><div><strong>0.9424</strong><span>Macro F1</span></div><div><strong>0.9842</strong><span>Weighted F1</span></div><div><strong>0.9503</strong><span>Balanced accuracy</span></div><div><strong>77</strong><span>Model features</span></div></div>
      </section>
      <section className="section-block">
        <div className="section-intro compact-intro"><div className="eyebrow">MODEL DIAGNOSTICS</div><h2>Where the model made its decisions.</h2><p>These figures are generated from the selected LightGBM model and the same held-out evaluation run.</p></div>
        <div className="figure-grid">
          <article className="panel figure-card"><div><h3>Top feature importance</h3><p>Split-based importance for the 20 highest-ranked input fields. It is not a causal explanation.</p></div><Image src="/data/feature_importance.png" alt="Top 20 LightGBM split-based feature importance" width={1400} height={900} /></article>
          <article className="panel figure-card"><div><h3>Holdout confusion matrix</h3><p>Observed versus predicted labels across the 9,612-record record-level holdout.</p></div><Image src="/data/confusion_matrix.png" alt="LightGBM confusion matrix for the held-out CIC-IDS2017 sample" width={1500} height={1200} /></article>
        </div>
      </section>
      <section className="section-block">
        <div className="section-intro compact-intro"><div className="eyebrow">LIMITATIONS</div><h2>What these results do not establish</h2></div>
        <div className="limitation-list">
          <article><span>01</span><div><h3>Record-level split risk</h3><p>The export omits flow/session identifiers needed for grouping. Duplicate or closely related records may appear in both training and test partitions, inflating scores.</p></div></article>
          <article><span>02</span><div><h3>Rare attack labels</h3><p>Heartbleed, Web Attack SQL Injection and Infiltration have 11, 21 and 36 rows in the full export. Their test supports are 2, 4 and 7, which is too small for stable class-level conclusions.</p></div></article>
          <article><span>03</span><div><h3>Temporal evidence is missing</h3><p>No timestamp or stable flow key is present in the uploaded 79-column export. The system cannot validate attack progression or future-stage prediction from these files.</p></div></article>
          <article><span>04</span><div><h3>Secondary dataset not supplied</h3><p>UNSW-NB15 is referenced as a planned secondary experiment, but no UNSW-NB15 CSVs were uploaded. No cross-dataset result is claimed.</p></div></article>
          <article><span>05</span><div><h3>Benchmark realism</h3><p>Prior audits have identified labelling, traffic-construction and duplicate-flow concerns in CIC-IDS2017. This implementation has not reconstructed PCAP traffic or independently verified ground-truth labels.</p></div></article>
        </div>
      </section>
      <section className="panel reference-panel">
        <div className="panel-heading"><div><div className="eyebrow">BIBLIOGRAPHY</div><h2>Sources consulted</h2><p>Verified titles, publication details and DOI links.</p></div><span className="pill pill-neutral">5 sources</span></div>
        <div className="reference-list">{references.map((ref) => <article key={ref.n}><span>{ref.n}</span><div><b>{ref.title}</b><small>{ref.detail}</small><a href={ref.href} target="_blank" rel="noreferrer">DOI: {ref.doi} <ExternalLink size={12} /></a></div></article>)}</div>
        <div className="source-links"><a href="https://www.unb.ca/cic/datasets/ids-2017.html" target="_blank" rel="noreferrer">CIC-IDS2017 official dataset page <ArrowUpRight size={13} /></a><a href="https://research.unsw.edu.au/projects/unsw-nb15-dataset" target="_blank" rel="noreferrer">UNSW-NB15 official dataset page <ArrowUpRight size={13} /></a></div>
      </section>
    </div>
  );
}
