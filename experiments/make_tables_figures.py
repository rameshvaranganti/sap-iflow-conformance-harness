"""Rebuild the paper's tables and Fig. 1 from results/*.csv.

Writes results/tables.md and results/fig1_heatmap.svg (no third-party libraries needed).
Run evaluate_mcp_builder.py and evaluate_mutations.py first.
"""
import csv
import pathlib
from collections import defaultdict

ROOT = pathlib.Path(__file__).resolve().parents[1]
RES = ROOT / "results"
INGRESS = ["IDOC", "HTTPS", "TIMER", "DUAL"]
TARGETS = ["SFTP", "HTTP", "FILE", "PROCESSDIRECT"]
TARGET_LABEL = {"SFTP": "SFTP", "HTTP": "HTTP", "FILE": "FILE", "PROCESSDIRECT": "ProcessDirect"}


def read(name):
    with (RES / name).open() as fh:
        return list(csv.DictReader(fh))


def table_ii(findings):
    by_check = defaultdict(set)
    for f in findings:
        by_check[(f["check"], f["severity"])].add(f["spec"])
    lines = ["TABLE II. Findings on 16 template-builder bundles", "",
             "| Check | Severity | Bundles failing |", "| --- | --- | --- |"]
    for (check, sev), specs in sorted(by_check.items()):
        lines.append(f"| {check} | {sev} | {len(specs)} / 16 |")
    return lines


def mutation_tables(rows):
    out = []
    for set_name, title in (("targeted", "Targeted fault-injection results"),
                            ("out_of_scope", "Out-of-scope fault-injection results")):
        agg = defaultdict(lambda: [0, 0])
        meta = {}
        for r in rows:
            if r["set"] != set_name:
                continue
            a = agg[r["operator"]]
            a[0] += 1
            a[1] += r["detected"] == "True"
            meta[r["operator"]] = (r["name"], r["expected_check"])
        out += ["", title, "", "| Operator | Applied | Detected | Check |", "| --- | --- | --- | --- |"]
        tn = td = 0
        for op in sorted(agg, key=lambda x: int(x[1:])):
            n, d = agg[op]
            tn, td = tn + n, td + d
            out.append(f"| {op} {meta[op][0]} | {n} | {d} | {meta[op][1] or '-'} |")
        out.append(f"| Total | {tn} | {td} | |")
    return out


def fig1_svg(results):
    grid = {(r["ingress"], r["target"]): int(r["errors"]) for r in results}
    cell, left, top = 90, 120, 16
    w, h = left + cell * 4 + 30, top + cell * 4 + 70
    lo, hi = min(grid.values()), max(grid.values())

    def shade(v):  # light to dark blue, greyscale-safe
        t = (v - lo) / (hi - lo) if hi > lo else 0
        r, g, b = (int(222 - t * 170), int(235 - t * 150), int(247 - t * 110))
        return f"rgb({r},{g},{b})", ("#ffffff" if t > 0.5 else "#1a1a1a")

    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
             f'font-family="Times New Roman, serif" font-size="16">',
             f'<rect width="{w}" height="{h}" fill="#ffffff"/>']
    for i, ing in enumerate(INGRESS):
        y = top + i * cell
        parts.append(f'<text x="{left - 12}" y="{y + cell / 2 + 6}" text-anchor="end">{ing}</text>')
        for j, tgt in enumerate(TARGETS):
            x = left + j * cell
            fill, ink = shade(grid[(ing, tgt)])
            parts.append(f'<rect x="{x + 2}" y="{y + 2}" width="{cell - 4}" height="{cell - 4}" fill="{fill}"/>')
            parts.append(f'<text x="{x + cell / 2}" y="{y + cell / 2 + 9}" text-anchor="middle" '
                         f'font-size="26" fill="{ink}">{grid[(ing, tgt)]}</text>')
    for j, tgt in enumerate(TARGETS):
        parts.append(f'<text x="{left + j * cell + cell / 2}" y="{top + 4 * cell + 24}" '
                     f'text-anchor="middle">{TARGET_LABEL[tgt]}</text>')
    parts.append(f'<text x="{left + 2 * cell}" y="{top + 4 * cell + 54}" text-anchor="middle">'
                 f'Requested receiver adapter</text>')
    parts.append(f'<text x="24" y="{top + 2 * cell}" text-anchor="middle" '
                 f'transform="rotate(-90 24 {top + 2 * cell})">Requested ingress</text>')
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def main():
    results = read("mcp_results.csv")
    lines = table_ii(read("mcp_findings.csv"))
    total = sum(int(r["errors"]) for r in results)
    lines += ["", f"Total errors: {total} (mean {total / len(results):.2f} per bundle); "
                  f"distinct normalized hashes: {len({r['normalized_hash'] for r in results})}"]
    lines += mutation_tables(read("mutation_results.csv"))
    (RES / "tables.md").write_text("\n".join(lines) + "\n")
    (RES / "fig1_heatmap.svg").write_text(fig1_svg(results))
    print("\n".join(lines))
    print(f"\nwrote {RES / 'tables.md'} and {RES / 'fig1_heatmap.svg'}")


if __name__ == "__main__":
    main()
