import React, { useMemo, useState } from "react";
import { ExternalLink, History, Search, Trash2 } from "lucide-react";

export default function HistoryView({
  history = [],
  onOpenReport,
  onDeleteHistory,
  loading,
}) {
  const [query, setQuery] = useState("");

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return history;
    return history.filter(
      (h) =>
        (h.company_name || "").toLowerCase().includes(q) ||
        (h.resolved_website || "").toLowerCase().includes(q) ||
        (h.query_name || "").toLowerCase().includes(q)
    );
  }, [history, query]);

  return (
    <div className="card panel">
      <div className="panel-header" style={{ flexWrap: "wrap" }}>
        <h2 className="panel-title">
          <History size={19} color="var(--primary)" />
          Research History ({filtered.length})
        </h2>

        <div className="input-wrapper" style={{ minWidth: 260 }}>
          <Search size={15} className="input-icon" />
          <input
            type="text"
            className="filter-input"
            style={{ paddingLeft: "2.2rem", width: "100%" }}
            placeholder="Filter by company or website..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
        </div>
      </div>

      {filtered.length === 0 ? (
        <div style={{ padding: "2.5rem 1rem", textAlign: "center", color: "var(--text-muted)" }}>
          No research history entries match your filter yet. Start by researching an Ahmedabad IT company.
        </div>
      ) : (
        <div className="data-table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Date</th>
                <th>Company Name</th>
                <th>Website</th>
                <th>Detected Tech</th>
                <th>Status</th>
                <th style={{ textAlign: "right" }}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((item) => (
                <tr key={item.id}>
                  <td style={{ color: "var(--text-secondary)", whiteSpace: "nowrap" }}>
                    {new Date(item.searched_at).toLocaleString()}
                  </td>
                  <td>
                    <div style={{ display: "flex", alignItems: "center", gap: "0.6rem" }}>
                      {item.logo_url ? (
                        <img
                          src={item.logo_url}
                          alt=""
                          width={22}
                          height={22}
                          style={{ borderRadius: 5, objectFit: "contain" }}
                          onError={(e) => {
                            e.currentTarget.style.display = "none";
                          }}
                        />
                      ) : null}
                      <span style={{ fontWeight: 600 }}>{item.company_name}</span>
                    </div>
                  </td>
                  <td className="mono" style={{ fontSize: "0.8rem" }}>
                    {item.resolved_website ? (
                      <a
                        href={item.resolved_website}
                        target="_blank"
                        rel="noreferrer"
                        style={{ color: "var(--primary)", textDecoration: "none", display: "inline-flex", alignItems: "center", gap: 4 }}
                      >
                        {item.resolved_website}
                        <ExternalLink size={12} />
                      </a>
                    ) : (
                      item.query_website || "—"
                    )}
                  </td>
                  <td>{item.technologies_count || 0} detected</td>
                  <td>
                    <span className={`status-badge ${item.status === "Failed" ? "warn" : ""}`}>
                      {item.status}
                    </span>
                  </td>
                  <td style={{ textAlign: "right", whiteSpace: "nowrap" }}>
                    <div style={{ display: "inline-flex", gap: "0.45rem" }}>
                      {item.company_id && (
                        <button
                          type="button"
                          className="btn-secondary"
                          disabled={loading}
                          onClick={() => onOpenReport(item.company_id)}
                        >
                          Reopen Report
                        </button>
                      )}
                      {onDeleteHistory && (
                        <button
                          type="button"
                          className="btn-secondary"
                          title="Delete history entry"
                          onClick={() => onDeleteHistory(item.id)}
                          style={{ padding: "0 0.6rem" }}
                        >
                          <Trash2 size={14} />
                        </button>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
