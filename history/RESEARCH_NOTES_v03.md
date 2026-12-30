# v0.3 research record

## Problem and model

Can independent coefficient/output quantization alter pairwise identifiability
under bounded measurement noise and a shared nuisance offset? Can a symbolic
integer formulation independently verify the finite enumeration result?

Let a be the ADC code, A ADC bits, C coefficient fractional bits and O output
fractional bits. Gain G and uncertain bias B are signed Q3.C integers, with
nearest-even coefficient quantization. The allowed offset is one of
{-1/32, 0, 1/32} (normalized units), constant across the entire suite for each
hypothesis separately. The ideal ADC is a floor quantizer with clipping and
a 1 V reference. The input voltage may be independently perturbed within
±noise_uv at each measurement.

The pre-limit output integer is:

    R = round_h(G * a * 2^O / (2^A * 2^C)) + round_even(B * 2^O / 2^C)

The model optionally clips R and finally applies signed Q1.O saturation or
wrap. The wide intermediate multiply has no hardware-width overflow.
Bias conversion is a separate nearest-even rounding operation: this is an
explicit chosen arithmetic architecture, not universal hardware behavior.
On the C=O diagonal the v0.2 architecture is recovered (verified across all
30 prior default settings).

The six synthetic hypotheses are normal, gain change, bias change, different
product rounding, output wrap, and output clipping. Only the specified single
changes are modeled. No stochastic distribution or real-world fault rate is
assumed.

## Formal interpretation

For each test t and model pair, let M_t be the set of offset index pairs (i,j)
for which the two models can produce an equal output using their respective
allowed ADC codes. Since noises are independent across tests conditional on
the offsets, the models share an observation vector exactly when the
intersection of M_t over all tests is nonempty. Thus an empty intersection is
a conditional separation certificate. In the bit masks, bit k corresponds
to offset indices (k // number_of_offsets, k % number_of_offsets) in
the order of the offset list. An empty mask at one test is the marginal
baseline; it is sufficient but not necessary for joint separation. The
nominal reference uses zero noise and zero offsets; nominal is not a guarantee.

The symbolic SMT-LIB encoding uses two bounded integer offset indices for
the whole suite, two bounded integer ADC variables per test, and equality of
exact rounded/limited output expressions. It uses symbolic ADC intervals,
not a disjunction over every ADC code. SAT produces a possible shared vector
which is replayed using the direct fixed-point conversion; UNSAT proves no
such vector exists within this model. UNKNOWN is explicitly retained.
The minimum suite is found exactly by searching subsets of the nine provided
test stimuli. It is independent of SMT and preserves only the pairs separable
using the full candidate set, not necessarily all 15 pairs.

## Observed reference results

- 64 default configurations: 8/12-bit ADC, C and O each in {2,3,4,6}, noise
  0/1000 µV. 960 model-pair SMT decisions agreed with enumeration; 0 UNKNOWN.
- 9 scaling configurations, 8/12/16-bit ADC and three noise bounds: 135 more
  decisions agreed; 0 UNKNOWN. 29 unit tests passed with native Z3.
- Three default configurations have one extra joint separation beyond
  the marginal baseline. They are (ADC,C,O,noise_uv) = (8,6,2,0),
  (8,6,2,1000), (12,6,2,0). The model pair is gain_error vs offset_error.
  In (8,6,2,1000), joint separates 12/15, marginal 11/15. This is a
  reproducible example of shared offset information helping diagnosis.
- Independent precision settings show that additional bits do not guarantee
  greater distinguishability in this model. For 12-bit ADC and 1000 µV noise,
  C=6, O=4 separates 14 pairs; C=6, O=6 separates 13, with a changed test-suite
  size. This is a model-specific empirical result, not a general theorem.
- The larger ADC/noise experiment shows that symbolic and enumerative
  performance can change with domain size. Timings are a single run on one
  machine, and work differs between columns. Do not claim a verified speedup
  or benchmark superiority from these data alone.

## Research limitations and next steps

The proof is exact only for the given finite offset set, fixed test set,
ideal ADC and precisely defined arithmetic. A SAT vector is a mathematical
counterexample, not a measured hardware observation. The uncertainty bounds,
sample models and input list are synthetic. There is no certificate of
novelty. Existing formal diagnosability, fixed-point verification and
test-selection methods overlap substantially with this work.

Next: verify the identified gap against a focused literature review; derive
and test an extension from three discrete offsets to a continuous or
quantized interval of offset values; compare on common workloads, vary
hypotheses/reference inputs and report negative outcomes. A defensible
research contribution would require a validated distinction from prior
work, clear formal results, reproducible experiments and limitations.

### Small checkable certificate of the joint/marginal difference

For ADC=8, C=6, O=2, noise=1000 µV, the gain_error/offset_error pair
has a nonempty nine-bit mask of 219 (binary 011011011) at input 0 µV
and 292 (binary 100100100) at input 125000 µV. Their bitwise AND is
zero, so no fixed offset assignment survives both tests. All nine masks
are nonempty individually: the marginal baseline misses this separation.
This is a concrete example useful for explaining the method, not a claim
that intersecting feasible sets is a new mathematical technique.
