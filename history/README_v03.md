# CalibProof v0.3 — independent fixed-point precision and SMT cross-check

A self-contained research prototype for a **synthetic civilian laboratory measurement
chain**. It studies which pairs of six hypothetical calibration behaviors can be
distinguished under an ideal ADC, finite constant offset uncertainty, and bounded
independent voltage noise. It is not a hardware-certified calibration tool.

## Run on Windows (PowerShell / VS Code)

Extract the ZIP fully. Open the inner `CalibProof_v03` directory (the one containing
`calibproof` and `tests`). Python 3.10+ is recommended. No dependencies are required
for enumeration:

```powershell
python -m calibproof.v03 --out my_results_v03
python -m unittest discover -s tests -v
```

The default sweep has 64 configurations (2 ADC widths × 4 coefficient precisions ×
4 output precisions × 2 noise levels), each with 15 model pairs. The old commands
`python -m calibproof` and `python -m calibproof.v02` are preserved.

## Optional solver path (free)

```powershell
python -m pip install z3-solver
python -m calibproof.v03 --engine compare --out my_results_smt
python -m unittest discover -s tests -v
```

The solver package is optional. If installing fails, the enumeration experiment
still runs. The Python Z3 adapter is intended for Windows; the included Linux
reference run used the system Z3 library via ctypes. Comparison never turns an
inconclusive (UNKNOWN) solver result into a separation claim. The SMT-dependent
tests are skipped, with a clear message, when no Z3 backend is available.

Small cross-check:
```powershell
python -m calibproof.v03 --engine compare --adc-bits 8 --coefficient-bits 6 --output-bits 2 --noise-uv 1000 --out my_case
```

Scaling experiment:
```powershell
python -m calibproof.v03 --engine compare --adc-bits 8 12 16 --coefficient-bits 4 --output-bits 4 --noise-uv 1000 10000 100000 --out my_scaling
```

The coefficient and output bits flags specify fractional bits (not total word
width). Coefficients contain three integer/sign bits and outputs one by default.

## Outputs

- `summary.csv`: joint/marginal/nominal pair counts and exact minimum suite size.
- `analysis.json`: pair-level decisions, collision masks and replayable witnesses.
  With comparison, includes independent SMT status and witness.
- `timings.csv`: machine-dependent runtimes; enum includes map construction,
  classification, witness replay and suite optimization; SMT time includes only
  the pair-level solver cross-check and replay. Not an apples-to-apples speedup.

Reference folders: `results_v03` (64 enum configurations),
`results_v03_smt` (64 comparison configurations), `results_v03_scaling` (9
comparison configurations). The prior versions' reference outputs are preserved.
To avoid overwriting reference outputs, use the example `my_*` output folders.

## Code map

- `precision.py`: explicit signed integer fixed-point conversion and witness replay.
- `solver.py`: symbolic integer constraints, optional Python/system Z3 backends.
- `v03.py`: finite-domain oracle, exact subset search, sweep and comparison.
- `tests/test_v03.py`: regression, independent fraction/vector oracles, solver and
  witness tests. 29 total tests passed in the Linux reference environment.
- `RESEARCH_NOTES.md`: assumptions, results, and next research questions.

All guarantees are conditional on the stated synthetic finite model. No
hardware validation, novelty guarantee, or publication claim is made.
