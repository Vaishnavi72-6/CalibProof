"""Exact finite-model calibration analysis for civilian laboratory examples.

All arithmetic is integer. An offset is fixed over a complete test sequence;
bounded integer measurement noise may vary independently between tests.
"""
from dataclasses import dataclass
from itertools import combinations, product
from typing import Iterable

@dataclass(frozen=True)
class CalibrationModel:
    name: str
    gain: int
    bias: int = 0
    upper_clip: int | None = None

    def raw(self, x: int, offset: int) -> int:
        y = self.gain * x + self.bias + offset
        return min(y, self.upper_clip) if self.upper_clip is not None else y

DEFAULT_MODELS = (
    CalibrationModel("normal", 2),
    CalibrationModel("gain_error", 3),
    CalibrationModel("offset_error", 2, 3),
    CalibrationModel("clipping", 2, upper_clip=9),
)
DEFAULT_INPUTS = tuple(range(8))
DEFAULT_OFFSETS = (0, 1, 2)
DEFAULT_STEPS = (1, 2, 4, 8)

@dataclass(frozen=True)
class Witness:
    offset_a: int
    offset_b: int
    outputs: tuple[int, ...]

def quantize(value: int, step: int) -> int:
    """Return the integer output code using floor division."""
    if step <= 0:
        raise ValueError("step must be positive")
    return value // step

def output_range(model: CalibrationModel, x: int, offset: int,
                 step: int, noise: int = 0) -> tuple[int, int]:
    """Exact inclusive output-code bounds for integer noise in [-noise, noise]."""
    if noise < 0:
        raise ValueError("noise must be nonnegative")
    raw = model.raw(x, offset)
    return quantize(raw-noise, step), quantize(raw+noise, step)

def collision(a: CalibrationModel, b: CalibrationModel, inputs: Iterable[int],
              step: int, offsets: tuple[int, ...] = DEFAULT_OFFSETS,
              noise: int = 0) -> Witness | None:
    """Return a common output vector, or None if model sets are disjoint.

    Crucially, the same offset assignment is used at every input for each
    respective hypothesis. Because noise is independent and bounded, every
    integer code between the endpoint codes is achievable.
    """
    if not offsets:
        raise ValueError("offsets must be nonempty")
    if step <= 0 or noise < 0:
        raise ValueError("step must be positive and noise nonnegative")
    inputs = tuple(inputs)
    for oa, ob in product(offsets, repeat=2):
        common = []
        for x in inputs:
            la, ha = output_range(a, x, oa, step, noise)
            lb, hb = output_range(b, x, ob, step, noise)
            lo = max(la, lb)
            if lo > min(ha, hb):
                break
            common.append(lo)
        else:
            return Witness(oa, ob, tuple(common))
    return None

def pair_separates(a, b, inputs, step, offsets=DEFAULT_OFFSETS, noise=0):
    return collision(a, b, inputs, step, offsets, noise) is None

def marginal_separates(a, b, inputs, step, offsets=DEFAULT_OFFSETS, noise=0):
    """Conservative baseline: each test can have a different unknown offset."""
    return any(pair_separates(a, b, (x,), step, offsets, noise) for x in inputs)

def nominal_separates(a, b, inputs, step, nominal_offset=1):
    """Optimistic baseline: a fixed nominal offset and no measurement noise."""
    return any(quantize(a.raw(x, nominal_offset), step) !=
               quantize(b.raw(x, nominal_offset), step) for x in inputs)

def minimum_suite(models, inputs, step, offsets=DEFAULT_OFFSETS, noise=0):
    """Exhaustively minimize test count while preserving all full-domain
    distinguishable pairs. Intended only for a small finite candidate set.

    If a pair is ambiguous over the full candidate domain, no subset of that
    domain can guarantee separation. Such pairs are not silently counted as
    solved.
    """
    inputs = tuple(dict.fromkeys(inputs))
    if len(inputs) > 16:
        raise ValueError("exhaustive search restricted to at most 16 input codes")
    target = [(a, b) for a, b in combinations(models, 2)
              if pair_separates(a, b, inputs, step, offsets, noise)]
    for size in range(len(inputs)+1):
        for candidate in combinations(inputs, size):
            if all(pair_separates(a, b, candidate, step, offsets, noise)
                   for a, b in target):
                return candidate
    raise AssertionError("full input set must preserve its own separations")

def analyze(step: int, noise: int = 0, models=DEFAULT_MODELS,
            inputs=DEFAULT_INPUTS, offsets=DEFAULT_OFFSETS) -> dict:
    """Compare exact joint, marginal-only, and nominal analyses."""
    details = []
    for a, b in combinations(models, 2):
        w = collision(a, b, inputs, step, offsets, noise)
        exact = w is None
        marginal = marginal_separates(a, b, inputs, step, offsets, noise)
        nominal = nominal_separates(a, b, inputs, step)
        details.append({
            "pair": [a.name, b.name],
            "joint_distinguishable": exact,
            "marginal_distinguishable": marginal,
            "nominal_distinguishable": nominal,
            "witness": None if exact else {
                "offset_a": w.offset_a, "offset_b": w.offset_b,
                "common_outputs": list(w.outputs),
            },
        })
    return {
        "step": step, "noise_bound": noise, "candidate_inputs": list(inputs),
        "offset_domain": list(offsets), "pairs": len(details),
        "joint": sum(d["joint_distinguishable"] for d in details),
        "marginal": sum(d["marginal_distinguishable"] for d in details),
        "nominal": sum(d["nominal_distinguishable"] for d in details),
        "nominal_false_certainty": sum(d["nominal_distinguishable"] and
                                        not d["joint_distinguishable"] for d in details),
        "marginal_missed_separation": sum(d["joint_distinguishable"] and
                                          not d["marginal_distinguishable"] for d in details),
        "min_suite": list(minimum_suite(models, inputs, step, offsets, noise)),
        "pair_details": details,
    }
