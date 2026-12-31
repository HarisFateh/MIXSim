from __future__ import annotations

import math

import numpy as np

from .network import Network


class FloydWarshallRouter:
    """All-pairs shortest paths and first-link probabilities."""

    def __init__(self) -> None:
        self.network: Network | None = None
        self.node_ids: list[int] = []
        self.node_to_index: dict[int, int] = {}
        self.dist = np.zeros((0, 0))
        self._next_cache: dict[tuple[int, int], list[int]] = {}
        self._edge_cost: dict[tuple[int, int], float] = {}
        self.link_by_edge: dict[tuple[int, int], int] = {}
        self.outgoing_links: dict[int, list[int]] = {}
        self.link_costs: dict[int, float] = {}

    def build(self, network: Network, link_costs: dict[int, float]) -> None:
        """All-pairs shortest distances (vectorized Floyd-Warshall).

        Ties within 1e-9 are kept: the first links of every shortest path are
        returned by :meth:`outgoing_probabilities`.
        """
        self.network = network
        self.link_costs = dict(link_costs)
        self.node_ids = list(network.nodes.keys())
        self.node_to_index = {node_id: i for i, node_id in enumerate(self.node_ids)}
        n = len(self.node_ids)

        dist = np.full((n, n), np.inf)
        np.fill_diagonal(dist, 0.0)
        self.link_by_edge = {}
        self.outgoing_links = {node_id: [] for node_id in self.node_ids}
        self._edge_cost: dict[tuple[int, int], float] = {}
        for link_id, link in network.links.items():
            u = link.from_node
            v = link.to_node
            if u not in self.node_to_index or v not in self.node_to_index:
                continue
            self.outgoing_links.setdefault(u, []).append(link_id)
            self.link_by_edge[(u, v)] = link_id
            cost = float(link_costs.get(link_id, math.inf))
            i = self.node_to_index[u]
            j = self.node_to_index[v]
            if cost < dist[i, j]:
                dist[i, j] = cost
            self._edge_cost[(u, v)] = min(cost, self._edge_cost.get((u, v), math.inf))

        for k in range(n):
            alt = dist[:, k:k + 1] + dist[k:k + 1, :]
            better = alt < dist - 1e-9
            if better.any():
                dist[better] = alt[better]
        self.dist = dist
        self._next_cache: dict[tuple[int, int], list[int]] = {}

    def _first_nodes(self, from_node: int, dest_node: int) -> list[int]:
        key = (from_node, dest_node)
        hit = self._next_cache.get(key)
        if hit is not None:
            return hit
        i = self.node_to_index[from_node]
        j = self.node_to_index[dest_node]
        if from_node == dest_node:
            out = [from_node]
        else:
            target = float(self.dist[i, j])
            out = []
            if math.isfinite(target):
                for (u, v), c in self._edge_cost.items():
                    if u != from_node:
                        continue
                    alt = c + float(self.dist[self.node_to_index[v], j])
                    if abs(alt - target) <= 1e-9 * max(1.0, abs(target)) or alt <= target:
                        out.append(v)
        self._next_cache[key] = out
        return out

    def distance(self, from_node: int, to_node: int) -> float:
        if from_node not in self.node_to_index or to_node not in self.node_to_index:
            return math.inf
        return self.dist[self.node_to_index[from_node]][self.node_to_index[to_node]]

    def outgoing_probabilities(self, from_node: int, dest_node: int) -> dict[int, float]:
        """Equal split over first links on shortest paths from node to destination."""
        if self.network is None:
            return {}
        if from_node not in self.node_to_index or dest_node not in self.node_to_index:
            return {}

        i = self.node_to_index[from_node]
        j = self.node_to_index[dest_node]
        if math.isinf(self.dist[i][j]):
            return {}
        first_nodes = sorted(self._first_nodes(from_node, dest_node))
        if not first_nodes:
            return {}

        links: list[int] = []
        for v in first_nodes:
            lid = self.link_by_edge.get((from_node, v))
            if lid is not None:
                links.append(lid)

        if not links:
            return {}
        p = 1.0 / len(links)
        return {lid: p for lid in links}

    def can_reach(self, from_node: int, dest_node: int) -> bool:
        return math.isfinite(self.distance(from_node, dest_node))
