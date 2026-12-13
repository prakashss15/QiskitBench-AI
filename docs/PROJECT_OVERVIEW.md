# QiskitBench AI

**LLMs for Qiskit Code Generation: Benchmarking, Failure Analysis and Test-Driven Repair on Qiskit Aer**

A student can ask a model for a Bell-state circuit and receive valid Python that applies Hadamard gates to both qubits. It will execute and produce random outcomes. The target state, however, has correlated measurement outcomes and a specific relative phase. This project turns that distinction into an experiment. It keeps the source, evaluates the circuit's physical behavior, feeds permitted evidence back to the model and measures the next version.

Follow one generated program from its task specification through validation, simulation, public diagnostics, repair and final evaluation. A batch repeats that procedure across tasks and models. The experimental unit is one fresh response to an initial generation request. Multiple repair modes may share that response.

| To understand | Start here |
| --- | --- |
| Why execution is insufficient | [Problem statement](PROBLEM_STATEMENT.md) and [literature](LITERATURE_REVIEW.md) |
| How to judge a circuit | [Dataset](BENCHMARK_DATASET.md) and [algorithms](ALGORITHMS.md) |
| Where code runs and evidence flows | [Architecture](SYSTEM_ARCHITECTURE.md) |
| How to compare repair modes | [Experiment design](EXPERIMENTAL_DESIGN.md) and [methodology](METHODOLOGY.md) |
| How to reproduce and present a run | [Installation](../README.md), [demo](DEMONSTRATION_GUIDE.md) and [results worksheet](RESULTS_TEMPLATE.md) |
| What has actually been verified | [Development status](../DEVELOPMENT_STATUS.md) |
