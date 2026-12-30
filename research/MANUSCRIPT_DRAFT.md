# Certificate-Based Minimum Test-Suite Selection for Fixed-Point Measurement Chains under Bounded Offset Uncertainty

**Working manuscript — not submitted, peer reviewed, or accepted**  
**Author(s):** [Confirm student and faculty authorship before submission]  
**Affiliation:** [Confirm affiliation]  
**Reproducibility:** CalibProof reference artifacts (included with repository).

## Abstract

Fixed-point instrumentation pipelines may exhibit indistinguishable output behaviors when analog-input perturbations and bounded software-offset uncertainty are considered. This study investigates exact minimum-cardinality selection of calibration stimuli that preserves every pairwise distinction achievable with a predefined finite candidate pool. We combine a finite effective-offset representation, a rectangle-based separation oracle, and counterexample-guided generation of necessary hitting-set constraints. Each conclusive solution includes replayable pairwise separation proofs and an independently checkable finite-pool cardinality lower bound. We evaluate 34 configurations (18 synthetic and 16 datasheet-informed) involving six hypothetical software behaviors. The method certifies an optimum in all 34 configurations and agrees with a strong explicit effective-domain hitting-set baseline in all 31 matched configurations; three explicit runs exceed a predeclared enumeration budget. Across matched configurations, the generated necessary constraints decrease from 623 to 203 and selected-suite proof artifacts from 120,164 to 62,641 bytes. The median explicit-to-lazy decision-time ratio is 1.106, while the datasheet-informed subset slightly favors explicit enumeration. The results demonstrate certificate compactness within the defined synthetic model and provide evidence for investigating the specialized integration of exact offset-domain reduction and proof-carrying calibration-test selection. No physical hardware measurements or general novelty claim are presented.

**Keywords:** fixed-point arithmetic, bounded uncertainty, test selection, calibration, hitting set, formal verification, ADC.

## 1. Introduction

Instrumentation software frequently performs quantized affine arithmetic, rounding, overflow handling and clipping after ADC conversion. Under bounded uncertainties, a stimulus that distinguishes two nominal calculations may no longer distinguish their realizable observation sets. An engineer may wish to avoid redundant tests while maintaining the distinctions that a finite candidate pool can reliably achieve.

We study the static finite-pool version of this problem. Here, the offset is an unknown constant that depends on the hypothesized model; ADC codes are allowed to vary independently at each stimulus inside specified intervals. The goal is not to discriminate every possible physical fault or identify a particular hardware parameter. Rather, the goal is to retain all distinguishable pairs of a defined collection of digital processing models while minimizing the number of candidates used.

The research question is whether the specialized architecture yields compact checkable certificates and useful computational behavior against an equivalent explicit-domain alternative. Minimum test cover [1], guaranteed fault-discrimination input design [2,3], implicit hitting-set methods [4] and formal fixed-point arithmetic [5] are existing research areas. Accordingly, this paper does not claim a new generic hitting-set algorithm, a first-ever formulation of diagnosis via bounded sets, or a new ADC characterization procedure.

## 2. Related work and hypothesis of contribution

The preliminary literature audit [1–7] identifies minimum distinguishing test cover, set-based robust discrimination, implicit hitting-set optimization, fixed-point SMT verification and circuit/ADC test optimization as directly relevant. The proposed specialization concerns a discrete measurement arithmetic chain with an exact effective software-offset quotient; generation of necessary rejection masks from ambiguous shared-output witnesses; and joint replay of model-pair outcome certificates and finite-pool minimum-cardinality certificates.

**Required before submission:** read the full closest papers, verify publication metadata and compare theorem assumptions, arithmetic semantics, solver models, optimization domains and proof outputs. The cited works were screened in the earlier related-work audit, not exhaustively reviewed. A comparison table identifying the nearest methods and their verified properties must be added after that work. Absence of a feature in an abstract is not evidence that prior work lacks it.

## 3. Problem formulation

Let P = {x1, ..., xn} be a finite pool of candidate voltages. Each model h belongs to a finite set H of six hypothetical behaviors. Let U denote the allowed constant software-offset interval and C(x) denote the integer ADC code interval for stimulus x. The set of achievable fixed-point outputs at stimulus x for fixed offset u is

    Y_h(x,u) = { f_h(c,u) : c in C(x) }.

The function f_h follows the explicitly defined coefficient encoding, multiplication rounding, effective bias scaling, clipping and fixed-point overflow semantics. The independent-per-stimulus ADC-code assumption yields

    V_h(S) = union over u in U of the Cartesian product over x in S of Y_h(x,u).

Two models are ambiguous for a subset S if V_a(S) intersects V_b(S). Equivalently, there is a feasible pair (u_a,u_b) such that for every x in S the two output sets intersect. They are separable otherwise. Tested predicates are SAT (ambiguity) and UNSAT (separation); exhausted resources yield UNKNOWN.

For each unordered pair let T contain those separable using the full pool P. We seek

    minimize |S| subject to S subset of P and all pairs in T separable on S.

The target set T is explicitly determined from P; any pair ambiguous on P is also ambiguous on its subsets. Therefore preserving T preserves the full-pool separability classification under this model.

### 3.1 Exact effective-offset quotient

The encoded coefficient bias is monotone in the continuous bounded offset. Its raw reachable integer codes consequently form a contiguous interval. Mapping those codes monotonically to the output-scale bias yields either a consecutive effective integer interval under requantization, or the raw index interval with an integer stride when the output scale is no smaller than the coefficient scale. Fixed-point outputs depend on this effective bias value. The implemented quotient therefore preserves the realizable finite bias states, and the exact inverse representative construction yields a feasible offset for each effective index. Detailed semantics and proof checks are provided in the earlier continuous analysis notes and in continuous.py.

### 3.2 Exact separation oracle

For a pair of models, branch and prune on the Cartesian product of their effective bias index intervals. For a rectangle of possible bias indices, compute sound output interval envelopes at each stimulus (including wrapped intervals when needed). A rectangle is rejected when any stimulus has disjoint envelopes; where no such argument applies, split the rectangle until exact point-level output sets can be checked. A feasible shared-output witness yields SAT. Complete exclusion, with a replayable rectangle transcript, yields UNSAT. A node limit yields UNKNOWN. The checker validates witnesses, rectangle partitions and terminal arguments against the declared model.

## 4. Counterexample-guided minimum-suite selection

For a full-pool separable pair and a fixed feasible offset pair (u_a,u_b), let

    R(u_a,u_b) = { x in P : Y_a(x,u_a) ∩ Y_b(x,u_b) = ∅ }.

Any subset preserving separation of this model pair must intersect R: if it contains no member, every selected stimulus permits a shared output at those fixed feasible offsets. R cannot be empty for a pair separable with the entire pool.

Algorithm:
1. Classify all full-pool pairs and collect the conclusive separation targets.
2. Initialize the known necessary masks to the empty set.
3. Solve the minimum-cardinality hitting-set master on these masks by increasing subset cardinality with deterministic index ordering.
4. Apply the separation oracle to the candidate subset for each target.
5. For any ambiguous pair, construct its nonempty rejection mask from the feasible witness offsets. Add masks not already present and repeat.
6. If all target pairs are certified separated, return the suite and certificates. If an oracle or master budget is exhausted, return UNKNOWN.

**Correctness argument.** Every valid subset must hit every sound mask. At each iteration the master optimum is therefore a lower bound on the true minimum. A successful candidate of that same cardinality is a feasible suite, giving the matching upper bound. When an ambiguity witness is found, its associated mask is missed by the current master solution; it cannot already have been satisfied by the current solution. Consequently some new necessary mask is added. There are finitely many nonempty masks, so the idealized unbudgeted method cannot repeat indefinitely. The practical implementation has explicit resource limits. The independent verifier directly recalculates the rejection masks from stored feasible offsets, validates the upper-bound pair certificates, and enumerates all smaller subsets to exclude them. This proves minimum cardinality only within P, under the specified model.

## 5. Experimental methodology

The final workload contains 18 synthetic cases (six parameter configurations, three pool sizes) and 16 datasheet-informed cases. The latter use a 12-bit, 5 V reference, two coefficient/output fractional-bit settings (12/10, 16/12), two bounded input perturbation radii (0 and 1000 microvolts), and four profiles using error magnitudes from the publicly available MCP3201 datasheet [8].

For normalized t the chosen illustrative ADC model is

    c = clip_12(floor((4096 + g)t + o + e)),

where the magnitudes of o, g, e are bounded by (0,0,0), (3,0,0), (3,5,1), or (3,5,2) code-scale units for ideal, offset-only, B-informed and C-informed profiles. The expression is continuous over the parameter box, monotone in t and g on the defined domain, and takes extrema at its endpoints. Flooring and clipping yield a contiguous set of reachable integer codes. Terms may vary independently between stimuli; this relaxes physical correlations and is not a manufacturer-certified enclosure. Chosen input perturbations, constant software nuisance offset, and hypothetical digital faults are separate from the datasheet terms.

The comparison includes:
- Lazy exact necessary-mask generation, with the rectangle separation oracle.
- Explicit exact effective-domain mask enumeration, with the same cardinality master, and a predeclared cap of 250,000 aggregate offset pairs per configuration.
- Greedy hitting set using explicit masks, followed by exact feasibility certification.

The full-pool classification is shared. The timed comparison includes each method's mask construction and solving, with checker timing recorded separately. Three repetitions use seeded shuffled method order; median per-method decision times produce per-case explicit/lazy ratios. Matched aggregate ratios only include configurations where both exact methods complete conclusively. The supplied machine metadata and 204 timing records provide reproducibility context. The optional direct SMT audit encodes the same model and compares 240 full-pool and 172 selected-suite decisions.

## 6. Results

| Cohort | Cases | Matched exact | Median explicit/lazy time ratio | Lazy / explicit necessary masks |
|---|---:|---:|---:|---:|
| Synthetic | 18 | 15 | 1.284 | 121 / 473 |
| Datasheet-informed | 16 | 16 | 0.928 | 82 / 150 |
| Combined | 34 | 31 | 1.106 | 203 / 623 |

Across the combined matched cohort the lazy method's selected-suite serialized artifact is 62,641 bytes against 120,164 bytes for the explicit method (47.9% smaller). This metric excludes the shared full-pool classifications and metadata; it includes the selected indices, necessary clauses and selected-suite proof transcripts. The lazy method is faster on 21 matched cases and slower on 10. The three larger explicit configurations exceed the declared effective-pair budget; their results are not used in runtime ratios. Greedy requires three rather than two stimuli in two offset-only scenarios; its other 29 completed configurations match the exact minimum.

| Profile | C12/O10 separable / minimum | C16/O12 separable / minimum |
|---|---:|---:|
| Ideal | 14/15 / 2 | 12/15 / 1 |
| Offset only | 12/15 / 2 | 12/15 / 2 |
| B-informed | 9/15 / 2 | 9/15 / 2 |
| C-informed | 9/15 / 2 | 9/15 / 2 |

These values are identical for the two chosen input perturbation radii. The count reduction is a sensitivity illustration under nested, synthetic code ranges, not a measurement of a physical ADC. The independent SMT audit in the reference environment gives 412 conclusive agreements without UNKNOWN. All 65 regression tests pass in the reference environment. The student reported successful execution on Windows; the raw local logs and resulting CSVs have not been inspected independently.

## 7. Discussion and limitations

The explicit baseline is a materially stronger comparison than exhaustive subset search because both methods now solve the same exact hitting-set master. The modest overall timing improvement and profile-specific reversal should be reported rather than generalized to other workloads. The more consistent observed advantage is compactness of the generated necessary masks and selected-suite certificates. The budget skips prevent claims of matched speedup on the largest cases. The study uses a small, designed workload, not independent statistical sampling of operating systems or physical hardware.

The ADC magnitudes are used within an explicit mathematical model; physical drift, DNL/INL correlation, temperature, reference circuitry and device transfer characteristics have not been validated. Pair distinguishability is not a claim about real fault prevalence or an operational reliability estimate. Extending the model to correlated/static error curves, more model families, larger adaptive pools, stronger alternative optimization backends and physically collected data remains future work.

No paper novelty, peer-review outcome or practical certification follows from these results alone. A focused full-paper literature comparison, independent implementation review, and additional validation should precede submission.

## 8. Conclusion

A proof-carrying minimum calibration suite can be determined exactly for the stated finite model. The reference experiments suggest that lazy mask generation can yield smaller certificates than full explicit mask enumeration, without implying universal runtime superiority. The artifact-verification architecture supports reproducibility and provides a concrete object of further research.

## Data and code availability

The companion portfolio package includes source, tests, proof transcripts, experiment metadata, CSVs and a browser-based evidence explorer. The researcher should record the public repository URL and an immutable release identifier after publication, and include their local reproduced artifacts and environment metadata separately.

## Preliminary references — verify before submission

[1] Moret and Shapiro, “On Minimizing a Set of Tests,” 1985. https://doi.org/10.1137/0906067

[2] Scott et al., “Input Design for Guaranteed Fault Diagnosis Using Zonotopes,” 2014. https://doi.org/10.1016/j.automatica.2014.03.016

[3] Niu, Gah and Yong, “Active Model Discrimination for Piecewise Affine Inclusion Systems,” 2023. https://doi.org/10.1016/j.ifacol.2023.10.239

[4] Saikko, Wallner and Järvisalo, “Implicit Hitting Set Algorithms for Reasoning Beyond NP,” 2016. https://www.dbai.tuwien.ac.at/user/wallner/files/SaikkoWJ2016.pdf

[5] Baranowski et al., “An SMT Theory of Fixed-Point Arithmetic,” 2020. https://pmc.ncbi.nlm.nih.gov/articles/PMC7324132/

[6] Hałgas, “Soft Fault Diagnosis in Linear Circuits,” 2023. https://doi.org/10.1016/j.measurement.2023.113061

[7] Satish, Vora and Sinha, “A Time Efficient Method for Determination of Static Non-Linearities of High-Speed High-Resolution ADCs,” 2005. https://doi.org/10.1016/j.measurement.2005.06.003

[8] Microchip, MCP3201 datasheet DS21290F. https://ww1.microchip.com/downloads/aemDocuments/documents/APID/ProductDocuments/DataSheets/21290F.pdf

**Authorship and disclosure:** This draft was prepared with AI assistance based on the implemented prototype and reference records. Confirm institutional rules, attribution, source accuracy, and the actual contributions of all authors prior to submission.
