# Experimental results worksheet

Copy this worksheet for a specific run or matched group of runs. Fill every result cell from exported evidence. A dash means awaiting measurement. Use N/A for an undefined or unavailable measure.

## Provenance

| Field | Recorded value |
| --- | --- |
| Run IDs and export filenames | — |
| Collection date, environment and dataset revision | — |
| Provider, exact model and prompt strategy | — |
| Mode, temperature, token limit and revision budget | — |
| Task IDs and independent generations per task | — |
| Python, Qiskit, Aer, shots and simulator seed | — |
| Worker configuration and timeout | — |
| Offline or live provider | — |

## Completeness and main results

| Arm | Planned | Provider failures | Completed paired programs | Initial correct / N | Final correct / N | Newly correct / initially failed | Change (pp) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A | — | — | — | — | — | N/A | — |
| B | — | — | — | — | — | — | — |
| C | — | — | — | — | — | — | — |

Report the exact public and held-out criteria and any cancelled or missing work. Give an interval method and sampling unit if reporting uncertainty.

| Model × difficulty | Initial pass@1 | Held-out final pass | Mean generation time (s) | Mean repair time (s) | Mean revisions | Mean depth | Tokens |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| — | — | — | — | — | — | — | — |

## Failure trace and interpretation

Select one representative run ID and task ID. Quote the observed failed check, expected and actual behavior, changed lines, public result after repair, and independent final result. Discuss a plausible cause only if supported by the trace.

Attach a paired correctness plot, failure chart with denominator, and model or difficulty comparison. Write a finding for each RQ supported by the collected data. Mark unanswered questions explicitly. Attach JSON for replay and CSV for tabulation.
