"""E1: run the harness on LLM-generated bundles.

Expected layout (one folder per attempt):
    datasets/generated_bundles/llm/<SPEC_ID>/run<k>/scenario.iflw, parameters.propdef, resources...
    datasets/generated_bundles/llm/run_log.csv   columns: spec,run,model,temperature,timestamp,parse_ok
An attempt whose output could not be split into a bundle should have parse_ok=False and no files;
it is counted as a failing bundle and reported separately.

Writes results/llm_results.csv and prints the Table III comparison metrics.
"""
import csv
import json
import pathlib
import sys
from collections import defaultdict

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from conformance_harness import Spec, check_bundle, load_bundle, passes  # noqa: E402

LLM = ROOT / "datasets" / "generated_bundles" / "llm"


def main():
    specs = {s["id"]: s for s in json.loads((ROOT / "datasets" / "specifications" / "specs.json").read_text())}
    log_path = LLM / "run_log.csv"
    if not log_path.exists():
        sys.exit(f"{log_path} not found: generate the LLM outputs first (see docstring).")
    rows = []
    hashes_by_spec = defaultdict(set)
    for entry in csv.DictReader(log_path.open()):
        s = specs[entry["spec"]]
        folder = LLM / entry["spec"] / f"run{entry['run']}"
        if entry.get("parse_ok", "True") != "True" or not (folder / "scenario.iflw").exists():
            rows.append({**entry, "pass": False, "unparseable": True, "errors": "", "checks": ""})
            continue
        b = load_bundle(folder)
        f = check_bundle(b, Spec(s["ingress"], s["target"]))
        hashes_by_spec[entry["spec"]].add(hash(b.iflw))
        rows.append({**entry, "pass": passes(f), "unparseable": False,
                     "errors": sum(1 for x in f if x.severity == "ERROR"),
                     "checks": "+".join(sorted({x.check for x in f if x.severity == "ERROR"}))})
    with (ROOT / "results" / "llm_results.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    n = len(rows)
    print(f"attempts={n} unparseable={sum(r['unparseable'] for r in rows)} "
          f"passing={sum(r['pass'] for r in rows)} "
          f"total_errors={sum(int(r['errors'] or 0) for r in rows)} "
          f"pass_rate={100 * sum(r['pass'] for r in rows) / n:.1f}%")
    print("note: for distinct flows across specifications, normalize iflowId/iflowName with "
          "conformance_harness.normalized_hash before comparing")


if __name__ == "__main__":
    main()
