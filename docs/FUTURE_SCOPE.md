# Future scope

1. **Extend semantic coverage.** Add randomized input-state generation, adversarial phase mutations and channels with analytic Kraus representations. Measure which existing negative controls each new test detects.
2. **Evaluate generalization.** Add unpublished task variants with new register layouts and parameterizations. Freeze a separate final task set before prompt tuning.
3. **Increase paired sample size.** Collect enough independent generations per task for useful uncertainty intervals. Preserve the initial-source pairing when comparing feedback policies.
4. **Study feedback granularity.** Compare runtime messages, failed test names, scalar discrepancies and structured state summaries under fixed token and revision budgets.
5. **Measure deployment performance.** Transpile equivalent successful circuits to a named target and record basis-gate counts, coupling constraints and depth. A hardware study would also need calibration timestamps and repeated observations.
6. **Broaden execution isolation.** Evaluate disposable virtual machines for less restricted Python and add security review before any shared deployment. A classroom laptop and multi-tenant service have different exposure.
7. **Study educational outcomes.** With an approved study protocol, measure whether students using failure traces explain phase, register order and entanglement more accurately afterward.

Each extension changes either coverage, the execution environment or the experimental population. Keep its results versioned separately.
