import React, { useMemo, useState } from "react";
import {
  ArrowLeft,
  BarChart2,
  Briefcase,
  Building2,
  Check,
  CheckCircle2,
  Copy,
  Cpu,
  Download,
  ExternalLink,
  FileSpreadsheet,
  FileText,
  Globe,
  History,
  Layers,
  Linkedin,
  Mail,
  MapPin,
  Network,
  Phone,
  RefreshCw,
  Search,
  Server,
  Shield,
  Users,
} from "lucide-react";
import { getExportUrl } from "../api";
import AnalyticsCharts from "./AnalyticsCharts";
import HistoryView from "./HistoryView";
import TechBadge from "./TechBadge";

const TABS = [
  { id: "overview", label: "Overview", icon: Building2 },
  { id: "people", label: "People", icon: Users },
  { id: "contacts", label: "Contacts", icon: Mail },
  { id: "jobs", label: "Jobs", icon: Briefcase },
  { id: "technology", label: "Technology", icon: Cpu },
  { id: "domain", label: "Domain Intelligence", icon: Server },
  { id: "competitors", label: "Competitors", icon: Layers },
  { id: "history", label: "History", icon: History },
];

const TECH_GROUP_ORDER = ["Frontend", "Backend", "Database", "Web Server", "Cloud", "CMS"];

function SafeLink({ url, label }) {
  if (!url || url === "Not publicly available.") {
    return <span style={{ color: "var(--text-muted)" }}>Not publicly available.</span>;
  }
  const href = url.startsWith("http") ? url : `https://${url}`;
  return (
    <a href={href} target="_blank" rel="noreferrer">
      {label || url} <ExternalLink size={12} style={{ verticalAlign: "middle" }} />
    </a>
  );
}

function CopyButton({ value }) {
  const [copied, setCopied] = useState(false);
  if (!value || value === "Not publicly available.") return null;

  const handleCopy = () => {
    navigator.clipboard?.writeText(value);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  };

  return (
    <button
      type="button"
      onClick={handleCopy}
      title="Copy to clipboard"
      style={{
        background: "transparent",
        border: "none",
        color: copied ? "var(--success)" : "var(--text-muted)",
        cursor: "pointer",
        padding: 2,
        display: "inline-flex",
        alignItems: "center",
      }}
    >
      {copied ? <Check size={14} /> : <Copy size={14} />}
    </button>
  );
}

function initialsFrom(name) {
  if (!name || name.startsWith("This company")) return "?";
  const parts = name.trim().split(/\s+/).slice(0, 2);
  return parts.map((p) => p[0]?.toUpperCase() || "").join("") || "?";
}

export default function Dashboard({
  report,
  history,
  onBackHome,
  onResearch,
  onOpenReport,
  onDeleteHistory,
  loading,
}) {
  const [activeTab, setActiveTab] = useState("overview");
  const [peopleFilter, setPeopleFilter] = useState("");
  const [techFilter, setTechFilter] = useState("");
  const [jobCategoryFilter, setJobCategoryFilter] = useState("All");
  const [jobQuery, setJobQuery] = useState("");
  const [logoError, setLogoError] = useState(false);

  const keyPeople = report?.key_people || [];
  const contacts = report?.contact_info || {};
  const jobs = report?.jobs || [];
  const techGroups = report?.technology_groups || {};
  const detectedTech = report?.detected_technologies || [];
  const competitors = report?.competitors || [];
  const dns = report?.dns_info || {};
  const ssl = report?.ssl_info || {};

  const filteredPeople = useMemo(() => {
    const q = peopleFilter.trim().toLowerCase();
    if (!q) return keyPeople;
    return keyPeople.filter(
      (p) =>
        (p.role_category || "").toLowerCase().includes(q) ||
        (p.name || "").toLowerCase().includes(q) ||
        (p.designation || "").toLowerCase().includes(q)
    );
  }, [keyPeople, peopleFilter]);

  const filteredJobs = useMemo(() => {
    return jobs.filter((j) => {
      const catOk = jobCategoryFilter === "All" || j.category === jobCategoryFilter;
      const q = jobQuery.trim().toLowerCase();
      const textOk =
        !q ||
        (j.title || "").toLowerCase().includes(q) ||
        (j.location || "").toLowerCase().includes(q);
      return catOk && textOk;
    });
  }, [jobs, jobCategoryFilter, jobQuery]);

  const countForTab = (tabId) => {
    if (tabId === "people") return keyPeople.filter((p) => p.is_published).length;
    if (tabId === "jobs") return jobs.length;
    if (tabId === "technology") return detectedTech.length;
    if (tabId === "competitors") return competitors.length;
    if (tabId === "history") return history.length;
    return null;
  };

  return (
    <div>
      {/* Back button + refresh */}
      <div
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          marginBottom: "1rem",
          gap: "0.75rem",
          flexWrap: "wrap",
        }}
      >
        <button type="button" className="btn-secondary" onClick={onBackHome}>
          <ArrowLeft size={15} />
          New Company Research
        </button>

        <button
          type="button"
          className="btn-secondary"
          disabled={loading}
          onClick={() => onResearch(report.name, report.website)}
        >
          <RefreshCw size={15} />
          {loading ? "Refreshing..." : "Refresh Live Intel"}
        </button>
      </div>

      {/* 1. Persistent SaaS Dashboard Header + Always-Visible Export Section */}
      <header className="card dash-header">
        <div className="company-identity">
          <div className="company-logo-box">
            {report.logo_url && !logoError ? (
              <img
                src={report.logo_url}
                alt={`${report.name} logo`}
                onError={() => setLogoError(true)}
              />
            ) : (
              <span>{initialsFrom(report.name)}</span>
            )}
          </div>

          <div style={{ minWidth: 0 }}>
            <div className="company-title-row">
              <h1>{report.name}</h1>
              <span
                className={`status-badge ${
                  report.research_status?.includes("Partial") ? "warn" : ""
                }`}
              >
                <CheckCircle2 size={13} />
                {report.research_status || "Live Verified"}
              </span>
            </div>

            <div className="company-meta-line">
              <SafeLink url={report.website} label={report.domain || report.website} />
              <span>&bull;</span>
              <span style={{ display: "inline-flex", alignItems: "center", gap: 4 }}>
                <MapPin size={13} />
                {report.location}
              </span>
              <span>&bull;</span>
              <span style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>
                Engine: {report.scrape_engine || "Scrapy + BeautifulSoup"} ({report.pages_crawled || 0} pages)
              </span>
            </div>
          </div>
        </div>

        {/* Export Section (Always Visible) */}
        <div className="export-bar" aria-label="Export Reports">
          <a
            href={getExportUrl("csv", report.id)}
            className="btn-secondary"
            download
          >
            <Download size={15} />
            Download CSV
          </a>
          <a
            href={getExportUrl("excel", report.id)}
            className="btn-secondary"
            download
          >
            <FileSpreadsheet size={15} />
            Download Excel
          </a>
          <a
            href={getExportUrl("pdf", report.id)}
            className="btn-primary"
            style={{ height: 38, padding: "0 1rem", fontSize: "0.84rem", textDecoration: "none" }}
            download
          >
            <FileText size={15} />
            Export PDF
          </a>
        </div>
      </header>

      {/* 2. Navigation Tabs */}
      <nav className="tabs-bar" aria-label="Intelligence Report Tabs">
        {TABS.map((tab) => {
          const Icon = tab.icon;
          const count = countForTab(tab.id);
          return (
            <button
              key={tab.id}
              type="button"
              className={`tab-btn ${activeTab === tab.id ? "active" : ""}`}
              onClick={() => setActiveTab(tab.id)}
            >
              <Icon size={15} />
              <span>{tab.label}</span>
              {count !== null && <span className="tab-count">{count}</span>}
            </button>
          );
        })}
      </nav>

      {/* 3. OVERVIEW TAB */}
      {activeTab === "overview" && (
        <div style={{ display: "flex", flexDirection: "column", gap: "1.25rem" }}>
          <div className="grid-2">
            <div className="card panel">
              <div className="panel-header">
                <h2 className="panel-title">
                  <Building2 size={18} color="var(--primary)" />
                  Company Profile
                </h2>
              </div>
              <p
                style={{
                  margin: "0 0 1.1rem",
                  color: "var(--text-secondary)",
                  lineHeight: 1.65,
                  fontSize: "0.93rem",
                }}
              >
                {report.description || "Not publicly available."}
              </p>

              <div className="kv-grid">
                <div className="kv-box">
                  <div className="kv-label">Website</div>
                  <div className="kv-value">
                    <SafeLink url={report.website} />
                  </div>
                </div>
                <div className="kv-box">
                  <div className="kv-label">Industry</div>
                  <div className="kv-value">{report.industry}</div>
                </div>
                <div className="kv-box">
                  <div className="kv-label">Location</div>
                  <div className="kv-value">{report.location}</div>
                </div>
                <div className="kv-box">
                  <div className="kv-label">Founded Year</div>
                  <div className="kv-value">{report.founded_year}</div>
                </div>
                <div className="kv-box">
                  <div className="kv-label">Domain Registration Year</div>
                  <div className="kv-value">{report.domain_registration_year}</div>
                </div>
                <div className="kv-box">
                  <div className="kv-label">Hosting Provider</div>
                  <div className="kv-value">{report.hosting_info}</div>
                </div>
              </div>
            </div>

            <div className="card panel">
              <div className="panel-header">
                <h2 className="panel-title">
                  <Globe size={18} color="var(--primary)" />
                  Public Portals &amp; Infrastructure Summary
                </h2>
              </div>

              <div className="kv-grid" style={{ marginBottom: "1rem" }}>
                <div className="kv-box">
                  <div className="kv-label">LinkedIn URL</div>
                  <div className="kv-value">
                    <SafeLink url={report.linkedin_url} label="Company LinkedIn" />
                  </div>
                </div>
                <div className="kv-box">
                  <div className="kv-label">Career Page URL</div>
                  <div className="kv-value">
                    <SafeLink url={report.career_page_url} label="Careers Portal" />
                  </div>
                </div>
                <div className="kv-box">
                  <div className="kv-label">Contact Page URL</div>
                  <div className="kv-value">
                    <SafeLink url={report.contact_page_url} label="Contact Page" />
                  </div>
                </div>
                <div className="kv-box">
                  <div className="kv-label">IP Address &amp; Server</div>
                  <div className="kv-value mono" style={{ fontSize: "0.84rem" }}>
                    {report.ip_address} &bull; {report.server_header}
                  </div>
                </div>
              </div>

              <div>
                <div className="kv-label" style={{ marginBottom: "0.55rem" }}>
                  Detected Technologies ({detectedTech.length})
                </div>
                {detectedTech.length > 0 ? (
                  <div style={{ display: "flex", flexWrap: "wrap", gap: "0.5rem" }}>
                    {detectedTech.slice(0, 14).map((tech) => (
                      <TechBadge key={tech} name={tech} />
                    ))}
                  </div>
                ) : (
                  <span style={{ color: "var(--text-muted)", fontSize: "0.88rem" }}>
                    No public frontend/backend signatures detected.
                  </span>
                )}
              </div>
            </div>
          </div>

          <AnalyticsCharts analytics={report.analytics} />
        </div>
      )}

      {/* 4. PEOPLE TAB ("Key People") */}
      {activeTab === "people" && (
        <div style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
          <div className="card panel" style={{ padding: "1rem 1.25rem" }}>
            <div className="panel-header" style={{ marginBottom: 0, flexWrap: "wrap" }}>
              <div>
                <h2 className="panel-title">
                  <Users size={18} color="var(--primary)" />
                  Key People
                </h2>
                <p style={{ margin: "0.25rem 0 0", fontSize: "0.84rem", color: "var(--text-secondary)" }}>
                  Publicly published leadership, founders, and talent acquisition contacts.
                </p>
              </div>
              <div className="input-wrapper" style={{ minWidth: 240 }}>
                <Search size={15} className="input-icon" />
                <input
                  type="text"
                  className="filter-input"
                  style={{ paddingLeft: "2.2rem", width: "100%" }}
                  placeholder="Filter by role or name..."
                  value={peopleFilter}
                  onChange={(e) => setPeopleFilter(e.target.value)}
                />
              </div>
            </div>
          </div>

          <div className="grid-4">
            {filteredPeople.map((person) => (
              <div key={person.role_category} className="card person-card">
                <div className="person-top">
                  <div className={`avatar-circle ${person.is_published ? "" : "unpublished"}`}>
                    {initialsFrom(person.is_published ? person.name : "")}
                  </div>
                  <div style={{ minWidth: 0 }}>
                    <div style={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: "0.35rem", marginBottom: "0.2rem" }}>
                      <span className="role-pill" style={{ marginBottom: 0 }}>{person.role_category}</span>
                      {person.is_published && (
                        <span
                          className="role-pill"
                          style={{
                            marginBottom: 0,
                            background:
                              person.source_provider === "Apollo"
                                ? "var(--warning-soft)"
                                : person.source_provider?.startsWith("Public Web")
                                  ? "var(--primary-soft)"
                                  : "var(--success-soft)",
                            color:
                              person.source_provider === "Apollo"
                                ? "var(--warning)"
                                : person.source_provider?.startsWith("Public Web")
                                  ? "var(--primary)"
                                  : "var(--success)",
                          }}
                        >
                          {person.source_provider || "Company Website"}
                        </span>
                      )}
                    </div>
                    <div className="person-name">
                      {person.is_published
                        ? person.name
                        : "This company has not publicly published this information."}
                    </div>
                    <div className="person-designation">
                      {person.is_published
                        ? person.designation
                        : "This company has not publicly published this information."}
                    </div>
                  </div>
                </div>

                <div className="person-meta">
                  <div className="person-meta-row">
                    <span>Work Email</span>
                    <span>{person.email || "Not publicly available."}</span>
                  </div>
                  <div className="person-meta-row">
                    <span>Phone</span>
                    <span>{person.phone || "Not publicly available."}</span>
                  </div>
                  <div className="person-meta-row">
                    <span>LinkedIn</span>
                    <span>
                      <SafeLink url={person.linkedin_url} label="Profile" />
                    </span>
                  </div>
                  <div className="person-meta-row">
                    <span>Source URL</span>
                    <span>
                      <SafeLink
                        url={person.source_url}
                        label={
                          person.source_url && person.source_url !== "Not publicly available."
                            ? (() => {
                                try {
                                  return new URL(person.source_url).hostname.replace(/^www\./, "");
                                } catch {
                                  return "View Source";
                                }
                              })()
                            : undefined
                        }
                      />
                    </span>
                  </div>
                  <div className="person-meta-row">
                    <span>Source Provider</span>
                    <span style={{ fontWeight: 600 }}>
                      {person.source_provider || (person.is_published ? "Company Website" : "Not Available")}
                    </span>
                  </div>
                  <div style={{ marginTop: "0.35rem" }}>
                    <div
                      style={{
                        display: "flex",
                        justifyContent: "space-between",
                        fontSize: "0.75rem",
                        marginBottom: 4,
                      }}
                    >
                      <span style={{ color: "var(--text-muted)" }}>Confidence Score</span>
                      <span className="mono" style={{ fontWeight: 600 }}>
                        {person.confidence_score || 0}%
                      </span>
                    </div>
                    <div className="confidence-bar-bg">
                      <div
                        className="confidence-bar-fill"
                        style={{ width: `${person.confidence_score || 0}%` }}
                      />
                    </div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* 5. CONTACTS TAB */}
      {activeTab === "contacts" && (
        <div className="grid-2">
          <div className="card panel">
            <div className="panel-header">
              <h2 className="panel-title">
                <Mail size={18} color="var(--primary)" />
                Contact Intelligence — Email Channels
              </h2>
            </div>

            <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
              {[
                ["General Email", contacts.general_email],
                ["HR Email", contacts.hr_email],
                ["Recruitment Email", contacts.recruitment_email],
                ["Support Email", contacts.support_email],
                ["Sales Email", contacts.sales_email],
              ].map(([label, val]) => (
                <div
                  key={label}
                  className="kv-box"
                  style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: "0.5rem" }}
                >
                  <div>
                    <div className="kv-label">{label}</div>
                    <div className="kv-value">{val || "Not publicly available."}</div>
                  </div>
                  <CopyButton value={val} />
                </div>
              ))}
            </div>
          </div>

          <div className="card panel">
            <div className="panel-header">
              <h2 className="panel-title">
                <Phone size={18} color="var(--primary)" />
                Phones, Office Address &amp; Social Channels
              </h2>
            </div>

            <div style={{ display: "flex", flexDirection: "column", gap: "0.85rem" }}>
              <div className="kv-box">
                <div className="kv-label">Phone Numbers</div>
                <div className="kv-value" style={{ display: "flex", flexDirection: "column", gap: "0.35rem" }}>
                  {(contacts.phone_numbers || ["Not publicly available."]).map((num) => (
                    <div
                      key={num}
                      style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}
                    >
                      <span>{num}</span>
                      <CopyButton value={num} />
                    </div>
                  ))}
                </div>
              </div>

              <div className="kv-box">
                <div className="kv-label">Office Address</div>
                <div className="kv-value">{contacts.office_address || "Not publicly available."}</div>
              </div>

              <div className="kv-box">
                <div className="kv-label">Contact Page URL</div>
                <div className="kv-value">
                  <SafeLink url={report.contact_page_url} />
                </div>
              </div>

              <div className="kv-box">
                <div className="kv-label" style={{ display: "flex", alignItems: "center", gap: 4 }}>
                  <Linkedin size={13} /> LinkedIn Profile
                </div>
                <div className="kv-value">
                  <SafeLink url={report.linkedin_url} />
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* 6. JOBS TAB */}
      {activeTab === "jobs" && (
        <div className="card panel">
          <div className="panel-header" style={{ flexWrap: "wrap" }}>
            <div>
              <h2 className="panel-title">
                <Briefcase size={18} color="var(--primary)" />
                Job Tracking ({filteredJobs.length})
              </h2>
              <div style={{ fontSize: "0.82rem", color: "var(--text-secondary)", marginTop: 4 }}>
                Career Page: <SafeLink url={report.career_page_url} />
              </div>
            </div>

            <div style={{ display: "flex", flexWrap: "wrap", gap: "0.5rem", alignItems: "center" }}>
              {["All", "Open Position", "Internship", "Remote", "Fresher"].map((cat) => (
                <button
                  key={cat}
                  type="button"
                  className={`chip-btn`}
                  style={
                    jobCategoryFilter === cat
                      ? {
                          background: "var(--primary)",
                          color: "#FFFFFF",
                          borderColor: "var(--primary)",
                        }
                      : undefined
                  }
                  onClick={() => setJobCategoryFilter(cat)}
                >
                  {cat === "Open Position" ? "Open Positions" : cat === "Remote" ? "Remote Jobs" : cat === "Fresher" ? "Fresher Jobs" : cat}
                </button>
              ))}
              <input
                type="text"
                className="filter-input"
                placeholder="Search job roles..."
                value={jobQuery}
                onChange={(e) => setJobQuery(e.target.value)}
              />
            </div>
          </div>

          {filteredJobs.length === 0 ? (
            <div
              style={{
                padding: "2.5rem 1rem",
                textAlign: "center",
                color: "var(--text-secondary)",
                background: "var(--bg-subtle)",
                borderRadius: 12,
                border: "1px solid var(--border-color)",
              }}
            >
              No public job openings found.
            </div>
          ) : (
            <div className="data-table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Position Title</th>
                    <th>Category</th>
                    <th>Location</th>
                    <th>Experience</th>
                    <th style={{ textAlign: "right" }}>Apply Link</th>
                  </tr>
                </thead>
                <tbody>
                  {filteredJobs.map((job) => (
                    <tr key={job.id || job.title}>
                      <td style={{ fontWeight: 600 }}>{job.title}</td>
                      <td>
                        <span className="role-pill" style={{ marginBottom: 0 }}>
                          {job.category}
                        </span>
                      </td>
                      <td>{job.location}</td>
                      <td>{job.experience}</td>
                      <td style={{ textAlign: "right" }}>
                        <SafeLink url={job.apply_url} label="Apply Now" />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* 7. TECHNOLOGY TAB */}
      {activeTab === "technology" && (
        <div style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
          <div className="card panel" style={{ padding: "1rem 1.25rem" }}>
            <div className="panel-header" style={{ marginBottom: 0, flexWrap: "wrap" }}>
              <h2 className="panel-title">
                <Cpu size={18} color="var(--primary)" />
                Technology Stack ({detectedTech.length} detected)
              </h2>
              <div className="input-wrapper" style={{ minWidth: 240 }}>
                <Search size={15} className="input-icon" />
                <input
                  type="text"
                  className="filter-input"
                  style={{ paddingLeft: "2.2rem", width: "100%" }}
                  placeholder="Filter technologies..."
                  value={techFilter}
                  onChange={(e) => setTechFilter(e.target.value)}
                />
              </div>
            </div>
          </div>

          <div className="grid-3">
            {TECH_GROUP_ORDER.map((group) => {
              const items = (techGroups[group] || []).filter((t) =>
                t.toLowerCase().includes(techFilter.trim().toLowerCase())
              );
              return (
                <div key={group} className="card panel">
                  <div className="panel-header">
                    <h3 className="panel-title" style={{ fontSize: "0.95rem" }}>
                      {group}
                    </h3>
                    <span className="tab-count">{items.length}</span>
                  </div>
                  {items.length > 0 ? (
                    <div style={{ display: "flex", flexWrap: "wrap", gap: "0.5rem" }}>
                      {items.map((tech) => (
                        <TechBadge key={tech} name={tech} />
                      ))}
                    </div>
                  ) : (
                    <div style={{ color: "var(--text-muted)", fontSize: "0.84rem" }}>
                      No {group.toLowerCase()} signatures detected publicly.
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* 8. DOMAIN INTELLIGENCE TAB */}
      {activeTab === "domain" && (
        <div style={{ display: "flex", flexDirection: "column", gap: "1.15rem" }}>
          <div className="grid-2">
            <div className="card panel">
              <div className="panel-header">
                <h2 className="panel-title">
                  <Server size={18} color="var(--primary)" />
                  Server &amp; Hosting Infrastructure
                </h2>
              </div>
              <div className="kv-grid">
                <div className="kv-box">
                  <div className="kv-label">IP Address</div>
                  <div className="kv-value mono">{report.ip_address}</div>
                </div>
                <div className="kv-box">
                  <div className="kv-label">Server Header</div>
                  <div className="kv-value mono">{report.server_header}</div>
                </div>
                <div className="kv-box">
                  <div className="kv-label">Hosting Information</div>
                  <div className="kv-value">{report.hosting_info}</div>
                </div>
                <div className="kv-box">
                  <div className="kv-label">Domain Registration Year</div>
                  <div className="kv-value">{report.domain_registration_year}</div>
                </div>
              </div>
            </div>

            <div className="card panel">
              <div className="panel-header">
                <h2 className="panel-title">
                  <Shield size={18} color="var(--primary)" />
                  SSL / TLS Certificate Information
                </h2>
              </div>
              <div className="kv-grid">
                <div className="kv-box">
                  <div className="kv-label">SSL Status</div>
                  <div className="kv-value">
                    {ssl.enabled ? "Valid & Active" : "Unavailable"}
                  </div>
                </div>
                <div className="kv-box">
                  <div className="kv-label">Protocol / Cipher</div>
                  <div className="kv-value mono" style={{ fontSize: "0.82rem" }}>
                    {ssl.protocol || "—"} / {ssl.cipher || "—"}
                  </div>
                </div>
                <div className="kv-box">
                  <div className="kv-label">Certificate Issuer</div>
                  <div className="kv-value">{ssl.issuer || "Not publicly available."}</div>
                </div>
                <div className="kv-box">
                  <div className="kv-label">Valid Until</div>
                  <div className="kv-value">{ssl.valid_until || "Not publicly available."}</div>
                </div>
              </div>
            </div>
          </div>

          <div className="card panel">
            <div className="panel-header">
              <h2 className="panel-title">
                <Network size={18} color="var(--primary)" />
                DNS Records ({report.domain})
              </h2>
            </div>
            <div className="data-table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th style={{ width: 120 }}>Record Type</th>
                    <th>Resolved Values</th>
                  </tr>
                </thead>
                <tbody>
                  {["A", "AAAA", "MX", "NS", "TXT", "CNAME"].map((rtype) => {
                    const vals = dns[rtype] || [];
                    return (
                      <tr key={rtype}>
                        <td className="mono" style={{ fontWeight: 700 }}>{rtype}</td>
                        <td className="mono" style={{ fontSize: "0.82rem" }}>
                          {vals.length > 0 ? vals.join("  |  ") : "No public records returned"}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* 9. COMPETITORS TAB */}
      {activeTab === "competitors" && (
        <div style={{ display: "flex", flexDirection: "column", gap: "1.25rem" }}>
          <div className="card panel">
            <div className="panel-header">
              <h2 className="panel-title">
                <Layers size={18} color="var(--primary)" />
                Top Ahmedabad Competitors &amp; Similar Companies
              </h2>
              <span style={{ fontSize: "0.82rem", color: "var(--text-muted)" }}>
                Ranked by industry overlap &amp; technology stack similarity
              </span>
            </div>

            <div className="grid-3">
              {competitors.map((comp) => (
                <div key={comp.domain} className="card panel" style={{ background: "var(--bg-subtle)" }}>
                  <div style={{ display: "flex", alignItems: "center", gap: "0.75rem", marginBottom: "0.85rem" }}>
                    <img
                      src={comp.logo_url}
                      alt={comp.name}
                      width={36}
                      height={36}
                      style={{ borderRadius: 8, background: "var(--bg-card)", padding: 4, border: "1px solid var(--border-color)" }}
                    />
                    <div style={{ minWidth: 0 }}>
                      <div style={{ fontWeight: 700, fontSize: "0.96rem" }}>{comp.name}</div>
                      <div style={{ fontSize: "0.78rem", color: "var(--text-secondary)" }}>
                        {comp.location}
                      </div>
                    </div>
                  </div>

                  <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "0.6rem", marginBottom: "0.85rem" }}>
                    <div className="kv-box" style={{ background: "var(--bg-card)", padding: "0.65rem" }}>
                      <div className="kv-label">Similarity Score</div>
                      <div className="kv-value" style={{ color: "var(--primary)" }}>
                        {comp.similarity_score}%
                      </div>
                    </div>
                    <div className="kv-box" style={{ background: "var(--bg-card)", padding: "0.65rem" }}>
                      <div className="kv-label">Tech Match</div>
                      <div className="kv-value" style={{ color: "var(--success)" }}>
                        {comp.technology_match_score}%
                      </div>
                    </div>
                  </div>

                  <div style={{ fontSize: "0.76rem", color: "var(--text-muted)", marginBottom: "0.4rem", fontWeight: 600 }}>
                    Core Stack
                  </div>
                  <div style={{ display: "flex", flexWrap: "wrap", gap: "0.35rem", marginBottom: "0.9rem" }}>
                    {(comp.competitor_technologies || []).slice(0, 5).map((t) => (
                      <span key={t} className="chip-btn" style={{ cursor: "default", fontSize: "0.72rem" }}>
                        {t}
                      </span>
                    ))}
                  </div>

                  <button
                    type="button"
                    className="btn-secondary"
                    style={{ width: "100%", justifyContent: "center" }}
                    disabled={loading}
                    onClick={() => onResearch(comp.name, comp.website)}
                  >
                    <BarChart2 size={14} />
                    Research {comp.name}
                  </button>
                </div>
              ))}
            </div>
          </div>

          <div className="card panel">
            <div className="panel-header">
              <h3 className="panel-title">Technology Comparison Matrix</h3>
            </div>
            <div className="data-table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Company</th>
                    <th>Similarity</th>
                    <th>Tech Match</th>
                    <th>Shared Technologies</th>
                    <th>Full Stack Preview</th>
                  </tr>
                </thead>
                <tbody>
                  <tr style={{ background: "var(--primary-soft)" }}>
                    <td style={{ fontWeight: 700 }}>{report.name} (Target)</td>
                    <td>100%</td>
                    <td>100%</td>
                    <td>—</td>
                    <td>{detectedTech.slice(0, 6).join(", ") || "Not publicly available."}</td>
                  </tr>
                  {competitors.map((comp) => (
                    <tr key={comp.domain}>
                      <td style={{ fontWeight: 600 }}>{comp.name}</td>
                      <td>{comp.similarity_score}%</td>
                      <td>{comp.technology_match_score}%</td>
                      <td>
                        {comp.shared_technologies?.length
                          ? comp.shared_technologies.join(", ")
                          : "Limited overlap"}
                      </td>
                      <td>{(comp.competitor_technologies || []).slice(0, 6).join(", ")}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* 10. HISTORY TAB */}
      {activeTab === "history" && (
        <HistoryView
          history={history}
          onOpenReport={onOpenReport}
          onDeleteHistory={onDeleteHistory}
          loading={loading}
        />
      )}
    </div>
  );
}
