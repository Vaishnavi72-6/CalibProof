"""Explicit ideal ADC and signed fixed-point arithmetic; no float operations."""
from dataclasses import dataclass
from fractions import Fraction

def round_ratio(n: int, d: int, mode: str = "nearest_even") -> int:
    """Round an exact rational n/d to an integer, including negative ties."""
    if d <= 0:
        raise ValueError("positive denominator required")
    if mode == "floor":
        return n // d
    if mode == "toward_zero":
        return (1 if n >= 0 else -1) * (abs(n) // d)
    if mode != "nearest_even":
        raise ValueError(f"unsupported rounding mode: {mode}")
    q, r = divmod(n, d)
    return q + int(2*r > d or (2*r == d and q % 2 != 0))

@dataclass(frozen=True)
class FixedFormat:
    integer_bits: int             # includes the sign bit
    fraction_bits: int

    def __post_init__(self):
        if self.integer_bits < 1 or self.fraction_bits < 0:
            raise ValueError("one sign/integer bit and nonnegative fraction bits required")

    @property
    def width(self): return self.integer_bits+self.fraction_bits
    @property
    def scale(self): return 1 << self.fraction_bits
    @property
    def minimum(self): return -(1 << (self.width-1))
    @property
    def maximum(self): return (1 << (self.width-1))-1

    def limit(self, raw: int, overflow: str = "saturate") -> int:
        if overflow == "saturate":
            return max(self.minimum, min(self.maximum, raw))
        if overflow == "wrap":
            return (raw-self.minimum) % (1 << self.width) + self.minimum
        raise ValueError(f"unsupported overflow mode: {overflow}")

    def encode(self, value: Fraction, rounding="nearest_even", overflow="saturate") -> int:
        value = Fraction(value)
        return self.limit(round_ratio(value.numerator*self.scale, value.denominator, rounding), overflow)

    def decode(self, raw: int) -> Fraction:
        if not self.minimum <= raw <= self.maximum:
            raise ValueError("raw code outside signed format")
        return Fraction(raw,self.scale)

    def multiply(self, a: int, b: int, rounding="nearest_even", overflow="saturate") -> int:
        return self.limit(round_ratio(a*b,self.scale,rounding),overflow)

def adc_code(voltage_uv: int, bits: int, reference_uv: int = 1_000_000) -> int:
    """Unipolar ideal floor ADC, with clipping and 2**bits levels."""
    if not 1 <= bits <= 16 or reference_uv <= 0:
        raise ValueError("ADC requires 1..16 bits and positive reference")
    levels = 1 << bits
    return max(0,min(levels-1,voltage_uv*levels//reference_uv))

def adc_candidates(voltage_uv: int, noise_uv: int, bits: int, reference_uv: int = 1_000_000) -> range:
    """All reachable codes for a continuous analog voltage interval.

    Endpoints are specified in integer microvolts, but analog voltages
    between endpoints are allowed, not restricted to integer microvolts.
    """
    if noise_uv < 0:
        raise ValueError("noise bound must be nonnegative")
    return range(adc_code(voltage_uv-noise_uv,bits,reference_uv),
                 adc_code(voltage_uv+noise_uv,bits,reference_uv)+1)
