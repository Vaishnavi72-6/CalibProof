# CalibProof v0.6 — minimum stimulus suite research record

## Objective

For a finite stimulus pool V, preserve every pair of synthetic calibration
models that can be distinguished under the complete pool. Find a
minimum-cardinality subset S of V with that property, despite a continuous
constant offset interval and independently bounded voltage noise at each
test. The model, arithmetic, and exact pair decision engine are defined
in v0.4 (see RESEARCH_NOTES_v04.md).

A pair already ambiguous under V is not made distinguishable by any
subset. Full-pool SAT witnesses certify that limitation; full-pool UNSAT
transcripts define the targets. This objective does not force a false
claim of full separation of all 15 pairs.

## Derivation: necessary hitting constraints

Fix one target pair (h1,h2) and any admissible offsets (a,b). For each
candidate voltage v, define Y1(v,a) and Y2(v,b) as the exact finite sets
of possible output codes under the bounded per-test analog noise.

Define D(h1,h2,a,b) = {v in V : Y1(v,a) intersect Y2(v,b) is empty}.

The full-pool target property ensures D is nonempty for every feasible
offset pair. A subset S preserves separation for this pair if and only
if, for every admissible (a,b), S intersects the corresponding D.

Proof: If some offset pair has no rejecting test in S, then for each
selected stimulus there exists a common output code. Independent per-test
noise permits those codes to coexist, while the same offsets are used
throughout, forming a common observation vector. Conversely, a rejecting
test for every feasible offset pair precludes any shared observation
vector. The v0.4 quantization reduction makes the effective offset
domain finite even though the underlying offset interval is continuous.

We need not enumerate every D. Start with no constraints. For the
minimum-cardinality (lexicographically first) hitting set for known D
sets, query the exact pair solver. A SAT witness proves the selected
set fails and supplies an admissible offset pair. Its D is disjoint
from the selected set, so the new constraint cannot already be in the
master. Add it. A complete UNSAT check for all targets proves the
candidate is feasible.

Every known D is a necessary constraint for every feasible suite.
Consequently, the minimum cardinality of the relaxation is a lower
bound on the true optimum. When the candidate satisfies the full
pairwise separation objective, its size is also a valid upper bound.
The two bounds coincide, proving minimum cardinality.

Termination without resource limits follows from the finite number
of candidate subsets: each unsuccessful candidate is excluded by a
new necessary constraint; the entire pool satisfies every constraint.
Unknown classification, exhausted master/iteration budgets, or exceeded
baseline budget are not optimality evidence.

## Checkable proof artifact

For each configuration store:
- Full-pool proof or witness for all model pairs.
- Every distinct necessary D, its target pair, and rational offsets.
- Selected stimuli and separation transcript for each target.
- An optimization trace of candidate selections and added constraints.

The verifier independently computes D using direct fixed-point conversion
over each allowed ADC code, checks offsets and the upper-bound witnesses/
transcripts, checks that the selected set hits every clause, and exhaustively
checks that no smaller candidate subset hits all those necessary clauses.
The trace is informative; the correctness proof uses the stored clauses
and final certificates, not a trusted search history. This proof establishes
the optimum relative to the candidate pool and arithmetic assumptions.
The checker does not authenticate wall-clock times or physical hardware.

Worst-case combinatorial work remains exponential in pool size. The
implementation caps the candidate pool at 25. The master and lower bound
checker perform finite subset scans; no claim of polynomial complexity
or universal performance advantage.

## Experimental protocol and results

Six predefined exploratory settings, described by
(ADC bits, coefficient fractional bits, output fractional bits, noise uV,
symmetric normalized offset bound):
- (8,6,2,1000,1/32), (12,6,2,1000,1/32)
- (8,6,6,1000,3/32), (8,8,8,0,1/32)
- (12,10,6,1000,1/32), (12,16,12,1000,1/32)

Each tested on nested pools of 9, 17, and 25 inputs. The original 9
stimuli are augmented with eight, then all sixteen equally spaced
midpoints on a 1 V grid. The case selection is informed by earlier
experiments and is exploratory rather than preregistered.

Both algorithms share the full-pool classification and exact pair solver.
Baseline enumerates suites in cardinality/lexicographic order and rejects
at the first ambiguous target. The master enumerates cheap bit masks;
the proposed method batches all target checks each iteration. Pair-query
counts include empty-suite trivial classifications and exclude 15 shared
full-pool queries per case. These are algorithm workload metrics, not
runtime. Single-run timings are recorded but not used as a performance
guarantee.

Results (Linux/Python reference):
- 18/18 independently verified minimum suites; all agree with exhaustive
  cardinality-ordered baseline, including the lexicographic choice.
- 220 preserved pair separations across 18 configurations; 2,040 smaller
  subset candidates excluded by necessary constraints; no unresolved cases.
- 812 CEGIS pair queries versus 10,025 exhaustive pair queries on these
  matched workloads (91.9% fewer); each of the 18 cases has fewer queries.
- Minimum suite sizes 2 or 3; test-count reduction ranges from 66.7% to
  92% relative to the respective full pool. This is a count reduction,
  not measured reduction in physical calibration time or energy.
- A8_low_requant with 9 candidates: 3 tests preserve 12/15 separations,
  36 vs 87 pair queries. With 25 candidates: 3 tests preserve 14/15
  separations, 28 vs 1,763 pair queries.
- A12_low_requant has 10, 12, 14 full-pool distinctions for the 9, 17,
  25 pools respectively. The larger pool can improve attainable diagnosis,
  but it may increase the number of tests needed to preserve that stronger
  target set (2, 2, 3).
- 57 unit tests passed, including all previous regressions.

## User's independently executed v0.5 Windows benchmark (reported in chat)

The user supplied the terminal results and aggregate records on
2026-12-30. Their verifier reported 2,880 records covering 240 decision
instances and agreeing aggregate tables. All 48 tests passed after the
v0.4 solver timeout was increased to 30 seconds. Benchmark uses the
original 3-second per-query solver limit, not the increased test timeout.

| Baseline | Matched instances | Windows median time ratio (baseline/compressed) | Linux reference ratio |
|---|---:|---:|---:|
| Raw enumeration | 180 | 4.208676 | 4.565 |
| Raw tree | 240 | 1.051893 | 1.035 |
| Direct fresh-query SMT | 237 | 40.193938 | 41.849 (240 matched) |

The reported Windows raw tree was faster for 92 of 240 instances;
SMT had three instances with at least one UNKNOWN repetition, while
compressed and raw trees were conclusive on all 240. Raw enumeration
skipped 60 due to the admission cap. These are user-provided terminal
summaries; we did not obtain the raw timing records from their laptop
or independently inspect its hardware/environment. Fresh-solver overhead,
small workloads and differing completion cohorts limit interpretation.

## Related work / publication boundary

The minimum test cover / minimum test set problem is established:
Moret and Shapiro (1985), "On Minimizing a Set of Tests", SIAM Journal
on Scientific and Statistical Computing, doi:10.1137/0906067.
https://epubs.siam.org/doi/10.1137/0906067

Hitting sets for structural diagnosis test selection likewise have
prior art (see structural diagnosis tutorial, SAFE 2015):
https://faultdiagnosistoolbox.github.io/assets/pdfs/safe15_tutorial_4.pdf

Prior v0.4 and v0.5 research checks also identify set-based fault
discrimination, fixed-point verification and proof certificates.
The counterexample-guided hitting-set framework is not claimed as
new in isolation. The candidate contribution is its specialization
to exact quantized offset uncertainty and checkable upper/lower-bound
certificates for this civilian measurement model. A broader systematic
literature review, independent test data or grounded measurement
specification, and authors' own understanding of the code and
derivation are still necessary before claiming novelty/publication.

## Limitations

Synthetic single-fault hypotheses, static calibration arithmetic,
fixed gain per hypothesis, one constant offset uncertainty variable,
ideal ADC, independent bounded noise per voltage, discrete finite
candidate pool, and no hardware measurements. No claims for real
device safety or systems used by any specific employer. Use the
project to demonstrate engineering and mathematical understanding,
not to imply that the results are experimentally hardware-qualified.
Follow your institution/venue's AI assistance and authorship policies.
