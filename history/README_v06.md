# CalibProof v0.6 — exact minimum calibration test-suite selection

A zero-cost offline research prototype for synthetic civilian scientific
instrumentation. This version uses the v0.4 exact continuous-offset
decision engine to select the smallest stimulus subset that preserves
every model-pair distinction achievable by the entire candidate pool.
It is not a hardware-certified calibration tool.

## Windows / VS Code

Extract fully and open the inner `CalibProof_v06` directory. Run:

```powershell
python -m calibproof.v06 --out my_results_v06
python -m calibproof.v06_verify my_results_v06/suite_results.json
python -m unittest discover -s tests -v
```

Reference output (18 configurations):

```text
Verified optimal suites: 18/18
Exhaustive agreement: 18/18 configurations; 0 not compared conclusively
Matched pair queries: CEGIS=812, exhaustive=10025
```

The standalone checker should print:

```text
Verified 18 minimum suites, 220 preserved pair separations, 2040 smaller-subset exclusions; 0 unresolved configurations (not proofs).
```

57 tests passed on the Linux reference machine. The v0.6 algorithm,
baseline and proof verifier use only Python's standard library. Z3 is
optional for older tests (install `python -m pip install z3-solver` if
needed). The v0.4 SMT regression now uses the 30-second timeout that
resolved the earlier Windows test issue; its conclusive-result assertions
are unchanged. The benchmark v0.5 timeout remains unchanged.

## Reproduce a single example

```powershell
python -m calibproof.v06 --case A8_low_requant --pool-sizes 9 17 25 --out my_example_v06
python -m calibproof.v06_verify my_example_v06/suite_results.json
```

For the nine-stimulus pool, 12/15 model pairs are separable with the
full pool. The minimum subset is [0, 125000, 999999] microvolts; the
three remaining model pairs cannot be separated by that pool under
the stated model. Expanding this same case to 25 candidates increases
the full-pool separable pairs to 14/15; the 3 selected stimuli are
125000, 156250 and 906250 microvolts.

**Important:** "minimum" means globally minimum cardinality among
subsets of the explicitly provided finite candidate pool. It does not
mean optimal over every possible real-valued input voltage, nor does
it imply all possible physical faults can be isolated.

## Method

1. Classify all 15 model pairs with the full pool; preserve exactly
   those with certified separation.
2. Start with an empty selected set and compute the smallest set
   satisfying all currently known necessary constraints.
3. Check selected-set separation for every target pair. An ambiguity
   witness fixes two feasible offsets that collide on the selected
   stimuli. Find the candidate inputs that prevent collision for
   those fixed offsets: any valid suite must include at least one.
4. Add each new necessary hitting-set constraint; repeat.
5. Once all target pairs are proved separated, return the minimum
   suite plus its witnesses/clauses and certificate transcripts.

The checker directly recomputes every necessary constraint from the
stored offsets, replays full-pool and selected-suite proofs, and
tests every smaller subset against the necessary constraints.
No solver is needed for the proof checker. The exhaustive baseline
searches subsets by cardinality and lexicographic index order using
the same exact pair solver, without counterexample-guided constraints.

The master is exact subset enumeration over cheap bit masks, not a
general optimization solver. The comparison counts pair queries,
including the vacuous empty-suite classifications; the shared
full-pool classifications are excluded. Timing is recorded separately,
not a universal speed guarantee. All resource limits are explicit:
a budget exhaustion returns UNKNOWN rather than an optimality claim.

## Files

- `calibproof/suite.py`: optimum-generation algorithm and exhaustive baseline.
- `calibproof/suite_verify.py`: feasibility and minimum-cardinality proof checker.
- `calibproof/v06.py`: experiment driver.
- `calibproof/v06_verify.py`: saved proof and summary verifier.
- `tests/test_v06.py`: independent explicit-vector oracle and tamper tests.
- `results_v06/suite_results.json`: detailed proof artifacts.
- `results_v06/summary.csv`: minimum sizes, selected stimuli, pair counts and query counts.
- `results_v06/timings.csv`: single-run timing data.
- `RESEARCH_NOTES.md`: exact derivation, results, scope and previous benchmark feedback.

Use `--quick` for just the first two configurations across pool sizes;
`--no-baseline` skips exhaustive subset comparison but retains certificate
checking. All prior versions and generated reference data are retained.
