"""E2: run the harness on independently developed iFlows listed in datasets/independent_bundles/sources.csv.

Each listed flow must be downloaded into datasets/independent_bundles/<flow_id>/ (not committed).
Spec-free checks run on every flow; C4 runs only where expected_ingress/expected_target are in the
harness vocabulary. Every finding is a potential false positive to investigate; do not change the
harness to make these flows pass without reporting before/after results.

Writes results/independent_results.csv.
"""
import csv
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import conformance_harness as h  # noqa: E402

BASE = ROOT / "datasets" / "independent_bundles"


def main():
    rows = []
    for src in csv.DictReader((BASE / "sources.csv").open()):
        folder = BASE / src["flow_id"]
        if not (folder / h.IFLW_NAME).exists():
            print(f"skip {src['flow_id']}: not downloaded")
            continue
        b = h.load_bundle(folder)
        c1, root, prop = h.check_c1(b)
        findings = list(c1)
        if root is not None and prop is not None:
            m = h.Model(root)
            findings += h.check_c2(m) + h.check_c3(m) + h.check_c5(b, prop) + h.check_c6(b, root) + h.check_c7(root)
            if src["expected_ingress"] in h.INGRESS and src["expected_target"] in h.TARGETS:
                findings += h.check_c4(m, h.Spec(src["expected_ingress"], src["expected_target"]))
        for f in findings or [None]:
            rows.append({"flow_id": src["flow_id"], "c4_applied": src["expected_ingress"] in h.INGRESS,
                         "check": f.check if f else "", "severity": f.severity if f else "",
                         "message": f.message if f else "no findings"})
    if not rows:
        sys.exit("no downloaded flows found")
    with (ROOT / "results" / "independent_results.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    print(f"flows={len({r['flow_id'] for r in rows})} "
          f"errors={sum(r['severity'] == 'ERROR' for r in rows)} warnings={sum(r['severity'] == 'WARN' for r in rows)}")


if __name__ == "__main__":
    main()
