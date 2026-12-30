# CalibProof v0.5 matched benchmark

Machine: Linux-6.18.64-x86_64-with-glibc2.41; Python 3.12.16; SMT: z3-native.
Cases: 16; repetitions: 3; fixed seed: 20261229.

## Completed instances

| Method | Conclusive | SAT | UNSAT | Unknown | Skipped |
|---|---:|---:|---:|---:|---:|
| compressed_tree | 240/240 | 53 | 187 | 0 | 0 |
| raw_enum | 180/240 | 39 | 141 | 0 | 60 |
| raw_tree | 240/240 | 53 | 187 | 0 | 0 |
| smt | 240/240 | 53 | 187 | 0 | 0 |

## Matched timing comparisons

Ratio = baseline median decision time / compressed-tree median decision time on the same instance.
Only instances conclusive on every repetition of both methods appear. Above 1 favors compression; below 1 favors baseline.
This is a one-machine synthetic workload comparison, not a general performance guarantee.

| Baseline | Status | Matched | Median ratio | Compressed faster | Baseline faster |
|---|---|---:|---:|---:|---:|
| raw_enum | all | 180 | 4.565 | 174 | 6 |
| raw_enum | sat | 39 | 2.831 | 37 | 2 |
| raw_enum | unsat | 141 | 5.989 | 137 | 4 |
| raw_tree | all | 240 | 1.035 | 135 | 105 |
| raw_tree | sat | 53 | 0.950 | 21 | 32 |
| raw_tree | unsat | 187 | 1.093 | 114 | 73 |
| smt | all | 240 | 41.849 | 240 | 0 |
| smt | sat | 53 | 61.875 | 53 | 0 |
| smt | unsat | 187 | 38.188 | 187 | 0 |

## Interpretation

- Each query uses the same model pair, candidate inputs and uncertainty bounds.
- Decision time includes per-instance setup and SAT witness construction; standalone artifact checking is timed separately.
- Raw enumeration skips instances exceeding the predeclared raw pair budget. Tree node limits and SMT timeouts are different resource controls; unknown is not separated.
- For UNSAT, only the tree methods export an explicit replayable proof transcript. SMT UNSAT and enumeration UNSAT are algorithm decisions, not exported proof objects.
- The baseline and compressed methods share a fixed-point specification; this checks implementation agreement, not real device behavior or novelty.
- Runtime ratios are measured, not derived from representation-size ratios. Negative results and skipped instances remain visible.
