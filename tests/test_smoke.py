import json
import pathlib
import py_compile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


class SmokeTest(unittest.TestCase):
    def test_all_python_files_compile(self):
        files = list((ROOT / "src").glob("*.py")) + list((ROOT / "experiments").glob("*.py"))
        for f in files:
            with self.subTest(file=f.name):
                py_compile.compile(str(f), doraise=True)

    def test_specifications_cover_16_combinations(self):
        specs = json.loads((ROOT / "datasets" / "specifications" / "specs.json").read_text())
        pairs = {(s["ingress"], s["target"]) for s in specs}
        self.assertEqual(len(pairs), 16)


if __name__ == "__main__":
    unittest.main()
