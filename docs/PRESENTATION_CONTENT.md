# Presentation content

A ten-minute presentation can allocate six minutes to the problem and demonstration, three to experimental design and results, and one to limitations.

| Slide | Content | Speaker cue |
| --- | --- | --- |
| 1. Research question | Project title and the effect of feedback on generated Qiskit programs | Ask whether a circuit that runs is necessarily correct. |
| 2. Motivating example | The plus and minus Bell states and their identical basis histograms | Explain what a fidelity check adds. |
| 3. Dataset | Thirty tasks across gates, entanglement, communication, search, transforms and correction | Pick one easy and one hard task. State their acceptance criteria. |
| 4. Architecture | Browser, API, provider, validator, worker, Aer and database | Trace where generated Python runs and where credentials remain. |
| 5. Live demonstration | Generate, observe failure, repair and evaluate | Label the offline provider and use measured simulator output. |
| 6. Experimental design | One shared initial program feeding A, B and C | Explain public feedback and held-out scoring. |
| 7. Results | Completed programs, denominators, before/after chart, latency and one failure trace | Report actual exports. If no live data exist, show the worksheet and label the study pending. |
| 8. Interpretation | Identify one finding, one uncertainty and one alternative explanation | Distinguish a runtime error from a quantum semantic failure. |
| 9. Limitations | Small tasks, contamination, simulator scope, provider variability and missing observations | Name the specific limitation affecting the displayed example. |
| 10. Conclusion | What the evaluator measures and the next controlled experiment | Close with the paired comparison and its evidence requirements. |

For questions, keep the run ID, task specification, initial and final source, held-out result and exported settings available. Use the [viva questions](VIVA_QUESTIONS.md) for rehearsal.
