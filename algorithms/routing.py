"""
Network Routing Module
Implements Dijkstra's Shortest Path Algorithm on a weighted network graph.
Features:
- Dijkstra shortest path computation
- All-paths enumeration for comparison in UI
- Dynamic link cost adjustments
- Link failure / recovery simulation
"""

import heapq
from typing import Dict, List, Tuple, Any, Optional


class RoutingError(Exception):
    """Exception raised when no route is available."""
    pass


class NetworkGraph:
    """
    Weighted directed/undirected graph representation of the agricultural IoT network.
    """
    def __init__(self):
        # adjacency: {node: {neighbor: {"cost": int, "delay_ms": int, "active": bool}}}
        self.adj: Dict[str, Dict[str, Dict[str, Any]]] = {}

    def add_node(self, node_id: str):
        if node_id not in self.adj:
            self.adj[node_id] = {}

    def add_edge(self, u: str, v: str, cost: int, delay_ms: int = 5, bidirectional: bool = True):
        self.add_node(u)
        self.add_node(v)
        self.adj[u][v] = {"cost": cost, "delay_ms": delay_ms, "active": True}
        if bidirectional:
            self.adj[v][u] = {"cost": cost, "delay_ms": delay_ms, "active": True}

    def update_edge_cost(self, u: str, v: str, new_cost: int, bidirectional: bool = True):
        if u in self.adj and v in self.adj[u]:
            self.adj[u][v]["cost"] = max(1, new_cost)
        if bidirectional and v in self.adj and u in self.adj[v]:
            self.adj[v][u]["cost"] = max(1, new_cost)

    def set_edge_status(self, u: str, v: str, active: bool, bidirectional: bool = True):
        if u in self.adj and v in self.adj[u]:
            self.adj[u][v]["active"] = active
        if bidirectional and v in self.adj and u in self.adj[v]:
            self.adj[v][u]["active"] = active

    def get_edges(self) -> List[Dict[str, Any]]:
        edges = []
        seen = set()
        for u in self.adj:
            for v, data in self.adj[u].items():
                pair = tuple(sorted([u, v]))
                if pair not in seen:
                    seen.add(pair)
                    edges.append({
                        "source": u,
                        "target": v,
                        "cost": data["cost"],
                        "delay_ms": data["delay_ms"],
                        "active": data["active"]
                    })
        return edges


class DijkstraRouter:
    """
    Dijkstra Shortest Path router for agricultural packet forwarding.
    """
    def __init__(self, graph: NetworkGraph):
        self.graph = graph

    def find_shortest_path(self, source: str, destination: str) -> Dict[str, Any]:
        """
        Runs Dijkstra's algorithm from source to destination.
        Returns the optimal path, total cost, accumulated delay, and hop count.
        """
        if source not in self.graph.adj:
            raise RoutingError(f"Source node '{source}' does not exist in network topology")
        if destination not in self.graph.adj:
            raise RoutingError(f"Destination node '{destination}' does not exist in network topology")

        # distances and predecessors
        distances: Dict[str, float] = {node: float('inf') for node in self.graph.adj}
        predecessors: Dict[str, Optional[str]] = {node: None for node in self.graph.adj}
        distances[source] = 0.0

        # priority queue: (cost, node)
        pq = [(0.0, source)]

        while pq:
            curr_dist, curr_node = heapq.heappop(pq)

            if curr_dist > distances[curr_node]:
                continue

            if curr_node == destination:
                break

            for neighbor, edge_data in self.graph.adj[curr_node].items():
                if not edge_data.get("active", True):
                    continue  # skip disabled/failed links

                weight = edge_data["cost"]
                distance = curr_dist + weight

                if distance < distances[neighbor]:
                    distances[neighbor] = distance
                    predecessors[neighbor] = curr_node
                    heapq.heappush(pq, (distance, neighbor))

        if distances[destination] == float('inf'):
            raise RoutingError(f"No active path found from '{source}' to '{destination}'")

        # Reconstruct path
        path = []
        curr = destination
        while curr is not None:
            path.append(curr)
            curr = predecessors[curr]
        path.reverse()

        # Calculate total delay
        total_delay_ms = 0
        for i in range(len(path) - 1):
            u, v = path[i], path[i + 1]
            total_delay_ms += self.graph.adj[u][v]["delay_ms"]

        total_cost = int(distances[destination])
        hop_count = len(path) - 1

        return {
            "source": source,
            "destination": destination,
            "path": path,
            "total_cost": total_cost,
            "hop_count": hop_count,
            "total_delay_ms": total_delay_ms,
            "algorithm": "Dijkstra Shortest Path"
        }

    def find_all_paths(self, source: str, destination: str, max_hops: int = 6) -> List[Dict[str, Any]]:
        """
        Finds all simple paths between source and destination to demonstrate alternative routes.
        """
        all_paths = []

        def dfs(current: str, path: List[str], current_cost: int, current_delay: int):
            if current == destination:
                all_paths.append({
                    "path": list(path),
                    "total_cost": current_cost,
                    "hop_count": len(path) - 1,
                    "total_delay_ms": current_delay
                })
                return

            if len(path) > max_hops:
                return

            for neighbor, edge in self.graph.adj.get(current, {}).items():
                if neighbor not in path and edge.get("active", True):
                    dfs(
                        neighbor,
                        path + [neighbor],
                        current_cost + edge["cost"],
                        current_delay + edge["delay_ms"]
                    )

        dfs(source, [source], 0, 0)
        all_paths.sort(key=lambda x: x["total_cost"])
        return all_paths
