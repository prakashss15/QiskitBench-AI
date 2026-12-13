# Methodology

1. Define a public task contract. Specify the role of each qubit, legal inputs, output register or state, and numerical tolerance. A correct alternative decomposition should meet the same contract.
2. Verify the trusted reference on both suites before evaluating generated programs. Pair this positive control with a mutation expected to fail. A valid reference alone cannot demonstrate that a checker rejects the wrong observable.
3. Generate a fresh response for each model, task, strategy and repetition. Preserve the extracted source and initial evaluation. Derive each feedback arm for that sample from the same source.
4. Evaluate public behavior after each revision. Mode A has no edits. Mode B supplies available runtime diagnostics. Mode C also supplies failed public comparisons. Keep the maximum number of revisions equal across B and C.
5. Stop a branch on public success or budget exhaustion. Score its terminal candidate independently on held-out cases. Record an initial held-out baseline without using that result for revision.
6. Aggregate paired results within model and task before combining groups. Report completion counts, infrastructure failures, correctness changes, uncertainty and added cost.

## Metric definitions

For a fixed arm and cohort, let N be evaluated initial programs, I the number initially correct, F the number finally correct, and R the initially incorrect programs that became correct. Specify the suite used to define correctness, and use the same suite at baseline and final. An unavailable worker or provider requires separate accounting.

| Quantity | Formula or interpretation |
| --- | --- |
| Initial correctness | 100 × I / N |
| Final correctness | 100 × F / N |
| Repair success | 100 × R / (N − I) |
| Absolute change | 100 × (F − I) / N percentage points |
| Regression count | Initially passing programs that fail finally |
| Syntax validity | Parsable responses / extracted candidates |
| Execution success | Candidates that constructed and ran / evaluated candidates |
| Held-out program pass | Programs passing every required held-out check / evaluated programs |
| Held-out test pass | Passed held-out cases / executed held-out cases |
| Generation latency | Time per initial provider request, with retries identified |
| Repair overhead | Sum of revision request times per program; also report revisions per initially failed program |
| Complexity | Circuit size in operations and depth in parallel layers; name the measurement stage |

Report undefined ratios as N/A. An absolute increase from 40% to 60%, for example, is **20 percentage points**. This arithmetic example is not a benchmark result.

For n independent initial generations of one task with c successes, the standard pass@k estimator is 1 − C(n−c,k)/C(n,k) for 1 ≤ k ≤ n, with C(n−c,k) = 0 when n−c < k. Report per-task estimates and the averaging rule. At k=1 this reduces to c/n. A repair revision is conditioned on prior source and feedback, so it cannot increase n. [Chen et al.](https://arxiv.org/abs/2107.03374)

When the sample size justifies an interval, display the method and underlying count. For paired repair comparisons, tabulate transitions on the same initial programs. For a cross-task uncertainty analysis, resample task identities and keep each task's paired records together.

The application's initial and final correctness require both public and held-out success. Its held-out rate counts whole programs. Its repair latency averages individual revision requests. The initial 95% interval uses the Wilson score method. The Model comparison page shows Pass@3 and Pass@5 only when every task/model group has at least 3 or 5 independent generations. Otherwise they are omitted rather than extrapolated (`backend/app/analytics.py`, `pass_at_k`). Select one feedback mode to interpret final success and improvement for that arm. Across arms, each initial sample can contribute multiple terminal candidates.
