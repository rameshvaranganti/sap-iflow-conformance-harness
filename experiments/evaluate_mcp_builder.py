"""RQ1 (template builder): run the harness on the 16 captured builder bundles.

Writes results/mcp_results.csv (one row per bundle) and results/mcp_findings.csv (one row per finding).
"""
import csv
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from conformance_harness import Spec, check_bundle, load_bundle, normalized_hash, passes  # noqa: E402

BUNDLES = ROOT / "datasets" / "generated_bundles" / "template_builder"


def main():
    specs = json.loads((ROOT / "datasets" / "specifications" / "specs.json").read_text())
    rows, finding_rows, hashes = [], [], set()
    for s in specs:
        folder = BUNDLES / s["id"]
        bundle = load_bundle(folder)
        manifest = json.loads((folder / "manifest.json").read_text())
        findings = check_bundle(bundle, Spec(s["ingress"], s["target"]))
        h = normalized_hash(bundle.iflw, manifest["iflowId"], manifest["iflowName"])
        hashes.add(h)
        counts = {f"{c}_errors": sum(1 for f in findings if f.check == c and f.severity == "ERROR")
                  for c in ("C1", "C2", "C3", "C4", "C5", "C6", "C7")}
        rows.append({"spec": s["id"], "ingress": s["ingress"], "target": s["target"],
                     "pass": passes(findings),
                     "errors": sum(1 for f in findings if f.severity == "ERROR"),
                     "warnings": sum(1 for f in findings if f.severity == "WARN"),
                     **counts, "normalized_hash": h[:16]})
        finding_rows += [{"spec": s["id"], "check": f.check, "severity": f.severity, "message": f.message}
                         for f in findings]
    out = ROOT / "results"
    with (out / "mcp_results.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    with (out / "mcp_findings.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=finding_rows[0].keys())
        w.writeheader()
        w.writerows(finding_rows)
    total = sum(r["errors"] for r in rows)
    print(f"bundles={len(rows)} passing={sum(r['pass'] for r in rows)} total_errors={total} "
          f"min={min(r['errors'] for r in rows)} max={max(r['errors'] for r in rows)} "
          f"mean={total / len(rows):.2f} distinct_hashes={len(hashes)}")


if __name__ == "__main__":
    main()
