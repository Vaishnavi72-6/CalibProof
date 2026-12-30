# CalibProof v0.4 — research notebook

## Research question

How can pairwise diagnosability of a precisely specified, fixed-point
measurement chain be verified over **all** constant offsets in a closed real
interval, rather than a few chosen samples, while providing human-checkable
evidence for both ambiguity and separation?

The candidate contribution to investigate is a specialized combination of
exact bias-domain compression, wrap-aware rectangle pruning, and replayable
certificates for this arithmetic pipeline. The component ideas
(quantization images, branch-and-bound, active model discrimination, and
SMT) are not themselves claimed as original. The contribution and scope
must still be checked against the literature.

## Model and exact reduction

Use the same six synthetic hypotheses and nine input voltages as v0.3.
Each hypothesis has one constant offset u in [L,U]; the two hypothetical
systems can have different admissible offsets. Independent per-test analog
noise is bounded by +/-N microvolts. The ADC is ideal, unipolar and a floor
quantizer with end clipping and 1 V reference. Thus reachable ADC codes at a
test are every integer between the quantized lower and upper voltage bounds.

Let C and O be coefficient and output fractional bit counts. For a nominal
bias beta, the raw signed Q3.C bias code is

    B(u) = saturate_Q3.C(round_even(2^C * (beta+u))).

Define b0=B(L), b1=B(U). B is monotone, and each integer between its endpoint
codes is reached somewhere in the continuous interval: nearest-even rounding
does not skip integer codes when its input varies continuously, while
saturation only clamps endpoints. Thus the reachable raw set is EXACTLY
[b0,b1] intersect the integers, including half-even boundary cases.

The effective output bias is

    E(B) = round_even(B * 2^O / 2^C).

If O>=C, E is B times the integer stride 2^(O-C). If O<C, consecutive
integer B values change E by either 0 or 1, so its image is exactly the
integer interval [E(b0), E(b1)] with stride 1. We therefore represent the
effective bias as stride * index, where the index has a contiguous integer
domain. All equivalent raw codes can be collapsed without discarding any
possible observation vector. Representatives are recovered by binary search
for a raw code and clamping the code center to the original interval; the
witness is independently replayed using the direct v0.3 conversion.

For a fixed gain and ADC code, the product is rounded at output precision
using the hypothesis-specific rounding mode. Add the effective bias, then
optional clipping, then saturation or modular wrap. This is an explicit
arithmetic architecture, not all possible hardware implementations.

## Rectangle algorithm and proof

For each pair, the search space is the Cartesian product of the two integer
index domains. At each test, for either hypothesis, the minimum/maximum
rounded product is obtained from its ADC interval endpoints (the product
and supported rounding modes are monotone, with reversed order for a
negative gain). Adding the endpoints of the bias-index interval gives a
sound integer raw range.

Apply monotone clipping/saturation to that range, or modular wrap. The wrap
image is exactly one or two intervals, or the entire signed code range if
the integer raw interval is sufficiently long. This is a sound
over-approximation of the reachable outputs; actual output sets may have holes.

- If the two output envelopes are disjoint at some test, no point within
  the rectangle can share a complete observation vector. Reject the rectangle.
- Otherwise split the longer index interval in half.
- At singleton index pairs, enumerate each test's actual ADC output-code
  sets. The pair is ambiguous exactly when every test has a common output:
  independent per-test disturbances permit the selected codes to co-occur,
  while each offset is held fixed across all tests.

Termination: every split partitions the finite rectangle into strictly
smaller rectangles. The empty-stack outcome is UNSAT. A complete
preorder transcript records splits and one rejecting test per leaf.
A checker reconstructs the full partition, checking every disjoint
envelope or direct exact singleton rejection. It rejects incomplete or
invalid transcripts. The verifier can operate without Z3.

SAT returns explicit rational offsets and ADC codes, replayed through the
direct model. A user-configured node limit may return UNKNOWN instead;
no proof or separation count is assigned to UNKNOWN.

Worst case still involves the entire effective pair grid and actual output
sets; there is no proof of polynomial complexity or universal speed advantage.

## Reference experiment design

- Default: ADC 8/12, C={4,6,8,10}, O={2,3,4,6,8}, noise={0,1000},
  offset bound 1/32; 80 configurations x 15 pairs = 1200 judgments.
- Stress: ADC 8/12, C={4,6,8,10}, O={3,4,6,8}, noise={0,1000,10000},
  five bounds {1/64,3/64,1/16,3/32,1/8}; 480 configurations x 15 pairs.
  This is a follow-up exploratory sweep, not a preregistered experiment.
  All settings are retained, including the negative results.
- Scaling: ADC 8/12, C=16, O={2,6,12}, 1000 uV, offset bound 1/32.

Default reference: 1066 separations with replayed certificates, 134
ambiguities with validated witnesses, zero tree UNKNOWN and zero sampled
false separations. Continuous and three-point counts agree for this
specific original bound. The direct raw-code SMT formulation agrees
with all 1200 tree decisions in the reference QF_LIA solver run.

### Explicit stress counterexample

At ADC=8, C=6, O=6, noise=1000 uV, U=3/32, L=-3/32, the sampled baseline
separates 13/15 pairs, while continuous analysis separates 11/15.
Two baseline separations are contradicted by feasible unsampled offsets.
For normal versus offset_error, both effective biases can equal +1/32:
normal can use u=+1/32; offset_error has nominal bias 1/8 and uses
u=-3/32. The identical gain and bias then produce the same observation
at every test. +1/32 was absent from the three-point grid
{-3/32,0,+3/32}. This is a concrete counterexample to inferring global
separation from the samples, not a new general theorem about sampling.

## Focused related-work check (not exhaustive)

1. Scott, Findeisen, Braatz, Raimondo (2014), "Input design for guaranteed
   fault diagnosis using zonotopes", Automatica 50, 1580–1589.
   https://doi.org/10.1016/j.automatica.2014.03.016
   Prior work on guaranteed separation with bounded disturbances and
   input design. Do not claim bounded-uncertainty diagnosis as new.
2. Raimondo, Marseglia, Braatz, Scott (2016), "Closed-loop input design
   for guaranteed fault diagnosis using set-valued observers",
   Automatica 74, 107–117. https://doi.org/10.1016/j.automatica.2016.07.033
   Prior work using general polytopic uncertainties and guaranteed diagnosis.
3. "An SMT Theory of Fixed-Point Arithmetic" (2020).
   https://pmc.ncbi.nlm.nih.gov/articles/PMC7324132/
   Formal fixed-point semantics and solver decision procedures already exist.
4. "Verifying fragility in digital systems with uncertainties using DSVerifier
   v2.0" (2019), Journal of Systems and Software 153, 22–43.
   https://doi.org/10.1016/j.jss.2019.03.015
   Prior formal verification of uncertain fixed-point digital systems.
5. Niu, Gah, Yong (2023), "Active Model Discrimination for Piecewise Affine
   Inclusion Systems", IFAC-PapersOnLine 56, 9448–9454.
   https://www.sciencedirect.com/science/article/abs/pii/S2405896323005906
   Prior bounded-noise model discrimination and maximizing separated pairs.

These sources overlap with substantial aspects of CalibProof. The targeted
search does not establish that the particular compression/certificate
combination is absent from other work. No first-ever, patentability, paper
acceptance or recruiter outcome is promised.

## Limitations and next experiment

This study covers a constant additive offset in a closed real interval,
not continuous unknown gain, temperature drift, nonlinear sensor models,
or dynamic error states. Input voltages remain a chosen discrete suite.
All model parameters are synthetic; exactness is conditional on these
equations. The experiment does not validate any physical device.

For a paper: define a formal research hypothesis and compare the proposed
certificate method against a raw-enumeration oracle, direct SMT, and an
uncompressed rectangle algorithm on matched workloads. Report runtime
distributions across repetitions, memory, certificate sizes, negative
results, and proof checking time. Select additional public civilian
instrumentation specifications or open data only when properly sourced.
Consider robust test-suite search and calibration-resolution tradeoffs,
but do not claim novelty before a broader literature review.

## Completed stress and scaling reference runs

- All 480 exploratory stress settings completed with zero tree UNKNOWN
  (7,200 pair judgments). There were 72 sampled false-separation instances
  across 36 settings. All occurred at bound 3/32 and arose from the same
  two model pairs (normal/offset_error and offset_error/rounding_error);
  these correlated instances are not 72 independent fault discoveries.
  The stress sweep was tree-only; the selected counterexample setting
  was also checked pair-by-pair with direct SMT (15/15 agreement).
- Six high-coefficient-precision scaling settings completed with 90/90
  conclusive SMT comparisons. For C=16, bound 1/32, the largest raw
  bias-pair domain contains 4,097^2 = 16,785,409 possibilities. With O=2,
  the largest effective pair domain across the six models has just 2
  possibilities; O=6 has 25; O=12 has 66,049. These are exact
  representation sizes, not measured speedup factors.
- 1,305 conclusive tree/SMT comparisons across the default, selected
  counterexample, and scaling runs; no disagreement or UNKNOWN in those
  reference comparison runs. The full stress sweep was not SMT-checked.
- 40 unit tests passed, including previous-version regressions. Reference
  solver backend was the native Z3 library on Linux, not the Windows
  Python-package installation. The exact same SMT-LIB formulas are used
  by either backend.
