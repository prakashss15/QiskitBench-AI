# Testing strategy

A credible evaluator needs passing controls, failing controls and tests of the experiment bookkeeping. Use the commands in the root README for executable checks. Record actual output in DEVELOPMENT_STATUS.md. The table below also provides acceptance probes for a reviewer.

| Layer | Positive control | Discriminating negative control |
| --- | --- | --- |
| Dataset | Unique IDs, valid metadata, ten tasks per level | Duplicate an ID in a temporary fixture |
| Reference oracle | Every bundled reference passes both suites | Replace Bell's CNOT with a wrong operation |
| Phase sensitivity | Correct Bell state has fidelity one | Reverse its relative phase while preserving computational-basis counts |
| Transformation semantics | Forward QFT matches its analytic matrix | Omit the output swaps or use the inverse phase convention |
| Parameterization | Valid rotations across selected angles | Hardcode one angle that passes the first public case |
| Measurement | Preserve the specified classical output | Write the measured result to the wrong wire |
| Static validation | Extract fenced Python and accept the supported interface | Malformed Python or an unsupported import |
| Execution boundary | Run a known bundled template offline | An edited source must require configured isolation |
| Feedback policy | Public diagnostics reach the structured arm | Inspect repair requests for accidental reference or held-out content |
| Pairing | One initial request seeds several arms | Compare stored initial sources and independent-generation counts |
| Persistence | Reopen the same run and export its evidence | Cancel a run and inspect previously committed observations |
| Aggregation | Compare hand-counted transitions with dashboard metrics | Exercise zero denominators, provider outages and repeated mode rows |

Use seeded shots for replayability and use fidelity or an exact distribution for deterministic ideal-state checks. A shot test should tolerate sampling variation. Test it across several independent seeds during validation.

For a browser acceptance check, begin with an empty database, start an offline run, inspect the initial failure and repaired candidate, then reload the page and export the run. Compare one displayed numerator with the exported records. An error state should preserve the distinction between an unavailable backend and a legitimate zero-count result.
