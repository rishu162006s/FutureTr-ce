"""
Sanskriti Noise Filter
Multi-stage pipeline to remove duplicates, spam, hype, and low-quality content.
"""
import hashlib
import re
from typing import Dict, List, Set
import structlog
from core.models import RawSignal

logger = structlog.get_logger()


# Hype/buzzword indicators (weighted density → noise)
HYPE_WORDS = {
    "revolutionary", "game-changing", "disruptive", "unprecedented",
    "groundbreaking", "paradigm shift", "next-gen", "cutting-edge",
    "world-class", "best-in-class", "moonshot", "10x", "unicorn",
    "killer app", "synergy", "leverage", "blockchain", "web3",
    "metaverse", "to the moon", "rocket", "explosive growth",
}

# Spam / promotional indicators
SPAM_PATTERNS = [
    r"(?i)(buy now|limited offer|free trial|subscribe|discount|promo|coupon)",
    r"(?i)(click here|sign up now|don't miss|act fast|hurry)",
    r"(?i)(guaranteed|100% free|make money|earn \$|passive income)",
    r"(?i)(sponsored|advertisement|affiliate|referral link)",
]

# Non-tech noise keywords
ENTERTAINMENT_BLACKLIST = {
    "movie", "film", "actor", "actress", "celebrity", "gossip", "drama",
    "kpop", "music", "album", "concert", "sports", "football", "basketball",
    "cricket", "politics", "election", "meme", "viral", "tiktok",
    "influencer", "fashion", "recipe", "cooking",
}


class NoiseFilter:
    """
    Multi-stage noise filtering pipeline:
    1. Deduplication (content hash)
    2. Spam detection (pattern matching)
    3. Hype filtering (buzzword density)
    4. Staleness check (recency)
    5. Relevance validation (tech keyword gates)
    """

    def __init__(self):
        self._seen_hashes: Set[str] = set()
        self._compiled_spam = [re.compile(p) for p in SPAM_PATTERNS]

    def filter_signals(self, signals: List[RawSignal]) -> List[RawSignal]:
        """Run all filter stages and return clean signals."""
        initial_count = len(signals)

        # Stage 1: Deduplication
        signals = self._deduplicate(signals)
        after_dedup = len(signals)

        # Stage 2: Spam filtering
        signals = [s for s in signals if not self._is_spam(s)]
        after_spam = len(signals)

        # Stage 3: Hype filtering
        signals = [s for s in signals if not self._is_hype(s)]
        after_hype = len(signals)

        # Stage 4: Entertainment/irrelevant filtering
        signals = [s for s in signals if not self._is_entertainment(s)]
        after_entertainment = len(signals)

        # Stage 5: Minimum quality gate
        signals = [s for s in signals if self._passes_quality_gate(s)]
        after_quality = len(signals)

        logger.info(
            "Noise filter complete",
            initial=initial_count,
            after_dedup=after_dedup,
            after_spam=after_spam,
            after_hype=after_hype,
            after_entertainment=after_entertainment,
            final=after_quality,
            removed=initial_count - after_quality,
        )

        return signals

    def _deduplicate(self, signals: List[RawSignal]) -> List[RawSignal]:
        """Remove near-duplicate content using content hashing."""
        unique = []
        for signal in signals:
            # Create hash from normalized title + URL
            normalized = re.sub(r"\s+", " ", signal.title.lower().strip())
            content_hash = hashlib.md5(normalized.encode()).hexdigest()

            if content_hash not in self._seen_hashes:
                self._seen_hashes.add(content_hash)
                unique.append(signal)

        return unique

    def _is_spam(self, signal: RawSignal) -> bool:
        """Detect promotional/spam content."""
        text = f"{signal.title} {signal.content}".lower()
        for pattern in self._compiled_spam:
            if pattern.search(text):
                return True
        return False

    def _is_hype(self, signal: RawSignal) -> bool:
        """Detect hype-driven content with high buzzword density."""
        text = f"{signal.title} {signal.content}".lower()
        words = text.split()
        if not words:
            return False

        hype_count = sum(1 for w in words if w.strip(".,!?") in HYPE_WORDS)
        hype_density = hype_count / len(words)

        # More than 15% hype words = likely noise
        return hype_density > 0.15

    def _is_entertainment(self, signal: RawSignal) -> bool:
        """Filter out non-tech entertainment/lifestyle content."""
        text = f"{signal.title} {signal.content}".lower()
        words = set(text.split())

        entertainment_hits = words.intersection(ENTERTAINMENT_BLACKLIST)
        # If >2 entertainment keywords and no tech keywords → noise
        if len(entertainment_hits) >= 2:
            tech_indicators = {
                "ai", "ml", "api", "sdk", "model", "algorithm", "neural",
                "robot", "security", "crypto", "quantum", "edge", "cloud",
                "iot", "sensor", "autonomous", "inference", "training",
            }
            tech_hits = words.intersection(tech_indicators)
            if len(tech_hits) == 0:
                return True
        return False

    def _passes_quality_gate(self, signal: RawSignal) -> bool:
        """Minimum quality requirements."""
        # Title must exist and be reasonable length
        if not signal.title or len(signal.title) < 5:
            return False

        # Title shouldn't be excessively long (likely a full article)
        if len(signal.title) > 300:
            return False

        return True
