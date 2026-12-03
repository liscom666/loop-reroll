"""Benchmark: instruction count before and after loop rerolling."""

import argparse
import csv
import os

from ir import make_unrolled_loop
from reroll import reroll_function


def axpy_body(i):
    """A round of a vector AXPY-like computation."""
    return [
        ("load", "a+%d" % i, "A", i),
        ("load", "b+%d" % i, "B", i),
        ("mul", "p+%d" % i, "a+%d" % i, "x"),
        ("add", "y+%d" % i, "b+%d" % i, "p+%d" % i),
    ]


def dot_body(i):
    return [
        ("load", "a+%d" % i, "A", i),
        ("load", "b+%d" % i, "B", i),
        ("mul", "p+%d" % i, "a+%d" % i, "b+%d" % i),
    ]


def simple_body(i):
    return [
        ("add", "s+%d" % i, "s", "one"),
    ]


CASES = [
    ("axpy", make_unrolled_loop("axpy", 16, axpy_body)),
    ("dot", make_unrolled_loop("dot", 32, dot_body)),
    ("accumulate", make_unrolled_loop("accumulate", 8, simple_body)),
]


def collect():
    rows = []
    for name, fn in CASES:
        new_fn, info = reroll_function(fn)
        before = info.get("original_insts", fn.instruction_count())
        after = info.get("new_insts", new_fn.instruction_count())
        rows.append({
            "case": name,
            "before": before,
            "after": after,
            "reduction_pct": round(100.0 * (before - after) / before, 1),
            "rounds": info.get("repetitions", 0),
            "round_length": info.get("round_length", 0),
        })
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=os.path.join(os.path.dirname(__file__), "results.csv"),
                        help="CSV path for the recorded results")
    args = parser.parse_args()

    rows = collect()
    header = "%-14s %8s %8s %9s %8s"
    print("=== Loop rerolling results ===")
    print(header % ("case", "before", "after", "reduction", "rounds"))
    print("-" * 52)
    total_before = total_after = 0
    for r in rows:
        total_before += r["before"]
        total_after += r["after"]
        print(header % (r["case"], r["before"], r["after"],
                        "%.1f%%" % r["reduction_pct"], r["rounds"]))

    print("-" * 52)
    print(header % ("TOTAL", total_before, total_after,
                    "%.1f%%" % (100.0 * (total_before - total_after) / total_before), ""))

    with open(args.out, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print("\nResults written to", args.out)


if __name__ == "__main__":
    main()
