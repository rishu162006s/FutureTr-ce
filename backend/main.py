"""
Sanskriti FastAPI Application
Main entry point with REST API routes and WebSocket support.
"""
import asyncio
from contextlib import asynccontextmanager
from datetime import datetime
from typing import List, Optional
import structlog
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from core.config import settings, DOMAINS, DOMAIN_COLORS, TECHNOLOGY_ONTOLOGY
from core.models import (
    DashboardState, ScoredSignal, RabbitHoleResult, TrendForecast,
    DomainSummary, AlertItem, StartupIdea, GraphNode, GraphEdge,
    MissionRequest, MissionResponse
)
from agents.orchestrator import SanskritiOrchestrator

logger = structlog.get_logger()

# Global orchestrator instance
orchestrator = SanskritiOrchestrator()

# WebSocket connections
ws_connections: List[WebSocket] = []


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    logger.info("🚀 Sanskriti Intelligence Platform starting...")
    logger.info(f"📡 API available at http://{settings.HOST}:{settings.PORT}")

    # Run initial pipeline on startup (in background)
    asyncio.create_task(_initial_pipeline())
    yield
    logger.info("Sanskriti shutting down...")


async def _initial_pipeline():
    """Run the pipeline on startup after a short delay."""
    await asyncio.sleep(2)
    try:
        await orchestrator.run_pipeline()
        # Notify all WebSocket clients
        await broadcast_update("pipeline_complete")
    except Exception as e:
        logger.error("Initial pipeline failed", error=str(e))


# ═══════════════════════════════════════════════════════════════
# APP CREATION
# ═══════════════════════════════════════════════════════════════
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="AI-powered innovation intelligence platform for detecting emerging technologies",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ═══════════════════════════════════════════════════════════════
# DASHBOARD ROUTES
# ═══════════════════════════════════════════════════════════════
@app.get("/api/dashboard", response_model=DashboardState)
async def get_dashboard():
    """Get the complete dashboard state."""
    return orchestrator.get_dashboard_state()


@app.post("/api/pipeline/run")
async def trigger_pipeline():
    """Manually trigger the intelligence pipeline."""
    state = await orchestrator.run_pipeline()
    await broadcast_update("pipeline_complete")
    return {"status": "complete", "signals": len(orchestrator.scored_signals)}


@app.get("/api/pipeline/status")
async def pipeline_status():
    """Get pipeline status."""
    return {
        "running": orchestrator._running,
        "last_run": orchestrator.last_run.isoformat() if orchestrator.last_run else None,
        "total_raw_signals": len(orchestrator.raw_signals),
        "total_scored_signals": len(orchestrator.scored_signals),
        "total_alerts": len(orchestrator.alerts),
    }


# ═══════════════════════════════════════════════════════════════
# SIGNAL ROUTES
# ═══════════════════════════════════════════════════════════════
@app.get("/api/signals", response_model=List[ScoredSignal])
async def get_signals(
    domain: Optional[str] = Query(None, description="Filter by domain"),
    classification: Optional[str] = Query(None, description="Filter by classification"),
    min_score: float = Query(0.0, description="Minimum composite score"),
    limit: int = Query(50, le=100),
):
    """Get scored signals with optional filters."""
    signals = orchestrator.scored_signals

    if domain:
        signals = [s for s in signals if s.domain == domain]
    if classification:
        signals = [s for s in signals if s.classification.value == classification]
    if min_score > 0:
        signals = [s for s in signals if s.score.composite >= min_score]

    signals.sort(key=lambda s: s.score.composite, reverse=True)
    return signals[:limit]


@app.get("/api/signals/{technology}")
async def get_signal_detail(technology: str):
    """Get detailed signal info for a specific technology."""
    signals = [s for s in orchestrator.scored_signals if s.technology == technology]
    if not signals:
        raise HTTPException(404, f"Technology '{technology}' not found")

    signal = max(signals, key=lambda s: s.score.composite)
    # Also get rabbit hole data
    rabbit_hole = orchestrator.knowledge_graph.explore_rabbit_hole(technology)

    return {
        "signal": signal,
        "rabbit_hole": rabbit_hole,
        "related": orchestrator.knowledge_graph.get_node_neighbors(technology),
    }


# ═══════════════════════════════════════════════════════════════
# RABBIT HOLE ROUTES
# ═══════════════════════════════════════════════════════════════
@app.get("/api/rabbit-hole/{technology}", response_model=RabbitHoleResult)
async def explore_rabbit_hole(
    technology: str,
    max_depth: int = Query(5, le=10),
    min_relevance: float = Query(0.3, ge=0.0, le=1.0),
):
    """Explore the rabbit hole from a given technology node."""
    result = orchestrator.knowledge_graph.explore_rabbit_hole(
        technology, max_depth=max_depth, min_relevance=min_relevance
    )
    return result


@app.post("/api/rabbit-hole/mission", response_model=MissionResponse)
async def explore_rabbit_hole_mission(request: MissionRequest):
    """Run an agentic goal-driven exploration of the knowledge graph."""
    if not request.goal:
        raise HTTPException(status_code=400, detail="Mission goal is required.")
    try:
        result = await orchestrator.run_mission(request)
        return result
    except Exception as e:
        logger.error(f"Mission failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/knowledge-graph")
async def get_knowledge_graph():
    """Get the full knowledge graph for visualization."""
    nodes, edges = orchestrator.knowledge_graph.get_full_graph()
    pagerank = orchestrator.knowledge_graph.compute_pagerank()
    communities = orchestrator.knowledge_graph.detect_communities()

    return {
        "nodes": [n.model_dump() for n in nodes],
        "edges": [e.model_dump() for e in edges],
        "pagerank": pagerank,
        "communities": communities,
    }


# ═══════════════════════════════════════════════════════════════
# DOMAIN ROUTES
# ═══════════════════════════════════════════════════════════════
@app.get("/api/domains")
async def get_domains():
    """Get all domain summaries."""
    state = orchestrator.get_dashboard_state()
    return state.domain_summaries


@app.get("/api/domains/{domain}")
async def get_domain_detail(domain: str):
    """Get detailed info for a specific domain."""
    state = orchestrator.get_dashboard_state()
    summary = next((d for d in state.domain_summaries if d.domain == domain), None)
    if not summary:
        raise HTTPException(404, f"Domain '{domain}' not found")

    # Get domain-specific signals
    domain_signals = [
        s for s in orchestrator.scored_signals if s.domain == domain
    ]

    return {
        "summary": summary,
        "signals": sorted(domain_signals, key=lambda s: s.score.composite, reverse=True)[:20],
        "technologies": DOMAINS.get(domain, []),
    }


# ═══════════════════════════════════════════════════════════════
# TRENDS ROUTES
# ═══════════════════════════════════════════════════════════════
@app.get("/api/trends", response_model=List[TrendForecast])
async def get_trends():
    """Get trend forecasts for top technologies."""
    state = orchestrator.get_dashboard_state()
    return state.trend_forecasts


# ═══════════════════════════════════════════════════════════════
# ALERTS ROUTES
# ═══════════════════════════════════════════════════════════════
@app.get("/api/alerts", response_model=List[AlertItem])
async def get_alerts():
    """Get recent alerts."""
    return orchestrator.alerts


# ═══════════════════════════════════════════════════════════════
# STARTUP IDEAS
# ═══════════════════════════════════════════════════════════════
@app.get("/api/startup-ideas", response_model=List[StartupIdea])
async def get_startup_ideas():
    """Generate startup ideas from current signals."""
    return orchestrator.generate_startup_ideas()


# ═══════════════════════════════════════════════════════════════
# TECHNOLOGY ONTOLOGY
# ═══════════════════════════════════════════════════════════════
@app.get("/api/ontology")
async def get_ontology():
    """Get the technology ontology structure."""
    return {
        "technologies": TECHNOLOGY_ONTOLOGY,
        "domains": DOMAINS,
        "domain_colors": DOMAIN_COLORS,
    }


# ═══════════════════════════════════════════════════════════════
# WEBSOCKET for real-time updates
# ═══════════════════════════════════════════════════════════════
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    ws_connections.append(websocket)
    logger.info("WebSocket client connected", total=len(ws_connections))

    try:
        while True:
            data = await websocket.receive_text()
            # Handle client messages if needed
            if data == "ping":
                await websocket.send_json({"type": "pong"})
    except WebSocketDisconnect:
        ws_connections.remove(websocket)
        logger.info("WebSocket client disconnected", total=len(ws_connections))


async def broadcast_update(event_type: str):
    """Broadcast update to all connected WebSocket clients."""
    state = orchestrator.get_dashboard_state()
    message = {
        "type": event_type,
        "timestamp": datetime.utcnow().isoformat(),
        "data": {
            "total_signals": state.total_signals_tracked,
            "total_technologies": state.total_technologies,
            "alerts_count": len(state.recent_alerts),
        },
    }
    disconnected = []
    for ws in ws_connections:
        try:
            await ws.send_json(message)
        except Exception:
            disconnected.append(ws)
    for ws in disconnected:
        ws_connections.remove(ws)


# ═══════════════════════════════════════════════════════════════
# HEALTH CHECK
# ═══════════════════════════════════════════════════════════════
@app.get("/api/health")
async def health():
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "uptime": datetime.utcnow().isoformat(),
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host=settings.HOST, port=settings.PORT, reload=True)
