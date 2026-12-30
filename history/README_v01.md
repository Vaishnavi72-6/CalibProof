# CalibProof v0.1 — finite-model research prototype

**Status:** proof of concept, not a validated research publication or a deployed instrument. Scope: offline testing of synthetic civilian laboratory measurement software.

## Goal

Investigate how coarse numerical representation and shared unknown calibration offsets change fault distinguishability. This implementation reproduces the initial finite experiment, compares three analysis methods, produces explicit ambiguity witnesses, and finds a smallest test subset preserving achievable separation.

## Setup (Ubuntu or Windows)

Python 3.10+; no third-party packages, paid APIs, packages to install, or hardware needed. Open a terminal in the extracted `CalibProof` folder.

Ubuntu:

```bash
python3 --version
python3 -m calibproof --out results
python3 -m unittest discover -s tests -v
```

Windows (if Python Launcher is installed):

```powershell
py -3 -m calibproof --out results
py -3 -m unittest discover -s tests -v
```

A custom noise experiment:

```bash
python3 -m calibproof --noise 0 1 2 --out results_extra
```

## Model

All inputs and outputs are dimensionless integers. This is *not* a calibrated physical sensor or an ADC transfer model. Input grid: 0 through 7. For each model hypothesis, an offset b in {0,1,2} is fixed throughout its test sequence.

| Hypothesis | Raw response before independent noise |
|---|---|
| Normal | 2x+b |
| Gain fault | 3x+b |
| Offset fault | 2x+3+b |
| Clipping fault | min(2x+b,9) |

Output code: floor((raw+e)/q), with q in {1,2,4,8} and integer noise e in [-N,N]. Noise can vary independently between observations. The offsets of two competing hypotheses need not be equal because each may be consistent with a different plausible parameter value.

q is an output quantization **step**, not a hardware bit width. Saturation in one toy model is a controlled fault. Later versions should model explicit signed fixed-point formats, overflow modes, rounding and realistic measurement chains separately.

## Three analysis methods

- **Nominal:** compares outputs at offset 1 with no noise; does not guarantee robust separation.
- **Marginal:** finds a test where outputs cannot overlap even if the offset is allowed to vary between tests. Sound but may miss jointly distinguishable models.
- **Exact joint:** checks whether there are two fixed offsets and permissible noise sequences yielding an identical vector over all tests. If none exist, the pair is guaranteed separated within the model. If one exists, the JSON report includes a reproducible pair of offsets and common output codes.

## Minimum test set

Exhaustively enumerate subsets of the available test inputs in increasing cardinality and keep the first one preserving every pair that is distinguishable over the full grid. This does not claim that ambiguous pairs can be resolved by the existing grid. The search is capped at 16 candidate inputs.

## Files

- `calibproof/core.py` — pure model and verification functions.
- `calibproof/__main__.py` — CLI and CSV/JSON report generator.
- `tests/test_core.py` — eight unit tests including an independent explicit noise-sequence oracle on a smaller grid.
- `results/summary.csv` — computed comparisons.
- `results/analysis.json` — model-pair details and ambiguity witnesses.
- `RESEARCH_NOTES.md` — assumptions, limitations and next stages.

## Recommended learning exercise

Run the default experiment, open summary.csv, then inspect the normal/offset pair at q=2 and N=0 in analysis.json. Confirm by hand that normal with b=2 and offset_error with b=0 both produce code x+1. Repeat at q=1. Explain why increased test count cannot separate this pair at q=2 under these models.

Do not present synthetic results as measurements from a spacecraft, instrument, or physical lab.
