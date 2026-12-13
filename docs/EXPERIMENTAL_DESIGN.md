# Experimental design

## Questions and measurements

| Question | Primary analysis |
| --- | --- |
| RQ1. How accurately do models generate Qiskit? | Initial program correctness and per-task pass@1, with the generation strategy held fixed |
| RQ2. Which tasks are hardest? | Initial failures divided by evaluated programs per task, with the denominator shown |
| RQ3. Which failures recur? | Primary observed category frequencies and example traces |
| RQ4. Does runtime feedback help? | Paired final correctness change from A to B |
| RQ5. Does structured feedback help? | Paired final correctness difference between C and B, with an equal revision budget |
| RQ6. Does difficulty matter? | Initial correctness and conditional repair success within each band |
| RQ7. What does repair cost? | Added request time, iterations and reported tokens per initial program and per successful repair |

## Preregister a comparison

Choose models and endpoints. Freeze task IDs, dataset revision, prompt strategy, temperature, token limit, simulator seed, shots, timeout, worker configuration and repair budget. Give every model the same tasks and settings where the provider supports them. Record deviations from this protocol.

Use three independent initial generations per task for a small study. For a full bank this plans 90 initial programs per model and prompt strategy. This is a planned sample size. A single initial program can seed arms A, B and C. Their pairing survives even when one arm uses several revisions.

For zero-shot versus structured generation, allocate fresh initial samples for each prompt strategy. For feedback comparisons, reuse the initial sample. Exclude held-out cases, reference code, hidden expected values and hidden error messages from all generation and repair prompts.

## Analysis plan

Freeze the terminal candidate before opening its final assessment. Identify infrastructure events and incomplete arms; report how many planned generations and paired comparisons remain. Pooling a successful offline demonstration with live models would give the cohort an artificial performance advantage. Use separate result tables.

Record every task-model cell, including cells with no successes. Summarize both the pooled program rate and an equally weighted mean of per-task rates if group sizes differ. Inspect discordant paired outcomes to learn where structured feedback helped or harmed. With few tasks or repeated samples per task, intervals that assume all rows independent can understate uncertainty. Report raw counts and treat subgroup ordering as exploratory.

Use a development batch to debug the pipeline, then freeze software and prompts for a fresh final batch. Record any exposed evaluation inputs, rerun disagreements, model alias changes or manual interventions as deviations.
