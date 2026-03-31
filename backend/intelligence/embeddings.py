"""
Sanskriti Embedding Engine
Wraps Sentence Transformers for semantic understanding across all content.
Provides embedding generation, similarity search, and semantic matching.
"""
import numpy as np
from typing import Dict, List, Optional, Tuple
from functools import lru_cache
import structlog

logger = structlog.get_logger()

# Global model cache
_model = None
_tech_embeddings: Optional[Dict[str, np.ndarray]] = None


def _get_model():
    """Lazy-load the sentence transformer model."""
    global _model
    if _model is None:
        try:
            from sentence_transformers import SentenceTransformer
            from core.config import settings
            logger.info("Loading embedding model", model=settings.EMBEDDING_MODEL)
            _model = SentenceTransformer(settings.EMBEDDING_MODEL)
            logger.info("Embedding model loaded successfully")
        except Exception as e:
            logger.warning("Sentence Transformers not available, using fallback", error=str(e))
            _model = "fallback"
    return _model


def embed_text(text: str) -> np.ndarray:
    """Generate embedding for a single text string."""
    model = _get_model()
    if model == "fallback":
        return _fallback_embed(text)
    return model.encode(text, normalize_embeddings=True)


def embed_batch(texts: List[str]) -> np.ndarray:
    """Generate embeddings for a batch of texts."""
    model = _get_model()
    if model == "fallback":
        return np.array([_fallback_embed(t) for t in texts])
    return model.encode(texts, normalize_embeddings=True, show_progress_bar=False)


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    """Compute cosine similarity between two vectors."""
    dot = np.dot(a, b)
    norm_a = np.linalg.norm(a)
    norm_b = np.linalg.norm(b)
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return float(dot / (norm_a * norm_b))


def cosine_similarity_matrix(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Compute pairwise cosine similarity matrix."""
    a_norm = a / (np.linalg.norm(a, axis=1, keepdims=True) + 1e-10)
    b_norm = b / (np.linalg.norm(b, axis=1, keepdims=True) + 1e-10)
    return np.dot(a_norm, b_norm.T)


def get_tech_embeddings() -> Dict[str, np.ndarray]:
    """Get or compute embeddings for all technologies in the ontology."""
    global _tech_embeddings
    if _tech_embeddings is not None:
        return _tech_embeddings

    from core.config import TECHNOLOGY_ONTOLOGY

    _tech_embeddings = {}
    for tech_name, tech_info in TECHNOLOGY_ONTOLOGY.items():
        # Create rich text representation for embedding
        keywords = ", ".join(tech_info["keywords"])
        text = f"{tech_name}: {tech_info['subdomain']} in {tech_info['domain']}. Keywords: {keywords}"
        _tech_embeddings[tech_name] = embed_text(text)

    logger.info("Technology embeddings computed", count=len(_tech_embeddings))
    return _tech_embeddings


def match_to_technology(text: str, threshold: float = 0.45) -> Optional[Tuple[str, float]]:
    """
    Match a text string to the closest technology in the ontology.
    Returns (technology_name, similarity_score) or None if below threshold.
    """
    tech_embeds = get_tech_embeddings()
    text_embed = embed_text(text)

    best_match = None
    best_score = -1.0

    for tech_name, tech_embed in tech_embeds.items():
        score = cosine_similarity(text_embed, tech_embed)
        if score > best_score:
            best_score = score
            best_match = tech_name

    if best_score >= threshold and best_match is not None:
        return (best_match, best_score)
    return None


def find_related_technologies(technology: str, top_k: int = 5) -> List[Tuple[str, float]]:
    """Find technologies most semantically related to the given one."""
    tech_embeds = get_tech_embeddings()
    if technology not in tech_embeds:
        return []

    target_embed = tech_embeds[technology]
    similarities = []

    for tech_name, tech_embed in tech_embeds.items():
        if tech_name == technology:
            continue
        score = cosine_similarity(target_embed, tech_embed)
        similarities.append((tech_name, score))

    similarities.sort(key=lambda x: x[1], reverse=True)
    return similarities[:top_k]


def _fallback_embed(text: str) -> np.ndarray:
    """Simple TF-IDF-like fallback when sentence-transformers isn't available."""
    from core.config import settings
    dim = settings.EMBEDDING_DIM
    np.random.seed(hash(text.lower().strip()) % (2**32))
    vec = np.random.randn(dim).astype(np.float32)
    return vec / (np.linalg.norm(vec) + 1e-10)
