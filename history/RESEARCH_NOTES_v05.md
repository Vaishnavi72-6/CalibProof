# v0.5 — benchmark methodology and research direction

## Research claim to evaluate (not an established novelty claim)

Under the explicitly defined fixed-point arithmetic of CalibProof,
the exact effective-bias quotient domain preserves SAT/UNSAT decisions
relative to the full raw coefficient-code domain. Does that reduction
improve search behavior and proof size, beyond the benefits of generic
interval pruning?

See RESEARCH_NOTES_v04.md for the exact domain-image argument,
certificate proof, counterexample to three-point sampling, model and
limitations. The scientific object is the synthetic static measurement
chain, not a device-specific calibrated model.

## Protocol

- Same six hypotheses; all 15 unordered pairs; same nine input voltages
  for every method. No selecting only favorable model pairs.
- Sixteen cases: ADC 8 or 12 bits, each crossed with eight settings
  (coefficient fractional bits, output fractional bits, noise uV,
  normalized symmetric offset limit):
  (6,2,1000,1/32), (6,6,1000,3/32), (8,8,0,1/32),
  (10,2,1000,1/32), (10,6,1000,1/32), (10,10,1000,1/32),
  (16,2,1000,1/32), (16,12,1000,1/32).
- This is a designed exploratory workload, not an independently
  preregistered validation; includes settings motivated by v0.4 results.
- Four methods, with three independent fresh-object invocations per
  method/instance. Method order shuffled within repeat using a seeded
  pseudorandom generator. All timings on one machine sequentially.
- Raw-tree ablation shares the search, range envelopes, point testing,
  caching, splitting heuristic and checker with the compressed tree.
  The only substantive representation change is the index domain and
  index-to-effective-bias/representative conversion. Raw conversion
  uses precomputed power-of-two scaling; no deliberate inefficiency.
- Raw enumeration precomputes actual output-code sets at all eligible
  raw bias codes, then searches possible pairs and stops on first common
  vector. Caps are disclosed; this is one implementation of a baseline,
  not a comparison against every possible optimized enumeration.
- Direct SMT encoding has a fresh solver context per query. Encoding,
  parsing, solver startup and solving are included in decision time.
  A specialized solver can outperform such small fresh generic queries,
  but an incremental, batched, or differently tuned solver is not
  covered by this benchmark.
- Run order is reproducible but actual timings are not deterministic.
  GC between invocations is excluded from timing; separate artifact
  checking is timed outside the decision call. No concurrent benchmark
  jobs or tests during the measured reference run.
- 10,000 raw-pair admission cap; 20,000 searched tree nodes; 3 s timeout
  per SMT query. Different budget types are not equal wall-time limits.
  Skips are recorded and excluded from matched ratios; UNKNOWN is not a
  decision. All available conclusive answers must agree, including
  across repeated calls.
- No machine-controlled CPU affinity/frequency, multi-machine study,
  memory profiler, confidence interval or hardware experiment. Three
  repetitions are an initial descriptive benchmark, not sufficient to
  assert broad statistical superiority.

## Outcome metrics

Decision status (SAT ambiguity / UNSAT separation / UNKNOWN / skipped);
raw/effective index pair domain size; median of repetitions per
instance; matched baseline-median divided by compressed-median ratio;
wins/losses; minimum and maximum measured times. Decision time includes
initialization and solving; each SAT witness is validated, and tree
UNSAT evidence is replayed separately. Tree transcript byte size
measures compact JSON encoding of the proof steps only, not the
configuration metadata, executable, or solver memory. Tree node
counts do not include root witness probes; the raw records retain probe
counts separately.

The aggregate ratio is a median across the matched instance ratios,
not a ratio of total times or a claim of universal speedup. Compare
SAT and UNSAT separately because early witnesses change work. Classify
all cases and report negative results, not merely the best speedup.

## Related work and novelty boundaries

Earlier targeted review in v0.4 identified active set-based diagnosis
and uncertain fixed-point SMT verification. Additional focused
references show interval arithmetic and certificate-based checking
also have established prior art:

- Fagarasan, Ploix, Gentil (2004), "Causal fault detection and isolation
  based on a set-membership approach", Automatica 40, 2099–2110.
  https://doi.org/10.1016/j.automatica.2004.06.021
  Existing interval-based handling of uncertain model parameters.
- "Bounding nonconvex feasible sets in set membership identification:
  OE and ARX models with quantized information", IFAC Proceedings
  Volumes 45 (2012), 1191–1196.
  https://doi.org/10.3182/20120711-3-BE-2027.00189
  Existing use of model structure to handle set-membership problems with
  quantized observations. This is particularly relevant prior art.
- "A Certificate-Based Approach to Formally Verified Approximations"
  (ITP 2019).
  https://drops.dagstuhl.de/storage/00lipics/lipics-vol141-itp2019/LIPIcs.ITP.2019.8/LIPIcs.ITP.2019.8.pdf
  Prior approaches combining rigorous numerical intervals and
  certificate validation. Our Python transcript replayer is not a
  proof-assistant formalization.

The specialized fixed-point-bias reduction and proof-producing search
combination is a candidate contribution; no claim of being the first
such algorithm is established by these searches. A publishable result
requires a broader literature study, stronger independent experimental
validation, and author understanding and verification of the derivation,
code and limitations. The user should follow their institution's and
target venue's policies on disclosure of AI-assisted development.

## Next research decision

Compare robust minimum stimulus suites under continuous uncertainty,
or evaluate a properly sourced public civilian measurement specification.
Before adding a feature, select the research hypothesis and a validation
protocol. Do not claim that these synthetic results prove behavior of
physical ADCs, space systems, or any employer's hardware.

## Reference results (optimized baselines; final run)

Native Z3 on Linux, Python 3.12.16; 16 configurations x 15 pairs x three
repetitions per method; 2,880 run records including skips. 48 regression
and benchmark tests passed.

| Method | Conclusive instances | SAT | UNSAT | UNKNOWN | Skipped |
|---|---:|---:|---:|---:|---:|
| Compressed tree | 240/240 | 53 | 187 | 0 | 0 |
| Raw tree | 240/240 | 53 | 187 | 0 | 0 |
| Raw enumeration | 180/240 | 39 | 141 | 0 | 60 |
| Direct fresh-query SMT | 240/240 | 53 | 187 | 0 | 0 |

No disagreements among conclusive decisions. The 60 enumeration skips
are the four C=16 cases, each with 15 pairs; they are not failures.

Final median paired time ratios (baseline / compressed tree):
- Raw enumeration: 4.565 across the 180 eligible instances (174 wins,
  6 losses for compressed). This is descriptive for the enumerator and
  admission policy, not an asymptotic result.
- Raw tree: 1.035 across 240 instances (135 wins, 105 losses).
  UNSAT median ratio 1.093, SAT median ratio 0.950. Compression
  therefore has a modest measured overall time benefit and can be
  slightly slower for early-witness cases.
- Fresh direct SMT: 41.849 across 240 instances. This large ratio is
  dominated in part by the cost of fresh generic solver setup on
  small queries, and not a claim to outperform Z3 in general.

The stronger structural evidence is that the two tree variants produce
the same decisions while their 187 UNSAT transcripts collectively
contain 719 raw-tree versus 419 compressed-tree search nodes;
compact JSON transcript bytes sum to 9,347 versus 5,447 (41.7% smaller
total). Both methods have a median certificate length of 13 bytes:
many instances are rejected by a single range check. The aggregate
reduction is concentrated in cases where output-bias aliases otherwise
create extra branches; it is not a uniform reduction on every problem.

An initial development run used more expensive raw bias arithmetic
and unnecessarily performed tree setup for the SMT baseline. These
were corrected before the final benchmark. Only optimized-baseline
results above and in results_v05_benchmark are used for conclusions.
This matters: the optimized raw-tree median ratio is close to 1,
rather than the larger preliminary ratio. Report that negative finding
explicitly and do not equate the mathematical domain-size reduction
with an equivalent speedup.

The most defensible current contribution is a checked reduction in
representation and aggregate proof/search burden for this particular
finite arithmetic model. The claimed practical gain needs validation
on more complex civilian models and more diverse experimental setups.
