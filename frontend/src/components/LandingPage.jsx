import React, { useState } from "react";
import {
  AlertCircle,
  Briefcase,
  Building2,
  Cpu,
  Globe,
  History,
  Search,
  ShieldCheck,
  Sparkles,
  Users,
} from "lucide-react";

const QUICK_COMPANIES = [
  { name: "eInfochips", website: "https://www.einfochips.com" },
  { name: "Radixweb", website: "https://radixweb.com" },
  { name: "TatvaSoft", website: "https://www.tatvasoft.com" },
  { name: "Simform", website: "https://www.simform.com" },
  { name: "Bacancy Technology", website: "https://www.bacancytechnology.com" },
  { name: "Hidden Brains", website: "https://www.hiddenbrains.com" },
  { name: "Cygnet Infotech", website: "https://www.cygnet.one" },
  { name: "Mindinventory", website: "https://www.mindinventory.com" },
];

export default function LandingPage({
  onResearch,
  loading,
  error,
  recentHistory = [],
  onOpenReport,
  onGoHistory,
}) {
  const [companyName, setCompanyName] = useState("");
  const [website, setWebsite] = useState("");

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!companyName.trim() && !website.trim()) return;
    onResearch(companyName.trim(), website.trim());
  };

  const handleQuickPick = (item) => {
    setCompanyName(item.name);
    setWebsite(item.website);
    onResearch(item.name, item.website);
  };

  return (
    <div>
      <section className="hero-section">
        <div className="hero-eyebrow">
          <Sparkles size={14} />
          Gujarat Tech Research &bull; Public Company Intelligence
        </div>

        <h1 className="hero-title">
          Deep Business Intelligence for{" "}
          <span className="hero-highlight">Ahmedabad IT Companies</span>
        </h1>

        <p className="hero-subtitle">
          Discover technology stacks, leadership &amp; HR contacts, verified public emails,
          open jobs, DNS/SSL infrastructure, and competitor benchmarks in seconds.
        </p>

        <form className="search-panel" onSubmit={handleSubmit}>
          <div className="search-grid">
            <div className="input-group">
              <label className="input-label" htmlFor="company-name-input">
                <span>Company Name</span>
              </label>
              <div className="input-wrapper">
                <Building2 size={17} className="input-icon" />
                <input
                  id="company-name-input"
                  type="text"
                  className="text-input"
                  placeholder="e.g. Simform, Radixweb, eInfochips..."
                  value={companyName}
                  onChange={(e) => setCompanyName(e.target.value)}
                  disabled={loading}
                />
              </div>
            </div>

            <div className="input-group">
              <label className="input-label" htmlFor="website-url-input">
                <span>Website URL</span>
                <span className="input-optional">Optional</span>
              </label>
              <div className="input-wrapper">
                <Globe size={17} className="input-icon" />
                <input
                  id="website-url-input"
                  type="text"
                  className="text-input"
                  placeholder="https://www.company.com"
                  value={website}
                  onChange={(e) => setWebsite(e.target.value)}
                  disabled={loading}
                />
              </div>
            </div>

            <button
              type="submit"
              className="btn-primary"
              disabled={loading || (!companyName.trim() && !website.trim())}
            >
              <Search size={17} />
              {loading ? "Researching..." : "Research Company"}
            </button>
          </div>

          {error && (
            <div className="error-banner" role="alert">
              <AlertCircle size={18} />
              <span>{error}</span>
            </div>
          )}

          <div className="quick-picks">
            <span className="quick-label">Popular Ahmedabad IT firms:</span>
            {QUICK_COMPANIES.map((item) => (
              <button
                key={item.name}
                type="button"
                className="chip-btn"
                onClick={() => handleQuickPick(item)}
                disabled={loading}
              >
                {item.name}
              </button>
            ))}
          </div>
        </form>

        {loading && (
          <div className="card loading-card">
            <div className="spinner" />
            <h3 style={{ margin: "0 0 0.45rem" }}>Gathering Live Company Intelligence...</h3>
            <p style={{ margin: 0, color: "var(--text-secondary)", fontSize: "0.9rem" }}>
              Running Scrapy crawler, BeautifulSoup extraction, conditional Playwright JS hydration,
              DNS/SSL/WHOIS lookups, and competitor benchmarking.
            </p>
          </div>
        )}
      </section>

      <section className="features-grid">
        <div className="card feature-card">
          <div className="feature-icon">
            <Cpu size={20} />
          </div>
          <h3>Tech Stack Fingerprinting</h3>
          <p>
            Identifies React, Angular, Vue, Node.js, Django, Laravel, WordPress, Nginx, Apache,
            and cloud providers automatically.
          </p>
        </div>

        <div className="card feature-card">
          <div className="feature-icon">
            <Users size={20} />
          </div>
          <h3>Key People &amp; HR Discovery</h3>
          <p>
            Locates publicly published Founders, CEOs, CTOs, Directors, HR, and Talent Acquisition
            contacts with confidence scores.
          </p>
        </div>

        <div className="card feature-card">
          <div className="feature-icon">
            <ShieldCheck size={20} />
          </div>
          <h3>DNS, SSL &amp; WHOIS Intel</h3>
          <p>
            Inspects IP addresses, hosting providers, server headers, DNS records, SSL issuers,
            and domain registration years.
          </p>
        </div>

        <div className="card feature-card">
          <div className="feature-icon">
            <Briefcase size={20} />
          </div>
          <h3>Jobs, Competitors &amp; Exports</h3>
          <p>
            Tracks open positions, internships, and fresher roles, benchmarks local competitors,
            and exports CSV, Excel &amp; PDF reports.
          </p>
        </div>
      </section>

      {recentHistory.length > 0 && (
        <section className="card panel" style={{ marginTop: "2rem" }}>
          <div className="panel-header">
            <h3 className="panel-title">
              <History size={18} color="var(--primary)" />
              Recent Researches
            </h3>
            <button type="button" className="btn-secondary" onClick={onGoHistory}>
              View All History
            </button>
          </div>
          <div className="data-table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Company</th>
                  <th>Website</th>
                  <th>Date</th>
                  <th>Status</th>
                  <th style={{ textAlign: "right" }}>Action</th>
                </tr>
              </thead>
              <tbody>
                {recentHistory.slice(0, 5).map((item) => (
                  <tr key={item.id}>
                    <td style={{ fontWeight: 600 }}>{item.company_name}</td>
                    <td className="mono" style={{ fontSize: "0.8rem" }}>
                      {item.resolved_website || item.query_website || "—"}
                    </td>
                    <td style={{ color: "var(--text-secondary)" }}>
                      {new Date(item.searched_at).toLocaleString()}
                    </td>
                    <td>
                      <span className={`status-badge ${item.status === "Failed" ? "warn" : ""}`}>
                        {item.status}
                      </span>
                    </td>
                    <td style={{ textAlign: "right" }}>
                      {item.company_id ? (
                        <button
                          type="button"
                          className="btn-secondary"
                          onClick={() => onOpenReport(item.company_id)}
                        >
                          Reopen Report
                        </button>
                      ) : (
                        <span style={{ color: "var(--text-muted)", fontSize: "0.8rem" }}>
                          Unavailable
                        </span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </div>
  );
}
