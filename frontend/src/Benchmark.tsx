import {
  ResponsiveContainer,
  BarChart,
  Bar,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
  ScatterChart,
  Scatter,
  Legend,
} from "recharts";
import { names, useData } from "./api";
type Metric = {
  model: string;
  size_mb: number;
  mean_ms: number;
  median_ms: number;
  p95_ms: number;
  accuracy: number;
  far: number;
  frr: number;
  roc_auc: number;
  eer: number;
  pairs: number;
  threshold: number;
};
export default function Benchmark() {
  const { data, error } = useData<{
    config: { source: string };
    models: Metric[];
  }>("/analytics/benchmark");
  const rows = data?.models
    .filter((m) => m.model !== "pytorch")
    .map((m) => ({ ...m, label: names[m.model], percent: m.accuracy * 100 }));
  return (
    <>
      <h1>Model benchmark</h1>
      <p>
        {error ||
          (!data
            ? "Loading…"
            : !rows?.length
              ? "Run the offline experiment to see results."
              : data.config.source +
                " · " +
                rows[0].pairs +
                " pairs · single-image latency")}
      </p>
      {!!rows?.length && (
        <>
          <div className="photos">
            {rows.map((m) => (
              <section key={m.model}>
                <h2>{m.label}</h2>
                <dl>
                  {Object.entries({
                    "Size (MB)": m.size_mb,
                    "Mean (ms)": m.mean_ms,
                    "Median (ms)": m.median_ms,
                    "P95 (ms)": m.p95_ms,
                    Threshold: m.threshold,
                    "Accuracy (%)": 100 * m.accuracy,
                    "FAR (%)": 100 * m.far,
                    "FRR (%)": 100 * m.frr,
                    "ROC-AUC": m.roc_auc,
                    "EER (%)": m.eer * 100,
                  }).map(([k, v]) => (
                    <div key={k}>
                      <dt>{k}</dt>
                      <dd>{v.toFixed(3)}</dd>
                    </div>
                  ))}
                </dl>
              </section>
            ))}
          </div>
          <div className="photos">
            {[
              ["size_mb", "Size (MB)"],
              ["mean_ms", "Mean latency (ms)"],
            ].map(([key, title]) => (
              <section key={key}>
                <h2>{title}</h2>
                <ResponsiveContainer width="100%" height={200}>
                  <BarChart data={rows} margin={{ top: 20 }}>
                    <CartesianGrid vertical={false} />
                    <XAxis dataKey="label" />
                    <YAxis />
                    <Tooltip />
                    <Bar
                      isAnimationActive={false}
                      dataKey={key}
                      name={title}
                      fill="var(--chart, #097966)"
                      maxBarSize={62}
                    />
                  </BarChart>
                </ResponsiveContainer>
              </section>
            ))}
          </div>
          <section>
            <h2>Accuracy (%) vs mean latency (ms)</h2>
            <ResponsiveContainer width="100%" height={240}>
              <ScatterChart margin={{ top: 25, right: 30 }}>
                <CartesianGrid />
                <XAxis
                  type="number"
                  dataKey="mean_ms"
                  name="Latency"
                  unit=" ms"
                />
                <YAxis
                  type="number"
                  dataKey="percent"
                  domain={[0, 100]}
                  name="Accuracy"
                  unit="%"
                />
                <Legend />
                <Tooltip />
                {rows.map((r, i) => (
                  <Scatter
                    isAnimationActive={false}
                    key={r.model}
                    name={r.label}
                    data={[r]}
                    fill={
                      i ? "var(--series, #6571da)" : "var(--chart, #097966)"
                    }
                  />
                ))}
              </ScatterChart>
            </ResponsiveContainer>
          </section>
        </>
      )}
    </>
  );
}
