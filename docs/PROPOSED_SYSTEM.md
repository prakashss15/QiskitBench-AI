# Proposed system

The task library supplies the contract for a generated function. A provider adapter requests code and preserves its raw response. A validation stage checks Python syntax, the callable interface and the supported circuit subset. A worker constructs and evaluates the circuit. The service stores each result and may request a revision with a controlled feedback policy.

Public tests expose an observed discrepancy that a model can act on. For example, a Bell-state fidelity below tolerance tells the model that the prepared state differs from the target. It does not uniquely identify the erroneous gate. The repair stage limits feedback according to the chosen mode and stops on public success or the configured attempt limit.

A researcher compares outcomes in the dashboard and exports the underlying run. The local demonstration substitutes deterministic source templates for provider calls. The simulation and semantic checks still use the selected task contract. This distinction lets a lecturer explain the pipeline before spending money on a live evaluation.

The following use cases show the system from the student's perspective.

```mermaid
flowchart LR
  S([Student researcher]) --> T(Inspect a task contract)
  S --> G(Generate and execute a circuit)
  S --> R(Track a repair)
  S --> B(Run matched experiments)
  S --> E(Export evidence)
  L([Lecturer]) --> D(Run an offline demonstration)
  L --> E
```
