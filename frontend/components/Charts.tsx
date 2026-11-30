"use client";

import {
  Bar, BarChart, CartesianGrid, Cell, Line, LineChart, ResponsiveContainer,
  Tooltip, XAxis, YAxis,
} from "recharts";

const palette = ["#83c59b", "#d59c53", "#7fa6d7", "#b1a1d7", "#d17e77", "#79b7b0", "#b4b7a2"];

export function ClassDistributionChart({ data }: { data: Record<string, number> }) {
  const rows = Object.entries(data).sort((a, b) => b[1] - a[1]).map(([name, value]) => ({
    name: name.replace("Web Attack ", "Web ").replace("DoS ", ""),
    value,
  }));
  return (
    <div className="chart-wrap">
      <ResponsiveContainer width="100%" height={285}>
        <BarChart data={rows} layout="vertical" margin={{ top: 4, right: 20, left: 5, bottom: 4 }}>
          <CartesianGrid stroke="#26312e" horizontal={false} />
          <XAxis type="number" tick={{ fill: "#81908a", fontSize: 11 }} tickLine={false} axisLine={false} />
          <YAxis type="category" dataKey="name" width={108} tick={{ fill: "#a9b4ae", fontSize: 11 }} tickLine={false} axisLine={false} />
          <Tooltip contentStyle={{ background: "#121a17", border: "1px solid #34443c", borderRadius: 8, color: "#e6eee9" }} />
          <Bar dataKey="value" radius={[0, 4, 4, 0]} barSize={11}>
            {rows.map((entry, index) => <Cell key={entry.name} fill={palette[index % palette.length]} />)}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

export function ModelComparisonChart({ rows }: { rows: Array<Record<string, string | number>> }) {
  const data = rows.map((row) => ({
    name: String(row.model).replace(" ", "\n"),
    macro: Number(row.macro_f1),
    weighted: Number(row.weighted_f1),
  }));
  return (
    <div className="chart-wrap">
      <ResponsiveContainer width="100%" height={230}>
        <BarChart data={data} margin={{ top: 12, right: 10, left: -18, bottom: 4 }}>
          <CartesianGrid stroke="#26312e" vertical={false} />
          <XAxis dataKey="name" tick={{ fill: "#9ba8a1", fontSize: 11 }} tickLine={false} axisLine={false} />
          <YAxis domain={[0, 1]} tickFormatter={(v) => `${Math.round(v * 100)}%`} tick={{ fill: "#81908a", fontSize: 10 }} tickLine={false} axisLine={false} />
          <Tooltip formatter={(v) => `${(Number(v) * 100).toFixed(2)}%`} contentStyle={{ background: "#121a17", border: "1px solid #34443c", borderRadius: 8, color: "#e6eee9" }} />
          <Bar dataKey="macro" name="Macro F1" fill="#83c59b" radius={[4, 4, 0, 0]} barSize={18} />
          <Bar dataKey="weighted" name="Weighted F1" fill="#b9c9be" radius={[4, 4, 0, 0]} barSize={18} />
        </BarChart>
      </ResponsiveContainer>
      <div className="chart-legend"><span><i className="legend-green" />Macro F1</span><span><i className="legend-muted" />Weighted F1</span></div>
    </div>
  );
}

export function MetricLineChart({ data }: { data: Array<{ name: string; value: number }> }) {
  return (
    <div className="chart-wrap">
      <ResponsiveContainer width="100%" height={190}>
        <LineChart data={data} margin={{ top: 10, right: 10, left: -18, bottom: 0 }}>
          <CartesianGrid stroke="#26312e" strokeDasharray="3 5" vertical={false} />
          <XAxis dataKey="name" tick={{ fill: "#81908a", fontSize: 10 }} tickLine={false} axisLine={false} />
          <YAxis domain={[0, 1]} tickFormatter={(v) => `${Math.round(v * 100)}%`} tick={{ fill: "#81908a", fontSize: 10 }} tickLine={false} axisLine={false} />
          <Tooltip formatter={(v) => `${(Number(v) * 100).toFixed(1)}%`} contentStyle={{ background: "#121a17", border: "1px solid #34443c", borderRadius: 8 }} />
          <Line type="monotone" dataKey="value" stroke="#8bc9a1" strokeWidth={2.5} dot={{ r: 3, fill: "#8bc9a1" }} activeDot={{ r: 5 }} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
