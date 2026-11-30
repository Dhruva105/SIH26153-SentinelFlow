import { ArrowDownRight, ArrowUpRight, LucideIcon } from "lucide-react";

export function MetricCard({
  label, value, detail, icon: Icon, tone = "green", footnote,
}: {
  label: string; value: string; detail: string; icon: LucideIcon;
  tone?: "green" | "amber" | "blue" | "neutral"; footnote?: string;
}) {
  return (
    <article className="metric-card">
      <div className="metric-top">
        <span className="metric-label">{label}</span>
        <span className={`metric-icon tone-${tone}`}><Icon size={16} /></span>
      </div>
      <div className="metric-value">{value}</div>
      <div className="metric-detail">{detail}</div>
      {footnote && <div className="metric-footnote">{footnote}</div>}
    </article>
  );
}
