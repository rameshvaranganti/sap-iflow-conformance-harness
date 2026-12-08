"""E4: time the harness over all bundles, 1,000 repetitions each after a warm-up."""
import csv
import pathlib
import platform
import statistics
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

# ADJUST: import the functions your harness actually exposes.
from conformance_harness import check_bundle, load_bundle  # noqa: E402

BUNDLE_DIR = ROOT / "datasets" / "reference_bundles"  # or generated_bundles; state which in the paper
REPS = 1000
WARMUP = 50


def main() -> None:
    bundles = [load_bundle(p) for p in sorted(BUNDLE_DIR.iterdir()) if p.is_dir()]  # ADJUST
    if not bundles:
        sys.exit(f"No bundles found in {BUNDLE_DIR}")

    for _ in range(WARMUP):
        for b in bundles:
            check_bundle(b)  # ADJUST: pass the specification if your function needs it

    times = []
    for _ in range(REPS):
        for b in bundles:
            t0 = time.perf_counter()
            check_bundle(b)  # ADJUST
            times.append((time.perf_counter() - t0) * 1000.0)

    times.sort()
    row = {
        "bundles": len(bundles),
        "calls": len(times),
        "mean_ms": round(statistics.mean(times), 4),
        "median_ms": round(statistics.median(times), 4),
        "p95_ms": round(times[int(0.95 * len(times)) - 1], 4),
        "min_ms": round(times[0], 4),
        "max_ms": round(times[-1], 4),
        "sd_ms": round(statistics.stdev(times), 4),
        "python": platform.python_version(),
        "os": platform.platform(),
        "cpu": platform.processor(),
    }
    out = ROOT / "results" / "performance_results.csv"
    with out.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=row.keys())
        writer.writeheader()
        writer.writerow(row)
    print(row)


if __name__ == "__main__":
    main()
