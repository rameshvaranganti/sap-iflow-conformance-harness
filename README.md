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

## Repository layout

| Path | Contents |
|------|----------|
| `src/` | harness, reference generator, mutation operators (M1-M16), output-diversity hashing |
| `experiments/` | one script per experiment (E1-E4) and table/figure generation |
| `datasets/specifications/` | the 16 ingress x target specifications |
| `datasets/reference_bundles/` | author-written correct bundles (RQ2) |
| `datasets/generated_bundles/` | template-builder and LLM outputs (RQ1) |
| `datasets/independent_bundles/` | `sources.csv` listing independent SAP flows (not redistributed) |
| `results/` | CSV outputs used in the paper |

## Reproducing the paper

```
python experiments/evaluate_mcp_builder.py        # Table II, Fig. 1
python experiments/evaluate_llm_generator.py      # Table III (E1)
python experiments/evaluate_independent_iflows.py # RQ2 independent flows (E2)
python experiments/evaluate_mutations.py          # Tables IV and V (E3)
python experiments/benchmark_performance.py       # Section V-D (E4)
python experiments/make_tables_figures.py
```

## Data notes

`datasets/independent_bundles/` lists SAP Business Accelerator Hub packages by name, ID and version only;
SAP content is not redistributed. No customer or employer artifacts are included.

## License

Code: MIT (see `LICENSE`). Datasets and results: CC BY 4.0.

## Citation

See `CITATION.cff`.
