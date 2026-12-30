# CalibProof v0.4 — continuous uncertainty and checkable proof certificates

A laptop-only, zero-cost research prototype for **synthetic civilian scientific
instrumentation**. It investigates whether two hypothetical fixed-point
calibration behaviors can be distinguished when measurement noise is bounded and
one unknown analog offset is constant across the full test suite. This is not
a validated hardware calibration or safety certification tool.

## First run on Windows

1. Extract the ZIP completely. Open the inner `CalibProof_v04` folder in VS Code
   (it contains `calibproof` and `tests`).
2. In PowerShell, run these commands using Python 3.10 or later:

```powershell
python -m calibproof.v04 --out my_results_v04
python -m calibproof.v04_verify my_results_v04/analysis.json
python -m unittest discover -s tests -v
```

The default experiment uses 80 configurations and 15 model pairs per configuration.
No additional packages are needed for the tree, the proof checker, or the baseline.
If Z3 is installed (as in v0.3), all 40 tests should run. Without it, solver-dependent
tests will be skipped.

## Reproduce the key counterexample

```powershell
python -m calibproof.v04 --engine compare --adc-bits 8 --coefficient-bits 6 --output-bits 6 --noise-uv 1000 --offset-limit 3/32 --out my_counterexample
python -m calibproof.v04_verify my_counterexample/analysis.json
```

The three-point baseline reports 13/15 separable model pairs, while the
continuous method reports 11/15. The two false separations arise because
the true offset interval contains feasible offsets not represented by the
three sampled values. Open `sampling_counterexamples.json` for the explicit
offsets and matching ADC outputs. Z3 is optional for comparison; if unavailable,
install it for free with `python -m pip install z3-solver` or omit
`--engine compare`. Nothing requires sending data to an online solver.

## Full verification and extra experiments

```powershell
python -m calibproof.v04 --engine compare --out my_results_v04_smt
python -m calibproof.v04 --adc-bits 8 12 --coefficient-bits 4 6 8 10 --output-bits 3 4 6 8 --noise-uv 0 1000 10000 --offset-limits 1/64 3/64 1/16 3/32 1/8 --summary-only --out my_stress
python -m calibproof.v04 --engine compare --adc-bits 8 12 --coefficient-bits 16 --output-bits 2 6 12 --noise-uv 1000 --out my_scaling
```

The default reference offset bound is +/-1/32 (normalized units). A bound
of 3/32 is a deliberately broader stress case, not a physical device spec.
The coefficient and output bits flags specify fractional bits. The full
reference comparison uses native Z3 on Linux, with QF_LIA selected explicitly;
Windows uses the installed Python Z3 package. Runtime and timeout behavior
may vary by machine, and UNKNOWN is never treated as a proof.

The stress run includes all 480 configurations, not just selected examples.
`--summary-only` omits the complete per-pair proof transcript but retains
the summaries and all sampling counterexamples. Remove the flag if full
certificates are required. The proof checker requires the full analysis.json.

## Interpret the output

- **sampled**: number separated by the endpoint/midpoint uncertainty baseline.
- **continuous**: number proved separated for every offset in the stated real interval.
- **false sep**: sampled separation contradicted by a validated continuous
  ambiguity witness. This does not invalidate the original result under the
  original discrete-domain assumptions.
- **unknown**: tree node budget reached; not classified as separation.
- **SMT**: number of both-conclusive tree-vs-Z3 comparisons; disagreement raises an error.

`summary.csv` contains aggregate counts and raw/effective bias-domain sizes;
`analysis.json` contains SAT witnesses or complete UNSAT tree transcripts;
`timings.csv` is machine-dependent. Tree timing excludes the separate
certificate replay and baseline, while SMT timing includes solver and
witness replay. These are not a rigorously controlled speed benchmark.

## How the method works

1. Map every real offset in the closed interval to the reachable raw
   quantized coefficient bias codes, exactly.
2. Collapse codes yielding identical effective output biases. The result
   is an integer interval multiplied by a fixed positive stride.
3. Search pairs of these intervals. Sound output range envelopes reject
   entire rectangles if one test cannot share an output.
4. Split inconclusive rectangles; evaluate exact output-code sets at
   singleton leaves. A feasible pair returns a rational offset and ADC
   observation witness. Every rejected rectangle contributes a proof leaf.
5. Replay the complete partition and check each leaf. Optionally compare
   the result with a direct SMT encoding of raw bias and ADC integers.

## Files

- `calibproof/continuous.py`: quotient-domain arithmetic, range envelopes, exact search.
- `calibproof/continuous_smt.py`: direct SMT model with independent raw bias variables.
- `calibproof/v04.py`: baseline comparison and experiment driver.
- `calibproof/v04_verify.py`: standalone proof/witness replayer.
- `tests/test_v04.py`: independent small-domain oracles, certificate tampering,
  uncertainty monotonicity, counterexample, and Z3 verification.
- `RESEARCH_NOTES.md`: mathematical derivation, related work and limitations.

All previous versions are preserved. Use a new output directory on each run
if you want to retain the included reference data. See README_v03.md for
the v0.3 commands.
