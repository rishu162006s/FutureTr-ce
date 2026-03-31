"use client";

import { useState, useEffect, useCallback, useRef } from "react";
import {
  api, DashboardState, ScoredSignal, DOMAIN_COLORS, DOMAIN_ICONS,
  getDomainClass, formatScore, getScoreColor, RabbitHoleResult,
  TrendForecast, StartupIdea, AlertItem as AlertItemType, DomainSummary,
} from "@/lib/api";
import TechRadar from "@/components/TechRadar";
import ForceGraph from "@/components/ForceGraph";
import RabbitHolePanel from "@/components/RabbitHolePanel";
import SignalDetail from "@/components/SignalDetail";
import TrendHeatmap from "@/components/TrendHeatmap";
import AgenticMissionView from "@/components/AgenticMissionView";

type View = "radar" | "signals" | "rabbit-hole" | "trends" | "domains" | "alerts" | "ideas";

export default function DashboardPage() {
  const [view, setView] = useState<View>("radar");
  const [dashboard, setDashboard] = useState<DashboardState | null>(null);
  const [loading, setLoading] = useState(true);
  const [pipelineRunning, setPipelineRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [rabbitHole, setRabbitHole] = useState<RabbitHoleResult | null>(null);
  const [rhHistory, setRhHistory] = useState<string[]>([]);
  const [rhLoading, setRhLoading] = useState(false);
  const [startupIdeas, setStartupIdeas] = useState<StartupIdea[]>([]);
  const [selectedSignal, setSelectedSignal] = useState<ScoredSignal | null>(null);
  const [domainFilter, setDomainFilter] = useState<string | null>(null);

  const fetchDashboard = useCallback(async () => {
    try {
      const data = await api.getDashboard();
      setDashboard(data);
      setError(null);
    } catch {
      setError("Backend not connected. Start the FastAPI server on port 8000.");
    } finally { setLoading(false); }
  }, []);

  useEffect(() => {
    fetchDashboard();
    const interval = setInterval(fetchDashboard, 30000);
    return () => clearInterval(interval);
  }, [fetchDashboard]);

  const runPipeline = async () => {
    setPipelineRunning(true);
    try { await api.runPipeline(); await fetchDashboard(); } catch (e) { console.error(e); }
    finally { setPipelineRunning(false); }
  };

  // ── Rabbit Hole: drill-down with history stack ──
  const drillDown = useCallback(async (tech: string, newHistory?: string[] | ((prev: string[]) => string[])) => {
    setRhLoading(true);
    if (view !== "rabbit-hole") setView("rabbit-hole");
    try {
      const result = await api.getRabbitHole(tech);
      setRabbitHole(result);
      if (typeof newHistory === "function") {
        setRhHistory(newHistory);
      } else {
        setRhHistory(newHistory ?? ((prev: string[]) => [...prev, tech]));
      }
    } catch (e) { console.error(e); }
    finally { setRhLoading(false); }
  }, [view]);

  const exploreRabbitHole = useCallback((tech: string) => {
    drillDown(tech, [tech]);
  }, [drillDown]);

  const handleRhNodeClick = useCallback((nodeId: string) => {
    drillDown(nodeId, undefined);
  }, [drillDown]);

  const handleBreadcrumb = useCallback((tech: string, idx: number) => {
    drillDown(tech, prev => prev.slice(0, idx + 1));
  }, [drillDown]);

  const goBack = useCallback(() => {
    if (rhHistory.length <= 1) return;
    const newHistory = rhHistory.slice(0, -1);
    const prev = newHistory[newHistory.length - 1];
    drillDown(prev, newHistory);
  }, [rhHistory, drillDown]);

  const resetRabbitHole = useCallback(() => {
    setRabbitHole(null);
    setRhHistory([]);
  }, []);

  const fetchIdeas = async () => {
    try { setStartupIdeas(await api.getStartupIdeas()); } catch (e) { console.error(e); }
  };

  useEffect(() => {
    if (view === "ideas") fetchIdeas();
  }, [view]);

  const navItems = [
    { id: "radar" as View, icon: "🎯", label: "Technology Radar" },
    { id: "signals" as View, icon: "📡", label: "Signals", badge: dashboard?.top_signals?.length },
    { id: "rabbit-hole" as View, icon: "🕳️", label: "Rabbit Hole" },
    { id: "trends" as View, icon: "📈", label: "Trends" },
    { id: "domains" as View, icon: "🏷️", label: "Domains" },
    { id: "alerts" as View, icon: "🔔", label: "Alerts", badge: dashboard?.recent_alerts?.length },
    { id: "ideas" as View, icon: "💡", label: "Startup Ideas" },
  ];

  const viewTitles: Record<View, string> = {
    radar: "Technology Radar", signals: "Signal vs Noise Intelligence",
    "rabbit-hole": "Rabbit Hole Explorer", trends: "Trend Analysis & Forecasting",
    domains: "Domain Intelligence", alerts: "Real-Time Alerts", ideas: "Startup Idea Generator",
  };

  // Count signals and strong signals
  const signalCount = dashboard?.top_signals?.filter(s => s.classification === "signal").length || 0;
  const weakCount = dashboard?.top_signals?.filter(s => s.classification === "weak_signal").length || 0;

  return (
    <div className="app-layout">
      {/* ── Sidebar ── */}
      <aside className="sidebar">
        <div className="sidebar-logo">
          <div className="logo-icon">🧠</div>
          <h1>FutureTr@ce</h1>
        </div>
        <div style={{ padding: "0 18px 16px", fontSize: 11, color: "var(--text-muted)" }}>
          Innovation Intelligence
        </div>
        <nav className="sidebar-nav">
          {navItems.map((item) => (
            <button key={item.id} className={`nav-item ${view === item.id ? "active" : ""}`}
              onClick={() => setView(item.id)}>
              <span className="nav-icon">{item.icon}</span>
              {item.label}
              {item.badge ? <span className="nav-badge">{item.badge}</span> : null}
            </button>
          ))}
        </nav>

        {/* Pipeline status */}
        <div style={{ padding: "16px 18px", borderTop: "1px solid var(--border-color)", marginTop: "auto" }}>
          <div style={{ fontSize: 11, color: "var(--text-muted)", marginBottom: 8 }}>
            Pipeline Status
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
            <div style={{ display: "flex", justifyContent: "space-between", fontSize: 11 }}>
              <span style={{ color: "var(--text-muted)" }}>Signals</span>
              <span style={{ color: "var(--accent-emerald)", fontFamily: "JetBrains Mono" }}>
                {signalCount} strong · {weakCount} weak
              </span>
            </div>
            <div style={{ display: "flex", justifyContent: "space-between", fontSize: 11 }}>
              <span style={{ color: "var(--text-muted)" }}>Technologies</span>
              <span style={{ color: "var(--text-primary)", fontFamily: "JetBrains Mono" }}>
                {dashboard?.total_technologies || 0}
              </span>
            </div>
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: 8, fontSize: 11, color: "var(--text-muted)", marginTop: 10 }}>
            <div className="pulse-dot" />
            {dashboard?.last_updated ? `${new Date(dashboard.last_updated).toLocaleTimeString()}` : "Waiting..."}
          </div>
        </div>
      </aside>

      {/* ── Main Content ── */}
      <main className="main-content">
        <header className="header">
          <h2 className="header-title">{viewTitles[view]}</h2>
          <div className="header-actions">
            <button className="header-btn" onClick={fetchDashboard}>↻ Refresh</button>
            <button className="header-btn primary" onClick={runPipeline} disabled={pipelineRunning}>
              {pipelineRunning ? "⏳ Scanning..." : "🚀 Run Pipeline"}
            </button>
          </div>
        </header>

        <div className="page-content">
          {error && (
            <div className="glass-card" style={{ borderColor: "rgba(239,68,68,0.3)", marginBottom: 24 }}>
              <p style={{ color: "var(--accent-rose)", fontSize: 14 }}>⚠️ {error}</p>
              <p style={{ color: "var(--text-muted)", fontSize: 13, marginTop: 8 }}>
                Run: <code style={{ color: "var(--accent-cyan)", fontFamily: "JetBrains Mono" }}>cd backend && python main.py</code>
              </p>
            </div>
          )}

          {/* ── Stats Row ── */}
          <div className="stats-grid animate-in">
            <StatCard accent="blue" label="Technologies Tracked" value={dashboard?.total_technologies || 0}
              sub="↑ Real-time monitoring" />
            <StatCard accent="emerald" label="Strong Signals" value={signalCount}
              sub={`+ ${weakCount} weak signals detected`} />
            <StatCard accent="amber" label="Domains" value={dashboard?.domain_summaries?.length || 5}
              sub="AI · Cyber · XR · Robot · IoT" />
            <StatCard accent="rose" label="Alerts" value={dashboard?.recent_alerts?.length || 0}
              sub="⚡ Breakouts & strong signals" />
          </div>

          {/* ── Views ── */}
          {view === "radar" && dashboard && (
            <div className="animate-in">
              <TechRadar items={dashboard.radar_items || []} onSelect={exploreRabbitHole} selectedTech={rhHistory[rhHistory.length - 1] || null} />
              {/* Top Signals Preview */}
              <div style={{ marginTop: 24 }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 16 }}>
                  <h3 style={{ fontSize: 16, fontWeight: 700 }}>🔥 Top Signals</h3>
                  <button className="header-btn" onClick={() => setView("signals")} style={{ fontSize: 12 }}>
                    View All →
                  </button>
                </div>
                <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(300px, 1fr))", gap: 12 }}>
                  {(dashboard.top_signals || []).slice(0, 6).map((signal, i) => (
                    <SignalCard key={signal.id || i} signal={signal}
                      onClick={() => setSelectedSignal(signal)} onExplore={exploreRabbitHole} />
                  ))}
                </div>
              </div>
            </div>
          )}

          {view === "signals" && <SignalsView signals={dashboard?.top_signals || []}
            onExplore={exploreRabbitHole} onSelect={setSelectedSignal}
            domainFilter={domainFilter} setDomainFilter={setDomainFilter} />}

          {view === "rabbit-hole" && <AgenticMissionView />}

          {view === "trends" && <TrendsView forecasts={dashboard?.trend_forecasts || []} />}
          {view === "domains" && <DomainsView summaries={dashboard?.domain_summaries || []}
            onViewDomain={(d) => { setDomainFilter(d); setView("signals"); }} />}
          {view === "alerts" && <AlertsView alerts={dashboard?.recent_alerts || []} onExplore={exploreRabbitHole} />}
          {view === "ideas" && <IdeasView ideas={startupIdeas} onExplore={exploreRabbitHole} />}
        </div>
      </main>

      {/* ── Signal Detail Modal ── */}
      {selectedSignal && (
        <SignalDetail signal={selectedSignal} onClose={() => setSelectedSignal(null)} onExplore={exploreRabbitHole} />
      )}
    </div>
  );
}


// ═══════════════════════════════════════════════════════════════
// SHARED COMPONENTS
// ═══════════════════════════════════════════════════════════════

function StatCard({ accent, label, value, sub }: { accent: string; label: string; value: number | string; sub: string }) {
  return (
    <div className={`stat-card ${accent}`}>
      <div className="stat-label">{label}</div>
      <div className="stat-value">{value}</div>
      <div className="stat-change positive">{sub}</div>
    </div>
  );
}

function SignalCard({ signal, onClick, onExplore }: { signal: ScoredSignal; onClick: () => void; onExplore: (t: string) => void }) {
  const color = DOMAIN_COLORS[signal.domain] || "#6b7280";
  return (
    <div className="signal-card" onClick={onClick} style={{ flexDirection: "column", alignItems: "stretch", gap: 10 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start" }}>
        <div>
          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <div className={`signal-indicator ${signal.classification}`} />
            <span className="signal-name">{signal.technology}</span>
          </div>
          <div style={{ marginTop: 4, display: "flex", gap: 6 }}>
            <span className={`domain-badge ${getDomainClass(signal.domain)}`}>{signal.domain}</span>
            <span className={`maturity-badge ${signal.maturity}`}>{signal.maturity}</span>
          </div>
        </div>
        <span style={{ fontFamily: "JetBrains Mono", fontSize: 18, fontWeight: 700, color: getScoreColor(signal.score.composite) }}>
          {formatScore(signal.score.composite)}%
        </span>
      </div>
      {/* Score mini breakdown */}
      <div style={{ display: "flex", gap: 6 }}>
        {(["novelty", "velocity", "credibility", "cross_source"] as const).map(key => (
          <div key={key} style={{ flex: 1 }}>
            <div style={{ height: 3, background: "rgba(148,163,184,0.1)", borderRadius: 2, overflow: "hidden" }}>
              <div style={{ height: "100%", width: `${signal.score[key] * 100}%`, background: getScoreColor(signal.score[key]), borderRadius: 2 }} />
            </div>
            <div style={{ fontSize: 9, color: "var(--text-muted)", textAlign: "center", marginTop: 2 }}>
              {key === "cross_source" ? "X-SRC" : key.slice(0, 4).toUpperCase()}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}


// ═══════════════════════════════════════════════════════════════
// SIGNALS VIEW
// ═══════════════════════════════════════════════════════════════

function SignalsView({ signals, onExplore, onSelect, domainFilter, setDomainFilter }: {
  signals: ScoredSignal[]; onExplore: (t: string) => void; onSelect: (s: ScoredSignal) => void;
  domainFilter: string | null; setDomainFilter: (d: string | null) => void;
}) {
  const [classFilter, setClassFilter] = useState<string>("all");
  const [sortBy, setSortBy] = useState<string>("composite");

  let filtered = signals;
  if (classFilter !== "all") filtered = filtered.filter(s => s.classification === classFilter);
  if (domainFilter) filtered = filtered.filter(s => s.domain === domainFilter);

  // Sort
  filtered = [...filtered].sort((a, b) => {
    if (sortBy === "composite") return b.score.composite - a.score.composite;
    if (sortBy === "novelty") return b.score.novelty - a.score.novelty;
    if (sortBy === "velocity") return b.score.velocity - a.score.velocity;
    if (sortBy === "opportunity") return b.opportunity_score - a.opportunity_score;
    return 0;
  });

  const domains = Array.from(new Set(signals.map(s => s.domain)));

  return (
    <div className="animate-in">
      {/* Filter bar */}
      <div style={{
        display: "flex", gap: 8, marginBottom: 20, flexWrap: "wrap", alignItems: "center",
        padding: "12px 16px", background: "var(--bg-card)", borderRadius: 12,
        border: "var(--glass-border)",
      }}>
        <span style={{ fontSize: 12, color: "var(--text-muted)", marginRight: 4 }}>Classification:</span>
        {["all", "signal", "weak_signal"].map(f => (
          <button key={f} onClick={() => setClassFilter(f)} className="header-btn" style={{
            background: classFilter === f ? "var(--accent-blue)" : undefined,
            color: classFilter === f ? "white" : undefined, fontSize: 12, padding: "5px 12px",
          }}>
            {f === "all" ? "All" : f === "signal" ? "🟢 Signals" : "🟡 Weak"}
          </button>
        ))}

        <span style={{ fontSize: 12, color: "var(--text-muted)", margin: "0 4px 0 16px" }}>Domain:</span>
        <button onClick={() => setDomainFilter(null)} className="header-btn" style={{
          background: !domainFilter ? "var(--accent-blue)" : undefined,
          color: !domainFilter ? "white" : undefined, fontSize: 12, padding: "5px 12px",
        }}>All</button>
        {domains.map(d => (
          <button key={d} onClick={() => setDomainFilter(d)} className="header-btn" style={{
            background: domainFilter === d ? DOMAIN_COLORS[d] : undefined,
            color: domainFilter === d ? "white" : undefined, fontSize: 12, padding: "5px 12px",
            borderColor: domainFilter === d ? "transparent" : undefined,
          }}>
            {DOMAIN_ICONS[d]} {d.replace("Artificial Intelligence", "AI")}
          </button>
        ))}

        <span style={{ fontSize: 12, color: "var(--text-muted)", margin: "0 4px 0 16px" }}>Sort:</span>
        {["composite", "novelty", "velocity", "opportunity"].map(s => (
          <button key={s} onClick={() => setSortBy(s)} className="header-btn" style={{
            background: sortBy === s ? "var(--accent-indigo)" : undefined,
            color: sortBy === s ? "white" : undefined, fontSize: 12, padding: "5px 12px",
          }}>
            {s.charAt(0).toUpperCase() + s.slice(1)}
          </button>
        ))}
      </div>

      <div style={{ fontSize: 12, color: "var(--text-muted)", marginBottom: 12 }}>
        Showing {filtered.length} of {signals.length} signals
      </div>

      <div className="signal-list">
        {filtered.map((signal, i) => (
          <div key={signal.id || i} className="signal-card" onClick={() => onSelect(signal)}>
            <div className={`signal-indicator ${signal.classification}`} />
            <div className="signal-info">
              <div className="signal-name">{signal.technology}</div>
              <div style={{ display: "flex", gap: 6, marginTop: 4 }}>
                <span className={`domain-badge ${getDomainClass(signal.domain)}`}>{signal.domain}</span>
                <span className={`maturity-badge ${signal.maturity}`}>{signal.maturity}</span>
              </div>
              <div style={{ fontSize: 12, color: "var(--text-muted)", marginTop: 6, lineHeight: 1.4 }}>
                {signal.explanation}
              </div>
            </div>
            <div style={{ display: "flex", flexDirection: "column", alignItems: "flex-end", gap: 6, minWidth: 100 }}>
              <div style={{ fontFamily: "JetBrains Mono", fontSize: 20, fontWeight: 700, color: getScoreColor(signal.score.composite) }}>
                {formatScore(signal.score.composite)}%
              </div>
              <div style={{ display: "flex", gap: 3, width: "100%" }}>
                {(["novelty", "velocity", "credibility", "cross_source"] as const).map(key => (
                  <div key={key} style={{ flex: 1, height: 4, background: "rgba(148,163,184,0.1)", borderRadius: 2, overflow: "hidden" }}>
                    <div style={{ height: "100%", width: `${signal.score[key] * 100}%`, background: getScoreColor(signal.score[key]), borderRadius: 2 }} />
                  </div>
                ))}
              </div>
              <div style={{ display: "flex", gap: 12, fontSize: 10, color: "var(--text-muted)" }}>
                <span>Opp: <span style={{ color: "var(--accent-emerald)" }}>{(signal.opportunity_score * 100).toFixed(0)}%</span></span>
                <span>Risk: <span style={{ color: "var(--accent-amber)" }}>{(signal.risk_level * 100).toFixed(0)}%</span></span>
              </div>
            </div>
          </div>
        ))}
        {filtered.length === 0 && (
          <div className="glass-card" style={{ textAlign: "center", padding: 60, color: "var(--text-muted)" }}>
            📡 No signals match your filters.
          </div>
        )}
      </div>
    </div>
  );
}


// ═══════════════════════════════════════════════════════════════
// TRENDS VIEW
// ═══════════════════════════════════════════════════════════════

function TrendsView({ forecasts }: { forecasts: TrendForecast[] }) {
  return (
    <div className="animate-in">
      {/* Heatmap */}
      <div style={{ marginBottom: 24 }}>
        <TrendHeatmap data={forecasts.map(f => ({
          technology: f.technology, domain: f.domain, historical: f.historical,
        }))} />
      </div>

      {/* Individual trend cards */}
      <h3 style={{ fontSize: 16, fontWeight: 700, marginBottom: 16 }}>📊 Technology Forecasts</h3>
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(380px, 1fr))", gap: 16 }}>
        {forecasts.map((trend, i) => {
          const color = DOMAIN_COLORS[trend.domain] || "#3b82f6";
          return (
            <div key={i} className="glass-card" style={{ borderTop: `3px solid ${color}` }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 16 }}>
                <div>
                  <div style={{ fontSize: 15, fontWeight: 700 }}>{trend.technology}</div>
                  <span className={`domain-badge ${getDomainClass(trend.domain)}`} style={{ marginTop: 4 }}>{trend.domain}</span>
                </div>
                {trend.breakout_detected && (
                  <span style={{
                    background: "rgba(239,68,68,0.15)", color: "var(--accent-rose)",
                    padding: "6px 14px", borderRadius: 8, fontSize: 12, fontWeight: 700,
                    animation: "pulse 2s infinite",
                  }}>⚡ BREAKOUT</span>
                )}
              </div>
              {/* Sparkline */}
              <svg width="100%" height={90} style={{ display: "block" }}>
                {trend.historical.length > 1 && (() => {
                  const vals = trend.historical.map(d => d.value);
                  const maxV = Math.max(...vals, 0.01);
                  const pts = vals.map((v, j) => ({
                    x: (j / (vals.length - 1)) * 100,
                    y: 85 - (v / maxV) * 75,
                  }));
                  const linePoints = pts.map(p => `${p.x}%,${p.y}`).join(" ");
                  const areaPoints = `0%,85 ${linePoints} 100%,85`;
                  return (
                    <>
                      <defs>
                        <linearGradient id={`grad-${i}`} x1="0" y1="0" x2="0" y2="1">
                          <stop offset="0%" stopColor={color} stopOpacity={0.3} />
                          <stop offset="100%" stopColor={color} stopOpacity={0} />
                        </linearGradient>
                      </defs>
                      <polyline points={areaPoints} fill={`url(#grad-${i})`} stroke="none" />
                      <polyline points={linePoints} fill="none" stroke={color} strokeWidth={2.5} strokeLinecap="round" strokeLinejoin="round" />
                      {/* End dot */}
                      <circle cx={`${pts[pts.length - 1].x}%`} cy={pts[pts.length - 1].y} r={4} fill={color} />
                    </>
                  );
                })()}
              </svg>
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 12, marginTop: 12 }}>
                <div>
                  <div style={{ fontSize: 10, color: "var(--text-muted)", textTransform: "uppercase" }}>Velocity</div>
                  <div style={{ fontFamily: "JetBrains Mono", fontSize: 18, fontWeight: 700, color: getScoreColor(trend.velocity) }}>
                    {(trend.velocity * 100).toFixed(0)}%
                  </div>
                </div>
                <div>
                  <div style={{ fontSize: 10, color: "var(--text-muted)", textTransform: "uppercase" }}>Accel</div>
                  <div style={{ fontFamily: "JetBrains Mono", fontSize: 18, fontWeight: 700 }}>
                    {trend.acceleration > 0 ? "📈" : "📉"} {(trend.acceleration * 100).toFixed(1)}%
                  </div>
                </div>
                <div>
                  <div style={{ fontSize: 10, color: "var(--text-muted)", textTransform: "uppercase" }}>Breakout</div>
                  <div style={{ fontFamily: "JetBrains Mono", fontSize: 18, fontWeight: 700,
                    color: trend.breakout_detected ? "var(--accent-rose)" : "var(--text-muted)" }}>
                    {(trend.breakout_confidence * 100).toFixed(0)}%
                  </div>
                </div>
              </div>
            </div>
          );
        })}
        {forecasts.length === 0 && (
          <div className="glass-card full-width" style={{ textAlign: "center", padding: 60, color: "var(--text-muted)" }}>
            📈 Run the pipeline to generate trend forecasts.
          </div>
        )}
      </div>
    </div>
  );
}


// ═══════════════════════════════════════════════════════════════
// DOMAINS VIEW
// ═══════════════════════════════════════════════════════════════

function DomainsView({ summaries, onViewDomain }: { summaries: DomainSummary[]; onViewDomain: (d: string) => void }) {
  return (
    <div className="animate-in">
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(370px, 1fr))", gap: 20 }}>
        {summaries.map((domain, i) => {
          const icon = DOMAIN_ICONS[domain.domain] || "📊";
          return (
            <div key={i} className="glass-card" style={{ position: "relative", overflow: "hidden" }}>
              {/* Top gradient bar */}
              <div style={{ position: "absolute", top: 0, left: 0, right: 0, height: 4, background: domain.color }} />
              <div style={{ display: "flex", alignItems: "center", gap: 14, marginBottom: 20, paddingTop: 4 }}>
                <div style={{
                  width: 52, height: 52, borderRadius: 14, display: "flex", alignItems: "center", justifyContent: "center",
                  background: `${domain.color}15`, fontSize: 28,
                }}>{icon}</div>
                <div>
                  <div style={{ fontSize: 18, fontWeight: 800, color: domain.color }}>{domain.domain}</div>
                  <div style={{ fontSize: 12, color: "var(--text-muted)" }}>
                    {domain.total_signals} signals · {domain.trend_direction === "rising" ? "📈 Rising" : "📊 Stable"}
                  </div>
                </div>
              </div>

              {/* Gauges */}
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16, marginBottom: 20 }}>
                <GaugeWidget label="Opportunity" value={domain.avg_opportunity_score} color="var(--accent-emerald)" />
                <GaugeWidget label="Risk" value={domain.avg_risk_level} color="var(--accent-amber)" />
              </div>

              {/* Technologies */}
              {domain.top_technologies.length > 0 && (
                <div>
                  <div style={{ fontSize: 11, color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: 0.5, marginBottom: 8 }}>
                    Top Technologies
                  </div>
                  {domain.top_technologies.map((tech: any, j: number) => (
                    <div key={j} style={{
                      display: "flex", alignItems: "center", justifyContent: "space-between",
                      padding: "10px 0", borderBottom: j < domain.top_technologies.length - 1 ? "1px solid var(--border-color)" : "none",
                    }}>
                      <div>
                        <span style={{ fontSize: 13, fontWeight: 600 }}>{tech.name}</span>
                        <span className={`maturity-badge ${tech.maturity}`} style={{ marginLeft: 8 }}>{tech.maturity}</span>
                      </div>
                      <span style={{
                        fontFamily: "JetBrains Mono", fontSize: 13, fontWeight: 700,
                        color: getScoreColor(tech.signal_score),
                      }}>{(tech.signal_score * 100).toFixed(0)}%</span>
                    </div>
                  ))}
                </div>
              )}

              <button onClick={() => onViewDomain(domain.domain)} style={{
                width: "100%", marginTop: 16, padding: "10px", borderRadius: 8,
                background: `${domain.color}10`, border: `1px solid ${domain.color}20`,
                color: domain.color, fontSize: 13, fontWeight: 600, cursor: "pointer",
                fontFamily: "Inter",
              }}>
                View {domain.domain} Signals →
              </button>
            </div>
          );
        })}
      </div>
    </div>
  );
}

function GaugeWidget({ label, value, color }: { label: string; value: number; color: string }) {
  const pct = value * 100;
  const circumference = 2 * Math.PI * 32;
  const offset = circumference - (pct / 100) * circumference;
  return (
    <div style={{ textAlign: "center" }}>
      <svg width={76} height={76} viewBox="0 0 76 76" style={{ display: "block", margin: "0 auto" }}>
        <circle cx={38} cy={38} r={32} fill="none" stroke="rgba(148,163,184,0.06)" strokeWidth={6} />
        <circle cx={38} cy={38} r={32} fill="none" stroke={color} strokeWidth={6}
          strokeLinecap="round" strokeDasharray={circumference} strokeDashoffset={offset}
          transform="rotate(-90 38 38)" style={{ transition: "stroke-dashoffset 0.8s ease" }} />
        <text x={38} y={42} textAnchor="middle" fill="var(--text-primary)"
          fontSize={16} fontWeight={700} fontFamily="JetBrains Mono">
          {pct.toFixed(0)}%
        </text>
      </svg>
      <div style={{ fontSize: 11, color: "var(--text-muted)", marginTop: 4 }}>{label}</div>
    </div>
  );
}


// ═══════════════════════════════════════════════════════════════
// ALERTS VIEW
// ═══════════════════════════════════════════════════════════════

function AlertsView({ alerts, onExplore }: { alerts: AlertItemType[]; onExplore: (t: string) => void }) {
  const severityConfig: Record<string, { icon: string; color: string }> = {
    critical: { icon: "🚨", color: "var(--accent-rose)" },
    warning: { icon: "⚠️", color: "var(--accent-amber)" },
    info: { icon: "ℹ️", color: "var(--accent-blue)" },
  };

  return (
    <div className="animate-in">
      {/* Summary bar */}
      <div style={{
        display: "flex", gap: 16, marginBottom: 20, padding: "14px 20px",
        background: "var(--bg-card)", borderRadius: 12, border: "var(--glass-border)",
      }}>
        {["critical", "warning", "info"].map(severity => {
          const count = alerts.filter(a => a.severity === severity).length;
          const cfg = severityConfig[severity];
          return (
            <div key={severity} style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <span>{cfg.icon}</span>
              <span style={{ fontFamily: "JetBrains Mono", fontSize: 16, fontWeight: 700, color: cfg.color }}>{count}</span>
              <span style={{ fontSize: 12, color: "var(--text-muted)", textTransform: "capitalize" }}>{severity}</span>
            </div>
          );
        })}
      </div>

      <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
        {alerts.map((alert, i) => {
          const cfg = severityConfig[alert.severity] || severityConfig.info;
          return (
            <div key={alert.id || i} className="alert-item" style={{
              borderLeft: `3px solid ${cfg.color}`, cursor: alert.technology ? "pointer" : undefined,
            }} onClick={() => alert.technology && onExplore(alert.technology)}>
              <span className="alert-icon">{cfg.icon}</span>
              <div className="alert-content">
                <div className="alert-title">{alert.title}</div>
                <div className="alert-message">{alert.message}</div>
                {alert.technology && (
                  <span className={`domain-badge ${getDomainClass(alert.domain)}`} style={{ marginTop: 6, display: "inline-flex" }}>
                    {alert.domain}
                  </span>
                )}
              </div>
              <span className="alert-time">{new Date(alert.timestamp).toLocaleTimeString()}</span>
            </div>
          );
        })}
        {alerts.length === 0 && (
          <div className="glass-card" style={{ textAlign: "center", padding: 60, color: "var(--text-muted)" }}>
            🔔 No alerts yet. Run the pipeline to detect breakouts.
          </div>
        )}
      </div>
    </div>
  );
}


// ═══════════════════════════════════════════════════════════════
// STARTUP IDEAS VIEW
// ═══════════════════════════════════════════════════════════════

function IdeasView({ ideas, onExplore }: { ideas: StartupIdea[]; onExplore: (t: string) => void }) {
  return (
    <div className="animate-in">
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(380px, 1fr))", gap: 20 }}>
        {ideas.map((idea, i) => {
          const color = DOMAIN_COLORS[idea.domain] || "#3b82f6";
          return (
            <div key={idea.id || i} className="glass-card" style={{ position: "relative", overflow: "hidden" }}>
              <div style={{ position: "absolute", top: 0, left: 0, right: 0, height: 4, background: `linear-gradient(90deg, ${color}, ${color}80)` }} />
              <div style={{ marginBottom: 16 }}>
                <div style={{ fontSize: 18, fontWeight: 800, marginBottom: 6 }}>💡 {idea.title}</div>
                <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
                  <span className={`domain-badge ${getDomainClass(idea.domain)}`}>{idea.domain}</span>
                  <span style={{
                    fontSize: 11, color: "var(--accent-emerald)", fontFamily: "JetBrains Mono",
                    background: "rgba(16,185,129,0.1)", padding: "2px 8px", borderRadius: 4,
                  }}>TAM: {idea.estimated_tam}</span>
                </div>
              </div>
              <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
                <IdeaSection icon="🎯" title="Problem" text={idea.problem} />
                <IdeaSection icon="💡" title="Solution" text={idea.solution} />
                <IdeaSection icon="👥" title="Target Market" text={idea.target_market} />
              </div>

              {idea.risk_factors.length > 0 && (
                <div style={{ marginTop: 14 }}>
                  <div style={{ fontSize: 11, color: "var(--text-muted)", marginBottom: 6 }}>Risk Factors</div>
                  <div style={{ display: "flex", flexWrap: "wrap", gap: 4 }}>
                    {idea.risk_factors.map((r, j) => (
                      <span key={j} style={{
                        fontSize: 10, padding: "3px 8px", background: "rgba(245,158,11,0.08)",
                        color: "var(--accent-amber)", borderRadius: 4,
                      }}>⚠️ {r}</span>
                    ))}
                  </div>
                </div>
              )}

              <div style={{
                display: "flex", justifyContent: "space-between", alignItems: "center",
                paddingTop: 16, marginTop: 16, borderTop: "1px solid var(--border-color)",
              }}>
                <span style={{ fontSize: 12, color: "var(--text-muted)" }}>Opportunity Score</span>
                <span style={{ fontFamily: "JetBrains Mono", fontSize: 22, fontWeight: 800, color: getScoreColor(idea.opportunity_score) }}>
                  {(idea.opportunity_score * 100).toFixed(0)}%
                </span>
              </div>

              <button onClick={() => onExplore(idea.technology)} style={{
                width: "100%", marginTop: 12, padding: "10px", borderRadius: 8,
                background: `${color}10`, border: `1px solid ${color}20`,
                color, fontSize: 12, fontWeight: 600, cursor: "pointer", fontFamily: "Inter",
              }}>
                🕳️ Explore {idea.technology} →
              </button>
            </div>
          );
        })}
        {ideas.length === 0 && (
          <div className="glass-card full-width" style={{ textAlign: "center", padding: 60, color: "var(--text-muted)" }}>
            💡 Run the pipeline to generate startup ideas from detected signals.
          </div>
        )}
      </div>
    </div>
  );
}

function IdeaSection({ icon, title, text }: { icon: string; title: string; text: string }) {
  return (
    <div>
      <div style={{ fontSize: 12, fontWeight: 700, color: "var(--text-primary)", marginBottom: 3 }}>
        {icon} {title}
      </div>
      <div style={{ fontSize: 13, color: "var(--text-secondary)", lineHeight: 1.5 }}>{text}</div>
    </div>
  );
}
