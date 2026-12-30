# CalibProof — experiment record 0.1

## Research question

Can bit-exact analysis of shared calibration uncertainty produce more informative diagnostic conclusions than nominal or independent-measurement analysis? How do output precision and admissible tests affect the conclusion?

## Boundaries

This implementation is intentionally small and exact. It uses an affine integer model plus a synthetic clipping variant, a discrete offset domain, and independently bounded integer noise applied before floor quantization. It is not a physical sensor model, formal proof artifact from an SMT solver, synthesized hardware, or proof of globally original research. Its scope is civilian offline measurement verification.

The exact algorithm is enumeration over pairs of offset assignments, not a novel general-purpose diagnosis method. The minimum-test search is exhaustive, not scalable optimization. The reported separation is model-relative and may not hold for unmodelled faults or uncertainty outside the specified bounds. A common output witness demonstrates ambiguity for the candidate test set; the conclusion is limited to that set.

## Relevant literature to compare before making a novelty claim

- Cimatti, Pecheur, Cavada, Formal Verification of Diagnosability via Symbolic Model Checking (IJCAI 2003): https://ijcai.org/proceedings/2003/0054.pdf
- Prabhu et al., A SMT-based diagnostic test generation method for combinational circuits (2012): https://doi.org/10.1109/VTS.2012.6231105
- Scott et al., Input design for guaranteed fault diagnosis using zonotopes (2014): https://doi.org/10.1016/j.automatica.2014.03.016
- An SMT Theory of Fixed-Point Arithmetic (2020): https://soarlab.org/publications/2020_ijcar_bhlnr/
- Permissible Area Analyses of Measurement Errors with Required Fault Diagnosability Performance (2019): https://www.mdpi.com/1424-8220/19/22/4880
- Hałgas, Diagnosis of Analog Circuits: The Problem of Ambiguity of Test Equation Solutions (2024): https://doi.org/10.3390/electronics13040684

These establish important prior art. They do not certify novelty for CalibProof; careful full-text comparison is still required.

## Next stage

1. Specify signed fixed-point formats, rounding and overflow behavior; separate ADC input resolution from software word length.
2. Implement an independent reference and bit-exact measurement conversion model, with explicit range and coefficient assumptions.
3. Extend the fault library; verify the simulator against exhaustive reference cases.
4. Add a formally specified constraint-solving approach and compare against this finite enumerator, including witness replay.
5. Validate a small civilian scientific-instrument calibration model in RTL simulation.
6. Benchmark scaling, precision and uncertainty effects against fair baselines; record negative results and limitations.

A publishable contribution depends on defensible novelty and validated results, not simply completing the software.
