# Viva questions and answers

1. **What is the experimental unit?** One independent initial generation for a specific model, task and generation strategy. Its subsequent revisions form a dependent history.
2. **Why can valid Python be an incorrect answer?** It can construct a legal circuit that prepares the wrong state, measures a different bit or implements another transformation.
3. **What does a task contract specify?** It defines the inputs, function signature, wire roles, expected observable and acceptable numerical error.
4. **Why use Aer?** It runs quantum-circuit simulations on a classical computer and supports methods suited to pure states, mixed states and shot-based observations.
5. **What does transpilation do?** It rewrites a circuit into operations and constraints supported by the target while aiming to preserve the computation.
6. **What is a shot?** One sample of the circuit's measurement process. Frequencies approach ideal probabilities as the sample size increases.
7. **Why store a simulator seed?** It makes sample-based observations easier to reproduce under the same simulator and software settings.
8. **What is global phase?** Multiplying a complete state by eⁱᶿ changes no measurement probability in isolation. Relative phase between components can affect interference.
9. **Why test Bell preparation with fidelity?** Bell states with opposite relative signs have identical computational-basis counts but different coherent states.
10. **Why use a density matrix?** It represents mixed states and the state of a subsystem after other qubits are discarded.
11. **What is a partial trace?** It sums over the degrees of freedom of discarded subsystems to obtain the density matrix of the retained subsystem.
12. **What does the string 01 mean for standard two-bit measurements?** With qi mapped to ci, the left digit is c1 and the right digit is c0. Thus q0 yielded one.
13. **Why test a QFT as a transformation?** Many incorrect circuits match an output distribution on one input. The matrix tests amplitudes and relative phase relationships across inputs.
14. **Why can Grover success be below one?** The algorithm rotates by a fixed angle each iteration. An integer number of rotations may only approach the marked-state direction.
15. **How can teleportation be checked?** Compare the receiver's corrected reduced state with the input for multiple preparations, including superpositions with relative phase.
16. **Why does checking only Simon orthogonality fail?** A circuit always returning zero meets that condition for every secret. Check the distribution or support as well.
17. **What distinguishes Mode B from Mode C?** Both can revise a failed initial program. C can receive structured public semantic test evidence in addition to runtime diagnostics.
18. **Why share the initial code across modes?** Pairing prevents differences in initial response quality from being mistaken for a feedback effect.
19. **When does repair stop?** On public-stage success or budget exhaustion. The terminal candidate is then assessed with held-out tests.
20. **Why withhold final test inputs?** A model given those inputs or expected outputs could specialize to them and inflate its estimated generalization.
21. **What counts as a successfully repaired program?** An initially incorrect program that meets the final correctness criterion, measured on comparable suites.
22. **How do you calculate repair success when every initial candidate passes?** Its denominator is zero. Report the rate as N/A alongside zero initially failing programs.
23. **What is percentage-point change?** It is the arithmetic difference between final and initial percentage rates.
24. **Can three repair attempts support pass@3?** No. The estimator requires at least three independent initial generations for the task.
25. **How should a rate-limit error be scored?** Record a provider event. If no candidate was produced, there is no generated program to grade.
26. **Why is AST validation insufficient for isolation?** It inspects code structure but cannot independently enforce runtime resource or operating-system access boundaries.
27. **What does circuit depth measure?** It counts layers along the longest dependency path under the circuit representation used for measurement.
28. **Does the deterministic demonstration measure an LLM?** It exercises software behavior with simulated responses and actual quantum checks. Live provider data are needed to estimate model behavior.
29. **Why preserve failed trials?** Omitting them can inflate correctness rates and conceal which tasks or infrastructure conditions caused attrition.
30. **What is the main external-validity limit?** Results apply to the selected small tasks, software versions, models and configurations. Scaling or hardware claims require additional experiments.
