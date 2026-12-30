# Version 0.2 research record

## Objective
Separate the effect of ADC resolution from fixed-point output fraction bits, and use exact integer semantics rather than the uniform output-step model of v0.1.

## Completed experimental sweep
Three ADC resolutions (8,12,16 bits), five fractional precisions (2,3,4,6,8 bits), two bounded input noise settings (0,1000 microvolts): 30 settings. Six synthetic model hypotheses give 15 unordered model pairs per setting. Nine possible input voltages, three discrete offset variants per hypothesis.

## Results to reproduce
At 12-bit ADC and a 1000 microvolt input noise bound, exact joint and marginal-only separation counts are both 9,14,14,13,13 out of 15 as output fractional width changes from 2 to 3 to 4 to 6 to 8 bits. The same table includes the nominal comparator, minimum test subsets, and common-output witnesses.

The increase from 2 to 3 fractional bits improves separation for these models. Increasing width further does not monotonically improve separation. Word length changes both numerical rounding and quantized coefficient values; finer formats may also hide a faulty rounding or overflow mode on the selected inputs. This is a model-specific observation, not a general theorem about ADC precision.

No default v0.2 configuration gave a higher separation count for exact joint analysis than for the independent marginal baseline. This negative result is included. Nominal-only analysis did overstate robust separability in some settings (for example, 12-bit ADC, 2 fraction bits, 1000 microvolts noise: 12 nominal vs 9 robust). It is necessary to compare against stronger set-based techniques rather than only the simple marginal baseline.

## Validation
The combined 18 unit tests include exhaustive rounding checks against Python rational arithmetic, ADC boundary checks, signed saturation and wrap tests, a complete 8-bit conversion check against a separately expressed rational reference for the finite configured fault models, witness replay, an explicit vector-set oracle on a small input domain, minimal-suite checks, and monotonicity with noise.

## Limitations/future experiments
- ADC is ideal, not an analog model of DNL, INL, jitter, reference drift, thermal characteristics or sampling bandwidth.
- Shared uncertainty is a finite, three-point model; noise is independently bounded. Do not claim continuous coefficient certification or stochastic confidence from these data.
- Test inputs are hand-selected and synthetic; exact minimum test-set searches apply to this finite grid only.
- Coefficient and output fractional widths vary together in the sweep. A future ablation must vary them independently before making causal claims about output width alone.
- Clipping and overflow are synthetic software hypotheses, not real defects confirmed from a device.
- The bit-mask construction is an implementation strategy, not demonstrated patent or paper novelty. Further review of fixed-point verification, test-set optimization and set-based diagnosis is needed.
- Future work: an independent RTL arithmetic implementation, explicit bit-vector/constraint approach, proof/witness replay, stronger reference models, scaling benchmarks, and a defensible research contribution. Use only public civilian scientific instrumentation examples.
