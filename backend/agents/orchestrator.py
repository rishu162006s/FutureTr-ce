"""
Sanskriti Agent Orchestrator
Coordinates the full intelligence pipeline:
DataScout → NoiseFilter → SignalScorer → KnowledgeGraph → Insights
"""
import asyncio
from datetime import datetime
from typing import Dict, List, Optional
import structlog
from core.config import TECHNOLOGY_ONTOLOGY, DOMAINS, DOMAIN_COLORS, MATURITY_SCORES
from core.models import (
    RawSignal, ScoredSignal, SignalClassification, TechnologyProfile,
    DashboardState, RadarItem, DomainSummary, AlertItem, TrendForecast,
    TrendDataPoint, StartupIdea, MaturityStage,
)
from agents.data_scout import DataScoutOrchestrator
from intelligence.noise_filter import NoiseFilter
from intelligence.signal_scorer import SignalScorer
from intelligence.knowledge_graph import KnowledgeGraph
from intelligence.reasoning_engine import AgenticExplorer
from core.models import MissionRequest, MissionResponse

logger = structlog.get_logger()


class SanskritiOrchestrator:
    """
    Main orchestrator that runs the full intelligence pipeline
    and maintains the system state.
    """

    def __init__(self):
        self.data_scout = DataScoutOrchestrator()
        self.noise_filter = NoiseFilter()
        self.signal_scorer = SignalScorer()
        self.knowledge_graph = KnowledgeGraph()
        self.reasoning_engine = AgenticExplorer(self.knowledge_graph)

        # State
        self.raw_signals: List[RawSignal] = []
        self.scored_signals: List[ScoredSignal] = []
        self.alerts: List[AlertItem] = []
        self.last_run: Optional[datetime] = None
        self._running = False

    async def run_pipeline(self) -> DashboardState:
        """Execute the full intelligence pipeline end-to-end."""
        if self._running:
            logger.warning("Pipeline already running, skipping")
            return self.get_dashboard_state()

        self._running = True
        start_time = datetime.utcnow()
        logger.info("🚀 Starting intelligence pipeline...")

        try:
            # Phase 1: Data Collection
            logger.info("Phase 1: Collecting data from all sources...")
            raw = await self.data_scout.collect_all()
            self.raw_signals = raw

            # Phase 2: Noise Filtering
            logger.info("Phase 2: Filtering noise...")
            clean_signals = self.noise_filter.filter_signals(raw)

            # Phase 3: Signal Scoring
            logger.info("Phase 3: Scoring signals...")
            self.scored_signals = self.signal_scorer.score_signals(
                clean_signals, self.scored_signals
            )

            # Phase 4: Update Knowledge Graph
            logger.info("Phase 4: Updating knowledge graph...")
            for signal in self.scored_signals:
                if signal.classification != SignalClassification.NOISE:
                    self.knowledge_graph.add_signal_node(
                        signal.technology, signal.score.composite
                    )

            # Phase 5: Generate Alerts
            logger.info("Phase 5: Generating alerts...")
            self._generate_alerts()

            self.last_run = datetime.utcnow()
            elapsed = (self.last_run - start_time).total_seconds()
            logger.info(
                "✅ Pipeline complete",
                elapsed_seconds=round(elapsed, 2),
                raw_signals=len(raw),
                scored_signals=len(self.scored_signals),
                alerts=len(self.alerts),
            )

        except Exception as e:
            logger.error("Pipeline failed", error=str(e))
        finally:
            self._running = False

        return self.get_dashboard_state()

    def get_dashboard_state(self) -> DashboardState:
        """Build the complete dashboard state from current data."""
        return DashboardState(
            radar_items=self._build_radar(),
            top_signals=sorted(
                [s for s in self.scored_signals if s.classification != SignalClassification.NOISE],
                key=lambda s: s.score.composite,
                reverse=True,
            )[:20],
            domain_summaries=self._build_domain_summaries(),
            recent_alerts=self.alerts[-20:],
            trend_forecasts=self._build_trends(),
            total_signals_tracked=len(self.scored_signals),
            total_technologies=len(set(s.technology for s in self.scored_signals)),
            last_updated=self.last_run or datetime.utcnow(),
        )

    def _build_radar(self) -> List[RadarItem]:
        """Build technology radar items from scored signals."""
        radar: List[RadarItem] = []
        seen = set()

        for signal in self.scored_signals:
            if signal.technology in seen:
                continue
            seen.add(signal.technology)

            # Map maturity to radar rings
            ring_map = {
                "early": "assess",
                "emerging": "trial",
                "scaling": "adopt",
                "saturated": "hold",
            }
            ring = ring_map.get(signal.maturity.value, "assess")

            # Override ring based on signal strength
            if signal.score.composite > 0.7:
                ring = "adopt" if signal.maturity.value in ["scaling", "emerging"] else "trial"

            radar.append(RadarItem(
                name=signal.technology,
                quadrant=signal.domain,
                ring=ring,
                score=signal.score.composite,
                is_new=signal.score.novelty > 0.7,
            ))

        # Add technologies from ontology that weren't detected
        for tech_name, tech_info in TECHNOLOGY_ONTOLOGY.items():
            if tech_name not in seen:
                ring_map = {
                    "early": "assess",
                    "emerging": "trial",
                    "scaling": "adopt",
                    "saturated": "hold",
                }
                radar.append(RadarItem(
                    name=tech_name,
                    quadrant=tech_info["domain"],
                    ring=ring_map.get(tech_info["maturity"], "assess"),
                    score=0.1,
                ))

        return radar

    def _build_domain_summaries(self) -> List[DomainSummary]:
        """Build per-domain dashboard summaries."""
        summaries = []

        for domain, techs in DOMAINS.items():
            domain_signals = [
                s for s in self.scored_signals
                if s.domain == domain and s.classification != SignalClassification.NOISE
            ]

            top_profiles = []
            for tech_name in techs:
                tech_signals = [s for s in domain_signals if s.technology == tech_name]
                if tech_signals:
                    best = max(tech_signals, key=lambda s: s.score.composite)
                    top_profiles.append(TechnologyProfile(
                        name=tech_name,
                        domain=domain,
                        subdomain=best.subdomain,
                        maturity=best.maturity,
                        signal_score=best.score.composite,
                        opportunity_score=best.opportunity_score,
                        risk_level=best.risk_level,
                        velocity=best.score.velocity,
                        source_count=len(best.sources),
                    ))

            top_profiles.sort(key=lambda p: p.signal_score, reverse=True)

            avg_opp = (
                sum(p.opportunity_score for p in top_profiles) / len(top_profiles)
                if top_profiles else 0.0
            )
            avg_risk = (
                sum(p.risk_level for p in top_profiles) / len(top_profiles)
                if top_profiles else 0.5
            )

            summaries.append(DomainSummary(
                domain=domain,
                color=DOMAIN_COLORS.get(domain, "#6b7280"),
                total_signals=len(domain_signals),
                top_technologies=top_profiles[:5],
                avg_opportunity_score=round(avg_opp, 3),
                avg_risk_level=round(avg_risk, 3),
                trend_direction="rising" if avg_opp > 0.4 else "stable",
            ))

        return summaries

    def _build_trends(self) -> List[TrendForecast]:
        """Build trend forecasts from signal history."""
        trends = []

        for signal in self.scored_signals[:10]:
            # Generate synthetic trend data based on signal characteristics
            historical = []
            for i in range(30):
                day_offset = 29 - i
                base_value = signal.score.composite * (0.5 + 0.5 * (i / 30))
                noise = (hash(f"{signal.technology}{i}") % 100) / 500 - 0.1
                historical.append(TrendDataPoint(
                    date=f"2026-03-{max(1, 30-day_offset):02d}",
                    value=round(max(0, base_value + noise), 3),
                    source_count=max(1, int(signal.score.cross_source * 4 * (i / 30))),
                ))

            # Simple forecast (extrapolation)
            forecast = []
            last_val = historical[-1].value if historical else 0.5
            for i in range(7):
                projected = last_val * (1 + signal.score.velocity * 0.05)
                forecast.append(TrendDataPoint(
                    date=f"2026-04-{i+1:02d}",
                    value=round(min(projected, 1.0), 3),
                ))
                last_val = projected

            trends.append(TrendForecast(
                technology=signal.technology,
                domain=signal.domain,
                historical=historical,
                forecast=forecast,
                velocity=signal.score.velocity,
                acceleration=signal.score.velocity * 0.1,
                breakout_detected=signal.score.composite > 0.7 and signal.score.velocity > 0.6,
                breakout_confidence=min(signal.score.composite * signal.score.velocity, 1.0),
            ))

        return trends

    def _generate_alerts(self):
        """Generate alerts from scored signals."""
        new_alerts = []

        for signal in self.scored_signals:
            if signal.classification == SignalClassification.SIGNAL and signal.score.composite > 0.65:
                new_alerts.append(AlertItem(
                    type="strong_signal",
                    title=f"Strong Signal: {signal.technology}",
                    message=signal.explanation,
                    technology=signal.technology,
                    domain=signal.domain,
                    severity="warning" if signal.score.composite > 0.8 else "info",
                ))

            if signal.score.velocity > 0.7:
                new_alerts.append(AlertItem(
                    type="breakout",
                    title=f"⚡ Breakout: {signal.technology}",
                    message=f"Rapid acceleration detected (velocity: {signal.score.velocity:.2f})",
                    technology=signal.technology,
                    domain=signal.domain,
                    severity="critical",
                ))

        self.alerts = new_alerts[:50]  # Keep latest 50

    def generate_startup_ideas(self) -> List[StartupIdea]:
        """Generate startup ideas from top signals and cross-domain opportunities."""
        ideas = []
        top_signals = [
            s for s in self.scored_signals
            if s.classification == SignalClassification.SIGNAL
        ][:5]

        idea_templates = {
            "Artificial Intelligence": {
                "problem": "Enterprises struggle to deploy and manage AI models at scale",
                "solution": "Platform for {tech} that simplifies deployment with monitoring and governance",
                "target_market": "Enterprise AI teams and ML engineers",
                "tam": "$15-25B",
            },
            "Cybersecurity": {
                "problem": "Growing attack surface from cloud-native and IoT deployments",
                "solution": "Automated {tech} solution for real-time threat prevention",
                "target_market": "Mid-market and enterprise security teams",
                "tam": "$8-15B",
            },
            "AR/VR": {
                "problem": "Immersive experiences require expensive specialized development",
                "solution": "Low-code {tech} platform for creating immersive business applications",
                "target_market": "Enterprise training, retail, and healthcare",
                "tam": "$5-12B",
            },
            "Robotics": {
                "problem": "Industrial automation requires deep robotics expertise",
                "solution": "{tech} platform enabling non-experts to deploy intelligent automation",
                "target_market": "Manufacturing, logistics, and warehousing",
                "tam": "$10-20B",
            },
            "IoT": {
                "problem": "IoT deployments suffer from fragmentation and security gaps",
                "solution": "Unified {tech} management platform with built-in security",
                "target_market": "Smart cities, industrial, and consumer IoT",
                "tam": "$6-14B",
            },
        }

        for signal in top_signals:
            template = idea_templates.get(signal.domain, idea_templates["Artificial Intelligence"])
            ideas.append(StartupIdea(
                title=f"{signal.technology} Platform",
                technology=signal.technology,
                domain=signal.domain,
                problem=template["problem"],
                solution=template["solution"].format(tech=signal.technology),
                target_market=template["target_market"],
                opportunity_score=signal.opportunity_score,
                risk_factors=[
                    f"Technology maturity: {signal.maturity.value}",
                    f"Risk level: {signal.risk_level:.0%}",
                    f"Cross-source validation: {signal.score.cross_source:.0%}",
                ],
                competitive_landscape=f"Growing market with {signal.score.cross_source*10:.0f}+ active players",
                estimated_tam=template["tam"],
            ))

        return ideas

    async def run_mission(self, request: MissionRequest) -> MissionResponse:
        """Run an agentic exploration mission on the knowledge graph."""
        return await self.reasoning_engine.run_mission(request)
