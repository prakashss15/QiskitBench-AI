# Benchmark dataset

The task bank contains 30 small circuit-programming problems in three difficulty bands. Difficulty describes the exercise design. An observed model ranking by difficulty requires data.

| Band | Tasks | Main source of difficulty |
| --- | --- | --- |
| Easy | Pauli X, Hadamard, Pauli Z, measurement, Bell preparation, phase gate, RX, RY, RZ, controlled operation | Correct gate conventions, register use and relative phase |
| Medium | Three- and four-qubit GHZ, teleportation, superdense coding, Deutsch, constant and balanced Deutsch–Jozsa, Bernstein–Vazirani, two-qubit Grover, SWAP | Interference, oracle conventions, communication and correlated qubits |
| Hard | Three-qubit QFT and inverse QFT, three-qubit Grover, phase estimation, bit- and phase-flip correction, parameterized circuit, Simon, variational preparation, multi-controlled operation | Whole transformations, parameter dependence, logical recovery and register order |

Each public contract specifies the task ID, difficulty, category, description, expected behavior, qubits, required function signature and inputs. Use the actual task metadata when quoting a signature or identifying the output wire. These details vary across tasks.

The repository stores the public descriptions in [tasks.json](../backend/benchmarks/tasks.json). Reference programs are individual Python files under `backend/benchmarks/references`. Analytic expectations are implemented independently in [oracles.py](../backend/quantum/oracles.py). This lets a reviewer audit the target mathematics separately from the circuit construction.

Public checks guide diagnosis. Held-out evaluation can exercise different inputs, preparations, or independent comparisons. For a fixed state with no input parameters, a second measurement or a stronger state check may cover a different property, but rechecking the same target is not evidence of generalization to a new algorithm.

## Reading a contract

For Bell preparation, check the register size, then compare the coherent two-qubit state with its target. Inspect computational-basis counts as an explanatory observation. For a circuit that represents an operator, a fixed |0…0⟩ input is usually insufficient. Z and identity, for example, agree on |0⟩ and differ on |+⟩. For parameterized operations choose nontrivial angles and test signs as well as endpoints.

The ordinary task interface contains public specifications. A course instructor with the local source tree can inspect the complete dataset, so preserve the held-out inputs when preparing live model prompts.
