# CalibProof — Research gap audit and final validation plan

**Status:** v0.6 prototype; 30 December 2026.  
**Scope:** synthetic civilian fixed-point scientific measurement and
calibration; zero-cost software workflow.  
**Research maturity:** reproducible prototype, not yet a demonstrated original
research contribution or hardware-validated instrument.

## Executive assessment

CalibProof is a substantial ECE software project: it models ADC quantization,
fixed-point processing, uncertain constant offset, bounded independent
measurement perturbations, and six hypothetical fault behaviors. It can
prove when a pair cannot share an observation vector, return a replayable
ambiguity witness when one exists, and find a minimum-cardinality stimulus
subset preserving all separations from a defined finite candidate pool.

The generic ingredients are established: set-membership model discrimination,
quantization-aware verification, interval pruning, minimum test cover, and
implicit hitting sets. The candidate contribution is the particular exact
effective-bias domain reduction and combination of separation/optimality
certificates for the stated arithmetic model. The current evidence does NOT
justify calling this the first such method or promising publication.

## Verified development evidence

These are reference runs included in the delivered v0.6 package, not hardware
measurements.

| Finding | Scope and result | Qualification |
|---|---|---|
| Continuous offset reference | 80 cases, 1,200 pair determinations, 1,066 separation certificates and 134 witnesses | Exact conditional on the synthetic model |
| Sampling failure | 72 instances in 36 of 480 stress settings | Same two pair types; exploratory; not 72 independent fault mechanisms |
| Representation reduction | At C=16, O=2, max raw grid 16,785,409 pairs vs max effective grid 2 | Exact domain cardinality, not equivalent speedup |
| Controlled decision benchmark | 240 distinct instances; compressed tree 240 conclusive; all available other conclusive decisions agree | Raw enumeration capped at 10,000 raw pairs; 60 skipped |
| Proof burden | 719 vs 419 summed UNSAT nodes; compact transcripts 9,347 vs 5,447 bytes | 41.7% lower aggregate transcript size; same median transcript size |
| v0.6 optimization | 18/18 finite-pool optimal suites; 220 preserved separations; 2,040 smaller subsets excluded | 6 exploratory parameter settings × 3 nested finite pools |
| v0.6 workload | 812 vs 10,025 pair queries; 91.9% fewer in the matched comparison | Excludes shared full-pool classification; includes vacuous empty-subset queries; not runtime |
| Regression | 57/57 tests passed on reference Linux environment | User reported completing v0.6 tests on Windows; no v0.6 terminal log or raw output inspected |

The user's earlier v0.5 terminal output reported 48/48 tests and a verified 2,880
run-record benchmark. Windows median matched ratios were 4.209 against raw
enumeration, 1.052 against uncompressed tree, and 40.194 against a fresh-query
SMT solver; the latter had 3 unresolved instances. This confirms reported
cross-platform reproduction of the main trends but does not establish generic
statistical performance superiority. The results do not represent ISRO or
DRDO equipment.

## Focused related-work audit

This is an initial search-based screening using public publication records,
abstracts and available text excerpts, NOT a systematic review of every full
paper, patent, thesis or code repository. Searches included phrases relating
to set-membership model discrimination, minimum test selection, implicit
hitting sets, quantized fault diagnosis, ADC static testing, and fixed-point
verification. In particular, search hits below should be retrieved and read in
full before writing the related-work section of a submitted paper.

| Work | Established result relevant to CalibProof | Candidate specialization to examine |
|---|---|---|
| Moret & Shapiro (1985), On Minimizing a Set of Tests | Minimum test sets preserving discrimination have established exact and heuristic solutions. | The tests here reject feasible *shared constant-offset pairs* instead of fixed binary signatures; minimum test selection itself is not novel. |
| Scott et al. (2014), Input Design for Guaranteed Fault Diagnosis Using Zonotopes | Bounded-uncertainty input design for guaranteed fault separation. | Our comparison is a static integer arithmetic chain and an explicitly finite stimulus pool. |
| Niu, Gah & Yong (2023), Active Model Discrimination for Piecewise Affine Inclusion Systems | Set-based model discrimination under bounded noise, including maximizing separations when all cannot be separated. | Distinguish exact rounding, saturation, wrapping and an optimal finite-pool subset with proof artifacts; do not claim the objective is new. |
| Saikko, Wallner & Järvisalo (2016), Implicit Hitting Set Algorithms for Reasoning Beyond NP | Generic optimal constraint-generation approach using minimum hitting sets and counterexamples. | v0.6 is a domain-specific instantiation; counterexample-guided hitting sets are not a new generic algorithm. |
| Baranowski et al. (2020), An SMT Theory of Fixed-Point Arithmetic | Formal fixed-point semantics and solver decision procedures already exist. | Examine separate coefficient and output bias quantization, the exact quotient of bias states, and the pairwise measurement certificates. |
| Hałgas (2023), Soft Fault Diagnosis in Linear Circuits | Test selection with tolerances and measurement uncertainties, including simulation and laboratory evidence. | Our present study is digital measurement arithmetic, with no laboratory data; this gap in validation matters. |
| Satish, Vora & Sinha (2005), A Time Efficient Method for Determination of Static Non-Linearities of High-Speed High-Resolution ADCs | Hardware ADC static-test time reduction is a long-established objective. | CalibProof targets diagnosis of hypothesized transfer/processing behaviors, not measurement of all ADC transition levels or full INL/DNL characterization. |

### Sources to read

1. Moret and Shapiro, SIAM (1985): https://doi.org/10.1137/0906067
2. Scott et al., Automatica (2014): https://doi.org/10.1016/j.automatica.2014.03.016
3. Niu et al., IFAC-PapersOnLine (2023): https://doi.org/10.1016/j.ifacol.2023.10.239 ; open author copy: https://bpb-us-e1.wpmucdn.com/sites.northeastern.edu/dist/e/2626/files/2023/10/2457.pdf
4. Saikko et al., KR (2016), extended paper: https://www.dbai.tuwien.ac.at/user/wallner/files/SaikkoWJ2016.pdf
5. An SMT Theory of Fixed-Point Arithmetic, IJCAR (2020): https://pmc.ncbi.nlm.nih.gov/articles/PMC7324132/
6. Hałgas, Measurement (2023): https://doi.org/10.1016/j.measurement.2023.113061
7. Satish et al., Measurement (2005): https://doi.org/10.1016/j.measurement.2005.06.003

The differences in the table are candidate comparison dimensions, not evidence
that the other work lacks every feature. Full-text review and citation-chaining
are needed to rule out the closest overlapping variants.

## Proposed research question (not an established novelty claim)

For a static fixed-point measurement chain with a common unknown offset across
all stimulus observations and independent bounded measurement perturbations,
can an exact effective-output-bias quotient and a separation-oracle-guided
minimum hitting set yield smaller proof artifacts and fewer exact decisions
than strong, equivalent baselines, while producing a replayable certificate
of both feasibility and finite-pool minimum cardinality?

Possible manuscript working title:
"Certificate-Based Minimum Test-Suite Selection for Fixed-Point Measurement
Chains under Bounded Offset Uncertainty."

### Stronger baselines before making a paper claim

The current exhaustive-subset comparison is a legitimate oracle but is not
enough to establish comparative utility against existing test optimization.

1. **Explicit effective-domain hitting set.** Enumerate all effective bias
   pairs for each full-pool separated model pair within a predeclared domain
   budget. Compute exact rejecting-stimulus masks by evaluating actual output
   sets. Deduplicate masks, and solve the same exact minimum hitting-set
   master. This provides a strong alternative to lazy constraint generation.
2. **Greedy hitting set on those same explicit masks.** Choose the stimulus
   that hits the most currently unsatisfied masks and report the result,
   including exact checker verification. Compare suite cardinality to the
   proved optimum; do not label greedy as optimal unless proved.
3. **Ablations.** Raw bias-domain versus quotient-domain checks with the same
   search code; explicit versus lazy clauses with the same master; common
   full-pool target classification and identical test/model inputs.
4. **Reporting.** For each method record completion, unknown/skipped reasons
   and same agreed cardinality for exact methods. Record model-pair calls,
   explicit bias tuples visited, masks formed, master subsets examined,
   certificate bytes, replay time, and total elapsed time with initialization
   and construction included. Different units of work are separate metrics.
   Use fixed resource limits, repeated timings, record machine/software
   metadata, and preserve negative results. Do not compare a method's
   inexpensive bitmask work directly to a model query as if equal cost.

### Zero-cost civilian measurement case grounded in public specifications

Use the manufacturer's MCP3201 12-bit SAR ADC documentation as an example of
a public instrumentation component specification, not a measured dataset.
The datasheet's DC Accuracy table gives maximum offset error ±3 LSB and
gain error ±5 LSB under stated conditions (including 5 V supply/reference,
100 ksps and the documented temperature range). At 5 V, an ideal LSB is
5/4096 V (~1.221 mV), so 3 LSB is ~3.662 mV and 5 LSB is ~6.104 mV.
Check the precise transfer convention and specifications in the actual
data sheet; these figures belong to the physical ADC stage, NOT the unknown
post-ADC software bias parameter in CalibProof.

Source: Microchip, MCP3201 product page and data sheet DS21290F, electrical
characteristics: https://www.microchip.com/en-us/product/MCP3201
https://ww1.microchip.com/downloads/aemDocuments/documents/APID/ProductDocuments/DataSheets/21290F.pdf

For a grounded experiment, explicitly model the ADC transfer separately
from the software fixed-point calibration stage. Distinguish bounded analog
offset, gain, and nonlinearity from digital coefficient and arithmetic
faults. Begin with a narrow documented subset of effects; model other
specification terms or disclose their exclusion. Do not pretend a
datasheet specifies per-sample noise bounds if it does not. If using a
separately chosen perturbation bound, label it as an analytical scenario.
Treat the result as **datasheet-informed simulation**, not hardware validation
or manufacturer endorsement. No physical ADC or paid lab is required.

A public, licensed, actual ADC transfer dataset or optional university
laboratory measurements would permit further validation. The targeted
search did not establish a suitable measured dataset. Do not invent or
digitally synthesize measurements and describe them as real measurements.

## Delivery milestones, in order

1. Preserve v0.6 as the validated computational prototype. Save the user's
   actual my_results_v06/summary.csv and suite_results.json, plus the v0.5
   Windows raw_runs.csv, if available.
2. Finish the full-text literature and gap matrix; specifically compare
   implicit hitting-set and active model-discrimination formulations.
3. Freeze the validation protocol (stronger baselines and one documented
   civilian measurement case) before running follow-up experiments.
4. Use results to decide whether the contribution is sufficient for a paper.
   If no distinction survives prior-art/strong-baseline review, position
   the work honestly as an engineering project or teaching tool.
5. Prepare GitHub-ready repository, reproducible example, concise README
   plus technical documentation, proof artifact demo, limitations, and
   resume wording. A small interface may improve demonstration, but does
   not substitute for experimental or scientific evidence.
6. Draft a manuscript only after the evidence is complete. The author
   should understand, verify and be able to explain the model, code and
   proof, and follow institutional and venue AI-assistance disclosure rules.

## Honest portfolio positioning today

"CalibProof — an offline prototype for certificate-based fault distinguishability
and optimal finite-pool stimulus selection in quantized measurement systems.
Implemented exact continuous-offset domain reduction, replayable separating
and ambiguity evidence, and matched computational experiments."

Avoid "world's first", "ISRO/DRDO approved", "hardware validated", guaranteed
employment, and unqualified claims of faster-than-Z3 or 92% physical testing
time reduction. The recruiter-facing value is the demonstrated understanding
of electronics, uncertainty, formal reasoning, test optimization, reproducible
software, and honest limits.
