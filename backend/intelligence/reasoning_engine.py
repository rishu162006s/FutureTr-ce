"""
Agentic Reasoning Engine for Mission-Driven Graph Exploration

Provides deep multi-step extraction and narrative/startup opportunity generation.
Implements a hybrid algorithmic/LLM-ready approach. 
"""
import uuid
import time
from typing import List, Dict, Any, Tuple
import structlog
import networkx as nx

from core.models import (
    MissionRequest, MissionPath, Opportunity, PathScores, 
    TrendEvolution, UndervaluedSignal, MissionResponse
)
from intelligence.knowledge_graph import KnowledgeGraph

logger = structlog.get_logger()

class AgenticExplorer:
    def __init__(self, kg: KnowledgeGraph):
        self.kg = kg
        self.graph = kg.graph

    async def run_mission(self, request: MissionRequest) -> MissionResponse:
        """Execute a full mission based on user intent."""
        start_time = time.time()
        logger.info(f"🚀 Running agentic mission: '{request.goal}'")
        
        # 1. Interpret goal (find seed nodes)
        seed_nodes = self._interpret_goal(request.goal, request.constraints.domain)
        
        if not seed_nodes:
            # Fallback if no matching seeds
            nodes = list(self.graph.nodes())
            seed_nodes = nodes[:2] if nodes else []

        # 2. Explore paths (Reasoning phase)
        raw_paths = []
        for seed in seed_nodes:
            paths = self._explore_multi_hop_paths(
                seed, 
                max_depth=request.constraints.depth, 
                target_risk=request.constraints.risk
            )
            raw_paths.extend(paths)

        # Ensure unique paths by nodes
        unique_paths = []
        seen_path_signatures = set()
        for p in raw_paths:
            sig = "-".join(p)
            if sig not in seen_path_signatures:
                unique_paths.append(p)
                seen_path_signatures.add(sig)

        # Take top 5 best candidate paths
        # (A real LLM could rank these, here we sort by length and domain crosses)
        best_paths = sorted(unique_paths, key=lambda x: self._evaluate_path_raw(x), reverse=True)[:5]
        
        # 3. Generate structured insights for paths
        mission_paths = []
        for path_nodes in best_paths:
            mp = await self._generate_path_insight(path_nodes, request)
            mission_paths.append(mp)
            
        top_opps = [mp.startup_idea for mp in mission_paths]

        elapsed = time.time() - start_time
        return MissionResponse(
            goal=request.goal,
            paths=mission_paths,
            top_opportunities=top_opps,
            metadata={
                "total_paths_explored": len(raw_paths),
                "processing_time": round(elapsed, 3),
                "seed_nodes_used": seed_nodes
            }
        )
        
    def _interpret_goal(self, goal: str, domain_constraint: str = None) -> List[str]:
        """
        Placeholder for LLM Prompt:
        "Given the user goal: {goal}, and available graph nodes: {list(self.graph.nodes)}, 
        select the 3 most relevant starting technologies."
        
        Using a basic algorithmic fallback.
        """
        goal_lower = goal.lower()
        candidates = []
        for node in self.graph.nodes():
            n_domain = self.graph.nodes[node].get("domain", "").lower()
            if domain_constraint and domain_constraint.lower() not in n_domain:
                continue
                
            node_lower = node.lower()
            # simple keyword match
            if node_lower in goal_lower:
                candidates.append((1.0, node))
            elif any(word in goal_lower for word in node_lower.split()):
                candidates.append((0.5, node))
            else:
                candidates.append((0.1, node))
                
        candidates.sort(reverse=True, key=lambda x: x[0])
        return [c[1] for c in candidates[:3]]

    def _explore_multi_hop_paths(self, start_node: str, max_depth: int, target_risk: str) -> List[List[str]]:
        """Find meaningful multi-hop paths. Avoids simple loops, encourages cross-domain."""
        paths = []
        
        # Simple DFS with cross-domain boosting
        def dfs(current_node: str, current_path: List[str], current_domain: str):
            if len(current_path) > max_depth:
                paths.append(list(current_path))
                return
            
            neighbors = list(self.graph.neighbors(current_node))
            
            # Sort neighbors by "interest" (cross domain > high weight)
            def neighbor_score(n):
                edge_data = self.graph.get_edge_data(current_node, n)
                weight = edge_data.get("weight", 0) if edge_data else 0
                n_domain = self.graph.nodes[n].get("domain", "")
                cross = 1.0 if n_domain != current_domain else 0.0
                return weight + cross
                
            neighbors.sort(key=neighbor_score, reverse=True)
            
            is_dead_end = True
            for neighbor in neighbors[:3]: # branching factor 3
                if neighbor not in current_path:
                    is_dead_end = False
                    dfs(neighbor, current_path + [neighbor], self.graph.nodes[neighbor].get("domain", ""))
            
            if is_dead_end and len(current_path) >= 2:
                paths.append(list(current_path))

        dfs(start_node, [start_node], self.graph.nodes[start_node].get("domain", ""))
        return paths

    def _evaluate_path_raw(self, path: List[str]) -> float:
        """Internal heuristic to rank raw paths before expensive insight generation."""
        score = len(path) * 0.5
        domains = set()
        for node in path:
            domain = self.graph.nodes[node].get("domain", "")
            domains.add(domain)
        # Big boost for crossing domains
        score += len(domains) * 2.0
        return score

    async def _generate_path_insight(self, path: List[str], request: MissionRequest) -> MissionPath:
        """
        Placeholder for LLM Generation.
        Prompt would be: "Given the path A -> B -> C in the context of the goal '{request.goal}',
        write an explanation, formulate a startup opportunity, and evaluate risk."
        
        We simulate it algorithmically with dynamic templating.
        """
        start = path[0]
        end = path[-1]
        
        domains = [self.graph.nodes[n].get("domain", "Unknown") for n in path]
        cross_domain = len(set(domains)) > 1
        
        # Simulated scores
        depth_score = min(len(path) / 5.0, 1.0)
        novelty_score = 0.8 if cross_domain else 0.4
        risk_score = 0.7 if request.constraints.risk == "high" else 0.3
        confidence_score = 0.85
        
        why_matters = (
            f"This path connects {start} directly to {end}. "
            f"{'It bridges multiple domains' if cross_domain else 'It deepens capabilities'} "
            f"to solve specific '{request.goal}' constraints."
        )
        
        insight = f"The transition from {path[0]} to {path[1] if len(path) > 1 else path[0]} opens up new infrastructure plays."
        
        opp = Opportunity(
            startup_idea=f"Platform unifying {' and '.join(path[:2])}",
            problem=f"Current tools for {start} do not integrate well with {end}.",
            solution=f"A cross-domain integration layer providing {end} capabilities to {start} teams.",
            target_market="Enterprise tech teams aiming for high-leverage automation.",
            why_now=f"Adoption of {start} is peaking, demanding {end} solutions.",
            competition_level="low" if cross_domain else "medium"
        )
        
        trend = TrendEvolution(
            evolution=[
                {"year": 2024, "tech": path[0]},
                {"year": 2025, "tech": path[min(1, len(path)-1)]},
                {"year": 2027, "tech": end}
            ],
            predicted_next=f"Mass adoption of {end} within {domains[0]}."
        )
        
        return MissionPath(
            nodes=path,
            insight=insight,
            why_this_matters=why_matters,
            startup_idea=opp,
            scores=PathScores(
                depth_score=depth_score,
                novelty_score=novelty_score,
                risk_score=risk_score,
                confidence_score=confidence_score
            ),
            trend=trend,
            contrarian=f"While most focus on {start} alone, the real value lock-in is at {end}.",
            undervalued=UndervaluedSignal(
                undervalued=True,
                reason=f"{end} is currently overshadowed by {start}."
            )
        )
