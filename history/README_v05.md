# CalibProof v0.5 — controlled research benchmark

An offline, software-only, synthetic **civilian scientific instrumentation**
project. v0.5 keeps the v0.4 continuous constant-offset model and its
certificate checker, and adds a matched benchmark to measure the impact of
domain compression rather than merely adding more simulation features.

## Start here on Windows

Extract everything and open the inner `CalibProof_v05` folder in VS Code.
You already installed Z3 for previous versions. Run:

```powershell
python -m unittest discover -s tests -v
python -m calibproof.v05 --quick --repeats 1 --smt required --out my_quick_v05
python -m calibproof.v05_verify my_quick_v05
```

The quick workload contains 6 configurations x 15 model pairs = 90
instances. With 4 enabled methods and 1 repetition it contains 360
run records, including explicit skipped enumeration records. All 48
tests passed on the Linux reference machine.

## Full benchmark

```powershell
python -m calibproof.v05 --repeats 3 --smt required --out my_benchmark_v05
python -m calibproof.v05_verify my_benchmark_v05
```

This takes longer than quick mode. The driver prints progress after each
of 16 configurations. It generates 240 decision instances, three
timings per method, and 2,880 records with all four methods enabled.
Times, ratios, and even solver timeout outcomes may vary by laptop.
If Z3 isn't available, use `--smt off` to benchmark the three
Python-only methods, or `--smt auto` to detect a backend.
The verifier confirms the record coverage and aggregate arithmetic, not
that times are authentic or that the physical model is valid.

## Four matched comparison methods

| Method | What it does |
| --- | --- |
| raw_enum | Exhaustive enumeration of every eligible raw bias-code pair, with precomputed output sets and early evaluation rejection |
| raw_tree | Rectangle branch/prune using raw bias-code indices and the same proof engine |
| compressed_tree | v0.4 exact effective-bias quotient-domain reduction and rectangle branch/prune |
| smt | Direct Z3 QF_LIA formulation of the raw bias and ADC variables |

All methods use identical equations, hypotheses, input tests, and
uncertainty bounds for each instance. Raw-tree and compressed-tree
use the same branch/prune and certificate code; the raw path uses an
optimized power-of-two bias conversion. The enumeration baseline
uses precomputed sets and does not purposely repeat ADC conversions
for all pairs. Z3 runs a fresh solver per instance, without tree setup.

The 10,000 raw-pair enumeration cap, 20,000 tree-node cap, and 3,000 ms
per-pair SMT timeout are explicit configurable resource limits.
Large enumeration domains are skipped a priori, not labeled failures.
An inconclusive tree or SMT result is UNKNOWN, never separated.

Every method and repeat constructs a fresh decision object. The
method order is shuffled with a recorded seed. Decision time includes
setup, solving and witness construction; separate replay time checks
the returned artifact. Only the tree methods export an UNSAT transcript.
No repeated-query incremental SMT implementation is benchmarked.

## Files in the benchmark folder

- `raw_runs.csv`: all repetitions, decisions, timings, skipped cases,
  tree-node counts and certificate sizes where applicable.
- `instance_medians.csv`: per-instance median/min/max decision times.
- `method_summary.csv`: coverage and statuses by method.
- `matched_comparisons.csv`: paired median time ratio per instance,
  with only fully conclusive repetitions of both methods.
- `comparison_summary.csv`: median matched ratios and wins/losses,
  also split into SAT and UNSAT.
- `metadata.json`: exact experiment matrix, hardware/software context,
  budgets, method set, repeat count and seed.
- `benchmark_report.md`: readable result tables and interpretation.

Reference data is in `results_v05_benchmark`; use distinct output
folders for new runs. Ratio = baseline time / compressed-tree time,
so values above one favor the compressed tree.

## Source

- `benchmark_methods.py`: noncompressed ablation and exhaustive baseline.
- `v05.py`: controlled benchmark driver and paired analysis.
- `v05_verify.py`: record-coverage and aggregate-audit tool.
- `tests/test_v05.py`: raw-domain and compressed-domain equivalence,
  budgets, certificates, and statistical aggregation tests.
- `RESEARCH_NOTES.md`: research interpretation and limitations.

All older experiments, reference folders, and commands are retained.
The v0.4 proof checker still runs independently of Z3. See
README_v04.md if you need those commands. No hardware or paid software
is necessary for these experiments.
