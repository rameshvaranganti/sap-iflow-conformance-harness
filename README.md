# sap-iflow-conformance-harness

A lightweight, dependency-free harness that checks a generated SAP Cloud Integration iFlow bundle
against the specification that produced it. Companion code and data for:

> R. Varanganti, "A Spec-Conformance Harness for Validating Machine-Generated SAP Cloud Integration Flows,"
> 2026 International Conference on Computer and Applications (ICCA), IEEE. (DOI to be added.)

## Checks

| ID | What is checked | Severity |
|----|-----------------|----------|
| C1 | iflw, propdef and XSLT files are well-formed XML | ERROR |
| C2 | Every process, sequence-flow and message-flow reference resolves | ERROR |
| C3 | Channels attach only inside an executable integration process | ERROR |
| C4 | Sender/receiver adapters and timer start events match the requested ingress and target | ERROR |
| C5 | Every `{{parameter}}` used is declared; unused declarations reported | ERROR / WARN |
| C6 | Every referenced script/mapping exists; every shipped artifact is referenced | ERROR |
| C7 | A BPMN diagram-interchange section is present | WARN |

The harness also normalizes each `.iflw` (iFlow ID and name replaced by placeholders) and hashes it,
so that *n* specifications producing fewer than *n* distinct hashes reveals silent parameter dropping.

## Requirements

Python 3.10+ (standard library only). No SAP tenant, credentials or network access needed.

## Quick start

```
python src/conformance_harness.py datasets/generated_bundles/template_builder/HTTPS_TO_HTTP --ingress HTTPS --target HTTP
python src/conformance_harness.py datasets/reference_bundles/HTTPS_TO_HTTP --ingress HTTPS --target HTTP
```

## Repository layout

| Path | Contents |
|------|----------|
| `src/conformance_harness.py` | checks C1-C7, output-diversity hashing, CLI |
| `src/reference_generator.py` | correct reference bundle for each specification (optionally with a router step) |
| `src/mutations.py` | targeted operators M1-M10 and out-of-scope operators M11-M16 |
| `experiments/` | one script per experiment and table/figure generation |
| `datasets/specifications/` | the 16 ingress x target specifications |
| `datasets/reference_bundles/` | output of `reference_generator.py` (RQ2) |
| `datasets/generated_bundles/template_builder/` | 16 bundles returned by `cpi-iflow-agentic-builder` on 2026-12-07 (RQ1) |
| `datasets/generated_bundles/llm/` | LLM outputs for E1 (added when the experiment is run) |
| `datasets/independent_bundles/` | `sources.csv` listing independent SAP flows (not redistributed) |
| `results/` | CSV outputs, `tables.md` and `fig1_heatmap.svg` |
| `tests/` | regression tests pinning the reported numbers |

## Reproducing the paper

```
python experiments/evaluate_mcp_builder.py          # RQ1 template builder: Table II, Fig. 1
python experiments/evaluate_mutations.py            # RQ3: targeted and out-of-scope mutants
python experiments/make_tables_figures.py           # results/tables.md, results/fig1_heatmap.svg
python experiments/benchmark_performance.py         # E4 timing on this machine
python experiments/evaluate_llm_generator.py        # E1, after adding LLM outputs
python experiments/evaluate_independent_iflows.py   # E2, after downloading listed flows
python -m unittest discover -s tests -v
```

## Results reproduced by this repository

| Experiment | Result |
|------------|--------|
| RQ1 template builder | 16/16 bundles fail; 108 errors (5-8 per bundle, mean 6.75); 1 distinct normalized flow |
| RQ2 reference bundles | 16/16 pass with no errors or warnings (also the 16 router variants) |
| RQ3 targeted mutants | 144 of 148 detected, each only by its targeted check; 4 misses are DUAL M4 equivalent mutants |
| RQ3 out-of-scope mutants | 0 of 88 detected (M11-M16) |

## Data notes

`datasets/independent_bundles/` lists SAP Business Accelerator Hub packages by name, ID and version only;
SAP content is not redistributed. No customer or employer artifacts are included.

## License

Code: MIT (see `LICENSE`). Datasets and results: CC BY 4.0.

## Citation

See `CITATION.cff`.
