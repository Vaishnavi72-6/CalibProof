# CalibProof

**Proof-carrying minimum calibration test-suite selection for fixed-point measurement chains under bounded uncertainty.**

CalibProof is a reproducible Python research prototype for civilian scientific instrumentation. Its purpose is to reduce a finite set of candidate calibration voltages to the smallest subset that preserves all model-pair distinctions available from the original pool. It handles bounded constant software-offset uncertainty, ADC quantization and independent bounded input perturbations.

This project is simulation-based; neither hardware certification nor worldwide research novelty is claimed.

## Interactive evidence explorer

Open [docs/index.html](docs/index.html) locally in a browser, or serve the `docs/` directory from a static web host. No server, dependency installation, or internet connection is required for this demonstration.

The explorer includes:

- All 34 saved configurations with input/precision/ADC profile filters.
- The certified suite, clickable candidate voltages and necessary-mask coverage.
- Full-pool separability/ambiguity decisions, with saved witness details or proof-record counts.
- Exact explicit and greedy test-suite baselines, timing and clause comparison.
- Browser-side enumeration of all subsets smaller than the recorded optimum, using the recorded necessary masks.

The no-dependency JavaScript test, `node tools/test_demo.js`, validates recorded hitting-set lower bounds and interface events in a lightweight DOM test double. Visual inspection in your local browser is still needed.

The browser is an **evidence replay**, not a new fixed-point solver. Run the independent Python artifact verifier to check the actual clauses, witnesses and rectangle proofs. Changing the selected voltages in the browser demonstrates necessity-mask coverage, not proof of separability.

## Results

Reference Linux run: 34 cases (18 synthetic, 16 datasheet-informed), 3 repetitions.

| Metric | Result |
|---|---:|
| Certified finite-pool minimum suites | 34/34 |
| Matched explicit exact baseline | 31/31 |
| Explicit enumeration budget skips | 3 |
| Greedy strictly worse than optimum | 2/31 completed cases |
| Necessary constraints (lazy vs explicit) | 203 vs 623 |
| Selected-suite proof artifacts (lazy vs explicit) | 62,641 vs 120,164 bytes |
| Median matched explicit/lazy runtime ratio | 1.106× |
| Separate SMT audit | 412/412 conclusive agreements |
| Unit/regression tests (reference) | 65/65 |

The lazy approach generated 67.4% fewer necessary constraints and 47.9% smaller selected-suite proof artifacts on the 31 matched configurations. This size comparison excludes shared classifications/metadata. The datasheet-informed subset alone had a median explicit/lazy runtime ratio of 0.928×, slightly favoring the explicit method. The three baseline skips are unresolved comparisons, not speedup evidence.

## Reproduce

Python 3.10+ syntax is required; the reference environment is Python 3.12.16. Python 3.13 is the student's reported Windows environment. Most computations use the standard library; Z3 is optional for the independent solver audit and earlier regression tests.

```powershell
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
python -m calibproof.final_validation --out my_final_validation
python -m calibproof.final_verify my_final_validation
```

Expected with Z3 installed: 65 passing tests on the reference configuration, 34 optimal suites, 31 exact explicit agreement cases, 3 enumeration-budget skips. Timing and SMT timeout outcomes vary with your machine.

Fast experiment (six selected cases):

```powershell
python -m calibproof.final_validation --quick --repeats 1 --out quick
python -m calibproof.final_verify quick
```

Verify the included results, rebuild the dashboard using local results, and optionally run the direct SMT audit:

```powershell
python -m calibproof.final_verify results_final_validation
python tools/build_demo.py my_final_validation
python -m calibproof.final_smt_check my_final_validation
```

Opening `docs/index.html` after rebuilding displays the locally verified run. Restore the reference data with `python tools/build_demo.py results_final_validation`. The dashboard does not infer SMT audit results from the experiment; the separate audit writes its own CSV. The verifier checks proof correctness and record/aggregate consistency, not independent timing authenticity.

## Architecture

```mermaid
flowchart TD
    A[Finite stimulus pool and bounded ADC codes] --> B[Fixed-point hypotheses and constant software offset]
    B --> C[Exact effective-offset quotient]
    C --> D[Full-pool model-pair classification]
    D --> E[Select minimum hitting set of known necessary masks]
    E --> F{All target pairs separated?}
    F -->|No: shared-output witness| G[Generate necessary rejecting-stimulus mask]
    G --> E
    F -->|Yes| H[Selected suite and pair certificates]
    H --> I[Independent feasibility and lower-bound verifier]
```

Each successful run provides a separation certificate for every target pair, a feasible common-output witness for each ambiguous full-pool pair, and necessary clauses excluding every smaller subset. A resource-limit failure is UNKNOWN, never proof.

## Repository guide

| Path | Purpose |
|---|---|
| `calibproof/continuous.py` | Exact effective-offset domain and rectangle proof search |
| `calibproof/suite.py` | Counterexample-guided minimum-suite algorithm |
| `calibproof/suite_verify.py` | Independent clause, feasibility and cardinality verification |
| `calibproof/explicit_cover.py` | Explicit effective-domain hitting set and greedy baselines |
| `calibproof/adc_profile.py` | Datasheet-informed illustrative ADC model |
| `calibproof/final_validation.py` | Comparison harness and result records |
| `calibproof/final_verify.py` | Full saved-result verification |
| `calibproof/final_smt_check.py` | Separate SMT decision audit |
| `tests/` | Automated regression and independent oracle tests |
| `results_final_validation/` | Reference evidence (CSV and JSON) |
| `docs/` | Offline evidence explorer, ready for static hosting |
| `research/` | Research notes, preliminary paper draft and related-work audit |
| `history/` | Development notes for v0.1 through v0.6 |
| `.github/workflows/validation.yml` | Proposed cross-platform CI; runs after GitHub upload |

## Research and limitations

See [validation notes](research/VALIDATION_NOTES.md), [related-work audit](research/RELATED_WORK_AUDIT.md), and [working manuscript](research/MANUSCRIPT_DRAFT.md). The public MCP3201 datasheet provides error magnitudes for an illustrative additive scenario, not a verified physical transfer model. The experiment uses hypothetical software faults, not actual agency equipment. The optimum is over the declared finite candidate pool and hypotheses only.

The related-work audit identifies established approaches in minimum test cover, robust discrimination, implicit hitting sets and fixed-point verification. The potential contribution is the specialized proof-carrying combination; novelty remains to be evaluated with full-text review and faculty feedback.

## Portfolio and publication

See [PORTFOLIO_GUIDE.md](PORTFOLIO_GUIDE.md) for upload steps, interview walkthrough and responsible résumé language. This code was developed iteratively with AI assistance; candidates should document their own contributions, rerun all experiments, and be able to explain the algorithms. Review the license and authorship before public release. No license has been assigned by this package.
