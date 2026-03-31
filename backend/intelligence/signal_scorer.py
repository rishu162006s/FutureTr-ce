"""
Sanskriti Signal Scoring Engine
Implements the 4-factor signal scoring model:
  composite = (novelty × 0.30) + (velocity × 0.25) + (credibility × 0.25) + (cross_source × 0.20)
"""
import math
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import structlog
from core.config import (
    settings, SOURCE_CREDIBILITY, TECHNOLOGY_ONTOLOGY, MATURITY_SCORES
)
from core.models import (
    RawSignal, ScoredSignal, SignalScore, SignalClassification,
    MaturityStage, SourceType
)

logger = structlog.get_logger()


class SignalScorer:
    """
    Scores raw signals using a composite 4-factor model.
    Each factor is normalized to [0, 1] and weighted.
    """

    def __init__(self):
        self._signal_history: Dict[str, List[Dict]] = {}  # tech -> historical counts
        self._seen_content_hashes: set = set()

    def score_signals(
        self, raw_signals: List[RawSignal], existing_signals: List[ScoredSignal] = None
    ) -> List[ScoredSignal]:
        """Score a batch of raw signals and return classified results."""
        if existing_signals is None:
            existing_signals = []

        # Group raw signals by matched technology
        tech_groups: Dict[str, List[RawSignal]] = {}
        for signal in raw_signals:
            from intelligence.embeddings import match_to_technology
            match = match_to_technology(f"{signal.title} {signal.content}")
            if match:
                tech_name, sim_score = match
                if tech_name not in tech_groups:
                    tech_groups[tech_name] = []
                tech_groups[tech_name].append(signal)

        # Score each technology group
        scored: List[ScoredSignal] = []
        for tech_name, signals in tech_groups.items():
            tech_info = TECHNOLOGY_ONTOLOGY.get(tech_name, {})
            score = self._compute_score(tech_name, signals, existing_signals)

            # Classify
            if score.composite >= settings.SIGNAL_THRESHOLD:
                classification = SignalClassification.SIGNAL
            elif score.composite >= settings.WEAK_SIGNAL_THRESHOLD:
                classification = SignalClassification.WEAK_SIGNAL
            else:
                classification = SignalClassification.NOISE

            # Compute opportunity and risk
            maturity = tech_info.get("maturity", "emerging")
            opportunity = self._compute_opportunity(score.composite, maturity)
            risk = self._compute_risk(score, maturity, len(signals))

            scored_signal = ScoredSignal(
                technology=tech_name,
                domain=tech_info.get("domain", "Unknown"),
                subdomain=tech_info.get("subdomain", ""),
                classification=classification,
                score=score,
                maturity=MaturityStage(maturity),
                sources=signals[:10],  # Keep top 10 sources
                explanation=self._generate_explanation(tech_name, score, signals),
                evidence=[s.url for s in signals if s.url],
                opportunity_score=opportunity,
                risk_level=risk,
            )
            scored.append(scored_signal)

        scored.sort(key=lambda s: s.score.composite, reverse=True)
        logger.info("Scored signals", total=len(scored),
                     signals=sum(1 for s in scored if s.classification == SignalClassification.SIGNAL),
                     weak=sum(1 for s in scored if s.classification == SignalClassification.WEAK_SIGNAL))
        return scored

    def _compute_score(
        self, tech_name: str, signals: List[RawSignal],
        existing: List[ScoredSignal]
    ) -> SignalScore:
        """Compute the 4-factor composite score."""
        novelty = self._compute_novelty(tech_name, signals, existing)
        velocity = self._compute_velocity(tech_name, signals)
        credibility = self._compute_credibility(signals)
        cross_source = self._compute_cross_source(signals)

        composite = (
            novelty * settings.NOVELTY_WEIGHT +
            velocity * settings.VELOCITY_WEIGHT +
            credibility * settings.CREDIBILITY_WEIGHT +
            cross_source * settings.CROSS_SOURCE_WEIGHT
        )

        return SignalScore(
            novelty=round(novelty, 4),
            velocity=round(velocity, 4),
            credibility=round(credibility, 4),
            cross_source=round(cross_source, 4),
            composite=round(min(composite, 1.0), 4),
        )

    def _compute_novelty(
        self, tech_name: str, signals: List[RawSignal],
        existing: List[ScoredSignal]
    ) -> float:
        """
        Novelty: How new/fresh is this signal?
        High novelty = not previously tracked or recently appeared.
        """
        existing_techs = {s.technology for s in existing}

        if tech_name not in existing_techs:
            base_novelty = 0.9  # New technology, very novel
        else:
            base_novelty = 0.3  # Already tracked

        # Recency bonus: newer signals = more novel
        now = datetime.utcnow()
        recent_count = sum(
            1 for s in signals
            if (now - s.timestamp).total_seconds() < 86400  # Last 24h
        )
        recency_bonus = min(recent_count * 0.05, 0.3)

        # Maturity penalty: more mature tech = less novel
        maturity = TECHNOLOGY_ONTOLOGY.get(tech_name, {}).get("maturity", "emerging")
        maturity_penalty = MATURITY_SCORES.get(maturity, 0.5) * 0.2

        return min(max(base_novelty + recency_bonus - maturity_penalty, 0.0), 1.0)

    def _compute_velocity(self, tech_name: str, signals: List[RawSignal]) -> float:
        """
        Velocity: Rate of mention growth.
        Uses time-windowed counting to detect acceleration.
        """
        now = datetime.utcnow()
        week_ago = now - timedelta(days=7)
        month_ago = now - timedelta(days=30)

        recent_week = sum(1 for s in signals if s.timestamp >= week_ago)
        recent_month = sum(1 for s in signals if s.timestamp >= month_ago)
        older = max(recent_month - recent_week, 1)

        # Velocity ratio: recent activity vs older activity
        velocity_ratio = recent_week / older

        # Store history for future comparisons
        if tech_name not in self._signal_history:
            self._signal_history[tech_name] = []
        self._signal_history[tech_name].append({
            "date": now.isoformat(),
            "count": len(signals),
        })

        # Normalize to [0, 1] using sigmoid-like function
        normalized = 2.0 / (1.0 + math.exp(-0.5 * velocity_ratio)) - 1.0
        return min(max(normalized, 0.0), 1.0)

    def _compute_credibility(self, signals: List[RawSignal]) -> float:
        """
        Credibility: Weighted average of source authority scores.
        High-credibility sources (arXiv, patents) boost the score.
        """
        if not signals:
            return 0.0

        total_weight = 0.0
        weighted_score = 0.0

        for signal in signals:
            source_score = SOURCE_CREDIBILITY.get(signal.source.value, 0.5)
            # Weight by raw_score (stars, upvotes, etc.)
            weight = max(signal.raw_score, 1.0)
            weighted_score += source_score * weight
            total_weight += weight

        if total_weight == 0:
            return 0.5

        return min(weighted_score / total_weight, 1.0)

    def _compute_cross_source(self, signals: List[RawSignal]) -> float:
        """
        Cross-source validation: How many independent sources confirm this signal?
        More diverse sources = higher confidence.
        """
        unique_sources = set(s.source.value for s in signals)
        source_count = len(unique_sources)

        # Scoring: 1 source = 0.2, 2 = 0.5, 3 = 0.75, 4+ = 0.9+
        if source_count >= 4:
            return 0.95
        elif source_count == 3:
            return 0.80
        elif source_count == 2:
            return 0.55
        elif source_count == 1:
            return 0.25
        return 0.0

    def _compute_opportunity(self, composite_score: float, maturity: str) -> float:
        """
        Opportunity score: inversely related to maturity, directly to signal strength.
        Early-stage + strong signal = highest opportunity.
        """
        maturity_multiplier = {
            "early": 1.0, "emerging": 0.85, "scaling": 0.5, "saturated": 0.15
        }
        mult = maturity_multiplier.get(maturity, 0.5)
        return round(composite_score * mult, 3)

    def _compute_risk(self, score: SignalScore, maturity: str, source_count: int) -> float:
        """
        Risk level: higher for early-stage, low cross-source, low credibility.
        """
        risk = 0.5  # Base risk

        # Early stage = higher risk
        if maturity == "early":
            risk += 0.2
        elif maturity == "saturated":
            risk -= 0.15

        # Low cross-source = higher risk
        if score.cross_source < 0.4:
            risk += 0.15

        # Low credibility = higher risk
        if score.credibility < 0.5:
            risk += 0.1

        # Few sources = higher risk
        if source_count < 3:
            risk += 0.1

        return round(min(max(risk, 0.0), 1.0), 3)

    def _generate_explanation(
        self, tech_name: str, score: SignalScore, signals: List[RawSignal]
    ) -> str:
        """Generate human-readable explanation of why this is classified as a signal."""
        parts = []

        # Novelty
        if score.novelty > 0.7:
            parts.append(f"🆕 Highly novel — '{tech_name}' is a newly emerging signal")
        elif score.novelty > 0.4:
            parts.append(f"📡 Moderate novelty — '{tech_name}' has growing freshness")

        # Velocity
        if score.velocity > 0.7:
            parts.append("🚀 Rapid acceleration in mentions detected")
        elif score.velocity > 0.4:
            parts.append("📈 Steady growth in signal activity")

        # Credibility
        if score.credibility > 0.7:
            sources = set(s.source.value for s in signals)
            parts.append(f"✅ High credibility from {', '.join(sources)}")

        # Cross-source
        unique_sources = len(set(s.source.value for s in signals))
        if unique_sources >= 3:
            parts.append(f"🔗 Validated across {unique_sources} independent sources")
        elif unique_sources == 2:
            parts.append("🔗 Corroborated by 2 independent sources")

        return " | ".join(parts) if parts else f"Signal detected for {tech_name}"
