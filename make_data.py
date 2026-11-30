"""Regenerate the sample datasets (fixed seeds, so results are reproducible)."""
from courier.models import Dataset, Parcel, generate, save

NODES = ["DEPOT", "A", "B", "C", "D", "E", "F", "G"]
EDGES = [["DEPOT", "A", 4], ["DEPOT", "B", 2], ["A", "B", 1], ["A", "C", 5],
         ["B", "D", 8], ["C", "D", 2], ["C", "E", 6], ["D", "E", 3],
         ["D", "F", 6], ["E", "G", 4], ["F", "G", 2], ["B", "F", 12]]
# id, destination, kg, value, priority, deadline
ROWS = [("P01", "A", 5, 120, 2, 60), ("P02", "C", 8, 200, 1, 45),
        ("P03", "E", 3, 90, 3, 180), ("P04", "G", 7, 160, 2, 120),
        ("P05", "D", 4, 150, 1, 60), ("P06", "F", 6, 100, 3, 240),
        ("P07", "B", 2, 60, 2, 30), ("P08", "E", 9, 210, 2, 150),
        ("P09", "A", 1, 40, 3, 90), ("P10", "G", 5, 130, 1, 90)]

if __name__ == "__main__":
    save(Dataset("DEPOT", 25, NODES, EDGES, [Parcel(*r) for r in ROWS]), "data/small.json")
    save(generate(40, 60, 100, seed=7), "data/medium.json")
    save(generate(300, 500, 300, seed=11), "data/large.json")
    print("Datasets written to data/")
