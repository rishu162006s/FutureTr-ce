"use client";

import { useState } from "react";
import { api, MissionResponse, MissionRequest, MissionPath } from "@/lib/api";

export default function AgenticMissionView() {
  const [goal, setGoal] = useState("");
  const [depth, setDepth] = useState(3);
  const [risk, setRisk] = useState("low");
  const [domain, setDomain] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<MissionResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const runMission = async () => {
    if (!goal.trim()) return;
    setLoading(true);
    setError(null);
    try {
      const response = await api.runMission({
        goal,
        constraints: {
          depth,
          risk,
          domain: domain || null,
        },
      });
      setResult(response);
    } catch (err: any) {
      setError(err?.message || "Failed to run mission.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="animate-in" style={{ display: "flex", flexDirection: "column", gap: 24 }}>
      <div className="glass-card">
        <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 14 }}>
          <span style={{ fontSize: 22 }}>🎯</span>
          <div>
            <div className="card-title" style={{ marginBottom: 2 }}>Agentic Mission Control</div>
            <div className="card-subtitle">
              Dispatch the reasoning engine to discover high-value multi-step opportunities.
            </div>
          </div>
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
          <input
            value={goal}
            onChange={(e) => setGoal(e.target.value)}
            placeholder="What is your mission? (e.g. Find cross-domain opportunities in AI and Healthcare)"
            style={{
              padding: "12px 16px", borderRadius: 8, border: "var(--glass-border)",
              background: "var(--bg-tertiary)", color: "var(--text-primary)",
              fontSize: 14, outline: "none", width: "100%",
            }}
            onKeyDown={(e) => { if (e.key === "Enter") runMission(); }}
          />

          <div style={{ display: "flex", gap: 16, alignItems: "center", flexWrap: "wrap" }}>
            <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <span style={{ fontSize: 12, color: "var(--text-muted)" }}>Depth:</span>
              <select
                value={depth} onChange={(e) => setDepth(Number(e.target.value))}
                style={{
                  background: "var(--bg-tertiary)", color: "var(--text-primary)", padding: "6px 12px",
                  borderRadius: 6, border: "var(--glass-border)", fontSize: 12, outline: "none"
                }}
              >
                <option value={3}>3 Hops</option>
                <option value={4}>4 Hops</option>
                <option value={5}>5 Hops</option>
              </select>
            </div>

            <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <span style={{ fontSize: 12, color: "var(--text-muted)" }}>Risk Profile:</span>
              <select
                value={risk} onChange={(e) => setRisk(e.target.value)}
                style={{
                  background: "var(--bg-tertiary)", color: "var(--text-primary)", padding: "6px 12px",
                  borderRadius: 6, border: "var(--glass-border)", fontSize: 12, outline: "none"
                }}
              >
                <option value="low">Low Risk</option>
                <option value="medium">Medium Risk</option>
                <option value="high">High Risk</option>
              </select>
            </div>

             <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <span style={{ fontSize: 12, color: "var(--text-muted)" }}>Target Domain:</span>
              <input
                value={domain} onChange={(e) => setDomain(e.target.value)}
                placeholder="Any"
                style={{
                  background: "var(--bg-tertiary)", color: "var(--text-primary)", padding: "6px 12px", width: 120,
                  borderRadius: 6, border: "var(--glass-border)", fontSize: 12, outline: "none"
                }}
              />
            </div>
            
            <button
              onClick={runMission}
              disabled={loading || !goal.trim()}
              className="header-btn primary"
              style={{ marginLeft: "auto", fontSize: 13, padding: "8px 16px" }}
            >
              {loading ? "⏳ Exploring Graph..." : "🚀 Launch Mission"}
            </button>
          </div>
        </div>
      </div>

      {error && (
        <div className="glass-card" style={{ borderColor: "rgba(239, 68, 68, 0.4)", color: "var(--accent-rose)" }}>
          {error}
        </div>
      )}

      {result && !loading && (
        <div className="animate-in" style={{ display: "flex", flexDirection: "column", gap: 24 }}>
          {/* Metadata Bar */}
          <div style={{ display: "flex", gap: 16, fontSize: 12, color: "var(--text-muted)" }}>
            <div className="glass-card" style={{ padding: "8px 16px", borderRadius: 8 }}>
              🛤️ {result.metadata.total_paths_explored} paths evaluated
            </div>
            <div className="glass-card" style={{ padding: "8px 16px", borderRadius: 8 }}>
              ⏱️ {result.metadata.processing_time}s inference time
            </div>
          </div>

          <h3 style={{ fontSize: 18, fontWeight: 600 }}>Optimal Paths & Opportunities</h3>

          <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
            {result.paths.map((path: MissionPath, idx: number) => (
              <div key={idx} className="glass-card" style={{ display: "flex", flexDirection: "column", gap: 16, borderLeft: "4px solid var(--accent-emerald)" }}>
                
                {/* Visual Path Mapping */}
                <div style={{ display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap", paddingBottom: 16, borderBottom: "1px solid var(--border-color)" }}>
                  {path.nodes.map((node, i) => (
                    <div key={i} style={{ display: "flex", alignItems: "center", gap: 8 }}>
                      <span style={{ background: "rgba(59, 130, 246, 0.15)", color: "var(--accent-blue)", padding: "4px 10px", borderRadius: 6, fontSize: 13, fontWeight: 500 }}>
                        {node}
                      </span>
                      {i < path.nodes.length - 1 && <span style={{ color: "var(--text-muted)", fontSize: 18 }}>→</span>}
                    </div>
                  ))}
                  
                  <div style={{ marginLeft: "auto", display: "flex", gap: 12 }}>
                    <div style={{ textAlign: "right" }}>
                      <div style={{ fontSize: 10, color: "var(--text-muted)", textTransform: "uppercase" }}>Confidence</div>
                      <div style={{ color: "var(--accent-cyan)", fontWeight: 600, fontFamily: "JetBrains Mono" }}>{(path.scores.confidence_score * 100).toFixed(0)}%</div>
                    </div>
                     <div style={{ textAlign: "right" }}>
                      <div style={{ fontSize: 10, color: "var(--text-muted)", textTransform: "uppercase" }}>Novelty</div>
                      <div style={{ color: "var(--accent-indigo)", fontWeight: 600, fontFamily: "JetBrains Mono" }}>{(path.scores.novelty_score * 100).toFixed(0)}%</div>
                    </div>
                  </div>
                </div>

                {/* Insights and Opps Grid */}
                <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 24 }}>
                  <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
                    <div>
                      <div style={{ fontSize: 10, color: "var(--accent-cyan)", fontWeight: 600, textTransform: "uppercase", marginBottom: 4 }}>Why This Matters</div>
                      <div style={{ fontSize: 13, lineHeight: 1.5, color: "var(--text-primary)" }}>{path.why_this_matters}</div>
                    </div>
                    <div>
                         <div style={{ fontSize: 10, color: "var(--accent-amber)", fontWeight: 600, textTransform: "uppercase", marginBottom: 4 }}>Contrarian Take</div>
                      <div style={{ fontSize: 13, lineHeight: 1.5, color: "var(--text-primary)" }}>{path.contrarian}</div>
                    </div>
                     {path.undervalued.undervalued && (
                        <div style={{ padding: 12, background: "rgba(245, 158, 11, 0.1)", borderRadius: 8, border: "1px solid rgba(245, 158, 11, 0.2)"}}>
                            <div style={{ fontSize: 11, color: "var(--accent-amber)", fontWeight: 600, marginBottom: 4 }}>Undervalued Catalyst</div>
                            <div style={{ fontSize: 12, color: "var(--text-secondary)" }}>{path.undervalued.reason}</div>
                        </div>
                    )}
                  </div>
                  
                  <div style={{ background: "var(--bg-secondary)", padding: 16, borderRadius: 12, border: "1px solid var(--border-color)" }}>
                    <div style={{ fontSize: 11, color: "var(--accent-emerald)", fontWeight: 600, textTransform: "uppercase", marginBottom: 8, display: "flex", alignItems: "center", gap: 6 }}>
                       💡 Startup Opportunity
                       <span style={{ marginLeft: "auto", fontSize: 10, background: "var(--bg-tertiary)", padding: "2px 6px", borderRadius: 4, color: "var(--text-primary)" }}>{path.startup_idea.competition_level} competition</span>
                    </div>
                    <div style={{ fontSize: 15, fontWeight: 600, color: "white", marginBottom: 12 }}>{path.startup_idea.startup_idea}</div>
                    
                    <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                        <div>
                         <div style={{ fontSize: 11, color: "var(--text-muted)", marginBottom: 2 }}>Problem</div>
                         <div style={{ fontSize: 13, color: "var(--text-secondary)" }}>{path.startup_idea.problem}</div>
                        </div>
                         <div>
                         <div style={{ fontSize: 11, color: "var(--text-muted)", marginBottom: 2 }}>Solution</div>
                         <div style={{ fontSize: 13, color: "var(--text-secondary)" }}>{path.startup_idea.solution}</div>
                        </div>
                        <div>
                         <div style={{ fontSize: 11, color: "var(--text-muted)", marginBottom: 2 }}>Why Now?</div>
                         <div style={{ fontSize: 12, color: "var(--accent-cyan)", fontStyle: "italic" }}>"{path.startup_idea.why_now}"</div>
                        </div>
                    </div>
                  </div>
                </div>

              </div>
            ))}
          </div>

        </div>
      )}
    </div>
  );
}
