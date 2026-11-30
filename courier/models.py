"""Data model, dataset loading/saving and random dataset generation."""
import json
import math
import random
from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class Parcel:
    pid: str
    destination: str
    weight: int      # whole kilograms (integer weights are needed by the DP table)
    value: int       # delivery benefit, e.g. fee in rupees
    priority: int    # 1 = most urgent, 3 = least urgent
    deadline: int    # minutes after the trip starts


@dataclass
class Dataset:
    depot: str
    capacity: int
    nodes: list
    edges: list      # [u, v, distance_km], undirected roads
    parcels: list


def validate(ds):
    """Raise ValueError if the dataset cannot be planned correctly."""
    nodes = set(ds.nodes)
    if ds.depot not in nodes:
        raise ValueError("depot is not a graph node")
    if not isinstance(ds.capacity, int) or ds.capacity < 0:
        raise ValueError("capacity must be a non-negative integer")
    for u, v, d in ds.edges:
        if u not in nodes or v not in nodes:
            raise ValueError(f"edge {u}-{v} uses an unknown node")
        if d < 0:
            raise ValueError("Dijkstra needs non-negative distances")
    ids = set()
    for p in ds.parcels:
        if p.pid in ids:
            raise ValueError(f"duplicate parcel id {p.pid}")
        ids.add(p.pid)
        if p.destination not in nodes:
            raise ValueError(f"{p.pid}: unknown destination {p.destination}")
        if not isinstance(p.weight, int) or p.weight <= 0:
            raise ValueError(f"{p.pid}: weight must be a positive integer")
        if p.value < 0 or p.priority not in (1, 2, 3):
            raise ValueError(f"{p.pid}: invalid value or priority")


def load(path):
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)
    ds = Dataset(raw["depot"], raw["capacity"], raw["nodes"], raw["edges"],
                 [Parcel(**p) for p in raw["parcels"]])
    validate(ds)
    return ds


def save(ds, path):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(asdict(ds), f, indent=1)


def generate(n_points, n_parcels, capacity, seed=42):
    """Random but reproducible city: points on a 20 km x 20 km grid."""
    rng = random.Random(seed)
    nodes = ["DEPOT"] + [f"C{i}" for i in range(1, n_points + 1)]
    pos = {n: (rng.uniform(0, 20), rng.uniform(0, 20)) for n in nodes}
    edges, seen = [], set()

    def connect(u, v):
        key = tuple(sorted((u, v)))
        if u != v and key not in seen:
            seen.add(key)
            # roads are 10-40% longer than the straight line
            length = math.dist(pos[u], pos[v]) * rng.uniform(1.1, 1.4)
            edges.append([u, v, round(length, 2)])

    for i in range(1, len(nodes)):               # spanning tree => connected
        connect(nodes[i], min(nodes[:i], key=lambda m: math.dist(pos[nodes[i]], pos[m])))
    for u in nodes:                              # extra roads to 3 neighbours
        for v in sorted(nodes, key=lambda m: math.dist(pos[u], pos[m]))[1:4]:
            connect(u, v)

    parcels = []
    for i in range(1, n_parcels + 1):
        priority = rng.randint(1, 3)
        parcels.append(Parcel(f"P{i:04d}", rng.choice(nodes[1:]), rng.randint(1, 12),
                              rng.randint(40, 200) + (3 - priority) * 50,
                              priority, rng.randrange(30, 481, 15)))
    return Dataset("DEPOT", capacity, nodes, edges, parcels)
