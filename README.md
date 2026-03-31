# Sanskriti — Agentic AI Innovation Intelligence Platform

> 🧠 Real-time technology intelligence that thinks like a research analyst, explores like a curious scientist, and presents like a world-class dashboard.

## Quick Start

### 1. Backend (FastAPI + AI Agents)

```bash
cd backend
pip install -r requirements.txt
python -m spacy download en_core_web_sm
python main.py
```
Backend runs at: **http://localhost:8000**
API docs at: **http://localhost:8000/docs**

### 2. Frontend (Next.js Dashboard)

```bash
cd frontend
npm install
npm run dev
```
Dashboard runs at: **http://localhost:3000**

### 3. Run the Pipeline

Once both are running, the intelligence pipeline auto-runs on startup. You can also manually trigger it:
- Click **"🚀 Run Pipeline"** in the dashboard header
- Or `POST http://localhost:8000/api/pipeline/run`

## Architecture

```
Data Sources (GitHub, HN, arXiv, Reddit)
    ↓
Data Scout Agents (async scrapers)
    ↓
Noise Filter (dedup, spam, hype filtering)
    ↓
Signal Scorer (novelty, velocity, credibility, cross-source)
    ↓
Knowledge Graph (semantic relationships)
    ↓
Rabbit Hole Engine (multi-hop exploration)
    ↓
Dashboard (7 interactive views)
```

## Dashboard Views

| View | Description |
|------|-------------|
| 🎯 **Technology Radar** | Technologies mapped by maturity (Adopt/Trial/Assess/Hold) |
| 📡 **Signals** | Signal vs Noise with 4-factor scoring breakdown |
| 🕳️ **Rabbit Hole** | Interactive graph explorer for technology connections |
| 📈 **Trends** | Time-series forecasts with breakout detection |
| 🏷️ **Domains** | AI, Cybersecurity, AR/VR, Robotics, IoT dashboards |
| 🔔 **Alerts** | Real-time breakout and signal notifications |
| 💡 **Startup Ideas** | AI-generated startup opportunities |

## Tech Stack

- **Frontend**: Next.js 14 + TypeScript + D3.js + Framer Motion
- **Backend**: FastAPI + Python 3.11+
- **AI/ML**: Sentence Transformers + spaCy + BERTopic
- **Graph**: NetworkX knowledge graph
- **Data**: GitHub API, HN Firebase, arXiv API, Reddit

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/dashboard` | GET | Full dashboard state |
| `/api/pipeline/run` | POST | Trigger intelligence pipeline |
| `/api/signals` | GET | Scored signals with filters |
| `/api/rabbit-hole/{tech}` | GET | Explore technology connections |
| `/api/knowledge-graph` | GET | Full knowledge graph |
| `/api/domains` | GET | Domain summaries |
| `/api/trends` | GET | Trend forecasts |
| `/api/alerts` | GET | Real-time alerts |
| `/api/startup-ideas` | GET | Generated startup ideas |
| `/api/ontology` | GET | Technology ontology |
| `/ws` | WebSocket | Real-time updates |
