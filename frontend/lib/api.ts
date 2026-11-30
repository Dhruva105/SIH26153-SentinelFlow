export type Prediction = {
  predicted_label: string;
  confidence: number;
  is_malicious: boolean;
  severity: string;
  top_alternative?: string;
};

export type Analytics = {
  dataset_profile: {
    name: string;
    rows_scanned: number;
    class_count: number;
    model_feature_columns: number;
    class_distribution: Record<string, number>;
    file_rows: Record<string, number>;
    timestamp_available: boolean;
    numeric_missing_cells: number;
    numeric_infinite_cells: number;
  };
  selected_model: string;
  summary: {
    accuracy: number;
    macro_f1: number;
    weighted_f1: number;
    balanced_accuracy: number;
    train_rows: number;
    test_rows: number;
    sample_rows: number;
    feature_count: number;
  };
  class_metrics: Array<{
    label: string; precision: number; recall: number; f1_score: number; support: number;
  }>;
  comparison: Array<Record<string, string | number>>;
  top_features: Array<{ feature: string; importance: number }>;
  evaluation_caveat: string;
};

export const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE_URL?.replace(/\/$/, "") || "http://localhost:8000";

export async function fetchJson<T>(path: string): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, { cache: "no-store" });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail || `Request failed (${response.status})`);
  }
  return response.json();
}

export function pct(value?: number) {
  return typeof value === "number" ? `${(value * 100).toFixed(1)}%` : "—";
}

export function compact(value?: number) {
  return typeof value === "number" ? new Intl.NumberFormat("en-IN", {
    notation: "compact", maximumFractionDigits: 1,
  }).format(value) : "—";
}
