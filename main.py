"""Command line entry point:  python main.py data/small.json [--two-opt]"""
import argparse
import sys

from courier.models import load
from courier.planner import plan
from courier.report_text import full_report


def main():
    ap = argparse.ArgumentParser(description="Intelligent courier planning system")
    ap.add_argument("dataset", help="path to a dataset JSON file")
    ap.add_argument("--capacity", type=int, help="override van capacity (kg)")
    ap.add_argument("--two-opt", action="store_true", help="improve the route with 2-opt")
    ap.add_argument("--save", help="also write the output to this file")
    args = ap.parse_args()
    try:
        ds = load(args.dataset)
        if args.capacity is not None:
            ds.capacity = args.capacity
        text = full_report(ds, plan(ds, optimise=args.two_opt))
    except (OSError, KeyError, TypeError, ValueError) as err:
        sys.exit(f"Error: {err}")
    print(text)
    if args.save:
        with open(args.save, "w", encoding="utf-8") as f:
            f.write(text + "\n")


if __name__ == "__main__":
    main()
