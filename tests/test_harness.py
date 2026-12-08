"""Regression tests: pin the numbers reported in the paper."""
import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from conformance_harness import Bundle, Spec, check_bundle, load_bundle, normalized_hash  # noqa: E402
from mutations import OUT_OF_SCOPE, TARGETED  # noqa: E402
from reference_generator import build_reference_bundle  # noqa: E402

SPECS = json.loads((ROOT / "datasets" / "specifications" / "specs.json").read_text())
EXPECTED_ERRORS = {"IDOC": [5, 6, 6, 6], "HTTPS": [6, 7, 7, 7], "TIMER": [7, 8, 8, 8], "DUAL": [6, 7, 7, 7]}
TARGET_ORDER = ["SFTP", "HTTP", "FILE", "PROCESSDIRECT"]


def to_bundle(files):
    return Bundle(files["scenario.iflw"], files.get("parameters.propdef", ""),
                  {k: v for k, v in files.items() if k not in ("scenario.iflw", "parameters.propdef")})


def errors(findings):
    return [f for f in findings if f.severity == "ERROR"]


class TemplateBuilder(unittest.TestCase):
    def test_error_counts_match_fig1(self):
        total = 0
        for s in SPECS:
            b = load_bundle(ROOT / "datasets" / "generated_bundles" / "template_builder" / s["id"])
            n = len(errors(check_bundle(b, Spec(s["ingress"], s["target"]))))
            self.assertEqual(n, EXPECTED_ERRORS[s["ingress"]][TARGET_ORDER.index(s["target"])], s["id"])
            total += n
        self.assertEqual(total, 108)

    def test_single_normalized_flow(self):
        hashes = set()
        for s in SPECS:
            folder = ROOT / "datasets" / "generated_bundles" / "template_builder" / s["id"]
            m = json.loads((folder / "manifest.json").read_text())
            hashes.add(normalized_hash(load_bundle(folder).iflw, m["iflowId"], m["iflowName"]))
        self.assertEqual(len(hashes), 1)


class ReferenceBundles(unittest.TestCase):
    def test_no_findings(self):
        for s in SPECS:
            for router in (False, True):
                files = build_reference_bundle(s["ingress"], s["target"], with_router=router)
                self.assertEqual(check_bundle(to_bundle(files), Spec(s["ingress"], s["target"])), [],
                                 f"{s['id']} router={router}")


class Mutations(unittest.TestCase):
    def test_targeted(self):
        applied = detected = 0
        for s in SPECS:
            spec = Spec(s["ingress"], s["target"])
            for op_id, _, op, expected in TARGETED:
                mutant = op(build_reference_bundle(spec.ingress, spec.target), spec)
                if mutant is None:
                    continue
                applied += 1
                checks = {f.check for f in errors(check_bundle(to_bundle(mutant), spec))}
                if op_id == "M4" and spec.ingress == "DUAL":
                    self.assertEqual(checks, set(), "DUAL M4 is an equivalent mutant")
                    continue
                self.assertEqual(checks, {expected}, f"{op_id} {s['id']}")
                detected += 1
        self.assertEqual((applied, detected), (148, 144))

    def test_out_of_scope_undetected(self):
        for s in SPECS:
            spec = Spec(s["ingress"], s["target"])
            for op_id, _, op, _ in OUT_OF_SCOPE:
                mutant = op(build_reference_bundle(spec.ingress, spec.target, with_router=(op_id == "M14")), spec)
                if mutant is not None:
                    self.assertEqual(errors(check_bundle(to_bundle(mutant), spec)), [], f"{op_id} {s['id']}")


if __name__ == "__main__":
    unittest.main()
