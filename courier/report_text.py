"""Plain-text rendering of a delivery plan."""
from .graph import INF, path_to
from .knapsack import greedy_pack, score


def table(headers, rows):
    rows = [[str(c) for c in r] for r in rows]
    widths = [max(len(r[i]) for r in [headers, *rows]) for i in range(len(headers))]
    line = lambda r: "  ".join(c.ljust(w) for c, w in zip(r, widths)).rstrip()
    return "\n".join([line(headers), line(["-" * w for w in widths]), *map(line, rows)])


def sorted_section(r, limit=20):
    rows = [(i, p.pid, p.destination, p.weight, p.value, p.priority, p.deadline)
            for i, p in enumerate(r["sorted"][:limit], 1)]
    out = table(["#", "Parcel", "Dest", "Kg", "Value", "Prio", "Deadline"], rows)
    if len(r["sorted"]) > limit:
        out += f"\n... {len(r['sorted']) - limit} more"
    return out


def packing_section(r, capacity):
    _, greedy = greedy_pack(r["dp_parcels"], capacity)
    rows = [(p.pid, p.destination, p.weight, score(p)) for p in r["selected"]]
    return "\n".join([
        table(["Parcel", "Dest", "Kg", "Score"], rows),
        f"Load: {r['load']}/{capacity} kg | DP score: {r['best_score']} | "
        f"greedy baseline: {greedy}",
        "Left for next trip: " + (", ".join(p.pid for p in r["left_behind"]) or "none"),
        "Unreachable: " + (", ".join(p.pid for p in r["unreachable"]) or "none"),
        "Loading order (first loaded -> last): "
        + ", ".join(p.pid for p in r["load_order"]),
    ])


def dp_section(r, rows_shown=8):
    """Selected rows/columns of the DP table (the full table can be huge)."""
    dp = r["dp"]
    cap = len(dp[0]) - 1
    cols = sorted({round(cap * i / 8) for i in range(9)})
    idx = sorted({round((len(dp) - 1) * i / rows_shown) for i in range(rows_shown + 1)})
    rows = [[f"{i} ({r['dp_parcels'][i - 1].pid})" if i else "0 (none)",
             *[dp[i][w] for w in cols]] for i in idx]
    return table(["items \\ kg", *map(str, cols)], rows)


def shortest_path_section(r, depot):
    dist, parent = r["runs"][depot]
    rows = [(s, f"{dist[s]:.2f}", " -> ".join(path_to(parent, depot, s)))
            for s in r["stops"] if dist[s] < INF]
    return table(["Stop", "Km", "Shortest path from depot"], rows)


def route_section(r):
    rows = [(i, l["from"], l["to"], f"{l['km']:.2f}", f"{l['eta']:.0f}",
             " -> ".join(l["path"])) for i, l in enumerate(r["legs"], 1)]
    return "\n".join([
        "Visit order: " + " -> ".join(r["route"]),
        table(["Leg", "From", "To", "Km", "ETA(min)", "Road path"], rows),
        f"Total route length: {r['length']:.2f} km",
    ])


def delivery_section(r):
    rows = [(d["parcel"].pid, d["parcel"].destination, f"{d['eta']:.0f}",
             d["parcel"].deadline, "on time" if d["on_time"] else "LATE")
            for d in r["deliveries"]]
    late = sum(not d["on_time"] for d in r["deliveries"])
    return table(["Parcel", "Dest", "ETA", "Deadline", "Status"], rows) + \
        f"\nLate deliveries: {late} of {len(rows)}"


def timing_section(r):
    return table(["Step", "Time (ms)"],
                 [(k, f"{v:.3f}") for k, v in r["times_ms"].items()])


def full_report(ds, r):
    parts = [
        ("PARCELS BY URGENCY (merge sort)", sorted_section(r)),
        ("PACKING PLAN (0/1 knapsack)", packing_section(r, ds.capacity)),
        ("DP TABLE SAMPLE", dp_section(r)),
        ("SHORTEST PATHS (Dijkstra)", shortest_path_section(r, ds.depot)),
        ("DELIVERY ROUTE", route_section(r)),
        ("DELIVERY STATUS", delivery_section(r)),
        ("RUNTIME", timing_section(r)),
    ]
    return "\n\n".join(f"=== {title} ===\n{body}" for title, body in parts)
