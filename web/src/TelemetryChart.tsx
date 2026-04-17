import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

export type ChartPoint = {
  t: string;
  temperature_c: number | null;
  smoke_ppm: number | null;
  /** 0 | 1 for flame detected (step line). */
  flame_yn: number | null;
};

export default function TelemetryChart({
  data,
  emptyHint,
}: {
  data: ChartPoint[];
  emptyHint: string;
}) {
  const anyFlame =
    data.length > 0 &&
    data.some((p) => p.flame_yn !== null && p.flame_yn !== undefined);

  if (data.length === 0) {
    return <p className="muted-p">{emptyHint}</p>;
  }

  return (
    <div className="chart-wrap">
      <ResponsiveContainer width="100%" height={300}>
        <LineChart
          data={data}
          margin={{ top: 8, right: anyFlame ? 56 : 12, left: 0, bottom: 8 }}
        >
          <CartesianGrid stroke="rgba(255,255,255,0.06)" strokeDasharray="3 3" />
          <XAxis dataKey="t" tick={{ fill: "var(--muted)", fontSize: 11 }} minTickGap={24} />
          <YAxis
            yAxisId="temp"
            tick={{ fill: "var(--muted)", fontSize: 11 }}
            domain={["auto", "auto"]}
            width={42}
            label={{ value: "°C", angle: -90, position: "insideLeft", fill: "var(--muted)" }}
          />
          <YAxis
            yAxisId="smoke"
            orientation="right"
            tick={{ fill: "var(--muted)", fontSize: 11 }}
            domain={["auto", "auto"]}
            width={40}
            label={{ value: "ppm", angle: 90, position: "insideRight", fill: "var(--muted)" }}
          />
          {anyFlame && (
            <YAxis
              yAxisId="flame"
              orientation="right"
              tick={{ fill: "var(--muted)", fontSize: 11 }}
              domain={[0, 1]}
              width={36}
              tickFormatter={(v) => (v === 1 ? "on" : v === 0 ? "off" : "")}
              label={{ value: "fl", angle: 90, position: "insideRight", fill: "var(--muted)" }}
            />
          )}
          <Tooltip
            contentStyle={{
              background: "var(--bg-elevated)",
              border: "1px solid var(--border)",
              borderRadius: 8,
            }}
            labelStyle={{ color: "var(--text)" }}
          />
          <Legend />
          <Line
            yAxisId="temp"
            type="monotone"
            dataKey="temperature_c"
            name="Temperature (°C)"
            stroke="#38bdf8"
            dot={false}
            strokeWidth={2}
            connectNulls
          />
          <Line
            yAxisId="smoke"
            type="monotone"
            dataKey="smoke_ppm"
            name="Smoke (ppm)"
            stroke="#f97316"
            dot={false}
            strokeWidth={2}
            connectNulls
          />
          {anyFlame && (
            <Line
              yAxisId="flame"
              type="stepAfter"
              dataKey="flame_yn"
              name="Flame"
              stroke="#fb7185"
              dot={false}
              strokeWidth={2}
              connectNulls
            />
          )}
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
