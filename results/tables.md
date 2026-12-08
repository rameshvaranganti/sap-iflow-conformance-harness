TABLE II. Findings on 16 template-builder bundles

| Check | Severity | Bundles failing |
| --- | --- | --- |
| C2 | ERROR | 16 / 16 |
| C3 | ERROR | 16 / 16 |
| C4 | ERROR | 15 / 16 |
| C5 | WARN | 16 / 16 |
| C6 | ERROR | 16 / 16 |
| C7 | WARN | 16 / 16 |

Total errors: 108 (mean 6.75 per bundle); distinct normalized hashes: 1

Targeted fault-injection results

| Operator | Applied | Detected | Check |
| --- | --- | --- | --- |
| M1 dangling processRef | 16 | 16 | C2 |
| M2 dangling sequence flow | 16 | 16 | C2 |
| M3 wrong receiver adapter | 16 | 16 | C4 |
| M4 wrong sender adapter | 12 | 8 | C4 |
| M5 timer start removed | 8 | 8 | C4 |
| M6 undeclared parameter | 16 | 16 | C5 |
| M7 orphan artifact | 16 | 16 | C6 |
| M8 missing artifact | 16 | 16 | C6 |
| M9 channel in local process | 16 | 16 | C3 |
| M10 truncated XML | 16 | 16 | C1 |
| Total | 148 | 144 | |

Out-of-scope fault-injection results

| Operator | Applied | Detected | Check |
| --- | --- | --- | --- |
| M11 wrong mapping logic | 16 | 0 | - |
| M12 wrong receiver address | 16 | 0 | - |
| M13 wrong authentication type | 16 | 0 | - |
| M14 wrong routing condition | 16 | 0 | - |
| M15 wrong timer schedule | 8 | 0 | - |
| M16 wrong Groovy script logic | 16 | 0 | - |
| Total | 88 | 0 | |
