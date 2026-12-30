# CalibProof — research validation release

CalibProof is an offline, zero-cost Python research prototype that finds
a provably minimum finite calibration stimulus suite for modeled
fixed-point software faults in civilian scientific instrumentation.
It preserves the distinctions achievable by the full candidate pool.
It is not a certified physical calibration tool.

## Run on Windows (VS Code / PowerShell)

Fully extract the ZIP. Open the inner `CalibProof_Final` directory (the
one containing both `calibproof` and `tests`). In its terminal run:

```powershell
python -m calibproof.final_validation --out my_final_validation
python -m calibproof.final_verify my_final_validation
python -m unittest discover -s tests -v
```

Reference output from the full experiment (3 repetitions):

```text
Lazy optimal: 34/34
Explicit exact agreement: 31/34 | skipped: 3
Verified 34 optimal lazy suites, 31 matched exact explicit suites, 31 feasible greedy suites, 3 explicit budget skips, 204 timing records.
```

65 tests passed on the reference machine, including optional Z3 tests.
The new experiment and proof checker use only Python's standard library.
If Z3 is unavailable, install it for the solver-based tests with
`python -m pip install z3-solver`. The solver-dependent tests can be
skipped in its absence. With it installed, the optional independent
SMT audit runs all 16 datasheet-informed scenarios:

```powershell
python -m calibproof.final_smt_check my_final_validation
```

Reference result: 412 conclusive comparisons, 0 SMT UNKNOWN. This
may take several minutes. A timeout is UNKNOWN, not proof.

For a shorter trial:

```powershell
python -m calibproof.final_validation --quick --repeats 1 --out quick
python -m calibproof.final_verify quick
```

To replay the included reference proof artifacts without rerunning
the experiment:

```powershell
python -m calibproof.final_verify results_final_validation
python -m calibproof.v06_verify results_v06/suite_results.json
```

## What is new

- The existing counterexample-guided minimum-suite method is compared
  against an exact explicit effective-domain hitting-set algorithm, not
  only the earlier exhaustive subset baseline.
- A greedy baseline uses the explicit constraints and is checked for
  feasibility. It is not assumed optimal.
- A 12-bit ADC simulation incorporates error magnitudes from the public
  MCP3201 datasheet, under a clearly specified synthetic error model.
- Proof artifacts can be replayed independently of an SMT solver.
- Full-pool target classifications and decision outcomes are separated
  from resource-limit skips and UNKNOWN outcomes.

## Reference results

| Metric | Result |
|---|---:|
| Certified minimum suites | 34/34 |
| Exact agreement with explicit hitting set | 31/31 completed |
| Explicit enumeration budget skips | 3 |
| Greedy uses more stimuli than the optimum | 2/31 |
| Median explicit/lazy time ratio (matched cases) | 1.106 |
| Total necessary clauses (lazy vs explicit) | 203 vs 623 |
| Total selected-suite proof bytes (lazy vs explicit) | 62,641 vs 120,164 |
| Optional direct SMT agreements | 412/412 |

The time ratio is the median of per-case ratios of three-run medians;
values above 1 favor the lazy method. This is a modest overall timing
benefit on one Linux machine, not universal superiority. For the
datasheet-informed subset alone it was 0.928, favoring explicit
enumeration slightly. The proof-size measurement includes the selected
indices, necessary constraints and selected-suite proof transcripts,
excluding data shared by both algorithms. See RESEARCH_NOTES.md.

## Files

- `calibproof/continuous.py`: exact continuous-offset quotient and
  rectangle decision proofs (now also supports explicit code intervals).
- `calibproof/suite.py`: lazy minimum-suite generation.
- `calibproof/suite_verify.py`: proof replay and cardinality checks.
- `calibproof/explicit_cover.py`: exact explicit and greedy baselines.
- `calibproof/adc_profile.py`: datasheet-informed synthetic ADC envelope.
- `calibproof/final_validation.py`: complete comparative experiment.
- `calibproof/final_verify.py`: proof, summary, and timing-table replay.
- `calibproof/final_smt_check.py`: optional separate SMT decision audit.
- `tests/`: regression, independent-oracle and tamper tests.
- `results_final_validation/`: reference CSV/JSON evidence and SMT audit.
- `README_v01.md` through `README_v06.md`: prior version instructions.
- `CalibProof_Research_Gap_and_Validation_Plan.md`: prior-art and gap plan.

The file verifier checks the mathematical certificates and consistency
of the declared CSV aggregates; it does not establish the authenticity
of recorded wall-clock measurements. The optional SMT audit is separate.

## Limits

The minimum is global only over the specified finite input pool and
modeled hypotheses and uncertainties. The simulated ADC envelope is an
illustrative additive model, not an exact MCP3201 physical transfer
function or a device guarantee. There are no physical measurements.
Research novelty has not been proven; calibration test selection, formal
fixed-point verification, and implicit hitting sets all have prior art.
This release supports an evidence-based research investigation.
