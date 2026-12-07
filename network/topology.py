"""
Network Topology Module
Constructs the Agricultural IoT network topology with nodes and links.
Provides graph representation for Dijkstra routing and topology visualization.
"""

from typing import Dict, List, Any, Optional
from .node import Node
from algorithms.routing import NetworkGraph, DijkstraRouter


class AgriculturalTopology:
    """
    Manages the physical and logical layout of the IoT network.
    """
    def __init__(self):
        self.nodes: Dict[str, Node] = {}
        self.graph = NetworkGraph()
        self.router = DijkstraRouter(self.graph)
        self._initialize_default_topology()

    def _initialize_default_topology(self):
        # 1. Define nodes
        default_nodes = [
            Node("SOIL_1", "Soil Sensor 1", "SENSOR_SOIL", "192.168.1.10", 120, 100),
            Node("SOIL_2", "Soil Sensor 2", "SENSOR_SOIL", "192.168.1.11", 120, 210),
            Node("WEATHER_1", "Weather Sensor 1", "SENSOR_WEATHER", "192.168.1.20", 120, 320),
            Node("WEATHER_2", "Weather Sensor 2", "SENSOR_WEATHER", "192.168.1.21", 120, 430),
            Node("IRRIG_1", "Irrigation Controller 1", "ACTUATOR_IRRIG", "192.168.1.30", 120, 540),
            Node("ROUTER_1", "Router 1 (Field North)", "ROUTER", "192.168.1.1", 380, 180),
            Node("ROUTER_2", "Router 2 (Aggregation)", "ROUTER", "192.168.1.2", 600, 220),
            Node("ROUTER_3", "Router 3 (Field South)", "ROUTER", "192.168.1.3", 380, 440),
            Node("GATEWAY_1", "Gateway (Zone Gateway)", "GATEWAY", "192.168.1.4", 600, 460),
            Node("SERVER", "Central Agricultural Server", "SERVER", "192.168.1.100", 860, 320),
        ]

        for n in default_nodes:
            self.nodes[n.node_id] = n
            self.graph.add_node(n.node_id)

        # 2. Define links (u, v, cost, delay_ms)
        links = [
            ("SOIL_1", "ROUTER_1", 1, 5),
            ("SOIL_1", "ROUTER_3", 3, 12),
            ("SOIL_2", "ROUTER_1", 1, 5),
            ("WEATHER_1", "ROUTER_1", 1, 5),
            ("WEATHER_2", "ROUTER_1", 2, 8),
            ("WEATHER_2", "ROUTER_3", 1, 5),
            ("IRRIG_1", "GATEWAY_1", 1, 4),
            ("IRRIG_1", "ROUTER_3", 2, 7),
            ("ROUTER_1", "ROUTER_2", 2, 10),
            ("ROUTER_1", "ROUTER_3", 2, 8),
            ("ROUTER_3", "GATEWAY_1", 1, 6),
            ("GATEWAY_1", "ROUTER_2", 2, 8),
            ("GATEWAY_1", "SERVER", 3, 12),
            ("ROUTER_2", "ROUTER_3", 1, 5),
            ("ROUTER_2", "SERVER", 1, 5),
            ("ROUTER_3", "SERVER", 3, 10),
        ]

        for u, v, cost, delay in links:
            self.graph.add_edge(u, v, cost, delay, bidirectional=True)
            self.nodes[u].neighbors.append(v)
            self.nodes[v].neighbors.append(u)

    def get_node(self, node_id: str) -> Optional[Node]:
        return self.nodes.get(node_id)

    def update_link_cost(self, u: str, v: str, new_cost: int):
        self.graph.update_edge_cost(u, v, new_cost, bidirectional=True)

    def set_link_status(self, u: str, v: str, active: bool):
        self.graph.set_edge_status(u, v, active, bidirectional=True)

    def get_links(self) -> List[Dict[str, Any]]:
        return self.graph.get_edges()

    def find_route(self, source: str, destination: str = "SERVER") -> Dict[str, Any]:
        return self.router.find_shortest_path(source, destination)

    def get_all_routes(self, source: str, destination: str = "SERVER") -> List[Dict[str, Any]]:
        return self.router.find_all_paths(source, destination)

    def reset(self):
        """Resets topology graph and nodes to initial defaults."""
        self.nodes.clear()
        self.graph = NetworkGraph()
        self.router = DijkstraRouter(self.graph)
        self._initialize_default_topology()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "nodes": [n.to_dict() for n in self.nodes.values()],
            "links": self.get_links()
        }
