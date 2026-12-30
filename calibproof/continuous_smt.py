"""Direct Z3 encoding of the raw coefficient bias interval (not tree search)."""
from fractions import Fraction as F
from math import gcd
from .continuous import domain,validate_witness
from .fixedpoint import adc_candidates,round_ratio
from .precision import convert
from .solver import num,rounded,backend

def expr(code,bias,h,s):
    n=s.coef.encode(h.gain)*s.out.scale
    d=(1<<s.adc_bits)*s.coef.scale
    common=gcd(abs(n),d)
    n,d=n//common,d//common
    r=rounded(f"(* {num(n)} {code})",d,h.rounding)
    # Raw bias code is symbolic. Requantization matches direct v0.3 conversion.
    if s.out.scale>=s.coef.scale:
        b=f"(* {bias} {s.out.scale//s.coef.scale})"
    else:
        b=rounded(bias,s.coef.scale//s.out.scale,"nearest_even")
    raw=f"(+ {r} {b})"
    if h.clip_at is not None:
        cut=F(h.clip_at)*s.out.scale
        c=num(round_ratio(cut.numerator,cut.denominator))
        raw=f"(let ((r {raw})) (ite (> r {c}) {c} r))"
    lo,hi=num(s.out.minimum),num(s.out.maximum)
    if h.overflow=="saturate":
        return f"(let ((r {raw})) (ite (< r {lo}) {lo} (ite (> r {hi}) {hi} r)))"
    if h.overflow=="wrap":
        return f"(+ (mod (- {raw} {lo}) {1<<s.out.width}) {lo})"
    raise ValueError("unsupported overflow mode")

def encode(p):
    s=p.s
    h1,h2=p.hs
    names=["ra","rb"]; lines=[]
    def declare(name,lo,hi):
        lines.append(f"(declare-const {name} Int)")
        lines.append(f"(assert (and (<= {num(lo)} {name}) (<= {name} {num(hi)})))")
    for name,h in zip(names,p.hs):
        d=domain(h,s,p.interval); declare(name,d.raw_lo,d.raw_hi)
    ranges=getattr(p,"ranges",None)
    for i,x in enumerate(p.inputs):
        r=ranges[i] if ranges is not None else adc_candidates(x,s.noise_uv,s.adc_bits,s.reference_uv)
        a,b=f"a{i}",f"b{i}"
        names.extend((a,b)); declare(a,r.start,r.stop-1); declare(b,r.start,r.stop-1)
        lines.append(f"(assert (= {expr(a,'ra',h1,s)} {expr(b,'rb',h2,s)}))")
    return "\n".join(lines),names

def solve(p,engine=None,timeout_ms=5000):
    if timeout_ms<1: raise ValueError("positive timeout required")
    engine=engine or backend("QF_LIA")
    script,names=encode(p)
    status,m=engine.solve(script,names,timeout_ms)
    if status!="sat": return status,None
    s=p.s; I=p.interval; h1,h2=p.hs
    a,b=(min(I.upper,max(I.lower,F(m[k],s.coef.scale)-h.bias)) for k,h in zip(("ra","rb"),p.hs))
    for k,h,off in zip(("ra","rb"),p.hs,(a,b)):
        if s.coef.encode(h.bias+off)!=m[k]: raise AssertionError("raw bias witness invalid")
    w={"offset_a":str(a),"offset_b":str(b),"observations":[
        {"input_uv":x,"adc_code_a":m[f"a{i}"],"adc_code_b":m[f"b{i}"],
         "output_code":convert(m[f"a{i}"],h1,s,a)} for i,x in enumerate(p.inputs)]}
    if not validate_witness(w,h1,h2,s,I,p.inputs,getattr(p,"ranges",None)): raise AssertionError("solver witness failed replay")
    return status,w
