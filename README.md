# Intelligent Courier Planning System

DAA capstone by Dishu Yadav (2501730126).

Given parcels and delivery points, the program picks the best parcels for one
trip, builds a delivery route and prints a packing plan.

| Step | Technique | Complexity |
|------|-----------|------------|
| Prioritise parcels | Merge sort | O(n log n) |
| Fill the van | 0/1 knapsack (dynamic programming) | O(nW) |
| Shortest paths | Dijkstra with binary heap | O((V+E) log V) per source |
| Visit order | Nearest-neighbour TSP approximation | O(k^2) |
| Optional improvement | 2-opt | O(k^2) per pass |

## Execution steps
Requires Python 3.9+. The planner itself uses only the standard library.

```bash
pip install -r requirements.txt          # for charts and the PDF
python make_data.py                      # recreate sample datasets
python main.py data/small.json           # run the planner
python main.py data/medium.json --two-opt --save outputs/medium_run.txt
python main.py data/small.json --capacity 40
python -m unittest -v                    # tests
python benchmark.py                      # runtime CSVs and charts
python build_report.py                   # rebuild the PDF report
```

## Layout
- `courier/` source code
- `data/` sample datasets (small, medium, large)
- `tests/` correctness tests
- `outputs/` run traces, benchmark CSVs and charts
- `screenshots/` screenshots of your own runs
- `report/` final report (PDF)

## Dataset format
`depot`, `capacity` (kg), `nodes`, `edges` as `[from, to, km]` (two-way roads)
and `parcels` with `pid`, `destination`, `weight` (whole kg), `value`,
`priority` (1 = urgent) and `deadline` (minutes after start).

## Limitations
One vehicle and one trip. Deadlines drive parcel ordering and are reported,
but the route is built on distance only, so deliveries can be late.
