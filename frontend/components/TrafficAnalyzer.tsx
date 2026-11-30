"use client";

import { useMemo, useRef, useState } from "react";
import { AlertCircle, ArrowDownToLine, CloudUpload, FileSpreadsheet, LoaderCircle, Search, ShieldAlert, X } from "lucide-react";
import { API_BASE } from "@/lib/api";

type Row = {
  predicted_label: string;
  confidence: number;
  is_malicious: boolean;
  severity: string;
  [key: string]: unknown;
};

export function TrafficAnalyzer() {
  const inputRef = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<File | null>(null);
  const [rows, setRows] = useState<Row[]>([]);
  const [summary, setSummary] = useState<{ count: number; malicious_count: number; benign_count: number; temporal_analysis?: {available: boolean; reason?: string; claim_boundary?: string} } | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState("all");

  const visibleRows = useMemo(() => rows.filter((row) => {
    const matchesText = String(row.predicted_label).toLowerCase().includes(query.toLowerCase());
    const matchesFilter = filter === "all" || (filter === "malicious" ? row.is_malicious : !row.is_malicious);
    return matchesText && matchesFilter;
  }), [rows, query, filter]);

  function chooseFile(next: File | undefined) {
    if (!next) return;
    if (!next.name.toLowerCase().endsWith(".csv")) {
      setError("Choose a .csv file.");
      return;
    }
    if (next.size > 50 * 1024 * 1024) {
      setError("File exceeds the 50 MB upload limit.");
      return;
    }
    setFile(next); setError(""); setRows([]); setSummary(null);
  }

  async function analyse() {
    if (!file) return;
    setLoading(true); setError(""); setRows([]); setSummary(null);
    try {
      const body = new FormData(); body.append("file", file);
      const response = await fetch(`${API_BASE}/analyze/file`, { method: "POST", body });
      const json = await response.json();
      if (!response.ok) throw new Error(json.detail || "Analysis failed.");
      setRows((json.predictions || []) as Row[]);
      setSummary(json);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Unable to reach the analysis API.");
    } finally { setLoading(false); }
  }

  function exportRows() {
    if (!rows.length) return;
    const columns = ["predicted_label", "confidence", "is_malicious", "severity", "top_alternative"];
    const csv = [columns.join(","), ...rows.map((row) => columns.map((key) =>
      JSON.stringify(row[key] ?? "")
    ).join(","))].join("\n");
    const url = URL.createObjectURL(new Blob([csv], { type: "text/csv" }));
    const link = document.createElement("a"); link.href = url; link.download = "sentinelflow-predictions.csv"; link.click();
    URL.revokeObjectURL(url);
  }

  return (
    <section className="panel analyzer-panel" id="analyzer">
      <div className="panel-heading">
        <div><div className="eyebrow">FLOW INSPECTION</div><h2>Traffic analyzer</h2><p>Upload a compatible flow CSV to classify network records in batch.</p></div>
        <span className="pill pill-neutral"><span className="tiny-dot" /> Model-backed</span>
      </div>
      <div className="upload-zone" onDragOver={(e) => e.preventDefault()} onDrop={(e) => {
        e.preventDefault(); const next = e.dataTransfer.files?.[0]; if (next) chooseFile(next);
      }}>
        <div className="upload-icon"><CloudUpload size={23} /></div>
        <div className="upload-copy"><b>{file ? file.name : "Drop a CSV file here"}</b><span>{file ? `${(file.size / 1024 / 1024).toFixed(2)} MB selected` : "or browse from your computer · CSV only · 50 MB max"}</span></div>
        <button type="button" className="button button-subtle" onClick={() => inputRef.current?.click()}>Browse files</button>
        <input ref={inputRef} hidden type="file" accept=".csv,text/csv" onChange={(e) => chooseFile(e.target.files?.[0])} />
      </div>
      <div className="upload-foot">
        <span><FileSpreadsheet size={14} /> CIC-IDS2017-compatible numeric columns</span>
        <span>Predictions are shown as a 500-row preview</span>
        <div className="upload-actions">
          {file && <button className="icon-button" onClick={() => { setFile(null); setRows([]); setSummary(null); }} aria-label="Clear file"><X size={15} /></button>}
          <button className="button button-primary" onClick={analyse} disabled={!file || loading}>
            {loading ? <><LoaderCircle size={15} className="spin" /> Analysing</> : "Run classification"}
          </button>
        </div>
      </div>
      {error && <div className="inline-error"><AlertCircle size={16} />{error}</div>}
      {summary && (
        <div className="analysis-result">
          <div className="result-summary">
            <div><small>FLOW RECORDS</small><strong>{summary.count.toLocaleString("en-IN")}</strong></div>
            <div><small>CLASSIFIED MALICIOUS</small><strong className="text-amber">{summary.malicious_count.toLocaleString("en-IN")}</strong></div>
            <div><small>CLASSIFIED BENIGN</small><strong>{summary.benign_count.toLocaleString("en-IN")}</strong></div>
            <button className="button button-subtle" onClick={exportRows}><ArrowDownToLine size={14} /> Export preview</button>
          </div>
          {summary.temporal_analysis && (
            <div className={`temporal-note ${summary.temporal_analysis.available ? "available" : ""}`}>
              <ShieldAlert size={15} />
              <span>{summary.temporal_analysis.available ? summary.temporal_analysis.claim_boundary : summary.temporal_analysis.reason}</span>
            </div>
          )}
          <div className="table-controls">
            <div className="search-field"><Search size={14} /><input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Search predicted class" /></div>
            <select value={filter} onChange={(e) => setFilter(e.target.value)} aria-label="Filter predictions">
              <option value="all">All flows</option><option value="malicious">Malicious</option><option value="benign">Benign</option>
            </select>
            <span className="rows-count">{visibleRows.length} shown</span>
          </div>
          <div className="table-scroll">
            <table className="data-table">
              <thead><tr><th>FLOW</th><th>CLASSIFICATION</th><th>CONFIDENCE</th><th>STATUS</th><th>SEVERITY</th></tr></thead>
              <tbody>
                {visibleRows.map((row, index) => (
                  <tr key={`${index}-${row.predicted_label}`}>
                    <td className="mono">FLW-{String(index + 1).padStart(4, "0")}</td>
                    <td><b>{row.predicted_label}</b></td>
                    <td><div className="confidence-cell"><span>{(row.confidence * 100).toFixed(1)}%</span><i><em style={{ width: `${row.confidence * 100}%` }} /></i></div></td>
                    <td><span className={`status-tag ${row.is_malicious ? "malicious" : "benign"}`}>{row.is_malicious ? "Malicious" : "Benign"}</span></td>
                    <td><span className={`severity-dot ${row.severity}`} />{row.severity}</td>
                  </tr>
                ))}
                {!visibleRows.length && <tr><td colSpan={5} className="empty-cell">No rows match this filter.</td></tr>}
              </tbody>
            </table>
          </div>
          {summary.count > rows.length && <p className="table-note">The API returned the first 500 predictions as a preview. Export currently exports this preview only.</p>}
        </div>
      )}
    </section>
  );
}
