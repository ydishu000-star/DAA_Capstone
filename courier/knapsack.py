"""0/1 knapsack: choose the most beneficial parcels for one trip."""

# Urgent parcels get a bonus multiplier on their value.
PRIORITY_WEIGHT = {1: 3, 2: 2, 3: 1}


def score(p):
    return p.value * PRIORITY_WEIGHT[p.priority]


def knapsack(parcels, capacity):
    """Bottom-up DP. dp[i][w] = best score using first i parcels, load <= w.

    Time O(nW), space O(nW). Returns (selected_parcels, best_score, dp_table).
    """
    n = len(parcels)
    dp = [[0] * (capacity + 1) for _ in range(n + 1)]
    for i, p in enumerate(parcels, 1):
        s, wt = score(p), p.weight
        prev, row = dp[i - 1], dp[i]
        for w in range(capacity + 1):
            row[w] = prev[w]                       # skip parcel i
            if wt <= w and prev[w - wt] + s > row[w]:
                row[w] = prev[w - wt] + s          # take parcel i
    chosen, w = [], capacity
    for i in range(n, 0, -1):                      # trace back the choices
        if dp[i][w] != dp[i - 1][w]:
            chosen.append(parcels[i - 1])
            w -= parcels[i - 1].weight
    return chosen[::-1], dp[n][capacity], dp


def greedy_pack(parcels, capacity):
    """Baseline for comparison: best score-per-kg first (not always optimal)."""
    chosen, load, total = [], 0, 0
    for p in sorted(parcels, key=lambda q: score(q) / q.weight, reverse=True):
        if load + p.weight <= capacity:
            chosen.append(p)
            load += p.weight
            total += score(p)
    return chosen, total
