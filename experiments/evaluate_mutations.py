"""RQ3: apply targeted (M1-M10) and out-of-scope (M11-M16) mutation operators to the reference bundles.

Checks first that every unmutated base bundle passes with no findings, then writes
results/mutation_results.csv (one row per mutant) and prints per-operator totals.
M14 is applied to router variants of the reference bundles (reference_generator with_router=True).
"""
import csv
import json
import pathlib
import sys
from collections import defaultdict

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from conformance_harness import Bundle, Spec, check_bundle  # noqa: E402
from mutations import OUT_OF_SCOPE, TARGETED  # noqa: E402
from reference_generator import build_reference_bundle  # noqa: E402


def to_bundle(files):
    return Bundle(files["scenario.iflw"], files.get("parameters.propdef", ""),
                  {k: v for k, v in files.items() if k not in ("scenario.iflw", "parameters.propdef")})


def main():
    specs = json.loads((ROOT / "datasets" / "specifications" / "specs.json").read_text())
    rows = []
    for s in specs:
        spec = Spec(s["ingress"], s["target"])
        for set_name, operators in (("targeted", TARGETED), ("out_of_scope", OUT_OF_SCOPE)):
            for op_id, op_name, op, expected in operators:
                base = build_reference_bundle(spec.ingress, spec.target, with_router=(op_id == "M14"))
                assert not check_bundle(to_bundle(base), spec), f"base bundle not clean: {s['id']} {op_id}"
                mutant = op(base, spec)
                if mutant is None:
                    continue
                findings = check_bundle(to_bundle(mutant), spec)
                errors = [f for f in findings if f.severity == "ERROR"]
                checks = sorted({f.check for f in errors})
                rows.append({"set": set_name, "operator": op_id, "name": op_name, "spec": s["id"],
                             "expected_check": expected or "", "detected": bool(errors),
                             "detected_by_expected": bool(expected) and expected in checks,
                             "only_expected": bool(expected) and checks == [expected],
                             "error_checks": "+".join(checks)})
    with (ROOT / "results" / "mutation_results.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    agg = defaultdict(lambda: [0, 0, 0])
    for r in rows:
        a = agg[(r["set"], r["operator"], r["name"], r["expected_check"])]
        a[0] += 1
        a[1] += r["detected"]
        a[2] += r["detected_by_expected"]
    for set_name in ("targeted", "out_of_scope"):
        tot = [0, 0, 0]
        print(f"\n{set_name}")
        for (sn, op, name, exp), (n, d, de) in sorted(agg.items(), key=lambda x: int(x[0][1][1:])):
            if sn != set_name:
                continue
            print(f"  {op:4} {name:28} applied={n:3} detected={d:3} by_expected={de:3} {exp}")
            tot = [tot[0] + n, tot[1] + d, tot[2] + de]
        print(f"  total applied={tot[0]} detected={tot[1]} by_expected={tot[2]}")


if __name__ == "__main__":
    main()
