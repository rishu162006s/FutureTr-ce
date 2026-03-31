/**
 * Sanskriti API Client
 * Connects the Next.js frontend to the FastAPI backend.
 */

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

async function fetchAPI<T>(endpoint: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${endpoint}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  });

  if (!res.ok) {
    throw new Error(`API Error: ${res.status} ${res.statusText}`);
  }

  return res.json();
}

// ── Types ──
export interface SignalScore {
  novelty: number;
  velocity: number;
  credibility: number;
  cross_source: number;
  composite: number;
}

export interface ScoredSignal {
  id: string;
  technology: string;
  domain: string;
  subdomain: string;
  classification: 'signal' | 'weak_signal' | 'noise';
  score: SignalScore;
  maturity: string;
  explanation: string;
  evidence: string[];
  opportunity_score: number;
  risk_level: number;
  sources: any[];
}

export interface RadarItem {
  name: string;
  quadrant: string;
  ring: string;
  score: number;
  is_new: boolean;
  moved: number;
}

export interface DomainSummary {
  domain: string;
  color: string;
  total_signals: number;
  top_technologies: any[];
  avg_opportunity_score: number;
  avg_risk_level: number;
  trend_direction: string;
}

export interface AlertItem {
  id: string;
  type: string;
  title: string;
  message: string;
  technology: string;
  domain: string;
  severity: string;
  timestamp: string;
  read: boolean;
}

export interface TrendDataPoint {
  date: string;
  value: number;
  source_count: number;
}

export interface TrendForecast {
  technology: string;
  domain: string;
  historical: TrendDataPoint[];
  forecast: TrendDataPoint[];
  velocity: number;
  acceleration: number;
  breakout_detected: boolean;
  breakout_confidence: number;
}

export interface GraphNode {
  id: string;
  label: string;
  domain: string;
  node_type: string;
  signal_strength: number;
  metadata: Record<string, any>;
}

export interface GraphEdge {
  source: string;
  target: string;
  weight: number;
  relationship: string;
}

export interface RabbitHoleResult {
  start_node: string;
  nodes: GraphNode[];
  edges: GraphEdge[];
  max_depth_reached: number;
  total_nodes_explored: number;
  exploration_path: string[];
  insights: string[];
}

export interface MissionConstraints {
  domain: string | null;
  risk: string;
  depth: number;
}

export interface MissionRequest {
  goal: string;
  constraints?: Partial<MissionConstraints>;
}

export interface Opportunity {
  startup_idea: string;
  problem: string;
  solution: string;
  target_market: string;
  why_now: string;
  competition_level: string;
}

export interface PathScores {
  depth_score: number;
  novelty_score: number;
  risk_score: number;
  confidence_score: number;
}

export interface TrendEvolution {
  evolution: any[];
  predicted_next: string;
}

export interface UndervaluedSignal {
  undervalued: boolean;
  reason: string;
}

export interface MissionPath {
  nodes: string[];
  insight: string;
  why_this_matters: string;
  startup_idea: Opportunity;
  scores: PathScores;
  trend: TrendEvolution;
  contrarian: string;
  undervalued: UndervaluedSignal;
}

export interface MissionResponse {
  goal: string;
  paths: MissionPath[];
  top_opportunities: Opportunity[];
  metadata: Record<string, any>;
}

export interface DashboardState {
  radar_items: RadarItem[];
  top_signals: ScoredSignal[];
  domain_summaries: DomainSummary[];
  recent_alerts: AlertItem[];
  trend_forecasts: TrendForecast[];
  total_signals_tracked: number;
  total_technologies: number;
  last_updated: string;
}

export interface StartupIdea {
  id: string;
  title: string;
  technology: string;
  domain: string;
  problem: string;
  solution: string;
  target_market: string;
  opportunity_score: number;
  risk_factors: string[];
  competitive_landscape: string;
  estimated_tam: string;
}

// ── API Functions ──
export const api = {
  getDashboard: () => fetchAPI<DashboardState>('/api/dashboard'),
  runPipeline: () => fetchAPI<any>('/api/pipeline/run', { method: 'POST' }),
  getPipelineStatus: () => fetchAPI<any>('/api/pipeline/status'),
  getSignals: (params?: Record<string, string>) => {
    const query = params ? '?' + new URLSearchParams(params).toString() : '';
    return fetchAPI<ScoredSignal[]>(`/api/signals${query}`);
  },
  getSignalDetail: (tech: string) => fetchAPI<any>(`/api/signals/${encodeURIComponent(tech)}`),
  getRabbitHole: (tech: string, depth?: number) =>
    fetchAPI<RabbitHoleResult>(`/api/rabbit-hole/${encodeURIComponent(tech)}?max_depth=${depth || 5}`),
  runMission: (request: MissionRequest) =>
    fetchAPI<MissionResponse>('/api/rabbit-hole/mission', { method: 'POST', body: JSON.stringify(request) }),
  getKnowledgeGraph: () => fetchAPI<{ nodes: GraphNode[]; edges: GraphEdge[]; pagerank: Record<string, number>; communities: Record<string, number> }>('/api/knowledge-graph'),
  getDomains: () => fetchAPI<DomainSummary[]>('/api/domains'),
  getDomainDetail: (domain: string) => fetchAPI<any>(`/api/domains/${encodeURIComponent(domain)}`),
  getTrends: () => fetchAPI<TrendForecast[]>('/api/trends'),
  getAlerts: () => fetchAPI<AlertItem[]>('/api/alerts'),
  getStartupIdeas: () => fetchAPI<StartupIdea[]>('/api/startup-ideas'),
  getOntology: () => fetchAPI<any>('/api/ontology'),
  getHealth: () => fetchAPI<any>('/api/health'),
};

// ── Domain Helpers ──
export const DOMAIN_COLORS: Record<string, string> = {
  'Artificial Intelligence': '#3b82f6',
  'Cybersecurity': '#ef4444',
  'AR/VR': '#a855f7',
  'Robotics': '#f59e0b',
  'IoT': '#10b981',
};

export const DOMAIN_ICONS: Record<string, string> = {
  'Artificial Intelligence': '🧠',
  'Cybersecurity': '🛡️',
  'AR/VR': '🥽',
  'Robotics': '🤖',
  'IoT': '📡',
};

export function getDomainClass(domain: string): string {
  const map: Record<string, string> = {
    'Artificial Intelligence': 'ai',
    'Cybersecurity': 'cybersecurity',
    'AR/VR': 'arvr',
    'Robotics': 'robotics',
    'IoT': 'iot',
  };
  return map[domain] || 'ai';
}

export function formatScore(score: number): string {
  return (score * 100).toFixed(0);
}

export function getScoreColor(score: number): string {
  if (score >= 0.7) return 'var(--accent-emerald)';
  if (score >= 0.5) return 'var(--accent-blue)';
  if (score >= 0.35) return 'var(--accent-amber)';
  return 'var(--accent-rose)';
}
