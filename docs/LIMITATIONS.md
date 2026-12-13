# Limitations and threats to validity

| Threat | Consequence | Interpretation or control |
| --- | --- | --- |
| Familiar algorithms in model training | Good scores can reflect recalled implementations | Describe the task bank and avoid claims of novel problem solving |
| Few tasks per family | A single algorithm can dominate a subgroup rate | Show per-task counts and equally weighted summaries |
| Limited parameter cases | Hardcoded answers may satisfy a finite suite | Keep evaluation cases private during repair; examine suspicious successes |
| Small circuits and ideal simulation | Laptop results cannot establish hardware fidelity or scalable advantage | Report simulator method and qubit count |
| Shot noise | Two correct samples can have different counts | Record seed and shots; use exact checks where appropriate |
| Restricted Python subset | Some valid Qiskit programs may be rejected by policy | Report validation failures separately from semantic errors |
| Model aliases and stochastic decoding | Replaying a prompt may yield another response | Archive raw responses and provider-reported settings |
| Shared initial samples | Counting every repair as independent inflates precision | Group by initial generation and retain paired arms |
| Worker or provider outages | Excluding failed requests changes the measured population | Report coverage, missing arms and service failures |
| Demonstration templates | Repair success is predetermined by available templates | Label offline cohorts and analyze live models separately |
| Publicly distributed local tests | A source-aware participant can inspect held-out material | Keep validation private from the model and disclose any contamination |
| Token metadata or prices unavailable | Monetary totals can be misleading | Report missing costs as unavailable and identify the pricing assumptions |

Depth and gate count depend on gate basis, compilation target and transpiler settings. A shorter source-level circuit need not run faster on a physical device. Gate-level noise on a simulator likewise does not establish device-specific performance. [AerSimulator methods](https://qiskit.github.io/qiskit-aer/stubs/qiskit_aer.AerSimulator.html)
