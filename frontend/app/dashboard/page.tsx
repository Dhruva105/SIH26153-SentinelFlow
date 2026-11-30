"use client";

import { useEffect, useMemo, useState } from "react";
import { Activity, AlertTriangle, ArrowUpRight, CheckCircle2, CircleHelp, Database, Gauge, Layers, RefreshCw, Shield, ShieldAlert, ShieldCheck, Timer, WifiOff } from "lucide-react";
import { ClassDistributionChart, ModelComparisonChart } from "@/components/Charts";
import { MetricCard } from "@/components/MetricCard";
import { TrafficAnalyzer } from "@/components/TrafficAnalyzer";
import { Analytics, API_BASE, compact, fetchJson, pct } from "@/lib/api";

type Health = { status: string; model_ready: boolean; model_error?: string | null };
type Alert = { id: string; observed_at: string; predicted_label: string; confidence: number; severity: string; trigger: string };

export default function DashboardPage() {
  const [analytics, setAnalytics] = useState<Analytics | null>(null);
  const [health, setHealth] = useState<Health | null>(null);
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [apiOnline, setApiOnline] = useState(false);
  const [alertError, setAlertError] = useState("");
  const [loading, setLoading] = useState(true);

  async function load() {
    setLoading(true);
    try {
      const a = await fetchJson<Analytics>("/analytics");
      setAnalytics(a);
      setApiOnline(true);
      const h = await fetchJson<Health>("/health");
      setHealth(h);
      const alertResult = await fetchJson<{alerts: Alert[]}>("/alerts");
      setAlerts(alertResult.alerts);
      setAlertError("");
    } catch {
      setApiOnline(false);
      try {
        const res = await fetch("/data/metrics.json", { cache: "no-store" });
        if (res.ok) setAnalytics(await res.json());
      } catch { /* page keeps the explicit empty state */ }
      setAlertError("Connect the FastAPI service to see alerts from this browser session.");
    } finally { setLoading(false); }
  }

  useEffect(() => { void load(); }, []);

  const distribution = analytics?.dataset_profile?.class_distribution || {};
  const metrics = analytics?.summary;
  const totalBenign = distribution["BENIGN"] || 0;
  const totalRows = analytics?.dataset_profile?.rows_scanned || Object.values(distribution).reduce((a,b) => a+b,0);
  const malicious = totalRows - totalBenign;
  const classRows = useMemo(() => (analytics?.class_metrics || []).slice().sort((a,b) => a.f1_score-b.f1_score), [analytics]);

  return (
    <div className="dashboard-page">
      <div className="page-head">
        <div><div className="eyebrow">SECURITY WORKSPACE / 30 NOV 2026</div><h1>Network overview</h1><p>Model performance, source-data coverage and flow inspection in one place.</p></div>
        <div className="page-head-actions">
          <span className={`connection-state ${apiOnline ? "connected" : "disconnected"}`}><i />{apiOnline ? "API connected" : "API not connected"}</span>
          <button className="button button-subtle" onClick={() => void load()}><RefreshCw size={14} /> Refresh data</button>
        </div>
      </div>

      {!apiOnline && <div className="connection-banner"><WifiOff size={17} /><div><b>Showing saved experiment results</b><span>Live prediction and alert endpoints are unavailable until the FastAPI backend is running. Historical metrics below are read from the completed local experiment.</span></div><code>{API_BASE}</code></div>}
      {health && !health.model_ready && <div className="inline-error"><AlertTriangle size={15} />The backend is reachable, but the model artifact is not available.</div>}

      <div className="section-title-row"><div><h2>Evaluation snapshot</h2><p>Measured on the 20% stratified holdout, not live network traffic.</p></div><span className="pill pill-neutral">CIC-IDS2017 · 8 daily files</span></div>
      <div className="metrics-grid">
        <MetricCard label="Holdout accuracy" value={pct(metrics?.accuracy)} detail="Selected model: LightGBM" icon={Gauge} tone="green" />
        <MetricCard label="Macro F1" value={metrics ? metrics.macro_f1.toFixed(4) : "—"} detail="Equal weight per observed class" icon={Activity} tone="blue" />
        <MetricCard label="Flows scanned" value={compact(totalRows)} detail={`${compact(totalBenign)} benign · ${compact(malicious)} attack-labelled`} icon={Database} tone="amber" />
        <MetricCard label="Model features" value={String(metrics?.feature_count ?? "—")} detail={`${analytics?.dataset_profile?.class_count ?? "—"} output classes`} icon={Layers} tone="neutral" />
      </div>

      <div className="dashboard-grid dashboard-grid-main">
        <section className="panel chart-panel">
          <div className="panel-heading"><div><div className="eyebrow">SOURCE LABELS</div><h2>Class distribution</h2><p>Original labels in all uploaded daily CSV files.</p></div><span className="quiet-tag">2.83M rows</span></div>
          {Object.keys(distribution).length ? <ClassDistributionChart data={distribution} /> : <div className="empty-state">Dataset profile is not available.</div>}
          <div className="chart-footnote"><AlertTriangle size={13} /> Strong label imbalance is present; accuracy alone is not an adequate metric.</div>
        </section>
        <section className="panel chart-panel">
          <div className="panel-heading"><div><div className="eyebrow">MODEL SELECTION</div><h2>Baseline comparison</h2><p>Macro and weighted F1 across the same holdout.</p></div><span className="model-chip"><span />{analytics?.selected_model || "—"}</span></div>
          {analytics?.comparison ? <ModelComparisonChart rows={analytics.comparison} /> : <div className="empty-state">Model comparison is not available.</div>}
          <div className="comparison-list">
            {(analytics?.comparison || []).map((r) => <div key={String(r.model)}><span>{String(r.model)}</span><b>{pct(Number(r.macro_f1))}</b><small>Macro F1</small></div>)}
          </div>
        </section>
      </div>

      <div className="dashboard-grid dashboard-grid-secondary">
        <section className="panel status-panel">
          <div className="panel-heading"><div><div className="eyebrow">DATA QUALITY</div><h2>What the source contains</h2></div><span className="pill pill-warning">Review required</span></div>
          <div className="quality-list">
            <div><span className="quality-icon"><Database size={15} /></span><span><b>2,830,743</b><small>Rows across eight CSVs</small></span><CheckCircle2 size={15} className="quality-check" /></div>
            <div><span className="quality-icon"><Layers size={15} /></span><span><b>79 columns</b><small>78 numeric features + Label</small></span><CheckCircle2 size={15} className="quality-check" /></div>
            <div><span className="quality-icon warning"><AlertTriangle size={15} /></span><span><b>{(analytics?.dataset_profile?.numeric_missing_cells || 0).toLocaleString("en-IN")} missing values</b><small>Numeric feature cells, handled by median imputation</small></span></div>
            <div><span className="quality-icon warning"><AlertTriangle size={15} /></span><span><b>{(analytics?.dataset_profile?.numeric_infinite_cells || 0).toLocaleString("en-IN")} infinite values</b><small>Replaced with missing values before imputation</small></span></div>
            <div><span className="quality-icon warning"><Timer size={15} /></span><span><b>No timestamp column</b><small>Temporal progression cannot be tested on this export</small></span></div>
          </div>
        </section>
        <section className="panel alert-panel" id="alerts">
          <div className="panel-heading"><div><div className="eyebrow">SESSION ALERTS</div><h2>Alert queue</h2><p>Raised from uploaded batches in this API session.</p></div><span className="alert-count">{alerts.length}</span></div>
          {alerts.length ? <div className="alert-list">{alerts.slice(0,5).map((alert) => <div className="alert-row" key={alert.id}>
            <span className={`alert-severity ${alert.severity}`}><ShieldAlert size={14} /></span>
            <div><b>{alert.predicted_label}</b><small>{alert.trigger}</small></div>
            <span className="alert-confidence">{(alert.confidence*100).toFixed(0)}%</span>
          </div>)}</div> : <div className="empty-state alert-empty"><Shield size={24} /><b>No session alerts</b><span>{alertError || "Upload a traffic CSV to create predictions and session alerts."}</span></div>}
        </section>
      </div>

      <TrafficAnalyzer />

      <section className="panel model-panel" id="model">
        <div className="panel-heading"><div><div className="eyebrow">MODEL DIAGNOSTICS</div><h2>Class-level performance</h2><p>Sorted from lowest to highest F1 to surface weak classes first.</p></div><span className="pill pill-neutral">Test support shown</span></div>
        <div className="table-scroll">
          <table className="data-table">
            <thead><tr><th>ATTACK LABEL</th><th>PRECISION</th><th>RECALL</th><th>F1 SCORE</th><th>TEST SUPPORT</th></tr></thead>
            <tbody>{classRows.map((item) => <tr key={item.label}>
              <td><b>{item.label}</b></td><td>{pct(item.precision)}</td><td>{pct(item.recall)}</td>
              <td><span className={item.f1_score < .8 ? "f1-low" : "f1-normal"}>{pct(item.f1_score)}</span></td>
              <td className="mono">{item.support.toLocaleString("en-IN")}</td>
            </tr>)}</tbody>
          </table>
        </div>
        <div className="research-warning"><CircleHelp size={15} /><span>Support matters: Heartbleed (2 test flows), SQL Injection (4) and Infiltration (7) are too small for stable class-level conclusions.</span></div>
      </section>

      <div className="disclaimer-strip"><ShieldCheck size={16} /><span>This is an offline research prototype. It does not ingest live packets, monitor a production network, or predict future attack stages.</span><a href="/research">Research limitations <ArrowUpRight size={13} /></a></div>
      {loading && <div className="loading-overlay"><RefreshCw size={14} className="spin" />Loading experiment data</div>}
    </div>
  );
}
