# Existing system

A common student workflow is to copy generated code into a notebook, fix import errors, simulate the circuit, and inspect a diagram or histogram. The notebook is valuable for exploration. To make a comparison reproducible, the researcher must also preserve unsuccessful responses, repeated trials, input conventions, simulator seeds and the feedback used for each edit.

| Existing technique | Evidence it provides | Additional evidence needed here |
| --- | --- | --- |
| Syntax and import checks | The code parses and resolves named APIs | Successful circuit construction |
| Simulator execution | The sampled circuit runs on a chosen backend | Agreement with the requested state, operator or classical output |
| Visual inspection | Wire connections and displayed gate order | A quantitative test robust to equivalent decompositions |
| Repeated prompting | A sequence of model responses | A paired baseline, cost, stopping rule and held-out score |
| Generic Python unit tests | Functional behavior on selected inputs | Quantum-aware handling of phase, sampling and register order |

Automated synthesis and evaluation precede this project. Its contribution is the local combination of these methods for a defined Qiskit task bank and feedback experiment. [Background literature](LITERATURE_REVIEW.md)
