"""Pearson correlation between alert metrics (temp, cpu, disk_errors).

Run from the repo root:   python correlation.py
Optional:                 python correlation.py data/opsgenie.db alerts

Pure Python (sqlite3 + math), so it needs no extra packages.

    r = sum((x - mean_x) * (y - mean_y))
        / ( sqrt(sum((x - mean_x)^2)) * sqrt(sum((y - mean_y)^2)) )
"""
import math
import sqlite3
import sys
from collections import defaultdict
from itertools import combinations

DB_PATH = sys.argv[1] if len(sys.argv) > 1 else "data/opsgenie.db"
TABLE = sys.argv[2] if len(sys.argv) > 2 else "alerts"


def pearson(x, y):
    """Pearson correlation coefficient of two equal-length lists."""
    n = len(x)
    if n < 3:
        return None
    mx, my = sum(x) / n, sum(y) / n
    num = sum((a - mx) * (b - my) for a, b in zip(x, y))
    den = math.sqrt(sum((a - mx) ** 2 for a in x)) * \
        math.sqrt(sum((b - my) ** 2 for b in y))
    return None if den == 0 else num / den


def strength(r):
    a = abs(r)
    if a >= 0.7:
        label = "strong"
    elif a >= 0.3:
        label = "moderate"
    else:
        label = "weak"
    return f"{label} {'positive' if r > 0 else 'negative'}"


def load_series(conn):
    """Return {metric_name: [values]} with values aligned row by row."""
    cols = [r[1] for r in conn.execute(f"PRAGMA table_info({TABLE})")]
    if not cols:
        sys.exit(f"Table '{TABLE}' not found in {DB_PATH}. "
                 f"Pass the right name: python correlation.py {DB_PATH} <table>")

    # Long format: one row per reading (server_id, metric, value, timestamp)
    if "metric" in cols and "value" in cols:
        rows = conn.execute(
            f"SELECT server_id, metric, value, "
            f"{'timestamp' if 'timestamp' in cols else 'NULL'} FROM {TABLE}"
        ).fetchall()
        by_key = defaultdict(dict)
        for server, metric, value, ts in rows:
            by_key[(server, ts)][metric] = value
        metrics = sorted({m for d in by_key.values() for m in d})
        complete = [d for d in by_key.values() if all(m in d for m in metrics)]
        basis = "readings that have every metric at the same timestamp"
        if len(complete) < 10:
            # timestamps do not line up: use the average per server instead
            sums = defaultdict(lambda: defaultdict(list))
            for server, metric, value, _ in rows:
                sums[server][metric].append(value)
            complete = [
                {m: sum(v[m]) / len(v[m]) for m in metrics}
                for v in sums.values() if all(m in v for m in metrics)
            ]
            basis = "per-server averages (timestamps did not line up)"
        print(f"Basis: {basis}; {len(complete)} data points\n")
        return {m: [d[m] for d in complete] for m in metrics}

    # Wide format: one column per metric
    numeric = {}
    for c in cols:
        if c.lower() in ("id", "server_id", "timestamp"):
            continue
        vals = [r[0] for r in conn.execute(f"SELECT {c} FROM {TABLE}")]
        if vals and all(isinstance(v, (int, float)) for v in vals):
            numeric[c] = vals
    print(f"Basis: numeric columns of '{TABLE}'; "
          f"{len(next(iter(numeric.values()), []))} rows\n")
    return numeric


def main():
    conn = sqlite3.connect(DB_PATH)
    series = load_series(conn)
    names = list(series)
    if len(names) < 2:
        sys.exit("Need at least two metrics to correlate.")

    print("Pairwise Pearson correlation (r):")
    for a, b in combinations(names, 2):
        r = pearson(series[a], series[b])
        if r is None:
            print(f"  {a:>12} vs {b:<12} not enough variation")
        else:
            print(f"  {a:>12} vs {b:<12} r = {r:+.3f}  ({strength(r)})")

    print("\nCorrelation matrix:")
    print(" " * 13 + "".join(f"{n:>13}" for n in names))
    for a in names:
        cells = []
        for b in names:
            r = 1.0 if a == b else pearson(series[a], series[b])
            cells.append(f"{r:>13.3f}" if r is not None else f"{'n/a':>13}")
        print(f"{a:>12} " + "".join(cells))


if __name__ == "__main__":
    main()