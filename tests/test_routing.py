"""
Tests for Dijkstra Shortest Path Routing Module:
- Multi-path topology setup
- Shortest path selection
- Dynamic link cost adaptation (route switching when costs change)
- Link failure rerouting
"""

import pytest
from algorithms.routing import NetworkGraph, DijkstraRouter, RoutingError


def test_dijkstra_shortest_path():
    graph = NetworkGraph()
    # Path A: S1 -> R1 -> R2 -> SERVER (cost 1 + 2 + 1 = 4)
    # Path B: S1 -> R3 -> SERVER (cost 3 + 3 = 6)
    graph.add_edge("S1", "R1", cost=1)
    graph.add_edge("R1", "R2", cost=2)
    graph.add_edge("R2", "SERVER", cost=1)
    graph.add_edge("S1", "R3", cost=3)
    graph.add_edge("R3", "SERVER", cost=3)

    router = DijkstraRouter(graph)
    res = router.find_shortest_path("S1", "SERVER")

    assert res["path"] == ["S1", "R1", "R2", "SERVER"]
    assert res["total_cost"] == 4
    assert res["hop_count"] == 3


def test_route_changes_when_costs_change():
    """Test 4 requirement: route shifts dynamically when link costs change."""
    graph = NetworkGraph()
    # Initially:
    # Path 1: S1 -> R1 -> SERVER (cost 1 + 5 = 6)
    # Path 2: S1 -> R2 -> SERVER (cost 3 + 2 = 5)  <- cheapest
    graph.add_edge("S1", "R1", cost=1)
    graph.add_edge("R1", "SERVER", cost=5)
    graph.add_edge("S1", "R2", cost=3)
    graph.add_edge("R2", "SERVER", cost=2)

    router = DijkstraRouter(graph)
    initial_route = router.find_shortest_path("S1", "SERVER")
    assert initial_route["path"] == ["S1", "R2", "SERVER"]
    assert initial_route["total_cost"] == 5

    # Change cost of R1 -> SERVER from 5 to 1
    graph.update_edge_cost("R1", "SERVER", new_cost=1)
    # Now Path 1 cost: 1 + 1 = 2 (cheaper than Path 2)
    updated_route = router.find_shortest_path("S1", "SERVER")
    assert updated_route["path"] == ["S1", "R1", "SERVER"]
    assert updated_route["total_cost"] == 2


def test_link_failure_rerouting():
    graph = NetworkGraph()
    graph.add_edge("S1", "R1", cost=1)
    graph.add_edge("R1", "SERVER", cost=1)
    graph.add_edge("S1", "R2", cost=2)
    graph.add_edge("R2", "SERVER", cost=2)

    router = DijkstraRouter(graph)
    assert router.find_shortest_path("S1", "SERVER")["path"] == ["S1", "R1", "SERVER"]

    # Mark R1 -> SERVER link as down/failed
    graph.set_edge_status("R1", "SERVER", active=False)
    rerouted = router.find_shortest_path("S1", "SERVER")
    assert rerouted["path"] == ["S1", "R2", "SERVER"]
