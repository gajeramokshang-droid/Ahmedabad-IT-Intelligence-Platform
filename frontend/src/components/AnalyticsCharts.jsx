import React from "react";
import { BarChart3 } from "lucide-react";

const CHART_COLORS = [
  "#2563EB",
  "#0EA5E9",
  "#10B981",
  "#8B5CF6",
];

function RingGauge({ label, score, color }) {
  const safeScore = Math.max(0, Math.min(100, Number(score) || 0));
  const radius = 32;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (safeScore / 100) * circumference;

  return (
    <div className="kv-box" style={{ display: "flex", alignItems: "center", gap: "0.9rem" }}>
      <svg width="78" height="78" viewBox="0 0 80 80" style={{ flexShrink: 0 }}>
        <circle
          cx="40"
          cy="40"
          r={radius}
          fill="none"
          stroke="var(--border-color)"
          strokeWidth="7"
        />
        <circle
          cx="40"
          cy="40"
          r={radius}
          fill="none"
          stroke={color}
          strokeWidth="7"
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          transform="rotate(-90 40 40)"
          style={{ transition: "stroke-dashoffset 600ms ease" }}
        />
        <text
          x="40"
          y="44"
          textAnchor="middle"
          fontSize="14"
          fontWeight="700"
          fill="var(--text-main)"
        >
          {safeScore}%
        </text>
      </svg>
      <div>
        <div className="kv-label" style={{ marginBottom: 4 }}>{label}</div>
        <div style={{ fontSize: "0.82rem", color: "var(--text-secondary)" }}>
          {safeScore >= 75 ? "Strong public signal" : safeScore >= 40 ? "Moderate coverage" : "Limited public data"}
        </div>
      </div>
    </div>
  );
}

export default function AnalyticsCharts({ analytics }) {
  const metrics = analytics?.metrics || [
    { label: "Technology Adoption", score: analytics?.technology_adoption || 0 },
    { label: "Hiring Activity", score: analytics?.hiring_activity || 0 },
    { label: "People Discovery Score", score: analytics?.people_discovery_score || 0 },
    { label: "Research Confidence Score", score: analytics?.research_confidence_score || 0 },
  ];

  return (
    <div className="card panel">
      <div className="panel-header">
        <h3 className="panel-title">
          <BarChart3 size={18} color="var(--primary)" />
          Intelligence Analytics
        </h3>
        <span style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>
          Real-time signal scoring (0–100%)
        </span>
      </div>

      <div className="grid-4" style={{ marginBottom: "1.25rem" }}>
        {metrics.map((m, idx) => (
          <RingGauge
            key={m.label}
            label={m.label}
            score={m.score}
            color={CHART_COLORS[idx % CHART_COLORS.length]}
          />
        ))}
      </div>

      {/* Horizontal comparative bar chart */}
      <div
        style={{
          padding: "1rem",
          borderRadius: 12,
          background: "var(--bg-subtle)",
          border: "1px solid var(--border-color)",
          display: "flex",
          flexDirection: "column",
          gap: "0.75rem",
        }}
      >
        {metrics.map((m, idx) => (
          <div key={m.label}>
            <div
              style={{
                display: "flex",
                justifyContent: "space-between",
                fontSize: "0.82rem",
                fontWeight: 600,
                marginBottom: 5,
              }}
            >
              <span>{m.label}</span>
              <span className="mono">{m.score}%</span>
            </div>
            <div className="confidence-bar-bg" style={{ height: 9 }}>
              <div
                className="confidence-bar-fill"
                style={{
                  width: `${m.score}%`,
                  background: CHART_COLORS[idx % CHART_COLORS.length],
                  transition: "width 500ms ease",
                }}
              />
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
