"""Integrates sorting, DP, Dijkstra and TSP into one delivery plan."""
import time

from .graph import (INF, build_graph, dijkstra, nearest_neighbor_tour, path_to,
                    tour_length, two_opt)
from .knapsack import knapsack, score
from .models import validate
from .sorting import merge_sort, urgency_key

SPEED_KMPH = 30
SERVICE_MIN = 5      # minutes spent at each stop


def plan(ds, optimise=False):
    validate(ds)
    times = {}

    def timed(name, fn):
        start = time.perf_counter()
        result = fn()
        times[name] = (time.perf_counter() - start) * 1000
        return result

    ordered = timed("sorting", lambda: merge_sort(ds.parcels, urgency_key))
    g = timed("graph build", lambda: build_graph(ds.nodes, ds.edges))

    # Parcels with no road from the depot must not occupy space in the van.
    depot_run = timed("reachability", lambda: dijkstra(g, ds.depot))
    reachable = [p for p in ordered if depot_run[0][p.destination] < INF]
    unreachable = [p for p in ordered if depot_run[0][p.destination] == INF]

    chosen, best, table = timed("knapsack DP", lambda: knapsack(reachable, ds.capacity))
    stops = sorted({p.destination for p in chosen} - {ds.depot})

    runs = timed("Dijkstra", lambda: {s: dijkstra(g, s) for s in [ds.depot, *stops]})
    dist = {s: runs[s][0] for s in runs}

    nn = timed("nearest-neighbour TSP",
               lambda: nearest_neighbor_tour(ds.depot, stops, dist))
    if not stops:
        nn = [ds.depot]
    route = timed("2-opt", lambda: two_opt(nn, dist)) if optimise else nn

    legs, clock, travelled, arrival = [], 0.0, 0.0, {ds.depot: 0.0}
    for a, b in zip(route, route[1:]):
        km = dist[a][b]
        travelled += km
        clock += km / SPEED_KMPH * 60
        arrival.setdefault(b, clock)
        legs.append({"from": a, "to": b, "km": km, "eta": clock,
                     "path": path_to(runs[a][1], a, b)})
        clock += SERVICE_MIN

    visit = {node: i for i, node in enumerate(route[:-1] or route)}
    deliveries = merge_sort(chosen, lambda p: (visit[p.destination], urgency_key(p)))
    chosen_ids = {p.pid for p in chosen}
    return {
        "sorted": ordered,
        "selected": chosen,
        "left_behind": [p for p in reachable if p.pid not in chosen_ids],
        "unreachable": unreachable,
        "best_score": best,
        "load": sum(p.weight for p in chosen),
        "dp": table,
        "dp_parcels": reachable,
        "dist": dist,
        "runs": runs,
        "stops": stops,
        "nn_route": nn,
        "nn_length": tour_length(nn, dist),
        "route": route,
        "legs": legs,
        "length": travelled,
        "deliveries": [{"parcel": p, "eta": arrival[p.destination],
                        "on_time": arrival[p.destination] <= p.deadline,
                        "score": score(p)} for p in deliveries],
        "load_order": deliveries[::-1],   # last delivery is loaded first
        "times_ms": times,
    }
