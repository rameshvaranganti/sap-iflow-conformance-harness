"""E4: time the harness, all seven checks per call, 1,000 repetitions per bundle after a warm-up.

    python experiments/benchmark_performance.py            # reference bundles (default)
    python experiments/benchmark_performance.py generated  # template-builder bundles

Writes results/performance_results.csv (appends one row per run).
"""
import csv
import json
import pathlib
import platform
import statistics
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from conformance_harness import Spec, check_bundle, load_bundle  # noqa: E402

SETS = {
    "reference": ROOT / "datasets" / "reference_bundles",
    "generated": ROOT / "datasets" / "generated_bundles" / "template_builder",
}
REPS = 1000
WARMUP = 50


def main():
    which = sys.argv[1] if len(sys.argv) > 1 else "reference"
    specs = json.loads((ROOT / "datasets" / "specifications" / "specs.json").read_text())
    work = [(load_bundle(SETS[which] / s["id"]), Spec(s["ingress"], s["target"])) for s in specs]
    sizes = [len(b.iflw.encode("utf-8")) for b, _ in work]

    for _ in range(WARMUP):
        for b, sp in work:
            check_bundle(b, sp)
    times = []
    for _ in range(REPS):
        for b, sp in work:
            t0 = time.perf_counter()
            check_bundle(b, sp)
            times.append((time.perf_counter() - t0) * 1000.0)

    times.sort()
    row = {
        "bundle_set": which,
        "bundles": len(work),
        "calls": len(times),
        "mean_ms": round(statistics.mean(times), 4),
        "median_ms": round(statistics.median(times), 4),
        "p95_ms": round(times[int(0.95 * len(times)) - 1], 4),
        "min_ms": round(times[0], 4),
        "max_ms": round(times[-1], 4),
        "sd_ms": round(statistics.stdev(times), 4),
        "mean_iflw_kb": round(statistics.mean(sizes) / 1024, 2),
        "python": platform.python_version(),
        "os": platform.platform(),
        "cpu": platform.processor() or platform.machine(),
    }
    out = ROOT / "results" / "performance_results.csv"
    new = not out.exists()
    with out.open("a", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=row.keys())
        if new:
            w.writeheader()
        w.writerow(row)
    print(row)


if __name__ == "__main__":
    main()
