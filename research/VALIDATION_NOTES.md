# CalibProof — validation results and research scope

## Problem and proposed contribution

Given a finite pool of calibration voltages P, six hypothetical
fixed-point arithmetic models, a bounded unknown *constant* software
offset for each model, and independently variable ADC codes per
stimulus, classify all 15 unordered model pairs. A pair is called
separable if the two models cannot generate an identical complete output
vector for any allowed nuisance offsets and codes. The task is to choose
the smallest subset of P preserving all separable pairs of the full pool.

The proposed investigation is proof-carrying, minimum-cardinality
calibration stimulus selection via exact effective-offset quotienting
and counterexample-guided generation of necessary hitting-set clauses.
The cardinality guarantee is conditional on the mathematical model,
the finite candidate pool, conclusive decision checks, and successful
certificate replay. It is not a guarantee over unmodeled faults,
continuous stimulus choices, or physical hardware.

The underlying ideas have substantial prior art. See the separate
research-gap and validation-plan document, and prior version notes for
the mathematical derivation. Do not claim this combination is the first
ever, or call the work publishable before a focused review and assessment
of the contribution by a supervisor or reviewers.

## Stronger comparison

For every full-pool separable pair, the exact explicit baseline
enumerates the finite product of the two effective-offset domains.
At each offset pair it forms a rejection mask of candidates on which
the possible digital output sets do not intersect. Every valid
separating suite must hit this mask. Duplicate masks are removed,
retaining a representative feasible offset pair. The same exact
bit-mask cardinality master as the lazy algorithm selects the minimum.
The lazy algorithm instead adds only necessary masks discovered by
ambiguity witnesses. Each resulting mask is directly reproducible from
the stored offsets. The checker proves feasibility and excludes every
smaller candidate subset using necessary masks.

The explicit method has an a priori aggregate enumeration cap of
250,000 effective-offset pairs for each case. Three configurations
(A12_large_partial, pools 9, 17 and 25) exceed it; each requires
792,588 pairs for its 12 targets. They are reported as SKIPPED, not
separation, failure, or evidence of a speedup. The greedy heuristic
hits the greatest number of remaining explicit masks per step
(deterministic tie break), and is separately tested for feasibility.

The workload is 18 synthetic configurations inherited from v0.6
and 16 new datasheet-informed configurations. Three repetitions use a
fixed seeded shuffled method order. Full-pool classification is shared;
method time includes constraint construction and minimum-suite solving,
and proof checking is separately timed. The reference environment is
Linux x86_64, Python 3.12.16. Timing ratios are per-case ratios of
three-run medians; only conclusive matched instances are included.

| Cohort | Matched | Median explicit/lazy decision-time ratio | Lazy faster | Explicit faster |
|---|---:|---:|---:|---:|
| Synthetic | 15 | 1.284 | 13 | 2 |
| Datasheet-informed | 16 | 0.928 | 8 | 8 |
| Combined | 31 | 1.106 | 21 | 10 |

| Cohort | Lazy clauses | Explicit clauses | Lazy proof bytes | Explicit proof bytes |
|---|---:|---:|---:|---:|
| Synthetic | 121 | 473 | 37,087 | 84,397 |
| Datasheet-informed | 82 | 150 | 25,554 | 35,767 |
| Combined | 203 | 623 | 62,641 | 120,164 |

In the combined matched cohort, the lazy method generates 67.4% fewer
necessary clauses, and the defined selected-suite proof artifact is
47.9% smaller in aggregate. The size metric is serialized selected indices,
clauses, and selected-suite proof transcripts, excluding common metadata
and full-pool classifications. It is not an all-files compression ratio.
The different per-method units (lazy pair queries and explicit offset
pair visits) are not comparable operation counts.

All 34 lazy outcomes were certified optimal. In all 31 explicit
completed cases the exact methods agree, including deterministic
selected indices. Greedy requires an extra stimulus in two cases:
MCP_C16_O12_N0_offset_only and MCP_C16_O12_N1000_offset_only
(three rather than two). In the other 29 completed cases greedy
reaches the optimum. Thus the stronger baseline substantially narrows
the speed advantage suggested by the preceding exhaustive comparison;
a more defensible result is proof compactness and fewer generated clauses.

## Datasheet-informed ADC simulation

Source: Microchip, MCP3201, 12-bit A/D converter with SPI serial
interface, DS21290F, DC accuracy table and transfer-function section.
https://ww1.microchip.com/downloads/aemDocuments/documents/APID/ProductDocuments/DataSheets/21290F.pdf

The public data sheet provides a 12-bit code scale, maximum offset error
magnitude of 3 LSB, maximum gain error magnitude of 5 LSB, and maximum
INL magnitudes of 1 LSB (B grade), 2 LSB (C grade). These magnitudes
are inputs to a chosen additive pre-quantization scenario. At a 5 V
reference the ideal LSB is 5/4096 V = 1220.703125 microvolts.

For a normalized input t, we choose the model

    code = clip_to_12bits(floor((4096 + g)*t + o + e))

with |g| <= G, |o| <= O, |e| <= E, in code-scale units. The profile
values (O,G,E) are:

    ideal       (0,0,0)
    offset_only (3,0,0)
    B_envelope  (3,5,1)
    C_envelope  (3,5,2)

For a stimulus x and a chosen perturbation radius n, let
t_lo = max(0,x-n)/Vref and t_hi = min(Vref,x+n)/Vref. The reachable
integer codes are precisely the contiguous interval from
clip(floor((4096-G)*t_lo-O-E)) to
clip(floor((4096+G)*t_hi+O+E)). The continuous parameter box is
connected, the expression is continuous and monotone in t and g
for this domain, and its extrema are attained at the endpoints.
After flooring and clipping no integer between the two endpoints
is omitted.

The terms may vary independently across stimuli: the simulation
relaxes correlations of a physical converter and does not model a
static transfer function. INL/DNL relationships, temperature, drift,
reference circuitry, device-specific behavior, and stochastic noise
are not established by this constructed model. In particular, the
maximum error magnitudes are not manufacturer claims of independent
additive random noise. The chosen 0 or 1000 microvolt bounded
perturbation is separate from the datasheet. The software offset
nuisance is another distinct constant parameter of +/- 1/4096.
Software gain/offset faults (16 LSB-scale perturbations), rounding,
wrap, and clipping are hypothetical software faults, not advertised
ADC faults. No measurements or hardware validation are claimed.

The 25 original nested candidate voltages are scaled to the 5 V
reference. Settings are coefficient fraction 12 or 16, output
fraction 10 or 12 respectively; each combines the two chosen input
perturbation bounds with four ADC profiles, for 16 configurations.

| Model profile | C12/O10 separable pairs | Minimum stimuli | C16/O12 separable pairs | Minimum stimuli |
|---|---:|---:|---:|---:|
| Ideal | 14/15 | 2 | 12/15 | 1 |
| Offset only | 12/15 | 2 | 12/15 | 2 |
| B magnitude envelope | 9/15 | 2 | 9/15 | 2 |
| C magnitude envelope | 9/15 | 2 | 9/15 | 2 |

These counts are identical for the two tested perturbation bounds.
The nested code ranges cannot increase distinguishability with other
parameters fixed. Identical counts do not imply identical observable
vectors. The loss of separation is a sensitivity result *within the
chosen mathematical model*. It is not evidence of actual MCP3201
performance or a conclusion about real grade-B versus grade-C devices.
The two precision settings use different output scaling; they do not
imply a general monotonic relationship with arithmetic precision.

## Independent validation and artifacts

65 unit/regression tests passed on the Linux reference environment.
The optional direct SMT audit checked 240 full-pool classifications
and 172 selected-suite separations across all 16 datasheet-informed
scenarios: 412 conclusive comparisons, no disagreements, no UNKNOWN.
The solver used the same declared code ranges but independently
encoded the arithmetic and continuous-offset feasibility decision.
This is an implementation cross-check, not independent physical data.

Results are in results_final_validation: proofs.json, summary.csv,
timings.csv, matched_timings.csv, metadata.json and smt_audit.csv.
The proof verifier replays mathematical artifacts, verifies necessary
constraints and optimality, and checks the recorded aggregate table
consistency. It does not authenticate timing values or independently
recreate the optional SMT audit; run the audit command for that.
Previous version reference outputs are archived unchanged, including
the v0.5 benchmark with unmatched/UNKNOWN cases and v0.6 exhaustive
subset comparison (18/18 optimal, 812 vs 10,025 pair queries).

## Remaining research work

1. Reproduce the full benchmark on the student's Windows system.
2. Select a concrete paper claim after reviewing nearby work,
   including general implicit hitting-set algorithms, fault
   discrimination, interval uncertainty and fixed-point verification.
3. Add further independent workload families, report all negative
   results and investigate correlated/static ADC error models.
4. Seek faculty supervision and peer review of the proof and experiment.
5. If physical validation later becomes possible, design and document
   a separate measurement protocol. Keep claims synthetic until then.

An engineering portfolio can present this release now as a research
prototype. Free reproducibility is possible; publication, novelty,
and recruitment outcomes are not guaranteed.
