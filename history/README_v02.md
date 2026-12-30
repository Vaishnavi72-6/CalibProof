# CalibProof v0.2 — ideal ADC and fixed-point verification

A civilian scientific-instrument software research prototype. Version 0.1 is preserved as a baseline. Version 0.2 makes the ADC resolution and numerical fixed-point format separate experimental parameters.

## Run using VS Code on Windows

Extract the ZIP and open the **inner CalibProof_v02 folder**, which directly contains the calibproof and tests folders. In the VS Code PowerShell terminal:

```powershell
python --version
python -m calibproof.v02 --out results_v02
python -m unittest discover -s tests -v
```

Python 3.10+ is sufficient; no pip installation. On Ubuntu use python3 in place of python.

Focused experiment:

```powershell
python -m calibproof.v02 --adc-bits 12 --fraction-bits 2 3 4 6 8 --noise-uv 0 1000 --out focused_results
```

Version 0.1 remains available:

```powershell
python -m calibproof --out results
```

## Model

- Ideal unipolar ADC: 1 V reference (1,000,000 microvolts). The code is floor(Vin * 2^N / Vref), clipped to [0, 2^N-1]. Reconstructed normalized value uses code/2^N (the lower bin edge).
- Coefficients use signed Q3.f (3 integer bits including sign, f fractional bits). Gain and offset are encoded using nearest-even rounding and saturation.
- Multiplication uses a wide integer intermediate, then rounds into the output scale. Offset is added before final output limiting.
- Output uses signed Q1.f (one sign/integer bit), range [-1, 1-2^-f]. That range deliberately exercises rounding and overflow near positive full scale.
- Shared, discrete offset uncertainty is {-1/32, 0, 1/32}, expressed in normalized engineering units, constant throughout a test run. Each competing hypothesis may have a different plausible value.
- Analog noise is bounded by +/- N microvolts at each test and can vary independently. The model considers every possible ADC code for that continuous analog interval. Code sets are explicitly enumerated, so wraparound is handled without assuming output codes remain contiguous.
- The known test-voltage grid is 0, 63000, 125000, 250000, 375000, 500000, 750000, 999999, 1000000 microvolts. This is a small synthetic grid, not a physical instrument dataset.

| Hypothesis | Configuration difference |
|---|---|
| normal | gain 1, bias 0, nearest-even, saturation |
| gain_error | gain 9/8 |
| offset_error | bias 1/8 |
| rounding_error | round toward zero at multiplication |
| overflow_wrap | final output wraps rather than saturating |
| clipping | extra upper limit of 1/2 normalized units |

All model values, gain/offset assumptions and test inputs are synthetic.

## Analysis

The exact joint method represents each pair of nuisance-offset assignments as one bit in a collision mask. At a given test voltage, a set bit means the two hypotheses can produce a common output under allowed noise. The bitwise intersection over all inputs ensures the same offset assignment is used across all tests. A nonzero intersection supplies an ambiguity witness with an example ADC code for each hypothesis, each test, and its common output code. An empty intersection means guaranteed separation under the declared finite model.

The independent marginal baseline asks if any single test guarantees separation. The nominal baseline fixes offset and noise at zero, so it can claim separation not guaranteed over the uncertainty set.

Minimum test count is exact for the declared finite test grid only; every subset of the nine potential inputs is considered by increasing size until it preserves all separations possible with the full grid. It never treats unresolved pairs as solved.

## Files

- calibproof/fixedpoint.py: exact signed format, ADC, rounding, overflow.
- calibproof/measurement.py: models, collision masks, ambiguity witnesses, minimum suite.
- calibproof/v02.py: command-line experiment.
- calibproof/core.py and __main__.py: preserved v0.1 experiment.
- tests/: combined 18 automated tests.
- results_v02/: generated 30-configuration experiment, CSV and detailed JSON.
- RESEARCH_NOTES.md: findings and limitations.
- README_v01.md, RESEARCH_NOTES_v01.md, results/: prior prototype and results.

## Research status

These simulations are not real hardware measurements, a demonstration of guaranteed spaceflight performance, or a verified worldwide first. They are an educational, model-relative research baseline for deeper literature comparison and experimental optimization. No SMT solver, hardware synthesis, or Verilog RTL is included yet.
