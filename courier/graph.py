"""Road graph, Dijkstra shortest paths and TSP route construction."""
import heapq
from itertools import permutations

INF = float("inf")


def build_graph(nodes, edges):
    """Adjacency list: {node: {neighbour: distance}} (undirected)."""
    g = {n: {} for n in nodes}
    for u, v, d in edges:
        if d < g[u].get(v, INF):       # keep the shortest of duplicate roads
            g[u][v] = d
            g[v][u] = d
    return g


def dijkstra(g, source):
    """Binary-heap Dijkstra, O((V + E) log V). Returns (dist, parent)."""
    dist = {n: INF for n in g}
    parent = {n: None for n in g}
    dist[source] = 0
    heap = [(0, source)]
    while heap:
        d, u = heapq.heappop(heap)
        if d > dist[u]:
            continue                   # stale heap entry
        for v, w in g[u].items():
            nd = d + w
            if nd < dist[v]:
                dist[v] = nd
                parent[v] = u
                heapq.heappush(heap, (nd, v))
    return dist, parent


def path_to(parent, source, target):
    path = [target]
    while path[-1] != source:
        prev = parent[path[-1]]
        if prev is None:
            raise ValueError(f"{target} is not reachable from {source}")
        path.append(prev)
    return path[::-1]


def tour_length(order, dist):
    return sum(dist[a][b] for a, b in zip(order, order[1:]))


def nearest_neighbor_tour(depot, stops, dist):
    """Greedy TSP heuristic, O(k^2). Starts and ends at the depot."""
    remaining = set(stops) - {depot}
    order = [depot]
    while remaining:
        here = order[-1]
        nxt = min(remaining, key=lambda s: (dist[here][s], s))
        order.append(nxt)
        remaining.remove(nxt)
    return order + [depot]


def two_opt(order, dist):
    """Improve a tour by reversing segments while that shortens it."""
    best = list(order)
    improved = True
    while improved:
        improved = False
        for i in range(1, len(best) - 2):
            for j in range(i + 1, len(best) - 1):
                a, b, c, d = best[i - 1], best[i], best[j], best[j + 1]
                if dist[a][c] + dist[b][d] < dist[a][b] + dist[c][d] - 1e-9:
                    best[i:j + 1] = reversed(best[i:j + 1])
                    improved = True
    return best


def brute_force_tour(depot, stops, dist):
    """Exact answer in O(k!), used only to check small cases."""
    others = sorted(set(stops) - {depot})
    return min(([depot, *p, depot] for p in permutations(others)),
               key=lambda o: tour_length(o, dist))
