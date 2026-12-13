# Algorithms and quantum observables

A qubit has amplitudes α and β with |α|² + |β|² = 1. Squared amplitude magnitudes give computational-basis probabilities. Relative phases change later interference. Multiplying the entire state or operator by one unit-magnitude scalar has no measurable effect on an isolated experiment.

| Family | Computation | Diagnostic observable |
| --- | --- | --- |
| X, H, Z, S and rotations | X exchanges basis states. H maps Z-basis states to equal superpositions. Z and S change a relative phase. RX, RY and RZ rotate about named Bloch axes. | Phase-sensitive inputs or an operator comparison expose errors hidden by one basis histogram. |
| Measurement and control | Measurement writes a classical result. A controlled gate acts only on its active control subspace. | Read back the designated classical bit and compare conditional outputs. |
| Bell and GHZ | Coherent superposition of the all-zero and all-one strings produces correlations spanning the register. | Pure-state fidelity catches a relative sign error. Counts illustrate the two correlated outcomes. |
| Teleportation | A shared Bell pair and two classical bits allow the receiver to reconstruct an unknown input. In a coherent version corrections are controlled before discarding the sender's wires. | Compare the reduced receiver state with several input states. Respect every populated measurement branch when testing a conditional implementation. |
| Superdense coding | A sender selects one of four local Pauli encodings on half a Bell pair, then transmits that qubit. Bell decoding reveals two classical bits. | Compare the decoded string with the contract for each selected message. |
| Deutsch and Deutsch–Jozsa | Interference distinguishes constant and balanced promised Boolean functions. | Inspect the query register after the final Hadamards. The all-zero string indicates a constant oracle. |
| Bernstein–Vazirani | A phase oracle encodes the parity of an unknown string s with the query x. Interference recovers s. | Compare the recovered query bits with s using the stated convention. |
| Grover search | A phase oracle marks a solution, and reflection about the initial superposition increases its amplitude. | For one marked item among N and r iterations, ideal success is sin²((2r+1)asin(1/√N)). Three-qubit success need not be exactly one. |
| SWAP and multi-control | SWAP exchanges two wire states; a multi-controlled X flips its target only for the specified controls. | Check the full truth table or unitary, including inactive controls. |
| QFT and inverse | For N basis states, the forward matrix entry at row y and column x is exp(2πixy/N)/√N. The inverse is its conjugate transpose. | Compare matrices up to a single global phase. Account for output-wire reversal if the contract specifies it. |
| Phase estimation | Controlled powers of a unitary imprint its eigenphase on a counting register. The inverse QFT converts phase into a binary estimate. | Compare the counting distribution with the specified eigenphase and precision. |
| Bit- and phase-flip codes | Three data qubits encode one logical qubit. Syndrome information distinguishes a single modeled fault. Hadamards interchange the X and Z error descriptions. | Compare the logical output with the original input after decoding. Check a superposition to detect lost phase coherence. |
| Simon | Interference samples bit strings orthogonal to a hidden period under binary inner product. | Check orthogonality and expected support. Returning only the zero string trivially satisfies orthogonality. |
| Parameterized and variational circuits | Tunable rotations and entangling operations define a family of states. | Evaluate multiple parameter settings. A match at one point says little about the entire family. |

For pure states, fidelity is |⟨target|actual⟩|². For a pure target and mixed output ρ, it is ⟨target|ρ|target⟩. Total variation distance between classical distributions p and q is ½Σ|pᵢ−qᵢ|. Exact state and operator comparisons avoid shot fluctuations. For sampled proportions, select a confidence bound from the shot count and the number of simultaneous comparisons.

A displayed bit string lists the high-index bit on the left. With q0 mapped to c0 and q1 to c1, X on q0 produces the measured string 01. Identify the actual qubit-to-classical-bit mapping before applying this example to another circuit. [IBM Quantum bit-ordering guide](https://quantum.cloud.ibm.com/docs/en/qiskit/bit-ordering) · [IBM Quantum teleportation course](https://quantum.cloud.ibm.com/learning/en/modules/computer-science/quantum-teleportation)
