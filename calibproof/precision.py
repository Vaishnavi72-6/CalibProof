"""Independent coefficient and output precisions for the civilian ADC model."""
from dataclasses import dataclass
from fractions import Fraction as F
from .fixedpoint import FixedFormat, round_ratio, adc_code, adc_candidates
from .measurement import MODELS, OFFSETS, INPUTS

@dataclass(frozen=True)
class PrecisionSetup:
    adc_bits: int
    coefficient_fraction_bits: int
    output_fraction_bits: int
    noise_uv: int
    reference_uv: int = 1_000_000
    output_integer_bits: int = 1
    coefficient_integer_bits: int = 3

    def __post_init__(self):
        if not 1 <= self.adc_bits <= 16:
            raise ValueError("ADC bits must be 1..16")
        if not all(0 <= n <= 16 for n in (self.coefficient_fraction_bits, self.output_fraction_bits)):
            raise ValueError("fraction bits must be 0..16")
        if self.reference_uv <= 0 or not 0 <= self.noise_uv <= self.reference_uv:
            raise ValueError("invalid voltage bounds")
        if not 1 <= self.output_integer_bits <= 8 or not 2 <= self.coefficient_integer_bits <= 8:
            raise ValueError("unsupported integer widths")

    @property
    def out(self): return FixedFormat(self.output_integer_bits, self.output_fraction_bits)
    @property
    def coef(self): return FixedFormat(self.coefficient_integer_bits, self.coefficient_fraction_bits)

def coefficients(h, s, offset):
    gain = s.coef.encode(h.gain)
    bias = s.coef.encode(h.bias + offset)
    return gain, round_ratio(bias*s.out.scale, s.coef.scale)

def finish(code, h, s, gain, bias):
    raw = round_ratio(gain*code*s.out.scale, (1<<s.adc_bits)*s.coef.scale, h.rounding)+bias
    if h.clip_at is not None:
        cut = F(h.clip_at)*s.out.scale
        raw = min(raw, round_ratio(cut.numerator, cut.denominator))
    return s.out.limit(raw, h.overflow)

def convert(code, h, s, offset=F(0)):
    if not 0 <= code < 1<<s.adc_bits:
        raise ValueError("ADC code outside range")
    return finish(code, h, s, *coefficients(h,s,offset))

def output_map(x, h, s, offset):
    g,b = coefficients(h,s,offset)
    result = {}
    for code in adc_candidates(x,s.noise_uv,s.adc_bits,s.reference_uv):
        result.setdefault(finish(code,h,s,g,b),code)
    return result

def replay(witness, h1, h2, s, inputs=INPUTS, offsets=OFFSETS):
    """Independently check every witness against the model and uncertainty domain."""
    try:
        a,b = F(witness["offset_a"]), F(witness["offset_b"])
        if a not in offsets or b not in offsets:
            return False
        obs = witness["observations"]
        if [p["input_uv"] for p in obs] != list(inputs):
            return False
        for p in obs:
            codes = adc_candidates(p["input_uv"],s.noise_uv,s.adc_bits,s.reference_uv)
            ca,cb = p["adc_code_a"],p["adc_code_b"]
            if ca not in codes or cb not in codes:
                return False
            if convert(ca,h1,s,a) != p["output_code"] or convert(cb,h2,s,b) != p["output_code"]:
                return False
        return True
    except (KeyError,TypeError,ValueError,ZeroDivisionError):
        return False
