"""Runtime experiments. Writes CSV files and charts into outputs/."""
import csv
import random
import statistics
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from courier.graph import (brute_force_tour, build_graph, dijkstra,
                           nearest_neighbor_tour, tour_length, two_opt)
from courier.knapsack import greedy_pack, knapsack
from courier.models import generate
from courier.planner import plan
from courier.sorting import insertion_sort, merge_sort, quick_sort, urgency_key

REPEATS = 5


def measure(fn):
    """Median wall-clock time in milliseconds over REPEATS runs."""
    samples = []
    for _ in range(REPEATS):
        start = time.perf_counter()
        fn()
        samples.append((time.perf_counter() - start) * 1000)
    return statistics.median(samples)


def write(name, headers, rows):
    with open(f"outputs/{name}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(headers)
        w.writerows([[round(c, 4) if isinstance(c, float) else c for c in r] for r in rows])


def chart(name, title, xlabel, rows, labels, log=False, ylabel="Median time (ms)"):
    plt.figure(figsize=(7, 4))
    xs = [r[0] for r in rows]
    for i, (label, marker) in enumerate(zip(labels, "os^D"), 1):
        plt.plot(xs, [r[i] for r in rows], marker=marker, label=label)
    if log:
        plt.yscale("log")
        ylabel += ", log scale"
    plt.title(title)
    plt.xlabel(xlabel)
    plt.ylabel(ylabel)
    plt.grid(alpha=0.3)
    plt.legend()
    plt.tight_layout()
    plt.savefig(f"outputs/{name}.png", dpi=160)
    plt.close()


def bench_sorting():
    rows = []
    for n in (100, 500, 1000, 2000, 5000):
        ps = generate(20, n, 10, seed=n).parcels
        rows.append([n] + [measure(lambda f=f: f(ps, urgency_key))
                           for f in (merge_sort, quick_sort, insertion_sort)])
    write("sorting", ["parcels", "merge_ms", "quick_ms", "insertion_ms"], rows)
    chart("sorting", "Sorting parcels by urgency", "Number of parcels", rows,
          ["Merge sort", "Quick sort", "Insertion sort"], log=True)


def bench_knapsack():
    rows = []
    for n in (50, 100, 200, 400, 800):
        ps = generate(20, n, 10, seed=n).parcels
        rows.append([n, measure(lambda: knapsack(ps, 100)),
                     measure(lambda: knapsack(ps, 300))])
    write("knapsack", ["parcels", "W100_ms", "W300_ms"], rows)
    chart("knapsack", "0/1 knapsack DP: O(nW)", "Number of parcels", rows,
          ["Capacity 100 kg", "Capacity 300 kg"])
    quality = []
    for seed in range(1, 201):
        ps = generate(10, 20, 10, seed=seed).parcels
        best = knapsack(ps, 40)[1]
        quality.append(100 * greedy_pack(ps, 40)[1] / best)
    write("greedy_quality", ["trials", "mean_pct_of_optimal", "worst_pct", "greedy_optimal_count"],
          [[len(quality), statistics.mean(quality), min(quality),
            sum(q > 99.999 for q in quality)]])


def bench_routing():
    rows = []
    for v in (50, 100, 200, 400, 800):
        ds = generate(v, 1, 10, seed=v)
        g = build_graph(ds.nodes, ds.edges)
        dist = {}
        stops = random.Random(v).sample(ds.nodes[1:], 30)
        for s in ["DEPOT", *stops]:
            dist[s] = dijkstra(g, s)[0]
        nn = nearest_neighbor_tour("DEPOT", stops, dist)
        rows.append([v, measure(lambda: dijkstra(g, "DEPOT")),
                     measure(lambda: [dijkstra(g, s) for s in ["DEPOT", *stops]]),
                     measure(lambda: nearest_neighbor_tour("DEPOT", stops, dist)),
                     measure(lambda: two_opt(nn, dist))])
    write("routing", ["delivery_points", "dijkstra_1_ms", "dijkstra_31_ms",
                      "nn_30_stops_ms", "two_opt_30_stops_ms"], rows)
    chart("routing", "Routing steps (30 stops)", "Delivery points in graph", rows,
          ["Dijkstra (1 source)", "Dijkstra (31 sources)", "Nearest neighbour", "2-opt"],
          log=True)


def bench_tsp_quality():
    rows = []
    for k in range(4, 10):
        gaps_nn, gaps_opt, t_nn, t_ex = [], [], [], []
        for seed in range(20):
            ds = generate(k, 1, 10, seed=1000 * k + seed)
            g = build_graph(ds.nodes, ds.edges)
            dist = {n: dijkstra(g, n)[0] for n in g}
            stops = ds.nodes[1:]
            start = time.perf_counter()
            nn = nearest_neighbor_tour("DEPOT", stops, dist)
            t_nn.append((time.perf_counter() - start) * 1000)
            start = time.perf_counter()
            exact = brute_force_tour("DEPOT", stops, dist)
            t_ex.append((time.perf_counter() - start) * 1000)
            best = tour_length(exact, dist)
            gaps_nn.append(100 * (tour_length(nn, dist) / best - 1))
            gaps_opt.append(100 * (tour_length(two_opt(nn, dist), dist) / best - 1))
        rows.append([k, statistics.median(t_nn), statistics.median(t_ex),
                     statistics.mean(gaps_nn), max(gaps_nn), statistics.mean(gaps_opt)])
    write("tsp_quality", ["stops", "nn_ms", "exact_ms", "nn_mean_gap_pct",
                          "nn_max_gap_pct", "two_opt_mean_gap_pct"], rows)
    chart("tsp_time", "Heuristic vs exact TSP", "Number of stops",
          [r[:3] for r in rows], ["Nearest neighbour", "Brute force"], log=True)
    chart("tsp_gap", "Average extra distance over optimal (20 graphs each)",
          "Number of stops", [[r[0], r[3], r[5]] for r in rows],
          ["Nearest neighbour", "NN + 2-opt"], ylabel="Gap (%)")


def bench_pipeline():
    sizes = [("T1", 10, 20, 40), ("T2", 50, 100, 100),
             ("T3", 200, 400, 200), ("T4", 500, 1000, 300)]
    rows = []
    for name, v, n, cap in sizes:
        ds = generate(v, n, cap, seed=v)
        runs = [plan(ds, optimise=True)["times_ms"] for _ in range(REPEATS)]
        med = {k: statistics.median(r[k] for r in runs) for k in runs[0]}
        rows.append([name, v, n, cap, med["sorting"], med["knapsack DP"], med["Dijkstra"],
                     med["nearest-neighbour TSP"], med["2-opt"]])
    steps = ["Sorting", "Knapsack DP", "Dijkstra", "NN TSP", "2-opt"]
    write("pipeline", ["dataset", "points", "parcels", "capacity",
                       *[s + " ms" for s in steps]], rows)
    plt.figure(figsize=(7, 4))
    width = 0.16
    for i, step in enumerate(steps):
        plt.bar([x + (i - 2) * width for x in range(len(rows))],
                [r[4 + i] for r in rows], width, label=step)
    plt.xticks(range(len(rows)), [f"{r[0]}\n{r[1]} points\n{r[2]} parcels" for r in rows])
    plt.yscale("log")
    plt.ylabel("Median time (ms), log scale")
    plt.title("Runtime of major pipeline steps")
    plt.grid(axis="y", alpha=0.3)
    plt.legend(ncol=3, fontsize=8)
    plt.tight_layout()
    plt.savefig("outputs/pipeline.png", dpi=160)
    plt.close()


if __name__ == "__main__":
    for job in (bench_sorting, bench_knapsack, bench_routing, bench_tsp_quality, bench_pipeline):
        job()
        print("done:", job.__name__)
