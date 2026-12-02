"use client";

import { useMemo, useRef, useState } from "react";
import { AlertCircle, ArrowDownToLine, CloudUpload, FileSpreadsheet, LoaderCircle, Search, ShieldAlert, X } from "lucide-react";
import { API_BASE } from "@/lib/api";

type Row = {
  predicted_label: string;
  confidence: number;
  is_malicious: boolean;
  severity: string;
  Label?: string;
  [key: string]: unknown;
};

type ClassMetric = {
  label: string;
  precision: number;
  recall: number;
  f1_score: number;
  support: number;
  actual_count: number;
  predicted_count: number;
};

type Evaluation = {
  available: boolean;
  reason?: string;
  target_column?: string;
  rows_evaluated?: number;
  rows_excluded_missing_label?: number;
  correct_predictions?: number;
  incorrect_predictions?: number;
  accuracy?: number;
  macro_precision?: number;
  macro_recall?: number;
  macro_f1?: number;
  weighted_f1?: number;
  class_metrics?: ClassMetric[];
  confusion_matrix?: { labels: string[]; matrix: number[][] };
  actual_classes_outside_model?: string[];
  evaluation_note?: string;
};

type AnalysisSummary = {
  filename: string;
  count: number;
  malicious_count: number;
  benign_count: number;
  truncated_preview: boolean;
  export_row_count?: number;
  predictions_csv?: string;
  temporal_analysis?: { available: boolean; reason?: string; claim_boundary?: string };
  evaluation?: Evaluation;
};

function percent(value?: number) {
  return typeof value === "number" ? `${(value * 100).toFixed(2)}%` : "—";
}

export function TrafficAnalyzer() {
  const inputRef = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<File | null>(null);
  const [rows, setRows] = useState<Row[]>([]);
  const [summary, setSummary] = useState<AnalysisSummary | null>(null);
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
      setSummary(json as AnalysisSummary);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Unable to reach the analysis API.");
    } finally { setLoading(false); }
  }

  function exportRows() {
    const csv = summary?.predictions_csv;
    if (!csv) {
      setError("The full export is not available for this result. Run the analysis again.");
      return;
    }
    const blob = new Blob(["\\uFEFF", csv], { type: "text/csv;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "sentinelflow-all-flow-predictions.csv";
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  }

  const evaluation = summary?.evaluation;
  const confusion = evaluation?.confusion_matrix;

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
            <button className="button button-subtle" onClick={exportRows} disabled={!summary.predictions_csv}><ArrowDownToLine size={14} /> Export all {summary.export_row_count?.toLocaleString("en-IN") ?? summary.count.toLocaleString("en-IN")} flows</button>
          </div>

          {evaluation?.available ? (
            <section className="evaluation-panel" aria-labelledby="batch-evaluation-title">
              <div className="evaluation-heading">
                <div>
                  <div className="eyebrow">GROUND-TRUTH CHECK</div>
                  <h3 id="batch-evaluation-title">Uploaded batch evaluation</h3>
                  <p>Predictions compared with the uploaded <code>{evaluation.target_column || "Label"}</code> column.</p>
                </div>
                <span className="pill pill-green">{evaluation.rows_evaluated?.toLocaleString("en-IN")} labelled rows</span>
              </div>
              <div className="evaluation-metrics">
                <div><small>ACCURACY</small><strong>{percent(evaluation.accuracy)}</strong></div>
                <div><small>MACRO PRECISION</small><strong>{percent(evaluation.macro_precision)}</strong></div>
                <div><small>MACRO RECALL</small><strong>{percent(evaluation.macro_recall)}</strong></div>
                <div><small>MACRO F1</small><strong>{percent(evaluation.macro_f1)}</strong></div>
                <div><small>WEIGHTED F1</small><strong>{percent(evaluation.weighted_f1)}</strong></div>
                <div><small>CORRECT</small><strong>{evaluation.correct_predictions?.toLocaleString("en-IN") ?? "—"}</strong></div>
                <div><small>INCORRECT</small><strong>{evaluation.incorrect_predictions?.toLocaleString("en-IN") ?? "—"}</strong></div>
              </div>
              <div className="evaluation-caveat"><ShieldAlert size={15}/><span>{evaluation.evaluation_note}</span></div>
              {!!evaluation.rows_excluded_missing_label && (
                <p className="evaluation-meta">{evaluation.rows_excluded_missing_label.toLocaleString("en-IN")} rows with an empty Label were excluded from evaluation.</p>
              )}
              {!!evaluation.actual_classes_outside_model?.length && (
                <div className="inline-error">Ground-truth classes not represented in the model: {evaluation.actual_classes_outside_model.join(", ")}. These records cannot be correctly predicted by this model.</div>
              )}
              <div className="evaluation-subheading"><h4>Per-class performance</h4><span>Based on the uploaded labelled rows</span></div>
              <div className="table-scroll">
                <table className="data-table">
                  <thead><tr><th>CLASS</th><th>ACTUAL COUNT</th><th>PREDICTED COUNT</th><th>PRECISION</th><th>RECALL</th><th>F1 SCORE</th></tr></thead>
                  <tbody>{(evaluation.class_metrics || []).map((item) => (
                    <tr key={item.label}>
                      <td><b>{item.label}</b></td>
                      <td className="mono">{item.actual_count.toLocaleString("en-IN")}</td>
                      <td className="mono">{item.predicted_count.toLocaleString("en-IN")}</td>
                      <td>{percent(item.precision)}</td><td>{percent(item.recall)}</td>
                      <td><span className={item.f1_score < .8 ? "f1-low" : "f1-normal"}>{percent(item.f1_score)}</span></td>
                    </tr>
                  ))}</tbody>
                </table>
              </div>
              {confusion && (
                <>
                  <div className="evaluation-subheading"><h4>Confusion matrix</h4><span>Rows = actual · columns = predicted</span></div>
                  <div className="table-scroll confusion-scroll">
                    <table className="data-table confusion-table">
                      <thead><tr><th>ACTUAL \\ PREDICTED</th>{confusion.labels.map((label) => <th key={label}>{label}</th>)}</tr></thead>
                      <tbody>{confusion.labels.map((label, rowIndex) => (
                        <tr key={label}><th>{label}</th>{confusion.matrix[rowIndex]?.map((count, columnIndex) => (
                          <td className={rowIndex === columnIndex ? "confusion-diagonal" : ""} key={confusion.labels[columnIndex]}>{count.toLocaleString("en-IN")}</td>
                        ))}</tr>
                      ))}</tbody>
                    </table>
                  </div>
                </>
              )}
            </section>
          ) : (
            <div className="evaluation-unavailable">
              <AlertCircle size={16}/>
              <div><b>Ground-truth evaluation unavailable</b><span>{evaluation?.reason || "This CSV does not contain a usable Label column. Predictions are still available, but accuracy cannot be calculated."}</span></div>
            </div>
          )}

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
              <thead><tr><th>FLOW</th>{evaluation?.available && <th>ACTUAL LABEL</th>}<th>CLASSIFICATION</th><th>CONFIDENCE</th><th>STATUS</th><th>SEVERITY</th></tr></thead>
              <tbody>
                {visibleRows.map((row, index) => (
                  <tr key={`${index}-${row.predicted_label}`}>
                    <td className="mono">FLW-{String(index + 1).padStart(4, "0")}</td>
                    {evaluation?.available && <td>{row.Label || "—"}</td>}
                    <td><b>{row.predicted_label}</b></td>
                    <td><div className="confidence-cell"><span>{(row.confidence * 100).toFixed(1)}%</span><i><em style={{ width: `${row.confidence * 100}%` }} /></i></div></td>
                    <td><span className={`status-tag ${row.is_malicious ? "malicious" : "benign"}`}>{row.is_malicious ? "Malicious" : "Benign"}</span></td>
                    <td><span className={`severity-dot ${row.severity}`} />{row.severity}</td>
                  </tr>
                ))}
                {!visibleRows.length && <tr><td colSpan={evaluation?.available ? 6 : 5} className="empty-cell">No rows match this filter.</td></tr>}
              </tbody>
            </table>
          </div>
          {summary.truncated_preview && <p className="table-note">The on-screen table shows the first 500 flows. The download includes all {summary.export_row_count?.toLocaleString("en-IN") ?? summary.count.toLocaleString("en-IN")} processed flows.</p>}
        </div>
      )}
    </section>
  );
}
