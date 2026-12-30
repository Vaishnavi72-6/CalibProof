"""Synthetic civilian laboratory calibration chain and exact finite audit."""
from dataclasses import dataclass
from fractions import Fraction as F
from itertools import combinations, product
from .fixedpoint import FixedFormat, round_ratio, adc_code, adc_candidates

@dataclass(frozen=True)
class Hypothesis:
    name: str
    gain: F = F(1)
    bias: F = F(0)
    rounding: str = "nearest_even"
    overflow: str = "saturate"
    clip_at: F | None = None

MODELS = (
    Hypothesis("normal"),
    Hypothesis("gain_error", gain=F(9,8)),
    Hypothesis("offset_error", bias=F(1,8)),
    Hypothesis("rounding_error", rounding="toward_zero"),
    Hypothesis("overflow_wrap", overflow="wrap"),
    Hypothesis("clipping", clip_at=F(1,2)),
)
OFFSETS = (F(-1,32), F(0), F(1,32))
INPUTS = (0,63000,125000,250000,375000,500000,750000,999999,1000000)

@dataclass(frozen=True)
class Setup:
    adc_bits: int
    fraction_bits: int
    noise_uv: int
    reference_uv: int = 1_000_000
    output_integer_bits: int = 1
    coefficient_integer_bits: int = 3

    def __post_init__(self):
        if not 1 <= self.adc_bits <= 16:
            raise ValueError("ADC bits must be 1..16")
        if not 0 <= self.fraction_bits <= 16:
            raise ValueError("fraction bits must be 0..16")
        if not 0 <= self.noise_uv <= self.reference_uv:
            raise ValueError("noise must be nonnegative and at most Vref")
        if self.reference_uv <= 0:
            raise ValueError("reference must be positive")
        FixedFormat(self.output_integer_bits,self.fraction_bits)
        FixedFormat(self.coefficient_integer_bits,self.fraction_bits)

    @property
    def out(self): return FixedFormat(self.output_integer_bits,self.fraction_bits)
    @property
    def coef(self): return FixedFormat(self.coefficient_integer_bits,self.fraction_bits)

def coefficient_codes(h: Hypothesis, setup: Setup, uncertainty: F) -> tuple[int,int]:
    # All coefficients use consistent nearest-even representation.
    # The rounding fault is isolated to multiplication/requantization.
    return setup.coef.encode(h.gain), setup.coef.encode(h.bias+uncertainty)

def convert_code(code: int, h: Hypothesis, setup: Setup, uncertainty: F = F(0)) -> int:
    """Convert known ADC code to signed fixed-point output code.

    Input reconstruction is code / 2**adc_bits (lower ADC bin edge).
    Gain and bias are Q3.f; multiply uses a wide accumulator, then rounds.
    Offset is added at the same scale before final clipping/overflow.
    """
    if not 0 <= code < (1 << setup.adc_bits):
        raise ValueError("ADC code outside range")
    gain,bias = coefficient_codes(h,setup,uncertainty)
    return finish_code(code,h,setup,gain,bias)

def finish_code(code, h, setup, gain, bias):
    raw = round_ratio(gain*code,1 << setup.adc_bits,h.rounding)+bias
    if h.clip_at is not None:
        raw = min(raw,setup.coef.encode(h.clip_at))
    return setup.out.limit(raw,h.overflow)

def output_map(voltage_uv, h, setup, uncertainty):
    """Map each achievable output code to a replayable example ADC code."""
    possible={}
    gain,bias=coefficient_codes(h,setup,uncertainty)
    for code in adc_candidates(voltage_uv,setup.noise_uv,setup.adc_bits,setup.reference_uv):
        y=finish_code(code,h,setup,gain,bias)
        possible.setdefault(y,code)
    return possible

def audit(setup: Setup, inputs=INPUTS, models=MODELS, uncertainties=OFFSETS):
    """Exact classification over finite offset variants and analog input bounds.

    For a model pair, each bit of a collision mask denotes a pair of offset
    assignments that can produce equal observations at that input.
    Intersecting masks across tests enforces a fixed assignment throughout.
    """
    inputs=tuple(dict.fromkeys(inputs))
    if not inputs or len(inputs)>16 or not uncertainties or len(models)<2:
        raise ValueError("1..16 inputs, nonempty offsets, and >=2 models required")
    maps={(i,u,t): output_map(x,h,setup,off)
          for i,h in enumerate(models)
          for u,off in enumerate(uncertainties)
          for t,x in enumerate(inputs)}
    assignments=tuple(product(range(len(uncertainties)),repeat=2))
    all_bits=(1 << len(assignments))-1
    pairs=[]
    masks=[]
    exact_targets=[]
    for i,j in combinations(range(len(models)),2):
        per_test=[]
        for t in range(len(inputs)):
            mask=0
            for k,(a,b) in enumerate(assignments):
                if not maps[i,a,t].keys().isdisjoint(maps[j,b,t]):
                    mask |= 1<<k
            per_test.append(mask)
        joint=all_bits
        for mask in per_test: joint &= mask
        exact=joint==0
        marginal=any(mask==0 for mask in per_test)
        nominal=any(convert_code(adc_code(x,setup.adc_bits,setup.reference_uv),models[i],setup)
                    != convert_code(adc_code(x,setup.adc_bits,setup.reference_uv),models[j],setup)
                    for x in inputs)
        witness=None
        if joint:
            k=(joint & -joint).bit_length()-1
            a,b=assignments[k]
            vector=[]
            for t,x in enumerate(inputs):
                ma,mb=maps[i,a,t],maps[j,b,t]
                y=min(ma.keys() & mb.keys())
                vector.append({"input_uv":x,"adc_code_a":ma[y],"adc_code_b":mb[y],"output_code":y})
            witness={"offset_a":str(uncertainties[a]),"offset_b":str(uncertainties[b]),"observations":vector}
        if exact:
            exact_targets.append(tuple(per_test))
        pairs.append({"pair":[models[i].name,models[j].name],
                      "joint":exact,"marginal":marginal,"nominal":nominal,"witness":witness})
        masks.append(tuple(per_test))

    def separated(test_mask,indexes):
        remain=all_bits
        for i in indexes: remain &= test_mask[i]
        return remain==0

    suite=None
    for length in range(len(inputs)+1):
        for indexes in combinations(range(len(inputs)),length):
            if all(separated(m,indexes) for m in exact_targets):
                suite=[inputs[i] for i in indexes]
                break
        if suite is not None: break
    return {
        "adc_bits":setup.adc_bits,"fraction_bits":setup.fraction_bits,
        "output_width":setup.out.width,"noise_uv":setup.noise_uv,
        "reference_uv":setup.reference_uv,"candidate_inputs_uv":list(inputs),
        "coefficient_offset_domain":[str(x) for x in uncertainties],
        "pairs":len(pairs),
        "joint":sum(p["joint"] for p in pairs),
        "marginal":sum(p["marginal"] for p in pairs),
        "nominal":sum(p["nominal"] for p in pairs),
        "nominal_false_certainty":sum(p["nominal"] and not p["joint"] for p in pairs),
        "marginal_missed_separation":sum(p["joint"] and not p["marginal"] for p in pairs),
        "minimum_test_count":len(suite),"min_suite_uv":suite,"details":pairs,
    }
