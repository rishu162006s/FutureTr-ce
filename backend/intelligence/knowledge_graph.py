"""
Sanskriti Knowledge Graph & Rabbit Hole Engine
NetworkX-based knowledge graph for technology relationships,
with best-first rabbit hole exploration algorithm.
"""
import heapq
from typing import Dict, List, Optional, Set, Tuple
import networkx as nx
import numpy as np
import structlog
from core.config import TECHNOLOGY_ONTOLOGY, DOMAIN_COLORS, settings
from core.models import GraphNode, GraphEdge, RabbitHoleResult

logger = structlog.get_logger()


class KnowledgeGraph:
    """
    Graph-based knowledge store for technology relationships.
    Supports semantic edge creation, rabbit hole exploration,
    and community detection.
    """

    def __init__(self):
        self.graph = nx.Graph()
        self._build_initial_graph()

    def _build_initial_graph(self):
        """Build the initial graph from the technology ontology."""
        from intelligence.embeddings import embed_text, cosine_similarity

        # Add all technology nodes
        for tech_name, tech_info in TECHNOLOGY_ONTOLOGY.items():
            self.graph.add_node(
                tech_name,
                label=tech_name,
                domain=tech_info["domain"],
                subdomain=tech_info["subdomain"],
                node_type="technology",
                maturity=tech_info["maturity"],
                signal_strength=0.0,
                keywords=tech_info["keywords"],
            )

        # Create semantic edges between technologies
        tech_names = list(TECHNOLOGY_ONTOLOGY.keys())
        embeddings = {}

        for name in tech_names:
            info = TECHNOLOGY_ONTOLOGY[name]
            text = f"{name} {info['subdomain']} {' '.join(info['keywords'])}"
            embeddings[name] = embed_text(text)

        # Compute pairwise similarities and create edges
        for i, name_a in enumerate(tech_names):
            for j, name_b in enumerate(tech_names):
                if i >= j:
                    continue
                sim = float(np.dot(embeddings[name_a], embeddings[name_b]))
                if sim >= settings.SEMANTIC_EDGE_THRESHOLD:
                    # Cross-domain edges get novelty bonus
                    domain_a = TECHNOLOGY_ONTOLOGY[name_a]["domain"]
                    domain_b = TECHNOLOGY_ONTOLOGY[name_b]["domain"]
                    bonus = 0.1 if domain_a != domain_b else 0.0

                    self.graph.add_edge(
                        name_a, name_b,
                        weight=round(sim + bonus, 4),
                        relationship="semantically_related",
                        cross_domain=domain_a != domain_b,
                    )

        # Also add same-domain edges for technologies in the same subdomain
        from collections import defaultdict
        subdomain_groups = defaultdict(list)
        for name, info in TECHNOLOGY_ONTOLOGY.items():
            key = f"{info['domain']}_{info['subdomain']}"
            subdomain_groups[key].append(name)

        for group_techs in subdomain_groups.values():
            for i, a in enumerate(group_techs):
                for b in group_techs[i+1:]:
                    if not self.graph.has_edge(a, b):
                        self.graph.add_edge(
                            a, b,
                            weight=0.70,
                            relationship="same_subdomain",
                            cross_domain=False,
                        )

        logger.info(
            "Knowledge graph initialized",
            nodes=self.graph.number_of_nodes(),
            edges=self.graph.number_of_edges(),
        )

    def add_signal_node(self, tech_name: str, signal_strength: float):
        """Update a technology node's signal strength."""
        if tech_name in self.graph:
            self.graph.nodes[tech_name]["signal_strength"] = signal_strength

    def add_concept_node(
        self, concept: str, domain: str = "", related_to: str = "",
        weight: float = 0.5
    ):
        """Add a new concept node discovered during exploration."""
        if concept not in self.graph:
            self.graph.add_node(
                concept,
                label=concept,
                domain=domain,
                node_type="concept",
                signal_strength=0.0,
            )
        if related_to and related_to in self.graph:
            self.graph.add_edge(
                concept, related_to,
                weight=weight,
                relationship="discovered_connection",
            )

    def explore_rabbit_hole(
        self, start_node: str,
        max_depth: int = None,
        min_relevance: float = None,
    ) -> RabbitHoleResult:
        """
        Best-first graph traversal from a starting technology.
        Explores connected nodes with relevance decay to avoid infinite loops.
        Returns the exploration tree as nodes + edges.
        """
        if max_depth is None:
            max_depth = settings.RABBIT_HOLE_MAX_DEPTH
        if min_relevance is None:
            min_relevance = settings.RABBIT_HOLE_MIN_RELEVANCE

        if start_node not in self.graph:
            return RabbitHoleResult(start_node=start_node)

        visited: Set[str] = set()
        # Priority queue: (-relevance, node, depth, parent)
        frontier = [(-1.0, start_node, 0, None)]
        result_nodes: List[GraphNode] = []
        result_edges: List[GraphEdge] = []
        exploration_path: List[str] = []
        max_reached = 0

        while frontier:
            neg_relevance, node, depth, parent = heapq.heappop(frontier)
            relevance = -neg_relevance

            if node in visited or depth > max_depth or relevance < min_relevance:
                continue

            visited.add(node)
            exploration_path.append(node)
            max_reached = max(max_reached, depth)

            # Create result node
            node_data = self.graph.nodes.get(node, {})
            result_nodes.append(GraphNode(
                id=node,
                label=node_data.get("label", node),
                domain=node_data.get("domain", ""),
                node_type=node_data.get("node_type", "technology"),
                signal_strength=node_data.get("signal_strength", 0.0),
                metadata={
                    "depth": depth,
                    "relevance": round(relevance, 4),
                    "maturity": node_data.get("maturity", "unknown"),
                },
            ))

            # Add edge from parent
            if parent is not None:
                edge_data = self.graph.edges.get((parent, node), {})
                result_edges.append(GraphEdge(
                    source=parent,
                    target=node,
                    weight=edge_data.get("weight", 0.5),
                    relationship=edge_data.get("relationship", "relates_to"),
                    metadata={"depth": depth},
                ))

            # Explore neighbors
            for neighbor in self.graph.neighbors(node):
                if neighbor not in visited:
                    edge_weight = self.graph.edges[node, neighbor].get("weight", 0.5)
                    child_relevance = relevance * edge_weight * (settings.RABBIT_HOLE_DECAY ** depth)
                    if child_relevance >= min_relevance:
                        heapq.heappush(
                            frontier,
                            (-child_relevance, neighbor, depth + 1, node)
                        )

        # Generate insights about the exploration
        insights = self._generate_exploration_insights(result_nodes, result_edges)

        return RabbitHoleResult(
            start_node=start_node,
            nodes=result_nodes,
            edges=result_edges,
            max_depth_reached=max_reached,
            total_nodes_explored=len(result_nodes),
            exploration_path=exploration_path,
            insights=insights,
        )

    def _generate_exploration_insights(
        self, nodes: List[GraphNode], edges: List[GraphEdge]
    ) -> List[str]:
        """Generate textual insights from a rabbit hole exploration."""
        insights = []

        if not nodes:
            return ["No connected technologies found."]

        # Find cross-domain connections
        domains = set(n.domain for n in nodes if n.domain)
        if len(domains) > 1:
            insights.append(
                f"🌐 Cross-domain convergence detected across {', '.join(domains)}"
            )

        # Find highest-signal connected nodes
        strong_nodes = [n for n in nodes if n.signal_strength > 0.5]
        if strong_nodes:
            names = ", ".join(n.label for n in strong_nodes[:3])
            insights.append(f"🔥 Strong signals found in connected technologies: {names}")

        # Find deepest path
        max_depth_node = max(nodes, key=lambda n: n.metadata.get("depth", 0))
        if max_depth_node.metadata.get("depth", 0) > 2:
            insights.append(
                f"🕳️ Deep connection discovered: {max_depth_node.label} "
                f"(depth {max_depth_node.metadata['depth']})"
            )

        # Identify potential startup opportunities from cross-domain links
        cross_domain_edges = [
            e for e in edges
            if any(n.domain for n in nodes if n.id == e.source) !=
               any(n.domain for n in nodes if n.id == e.target)
        ]
        if cross_domain_edges:
            insights.append(
                f"💡 {len(cross_domain_edges)} cross-domain connections suggest "
                "potential startup opportunities at technology intersections"
            )

        return insights

    def get_full_graph(self) -> Tuple[List[GraphNode], List[GraphEdge]]:
        """Return the full graph as nodes and edges for visualization."""
        nodes = []
        for node_id, data in self.graph.nodes(data=True):
            nodes.append(GraphNode(
                id=node_id,
                label=data.get("label", node_id),
                domain=data.get("domain", ""),
                node_type=data.get("node_type", "technology"),
                signal_strength=data.get("signal_strength", 0.0),
                metadata={
                    "maturity": data.get("maturity", "unknown"),
                    "degree": self.graph.degree(node_id),
                },
            ))

        edges = []
        for source, target, data in self.graph.edges(data=True):
            edges.append(GraphEdge(
                source=source,
                target=target,
                weight=data.get("weight", 0.5),
                relationship=data.get("relationship", "relates_to"),
            ))

        return nodes, edges

    def get_node_neighbors(self, node_id: str) -> List[Tuple[str, float]]:
        """Get sorted neighbors of a node with edge weights."""
        if node_id not in self.graph:
            return []
        neighbors = [
            (n, self.graph.edges[node_id, n].get("weight", 0.5))
            for n in self.graph.neighbors(node_id)
        ]
        neighbors.sort(key=lambda x: x[1], reverse=True)
        return neighbors

    def compute_pagerank(self) -> Dict[str, float]:
        """Compute PageRank for all nodes — identifies most connected/important technologies."""
        try:
            return nx.pagerank(self.graph, weight="weight")
        except Exception:
            return {n: 1.0 / self.graph.number_of_nodes() for n in self.graph.nodes}

    def detect_communities(self) -> Dict[str, int]:
        """Detect technology communities using Louvain-like algorithm."""
        try:
            from networkx.algorithms.community import greedy_modularity_communities
            communities = greedy_modularity_communities(self.graph, weight="weight")
            result = {}
            for i, community in enumerate(communities):
                for node in community:
                    result[node] = i
            return result
        except Exception:
            return {n: 0 for n in self.graph.nodes}
