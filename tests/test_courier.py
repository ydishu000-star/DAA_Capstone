import random
import unittest
from itertools import combinations

from courier.graph import (INF, brute_force_tour, build_graph, dijkstra,
                           nearest_neighbor_tour, path_to, tour_length, two_opt)
from courier.knapsack import knapsack, score
from courier.models import Dataset, Parcel, generate, validate
from courier.planner import plan
from courier.sorting import insertion_sort, merge_sort, quick_sort, urgency_key


def parcel(pid="P1", dest="A", weight=1, value=10, priority=2, deadline=60):
    return Parcel(pid, dest, weight, value, priority, deadline)


def floyd_warshall(g):
    d = {u: {v: 0 if u == v else g[u].get(v, INF) for v in g} for u in g}
    for k in g:
        for i in g:
            for j in g:
                d[i][j] = min(d[i][j], d[i][k] + d[k][j])
    return d


class SortingTests(unittest.TestCase):
    def test_against_builtin(self):
        rng = random.Random(1)
        for n in (0, 1, 2, 10, 500):
            data = [rng.randint(-20, 20) for _ in range(n)]
            for algo in (merge_sort, quick_sort, insertion_sort):
                self.assertEqual(algo(data), sorted(data), algo.__name__)

    def test_merge_sort_is_stable(self):
        data = [(2, "a"), (1, "b"), (2, "c"), (1, "d")]
        self.assertEqual(merge_sort(data, lambda x: x[0]),
                         [(1, "b"), (1, "d"), (2, "a"), (2, "c")])

    def test_urgency_order(self):
        ps = [parcel("X", deadline=90), parcel("Y", priority=3, deadline=30),
              parcel("Z", priority=1, deadline=30)]
        self.assertEqual([p.pid for p in merge_sort(ps, urgency_key)], ["Z", "Y", "X"])


class KnapsackTests(unittest.TestCase):
    def test_matches_brute_force(self):
        rng = random.Random(2)
        for _ in range(100):
            ps = [parcel(f"P{i}", weight=rng.randint(1, 9), value=rng.randint(1, 99),
                         priority=rng.randint(1, 3)) for i in range(rng.randint(0, 9))]
            cap = rng.randint(0, 30)
            best = max(sum(map(score, c)) for k in range(len(ps) + 1)
                       for c in combinations(ps, k) if sum(p.weight for p in c) <= cap)
            chosen, got, _ = knapsack(ps, cap)
            self.assertEqual(got, best)
            self.assertEqual(sum(map(score, chosen)), best)
            self.assertLessEqual(sum(p.weight for p in chosen), cap)


class GraphTests(unittest.TestCase):
    def test_dijkstra_matches_floyd_warshall(self):
        for seed in range(10):
            ds = generate(15, 1, 10, seed=seed)
            g = build_graph(ds.nodes, ds.edges)
            ref = floyd_warshall(g)
            for s in g:
                dist, parent = dijkstra(g, s)
                for t in g:
                    self.assertAlmostEqual(dist[t], ref[s][t])
                    path = path_to(parent, s, t)
                    self.assertAlmostEqual(tour_length(path, g), dist[t])

    def test_routes_are_valid_and_not_below_optimum(self):
        for seed in range(25):
            ds = generate(7, 1, 10, seed=seed)
            g = build_graph(ds.nodes, ds.edges)
            dist = {n: dijkstra(g, n)[0] for n in g}
            stops = ds.nodes[1:]
            nn = nearest_neighbor_tour("DEPOT", stops, dist)
            improved = two_opt(nn, dist)
            exact = brute_force_tour("DEPOT", stops, dist)
            for tour in (nn, improved):
                self.assertEqual(tour[0], "DEPOT")
                self.assertEqual(tour[-1], "DEPOT")
                self.assertEqual(sorted(tour[1:-1]), sorted(stops))
                self.assertGreaterEqual(tour_length(tour, dist) + 1e-9,
                                        tour_length(exact, dist))
            self.assertLessEqual(tour_length(improved, dist),
                                 tour_length(nn, dist) + 1e-9)


class PlannerTests(unittest.TestCase):
    def test_end_to_end(self):
        ds = generate(30, 50, 80, seed=3)
        r = plan(ds)
        self.assertLessEqual(r["load"], 80)
        self.assertEqual({p.destination for p in r["selected"]}, set(r["route"][1:-1]))
        self.assertEqual(len(r["deliveries"]), len(r["selected"]))

    def test_zero_capacity_and_no_parcels(self):
        for parcels, cap in (([parcel()], 0), ([], 10)):
            r = plan(Dataset("D", cap, ["D", "A"], [["D", "A", 1]], parcels))
            self.assertEqual(r["route"], ["D"])
            self.assertEqual(r["length"], 0)

    def test_unreachable_parcel_is_not_packed(self):
        ds = Dataset("D", 10, ["D", "A", "Z"], [["D", "A", 1]],
                     [parcel("P1", "A"), parcel("P2", "Z", value=999)])
        r = plan(ds)
        self.assertEqual([p.pid for p in r["selected"]], ["P1"])
        self.assertEqual([p.pid for p in r["unreachable"]], ["P2"])

    def test_invalid_input_rejected(self):
        for bad in (Dataset("D", 5, ["D", "A"], [["D", "A", -1]], []),
                    Dataset("D", 5, ["D", "A"], [], [parcel(weight=0)]),
                    Dataset("D", 5, ["D", "A"], [], [parcel(), parcel()])):
            with self.assertRaises(ValueError):
                validate(bad)


if __name__ == "__main__":
    unittest.main()
