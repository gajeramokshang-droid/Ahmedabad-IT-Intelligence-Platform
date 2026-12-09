import React, { useEffect, useState } from "react";
import { Globe2, History, Moon, Search, Sun } from "lucide-react";
import {
  deleteHistoryItem,
  fetchCompanyById,
  fetchHistory,
  researchCompany,
} from "./api";
import Dashboard from "./components/Dashboard";
import HistoryView from "./components/HistoryView";
import LandingPage from "./components/LandingPage";

const THEME_STORAGE_KEY = "ahd_it_theme";

export default function App() {
  const [theme, setTheme] = useState(() => {
    try {
      return localStorage.getItem(THEME_STORAGE_KEY) === "dark" ? "dark" : "light";
    } catch {
      return "light";
    }
  });

  const [view, setView] = useState("landing"); // "landing" | "dashboard" | "history"
  const [report, setReport] = useState(null);
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    try {
      localStorage.setItem(THEME_STORAGE_KEY, theme);
    } catch {
      // ignore storage errors
    }
  }, [theme]);

  const loadHistory = async () => {
    try {
      const items = await fetchHistory();
      setHistory(Array.isArray(items) ? items : []);
    } catch {
      // ignore initial offline error
    }
  };

  useEffect(() => {
    loadHistory();
  }, []);

  const toggleTheme = () => {
    setTheme((prev) => (prev === "light" ? "dark" : "light"));
  };

  const handleResearch = async (companyName, website = "") => {
    setLoading(true);
    setError("");
    try {
      const data = await researchCompany(companyName, website);
      setReport(data);
      setView("dashboard");
      await loadHistory();
    } catch (err) {
      setError(err.message || "Unable to complete company research.");
    } finally {
      setLoading(false);
    }
  };

  const handleOpenReport = async (companyId) => {
    setLoading(true);
    setError("");
    try {
      const data = await fetchCompanyById(companyId);
      setReport(data);
      setView("dashboard");
    } catch (err) {
      setError(err.message || "Unable to load saved report.");
    } finally {
      setLoading(false);
    }
  };

  const handleDeleteHistory = async (id) => {
    try {
      await deleteHistoryItem(id);
      setHistory((prev) => prev.filter((item) => item.id !== id));
    } catch {
      // ignore
    }
  };

  return (
    <div className="app-shell theme-transition">
      <header className="top-nav">
        <div className="top-nav-inner">
          <button
            type="button"
            className="brand-btn"
            onClick={() => {
              setError("");
              setView("landing");
            }}
          >
            <div className="brand-mark">
              <Globe2 size={20} />
            </div>
            <div>
              <div className="brand-title">Ahmedabad IT Intelligence Platform</div>
              <div className="brand-subtitle">
                Gujarat Tech Research &bull; Enterprise Company Intelligence
              </div>
            </div>
          </button>

          <div className="nav-actions">
            <button
              type="button"
              className={`nav-pill ${view === "landing" ? "active" : ""}`}
              onClick={() => setView("landing")}
            >
              <Search size={15} />
              Research
            </button>

            {report && (
              <button
                type="button"
                className={`nav-pill ${view === "dashboard" ? "active" : ""}`}
                onClick={() => setView("dashboard")}
              >
                Current Report
              </button>
            )}

            <button
              type="button"
              className={`nav-pill ${view === "history" ? "active" : ""}`}
              onClick={() => {
                loadHistory();
                setView("history");
              }}
            >
              <History size={15} />
              History ({history.length})
            </button>

            <button
              type="button"
              className="theme-toggle-btn"
              onClick={toggleTheme}
              aria-label={theme === "light" ? "Switch to Dark Theme" : "Switch to Light Theme"}
              title={theme === "light" ? "Switch to Dark Theme" : "Switch to Light Theme"}
            >
              {theme === "light" ? <Sun size={18} /> : <Moon size={18} />}
            </button>
          </div>
        </div>
      </header>

      <main className="container">
        {view === "landing" && (
          <LandingPage
            onResearch={handleResearch}
            loading={loading}
            error={error}
            recentHistory={history}
            onOpenReport={handleOpenReport}
            onGoHistory={() => setView("history")}
          />
        )}

        {view === "dashboard" && report && (
          <Dashboard
            report={report}
            history={history}
            onBackHome={() => setView("landing")}
            onResearch={handleResearch}
            onOpenReport={handleOpenReport}
            onDeleteHistory={handleDeleteHistory}
            loading={loading}
          />
        )}

        {view === "history" && (
          <HistoryView
            history={history}
            onOpenReport={handleOpenReport}
            onDeleteHistory={handleDeleteHistory}
            loading={loading}
          />
        )}
      </main>
    </div>
  );
}
