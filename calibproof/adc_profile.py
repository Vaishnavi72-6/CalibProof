"""Public-datasheet-scaled synthetic ADC envelope, not a device model/certification."""
from fractions import Fraction as F
from .measurement import Hypothesis
from .suite import pool

DATASHEET="https://ww1.microchip.com/downloads/aemDocuments/documents/APID/ProductDocuments/DataSheets/21290F.pdf"
BITS=12
REF_UV=5_000_000
# Magnitudes are drawn from the DC accuracy table. How they are combined is
# our illustrative additive pre-quantization error model, not a vendor claim.
PROFILES={"ideal":(0,0,0),"offset_only":(3,0,0),"B_envelope":(3,5,1),"C_envelope":(3,5,2)}
# Hypothetical SOFTWARE faults, expressly not specifications of the ADC.
# 16 LSB-scale gain/offset perturbations, clipping and arithmetic faults.
DIGITAL_MODELS=(
    Hypothesis("normal"),
    Hypothesis("software_gain_error",gain=F(1)+F(16,4096)),
    Hypothesis("software_offset_error",bias=F(16,4096)),
    Hypothesis("rounding_error",rounding="toward_zero"),
    Hypothesis("overflow_wrap",overflow="wrap"),
    Hypothesis("clipping",clip_at=F(1,2)),
)

def code_range(x,noise,profile):
    """Exact reachable code set of the *chosen* continuous additive code model.

    clamp(floor((4096+g)*t + o + e)), t in clipped input-voltage interval
    normalized to 5 V; |g|<=G, |o|<=O, |e|<=E.
    Terms may vary independently at every test. This relaxes real-device
    correlations. No claim that all physical transfer functions are covered.
    """
    if profile not in PROFILES or not 0<=x<=REF_UV or not 0<=noise<=REF_UV:
        raise ValueError("invalid ADC scenario")
    O,G,E=PROFILES[profile]
    lo=F(max(0,x-noise),REF_UV);hi=F(min(REF_UV,x+noise),REF_UV)
    a=(4096-G)*lo-O-E;b=(4096+G)*hi+O+E
    def floorclip(v): return max(0,min(4095,v.numerator//v.denominator))
    return range(floorclip(a),floorclip(b)+1)

def profile_ranges(inputs,noise,profile):
    return {x:code_range(x,noise,profile) for x in inputs}

def scaled_pool(n):
    return tuple(x*5 for x in pool(n))
