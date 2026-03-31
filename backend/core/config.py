"""
Sanskriti Platform Configuration
Central configuration for all system parameters, API keys, scoring weights,
technology ontology, and domain classifications.
"""
import os
from typing import Dict, List, Set
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Server
    APP_NAME: str = "Sanskriti Intelligence Platform"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./sanskriti.db"
    REDIS_URL: str = "redis://localhost:6379/0"

    # Security
    SECRET_KEY: str = "sanskriti-dev-secret-change-in-production"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    ALGORITHM: str = "HS256"

    # Scraping Intervals (seconds)
    GITHUB_INTERVAL: int = 900       # 15 minutes
    HN_INTERVAL: int = 900           # 15 minutes
    ARXIV_INTERVAL: int = 3600       # 1 hour
    REDDIT_INTERVAL: int = 1800      # 30 minutes

    # Embedding Model
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    EMBEDDING_DIM: int = 384

    # Signal Scoring Weights
    NOVELTY_WEIGHT: float = 0.30
    VELOCITY_WEIGHT: float = 0.25
    CREDIBILITY_WEIGHT: float = 0.25
    CROSS_SOURCE_WEIGHT: float = 0.20

    # Signal Classification Thresholds
    SIGNAL_THRESHOLD: float = 0.55
    WEAK_SIGNAL_THRESHOLD: float = 0.35

    # Rabbit Hole Settings
    RABBIT_HOLE_MAX_DEPTH: int = 5
    RABBIT_HOLE_MIN_RELEVANCE: float = 0.30
    SEMANTIC_EDGE_THRESHOLD: float = 0.65
    RABBIT_HOLE_DECAY: float = 0.85

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()


# ═══════════════════════════════════════════════════════════════
# SOURCE CREDIBILITY SCORES
# ═══════════════════════════════════════════════════════════════
SOURCE_CREDIBILITY: Dict[str, float] = {
    "arxiv": 0.92,
    "patent": 0.95,
    "github": 0.85,
    "hackernews": 0.75,
    "reddit": 0.45,
    "news": 0.60,
    "techcrunch": 0.70,
    "crunchbase": 0.80,
}


# ═══════════════════════════════════════════════════════════════
# VERIFIED TECHNOLOGY ONTOLOGY
# Strict curated list — system ONLY outputs these technologies
# ═══════════════════════════════════════════════════════════════
TECHNOLOGY_ONTOLOGY: Dict[str, Dict] = {
    # ── Artificial Intelligence ──
    "AI Agents": {
        "domain": "Artificial Intelligence",
        "subdomain": "Autonomous Systems",
        "keywords": ["ai agent", "autonomous agent", "agentic", "langchain", "autogpt", "crew ai"],
        "maturity": "emerging",
    },
    "Retrieval Augmented Generation": {
        "domain": "Artificial Intelligence",
        "subdomain": "NLP & Search",
        "keywords": ["rag", "retrieval augmented", "vector search", "semantic retrieval"],
        "maturity": "emerging",
    },
    "Edge AI": {
        "domain": "Artificial Intelligence",
        "subdomain": "Edge Computing",
        "keywords": ["edge ai", "edge inference", "tinyml", "on-device ai", "edge ml"],
        "maturity": "emerging",
    },
    "Federated Learning": {
        "domain": "Artificial Intelligence",
        "subdomain": "Privacy-Preserving AI",
        "keywords": ["federated learning", "federated ml", "distributed learning", "privacy ai"],
        "maturity": "early",
    },
    "Multimodal AI": {
        "domain": "Artificial Intelligence",
        "subdomain": "Foundation Models",
        "keywords": ["multimodal", "vision language", "vlm", "gpt-4v", "gemini"],
        "maturity": "emerging",
    },
    "MLOps": {
        "domain": "Artificial Intelligence",
        "subdomain": "Infrastructure",
        "keywords": ["mlops", "ml pipeline", "model monitoring", "feature store", "ml platform"],
        "maturity": "scaling",
    },
    "Quantum Machine Learning": {
        "domain": "Artificial Intelligence",
        "subdomain": "Quantum AI",
        "keywords": ["quantum ml", "quantum machine learning", "qml", "quantum neural"],
        "maturity": "early",
    },
    "Neuromorphic Computing": {
        "domain": "Artificial Intelligence",
        "subdomain": "Hardware AI",
        "keywords": ["neuromorphic", "spiking neural", "brain-inspired computing"],
        "maturity": "early",
    },

    # ── Cybersecurity ──
    "Zero Trust Security": {
        "domain": "Cybersecurity",
        "subdomain": "Network Security",
        "keywords": ["zero trust", "zero-trust", "ztna", "microsegmentation"],
        "maturity": "scaling",
    },
    "AI-Powered Threat Detection": {
        "domain": "Cybersecurity",
        "subdomain": "Threat Intelligence",
        "keywords": ["ai threat detection", "ml security", "ai siem", "intelligent soc"],
        "maturity": "emerging",
    },
    "Post-Quantum Cryptography": {
        "domain": "Cybersecurity",
        "subdomain": "Cryptography",
        "keywords": ["post-quantum", "pqc", "lattice cryptography", "quantum-safe"],
        "maturity": "early",
    },
    "Confidential Computing": {
        "domain": "Cybersecurity",
        "subdomain": "Data Protection",
        "keywords": ["confidential computing", "trusted execution", "tee", "enclave", "secure enclave"],
        "maturity": "emerging",
    },

    # ── AR/VR (XR) ──
    "Spatial Computing": {
        "domain": "AR/VR",
        "subdomain": "Mixed Reality",
        "keywords": ["spatial computing", "mixed reality", "apple vision", "meta quest", "xr"],
        "maturity": "emerging",
    },
    "Photorealistic Rendering": {
        "domain": "AR/VR",
        "subdomain": "Graphics",
        "keywords": ["neural radiance", "nerf", "gaussian splatting", "3d rendering", "photorealism"],
        "maturity": "emerging",
    },
    "Haptic Interfaces": {
        "domain": "AR/VR",
        "subdomain": "Interaction",
        "keywords": ["haptic", "force feedback", "tactile", "haptic glove"],
        "maturity": "early",
    },

    # ── Robotics ──
    "Autonomous Robotics": {
        "domain": "Robotics",
        "subdomain": "Autonomous Systems",
        "keywords": ["autonomous robot", "robot navigation", "slam", "robot learning"],
        "maturity": "emerging",
    },
    "Digital Twins": {
        "domain": "Robotics",
        "subdomain": "Simulation",
        "keywords": ["digital twin", "simulation", "virtual replica", "digital shadow"],
        "maturity": "scaling",
    },
    "Soft Robotics": {
        "domain": "Robotics",
        "subdomain": "Bio-Inspired",
        "keywords": ["soft robot", "soft actuator", "bio-inspired robot", "compliant robot"],
        "maturity": "early",
    },
    "Warehouse Automation": {
        "domain": "Robotics",
        "subdomain": "Industrial",
        "keywords": ["warehouse robot", "logistics automation", "amr", "pick and place"],
        "maturity": "scaling",
    },

    # ── Internet of Things (IoT) ──
    "Matter Protocol": {
        "domain": "IoT",
        "subdomain": "Standards",
        "keywords": ["matter protocol", "matter iot", "thread", "smart home protocol"],
        "maturity": "emerging",
    },
    "Industrial IoT": {
        "domain": "IoT",
        "subdomain": "Industrial",
        "keywords": ["iiot", "industrial iot", "industry 4.0", "smart factory", "predictive maintenance"],
        "maturity": "scaling",
    },
    "IoT Edge Computing": {
        "domain": "IoT",
        "subdomain": "Edge",
        "keywords": ["iot edge", "fog computing", "edge gateway", "mec"],
        "maturity": "emerging",
    },
    "Swarm Intelligence": {
        "domain": "IoT",
        "subdomain": "Distributed Systems",
        "keywords": ["swarm intelligence", "swarm robotics", "distributed swarm", "multi-agent swarm"],
        "maturity": "early",
    },
}

# Build derived lookups
TECH_NAMES: List[str] = list(TECHNOLOGY_ONTOLOGY.keys())
TECH_NAME_SET: Set[str] = set(TECH_NAMES)

DOMAINS: Dict[str, List[str]] = {}
for tech_name, tech_info in TECHNOLOGY_ONTOLOGY.items():
    domain = tech_info["domain"]
    if domain not in DOMAINS:
        DOMAINS[domain] = []
    DOMAINS[domain].append(tech_name)

DOMAIN_COLORS: Dict[str, str] = {
    "Artificial Intelligence": "#3b82f6",  # Blue
    "Cybersecurity": "#ef4444",            # Red
    "AR/VR": "#a855f7",                    # Purple
    "Robotics": "#f59e0b",                 # Amber
    "IoT": "#10b981",                      # Emerald
}

MATURITY_STAGES = ["early", "emerging", "scaling", "saturated"]

MATURITY_SCORES: Dict[str, float] = {
    "early": 0.25,
    "emerging": 0.50,
    "scaling": 0.75,
    "saturated": 1.0,
}
