"""
Sanskriti Data Models
Pydantic schemas for signals, technologies, rabbit holes, and API responses.
"""
from __future__ import annotations
import uuid
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


# ═══════════════════════════════════════════════════════════════
# ENUMS
# ═══════════════════════════════════════════════════════════════
class SignalClassification(str, Enum):
    SIGNAL = "signal"
    WEAK_SIGNAL = "weak_signal"
    NOISE = "noise"


class MaturityStage(str, Enum):
    EARLY = "early"
    EMERGING = "emerging"
    SCALING = "scaling"
    SATURATED = "saturated"


class SourceType(str, Enum):
    ARXIV = "arxiv"
    GITHUB = "github"
    HACKERNEWS = "hackernews"
    REDDIT = "reddit"
    NEWS = "news"
    PATENT = "patent"
    CRUNCHBASE = "crunchbase"


class Domain(str, Enum):
    AI = "Artificial Intelligence"
    CYBERSECURITY = "Cybersecurity"
    AR_VR = "AR/VR"
    ROBOTICS = "Robotics"
    IOT = "IoT"


# ═══════════════════════════════════════════════════════════════
# RAW DATA MODELS
# ═══════════════════════════════════════════════════════════════
class RawSignal(BaseModel):
    """Raw data from any source before analysis."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    source: SourceType
    title: str
    content: str = ""
    url: str = ""
    metadata: Dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    raw_score: float = 0.0  # Source-specific score (stars, upvotes, etc.)

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}


# ═══════════════════════════════════════════════════════════════
# SCORED / ANALYZED MODELS
# ═══════════════════════════════════════════════════════════════
class SignalScore(BaseModel):
    """Breakdown of signal scoring components."""
    novelty: float = 0.0
    velocity: float = 0.0
    credibility: float = 0.0
    cross_source: float = 0.0
    composite: float = 0.0


class ScoredSignal(BaseModel):
    """A signal after scoring and classification."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    technology: str  # Must be from TECHNOLOGY_ONTOLOGY
    domain: str
    subdomain: str = ""
    classification: SignalClassification
    score: SignalScore
    maturity: MaturityStage = MaturityStage.EMERGING
    sources: List[RawSignal] = []
    explanation: str = ""
    evidence: List[str] = []
    first_seen: datetime = Field(default_factory=datetime.utcnow)
    last_updated: datetime = Field(default_factory=datetime.utcnow)
    opportunity_score: float = 0.0
    risk_level: float = 0.0


class TechnologyProfile(BaseModel):
    """Full profile for a tracked technology."""
    name: str
    domain: str
    subdomain: str
    maturity: MaturityStage
    signal_score: float = 0.0
    opportunity_score: float = 0.0
    risk_level: float = 0.0
    velocity: float = 0.0  # Growth rate
    source_count: int = 0
    signals: List[ScoredSignal] = []
    related_technologies: List[str] = []
    description: str = ""
    trend_data: List[Dict[str, Any]] = []  # Time-series data points
    evidence_sources: List[str] = []


# ═══════════════════════════════════════════════════════════════
# RABBIT HOLE MODELS
# ═══════════════════════════════════════════════════════════════
class GraphNode(BaseModel):
    """Node in the knowledge graph / rabbit hole explorer."""
    id: str
    label: str
    domain: str = ""
    node_type: str = "technology"  # technology, paper, repo, concept
    signal_strength: float = 0.0
    metadata: Dict[str, Any] = Field(default_factory=dict)


class GraphEdge(BaseModel):
    """Edge connecting two nodes in the knowledge graph."""
    source: str
    target: str
    weight: float = 0.0
    relationship: str = "relates_to"
    metadata: Dict[str, Any] = Field(default_factory=dict)


class RabbitHoleResult(BaseModel):
    """Result from a rabbit hole exploration."""
    start_node: str
    nodes: List[GraphNode] = []
    edges: List[GraphEdge] = []
    max_depth_reached: int = 0
    total_nodes_explored: int = 0
    exploration_path: List[str] = []
    insights: List[str] = []


# ═══════════════════════════════════════════════════════════════
# TREND MODELS
# ═══════════════════════════════════════════════════════════════
class TrendDataPoint(BaseModel):
    """Single point in a trend time series."""
    date: str
    value: float
    source_count: int = 0


class TrendForecast(BaseModel):
    """Trend analysis with forecast."""
    technology: str
    domain: str
    historical: List[TrendDataPoint] = []
    forecast: List[TrendDataPoint] = []
    velocity: float = 0.0
    acceleration: float = 0.0
    breakout_detected: bool = False
    breakout_confidence: float = 0.0


# ═══════════════════════════════════════════════════════════════
# DASHBOARD / API RESPONSE MODELS
# ═══════════════════════════════════════════════════════════════
class RadarItem(BaseModel):
    """Item on the technology radar chart."""
    name: str
    quadrant: str  # Domain
    ring: str  # adopt, trial, assess, hold
    score: float
    is_new: bool = False
    moved: int = 0  # -1 = moved in, 0 = no change, 1 = moved out


class DomainSummary(BaseModel):
    """Summary for a single domain dashboard."""
    domain: str
    color: str
    total_signals: int = 0
    top_technologies: List[TechnologyProfile] = []
    avg_opportunity_score: float = 0.0
    avg_risk_level: float = 0.0
    trend_direction: str = "stable"  # rising, stable, declining
    heatmap_data: List[Dict[str, Any]] = []


class AlertItem(BaseModel):
    """Real-time alert notification."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    type: str  # breakout, new_signal, score_change, trend_shift
    title: str
    message: str
    technology: str = ""
    domain: str = ""
    severity: str = "info"  # info, warning, critical
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    read: bool = False


class DashboardState(BaseModel):
    """Complete dashboard state for the frontend."""
    radar_items: List[RadarItem] = []
    top_signals: List[ScoredSignal] = []
    domain_summaries: List[DomainSummary] = []
    recent_alerts: List[AlertItem] = []
    trend_forecasts: List[TrendForecast] = []
    total_signals_tracked: int = 0
    total_technologies: int = 0
    last_updated: datetime = Field(default_factory=datetime.utcnow)


class StartupIdea(BaseModel):
    """Generated startup idea from signal analysis."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    technology: str
    domain: str
    problem: str
    solution: str
    target_market: str
    opportunity_score: float
    risk_factors: List[str] = []
    competitive_landscape: str = ""
    estimated_tam: str = ""

# ═══════════════════════════════════════════════════════════════
# AGENTIC RABBIT HOLE (MISSION) MODELS
# ═══════════════════════════════════════════════════════════════
class MissionConstraints(BaseModel):
    domain: Optional[str] = None
    risk: Optional[str] = "low"  # low, medium, high, any
    depth: int = 5

class MissionRequest(BaseModel):
    goal: str
    constraints: MissionConstraints = Field(default_factory=MissionConstraints)

class PathInsight(BaseModel):
    why_this_matters: str
    real_world_impact: str
    insight: str

class Opportunity(BaseModel):
    startup_idea: str
    problem: str
    solution: str
    target_market: str
    why_now: str
    competition_level: str = "medium"

class PathScores(BaseModel):
    depth_score: float
    novelty_score: float
    risk_score: float
    confidence_score: float

class TrendEvolution(BaseModel):
    evolution: List[Dict[str, Any]] = []  # e.g. {"year": 2024, "tech": "..."}
    predicted_next: str

class UndervaluedSignal(BaseModel):
    undervalued: bool
    reason: str

class MissionPath(BaseModel):
    nodes: List[str]
    insight: str
    why_this_matters: str
    startup_idea: Opportunity
    scores: PathScores
    trend: TrendEvolution
    contrarian: str
    undervalued: UndervaluedSignal

class MissionResponse(BaseModel):
    goal: str
    paths: List[MissionPath] = []
    top_opportunities: List[Opportunity] = []
    metadata: Dict[str, Any] = Field(default_factory=dict)
