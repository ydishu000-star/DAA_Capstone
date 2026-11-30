"""Builds report/DAA_Capstone_Report.pdf from live runs and benchmark CSVs."""
import csv
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader
from reportlab.platypus import (CondPageBreak, Image, KeepTogether, PageBreak, Paragraph, Preformatted,
                                SimpleDocTemplate, Spacer, Table, TableStyle)

from courier.models import load
from courier.planner import plan
from courier import report_text as rt

S = getSampleStyleSheet()
S["BodyText"].fontSize, S["BodyText"].leading = 10, 14
S["Code"].fontSize, S["Code"].leading, S["Code"].leftIndent = 7.4, 9.2, 0
WIDTH = A4[0] - 4 * cm
story = []


def H(text, level=1):
    story.append(Paragraph(text, S[f"Heading{level}"]))


def P(text):
    story.append(Paragraph(text, S["BodyText"]))
    story.append(Spacer(1, 5))


def code(text):
    box = Table([[Preformatted(text, S["Code"], maxLineLength=104)]], colWidths=[WIDTH])
    box.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f3f4f6"))]))
    # one-cell tables cannot split across pages, so split long traces
    lines = text.split("\n")
    if len(lines) > 60:
        story.append(Preformatted(text, S["Code"], maxLineLength=104))
    else:
        story.append(box)
    story.append(Spacer(1, 8))


def grid(rows, widths):
    cells = [[Paragraph(escape(str(c)), S["BodyText"]) for c in r] for r in rows]
    t = Table(cells, colWidths=[w * WIDTH for w in widths], repeatRows=1)
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                           ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dbe6fb")),
                           ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    story.append(t)
    story.append(Spacer(1, 8))


def picture(name):
    path = f"outputs/{name}.png"
    w, h = ImageReader(path).getSize()
    story.append(Image(path, width=WIDTH, height=WIDTH * h / w))
    story.append(Spacer(1, 8))


def read(name):
    with open(f"outputs/{name}.csv", encoding="utf-8") as f:
        return list(csv.reader(f))


def fmt(rows, digits=3):
    out = [rows[0]]
    for r in rows[1:]:
        out.append([f"{float(c):.{digits}f}" if "." in c else c for c in r])
    return out


small = load("data/small.json")
rs = plan(small)
medium = load("data/medium.json")
rm, rm2 = plan(medium), plan(medium, optimise=True)
large = load("data/large.json")
rl = plan(large, optimise=True)

story.append(Spacer(1, 3 * cm))
story.append(Paragraph("Intelligent Courier Planning System", S["Title"]))
P("<para align='center'>Design and Analysis of Algorithms: Capstone Project<br/>"
  "<b>Dishu Yadav</b>, Roll No. 2501730126</para>")
story.append(Spacer(1, 1 * cm))
grid([["Phase", "Title", "Section"],
      ["1", "Courier Problem Design and Planning", "1"],
      ["2", "Package Prioritization and Box Filling", "2"],
      ["3", "Route Maker and Graph Processing", "3"],
      ["4", "Performance Testing and Optimization", "4"],
      ["5", "Final Report and Demonstration", "5"]], [0.15, 0.65, 0.2])
story.append(PageBreak())

H("1. Courier Problem Design and Planning")
H("Problem statement", 2)
P("A courier has one van with weight capacity W, a depot, a road network and n parcels. "
  "Choose the parcels for one trip so that total priority-weighted benefit is maximum "
  "without exceeding W, then visit their delivery points and return to the depot by a "
  "short route. Output an ordered route, delivery status and a packing plan.")
H("Data design", 2)
grid([["Item", "Fields / format", "Rule"],
      ["Parcel", "pid, destination, weight, value, priority, deadline",
       "weight is a positive integer (kg); priority 1, 2 or 3; deadline in minutes"],
      ["Delivery points", "list of node names, one is the depot", "destination must be a node"],
      ["Roads", "[u, v, km], stored as an adjacency list", "two-way, non-negative distance"],
      ["Benefit", "value x multiplier (priority 1: 3, 2: 2, 3: 1)", "used as knapsack score"]],
     [0.2, 0.45, 0.35])
H("System design", 2)
code("parcels + road graph (JSON)\n"
     "        |  validate input\n"
     "        v\n"
     "[Merge sort]          parcels ordered by deadline, then priority\n"
     "        v\n"
     "[Dijkstra from depot] remove parcels that cannot be reached\n"
     "        v\n"
     "[0/1 Knapsack DP]     best set of parcels within capacity W\n"
     "        v\n"
     "[Dijkstra per stop]   distance matrix between depot and chosen stops\n"
     "        v\n"
     "[Nearest neighbour]   visit order  ->  [2-opt, optional]\n"
     "        v\n"
     "ordered route + ETAs + packing / loading plan")
H("Algorithm selection", 2)
grid([["Need", "Chosen", "Reason", "Time / space"],
      ["Sort parcels", "Merge sort", "Stable; guaranteed O(n log n)", "O(n log n) / O(n)"],
      ["Select parcels", "0/1 knapsack DP", "Parcels cannot be split; greedy is not optimal",
       "O(nW) / O(nW)"],
      ["Shortest paths", "Dijkstra (heap)", "Non-negative road lengths",
       "O((V+E) log V) / O(V+E)"],
      ["Route", "Nearest neighbour", "Exact TSP is factorial; this is fast", "O(k^2) / O(k)"],
      ["Improve route", "2-opt", "Removes inefficient segment orderings", "O(k^2) per pass / O(k)"]],
     [0.19, 0.2, 0.36, 0.25])
P("O(nW) is pseudo-polynomial: it grows with the numeric value of the capacity. "
  "Nearest neighbour is a heuristic with no constant-factor guarantee.")

story.append(PageBreak())
H("2. Package Prioritization and Box Filling")
H("Sample input: 10 parcels, capacity 25 kg, sorted by urgency", 2)
code(rt.sorted_section(rs))
H("Knapsack recurrence", 2)
code("dp[0][w] = 0\n"
     "dp[i][w] = dp[i-1][w]                                          if weight_i > w\n"
     "dp[i][w] = max(dp[i-1][w], score_i + dp[i-1][w - weight_i])    otherwise")
P("The selected parcels are recovered by tracing back from dp[n][W]: if dp[i][w] differs "
  "from dp[i-1][w], parcel i was taken and w is reduced by its weight.")
H("DP table evidence (selected rows and capacities)", 2)
code(rt.dp_section(rs))
H("Selected parcels and packing plan", 2)
code(rt.packing_section(rs, small.capacity))
P("The loading order is the reverse of the delivery order, so the parcel needed first "
  "is nearest the door. On this small input the greedy score-per-kg baseline matches the "
  f"DP. On the medium dataset the DP scores {rm['best_score']} while greedy does not do "
  "as well, as Figure 4 in section 5 shows.")

story.append(PageBreak())
H("3. Route Maker and Graph Processing")
H("Graph representation (adjacency list, km)", 2)
adj = {n: [] for n in small.nodes}
for u, v, d in small.edges:
    adj[u].append(f"{v}:{d}")
    adj[v].append(f"{u}:{d}")
code("\n".join(f"{n:6s} -> {', '.join(a)}" for n, a in adj.items()))
H("Dijkstra shortest paths from the depot", 2)
code(rt.shortest_path_section(rs, small.depot))
H("Final route (nearest neighbour)", 2)
code(rt.route_section(rs))
P("Route length = " + " + ".join(f"{l['km']:g}" for l in rs["legs"]) +
  f" = <b>{rs['length']:g} km</b>. ETAs assume 30 km/h and 5 minutes of service per stop. "
  "A road path may pass through a point that has no parcel in this trip.")
H("Delivery status", 2)
code(rt.delivery_section(rs))

story.append(PageBreak())
H("4. Performance Testing and Optimization")
H("Correctness tests", 2)
grid([["Test", "Checked against"],
      ["Merge, quick, insertion sort", "Python sorted() on random lists; stability of merge sort"],
      ["Knapsack DP", "Exhaustive search on 100 random cases"],
      ["Dijkstra distances and paths", "Floyd-Warshall on 10 random graphs"],
      ["Routes", "Valid closed tour, never below the brute-force optimum, 2-opt never worse"],
      ["Edge cases", "Zero capacity, no parcels, unreachable point, invalid input"]], [0.4, 0.6])
with open("outputs/test_run.txt", encoding="utf-8") as f:
    log = f.read().replace("tests.test_courier.", "")
code(log.strip())
P("Timings below are medians of 5 runs (TSP comparison: median over 20 graphs). "
  "They depend on the machine, so a rerun will give different values.")
H("Sorting", 2)
grid(fmt(read("sorting")), [0.25] * 4)
picture("sorting")
P("Merge and quick sort grow roughly as n log n and stay close. Insertion sort grows "
  "quadratically and becomes far slower. Merge sort is kept for its stability and "
  "worst-case guarantee.")
H("Knapsack dynamic programming", 2)
grid(fmt(read("knapsack")), [0.34, 0.33, 0.33])
picture("knapsack")
P("Time rises about linearly with the number of parcels and with capacity, matching O(nW).")
g = read("greedy_quality")[1]
P(f"Across {g[0]} random cases the greedy baseline reached {float(g[1]):.2f}% of the optimal "
  f"score on average and {float(g[2]):.2f}% in the worst case. It was optimal in {g[3]} cases.")
H("Graph and route steps", 2)
grid([["Points", "Dijkstra x1 (ms)", "Dijkstra x31 (ms)", "NN (ms)", "2-opt (ms)"],
      *fmt(read("routing"))[1:]], [0.2] * 5)
picture("routing")
P("Dijkstra cost grows with graph size. The TSP steps depend on the number of stops "
  "(fixed at 30 here), not on the size of the graph.")
H("Nearest neighbour against the exact optimum", 2)
grid([["Stops", "NN (ms)", "Exact (ms)", "NN mean gap %", "NN max gap %", "2-opt mean gap %"],
      *fmt(read("tsp_quality"), 3)[1:]], [0.1, 0.16, 0.17, 0.19, 0.18, 0.2])
picture("tsp_time")
picture("tsp_gap")
P("Brute force grows factorially. Nearest neighbour stays very fast but gives longer "
  "tours; 2-opt closes most of that gap on these small graphs.")
story.append(PageBreak())
H("Comparison of major pipeline steps", 2)
grid([["Data", "Points", "Parcels", "W", "Sort", "DP", "Dijkstra", "NN", "2-opt"],
      *fmt(read("pipeline"), 2)[1:]],
     [0.14, 0.11, 0.12, 0.08, 0.1, 0.1, 0.15, 0.09, 0.11])
picture("pipeline")
P("All times are in ms. The DP and the repeated Dijkstra runs are the costliest steps "
  "on larger inputs.")
H("Future optimizations", 2)
for item in [
    "Use a one-dimensional DP array for the score, plus compact decision bits, to cut memory.",
    "Stop each Dijkstra run once all chosen stops are settled, or cache runs between trips.",
    "Build time windows into the route (for example insertion heuristics) to reduce late deliveries.",
    "Extend to several vehicles and trips (vehicle routing problem).",
    "Add volume as a second packing constraint and use Or-opt moves after 2-opt."]:
    P("• " + item)

story.append(PageBreak())
H("5. Final Report and Demonstration")
H("Screenshots from execution", 2)
P("Captured in Windows PowerShell.")
SHOTS = [
    ("01_small_parcels_packing", "small dataset: sorted parcels, packing plan and DP table"),
    ("02_small_route_status", "small dataset: shortest paths, route, delivery status and runtime"),
    ("03_medium_parcels", "medium dataset with --two-opt: parcels sorted by urgency"),
    ("04_medium_packing", "medium dataset: packing plan, DP score 12607, greedy 12577"),
    ("05_medium_dp_dijkstra", "medium dataset: DP table sample and Dijkstra shortest paths"),
    ("06_medium_route", "medium dataset: delivery route, 102.22 km"),
    ("07_medium_status_runtime", "medium dataset: delivery status (8 of 27 late) and runtime"),
    ("08_unit_tests", "unit tests: all 10 passed"),
    ("09_execution_command", "PowerShell command used to run the project") ]
for number, (name, caption) in enumerate(SHOTS, 1):
    path = f"screenshots/{name}.jpg"
    w, h = ImageReader(path).getSize()
    scale = min(WIDTH / w, 11 * cm / h)
    story.append(KeepTogether([
        Image(path, width=w * scale, height=h * scale), Spacer(1, 3),
        Paragraph(f"<i>Figure {number}: {caption}</i>", S["BodyText"]), Spacer(1, 10)]))

H("Results", 2)
rows = [["Dataset", "Points / parcels", "Load (kg)", "Stops", "NN km", "Final km", "Late"]]
for name, ds, r in (("small", small, rs), ("medium + 2-opt", medium, rm2),
                    ("large + 2-opt", large, rl)):
    rows.append([name, f"{len(ds.nodes) - 1} / {len(ds.parcels)}",
                 f"{r['load']}/{ds.capacity}", len(r["stops"]), f"{r['nn_length']:.2f}",
                 f"{r['length']:.2f}",
                 f"{sum(not d['on_time'] for d in r['deliveries'])}/{len(r['deliveries'])}"])
grid(rows, [0.2, 0.18, 0.14, 0.1, 0.13, 0.13, 0.12])
late = lambda r: sum(not d["on_time"] for d in r["deliveries"])
P("The system fills the van to the best achievable score and returns a complete closed "
  f"route. On the medium dataset, late deliveries are {late(rm)} without 2-opt and "
  f"{late(rm2)} with it. The larger datasets have many late deliveries because the route "
  "minimises distance and does not enforce deadlines.")
H("Limitations", 2)
P("One vehicle and one trip; constant speed and service time; weight is the only packing "
  "limit; the route is approximate; all datasets are synthetic.")
story.append(CondPageBreak(5 * cm))
H("Execution steps", 2)
code("pip install -r requirements.txt\npython make_data.py\n"
     "python main.py data/small.json\npython -m unittest -v\n"
     "python benchmark.py\npython build_report.py")
H("Conclusion", 2)
P("Sorting, dynamic programming, shortest paths and approximation work as one pipeline. "
  "Exact methods are used where they are affordable (knapsack, shortest paths) and a "
  "heuristic is used where exact search grows factorially (route order).")


def footer(c, doc):
    c.setFont("Helvetica", 8)
    c.drawString(2 * cm, 1.2 * cm, "Dishu Yadav | 2501730126 | DAA Capstone")
    c.drawRightString(A4[0] - 2 * cm, 1.2 * cm, str(doc.page))


SimpleDocTemplate("report/DAA_Capstone_Report.pdf", pagesize=A4, leftMargin=2 * cm,
                  rightMargin=2 * cm, topMargin=1.8 * cm, bottomMargin=2 * cm,
                  title="DAA Capstone - Courier Planning", author="Dishu Yadav"
                  ).build(story, onFirstPage=footer, onLaterPages=footer)
print("report/DAA_Capstone_Report.pdf written")
