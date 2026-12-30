"""SMT-LIB integer constraints for exact model-pair ambiguity.

Optional Z3 Python package or system libz3. No code enumeration in the
SMT encoding; fixed uncertain offsets are chosen once for a complete suite.
"""
from fractions import Fraction as F
from math import gcd
from ctypes import CDLL, c_void_p as P, c_char_p as S, c_int as I, byref
from ctypes.util import find_library
from .precision import coefficients, convert, replay
from .fixedpoint import adc_candidates, round_ratio
from .measurement import INPUTS, OFFSETS

def num(n):
    return str(n) if n >= 0 else f"(- {-n})"

def choose(index, values):
    expr=num(values[-1])
    for i in range(len(values)-2,-1,-1):
        expr=f"(ite (= {index} {i}) {num(values[i])} {expr})"
    return expr

def rounded(n,d,mode):
    q=f"(div {n} {d})"
    r=f"(mod {n} {d})"
    if mode == "floor":
        return q
    if mode == "toward_zero":
        return f"(ite (< {n} 0) (- (div (- {n}) {d})) {q})"
    if mode != "nearest_even":
        raise ValueError("unsupported rounding")
    return f"(+ {q} (ite (or (> (* 2 {r}) {d}) (and (= (* 2 {r}) {d}) (= (mod {q} 2) 1))) 1 0))"

def output_expr(code,index,h,s,offsets):
    coeffs=[coefficients(h,s,x) for x in offsets]
    gain=coeffs[0][0]
    n=gain*s.out.scale
    d=(1<<s.adc_bits)*s.coef.scale
    common=gcd(abs(n),d)
    n,d=n//common,d//common
    raw=f"(+ {rounded(f'(* {num(n)} {code})',d,h.rounding)} {choose(index,[b for _,b in coeffs])})"
    # let-binding keeps large subexpressions from being duplicated.
    if h.clip_at is not None:
        cut=F(h.clip_at)*s.out.scale
        c=num(round_ratio(cut.numerator,cut.denominator))
        raw=f"(let ((r {raw})) (ite (> r {c}) {c} r))"
    lo,hi=num(s.out.minimum),num(s.out.maximum)
    if h.overflow == "saturate":
        return f"(let ((r {raw})) (ite (< r {lo}) {lo} (ite (> r {hi}) {hi} r)))"
    if h.overflow == "wrap":
        return f"(+ (mod (- {raw} {lo}) {1<<s.out.width}) {lo})"
    raise ValueError("unsupported overflow")

def encode(h1,h2,s,inputs=INPUTS,offsets=OFFSETS):
    if not offsets:
        raise ValueError("empty offset domain")
    names=["oa","ob"]
    lines=[]
    def declare(name,lo,hi):
        lines.append(f"(declare-const {name} Int)")
        lines.append(f"(assert (and (<= {num(lo)} {name}) (<= {name} {num(hi)})))")
    for name in names:
        declare(name,0,len(offsets)-1)
    for i,x in enumerate(inputs):
        r=adc_candidates(x,s.noise_uv,s.adc_bits,s.reference_uv)
        a,b=f"a{i}",f"b{i}"
        names.extend((a,b))
        declare(a,r.start,r.stop-1)
        declare(b,r.start,r.stop-1)
        lines.append(f"(assert (= {output_expr(a,'oa',h1,s,offsets)} {output_expr(b,'ob',h2,s,offsets)}))")
    return "\n".join(lines),names

class PythonZ3:
    name="z3-python"
    def __init__(self,logic=None):
        import z3
        self.z=z3
        self.logic=logic
    def solve(self,script,names,timeout_ms):
        z=self.z
        solver=z.SolverFor(self.logic) if self.logic else z.Solver()
        solver.set(timeout=timeout_ms)
        solver.from_string(script)
        state=solver.check()
        if state == z.unsat:
            return "unsat",None
        if state != z.sat:
            return "unknown",None
        m=solver.model()
        return "sat",{n:m.eval(z.Int(n),model_completion=True).as_long() for n in names}

class NativeZ3:
    """Small system-library adapter; Windows users can use z3-solver instead."""
    name="z3-native"
    def __init__(self,logic=None):
        self.logic=logic
        path=find_library("z3")
        if not path:
            raise ImportError("system libz3 not found")
        lib=CDLL(path)
        def fn(n, result, args):
            f=getattr(lib,"Z3_"+n)
            f.restype=result
            f.argtypes=args
            setattr(self,n,f)
        fn("mk_config",P,[])
        fn("set_param_value",None,[P,S,S])
        fn("del_config",None,[P])
        fn("mk_context",P,[P])
        fn("del_context",None,[P])
        fn("mk_solver",P,[P])
        fn("mk_solver_for_logic",P,[P,P])
        fn("solver_inc_ref",None,[P,P])
        fn("solver_dec_ref",None,[P,P])
        fn("solver_from_string",None,[P,P,S])
        fn("solver_check",I,[P,P])
        fn("solver_get_model",P,[P,P])
        fn("model_inc_ref",None,[P,P])
        fn("model_dec_ref",None,[P,P])
        fn("mk_string_symbol",P,[P,S])
        fn("mk_int_sort",P,[P])
        fn("mk_const",P,[P,P,P])
        fn("model_eval",I,[P,P,P,I,P])
        fn("get_numeral_int",I,[P,P,P])
    def solve(self,script,names,timeout_ms):
        cfg=self.mk_config()
        self.set_param_value(cfg,b"timeout",str(timeout_ms).encode())
        ctx=self.mk_context(cfg)
        self.del_config(cfg)
        solver=self.mk_solver_for_logic(ctx,self.mk_string_symbol(ctx,self.logic.encode())) if self.logic else self.mk_solver(ctx)
        self.solver_inc_ref(ctx,solver)
        try:
            self.solver_from_string(ctx,solver,script.encode())
            status=self.solver_check(ctx,solver)
            if status == -1: return "unsat",None
            if status != 1: return "unknown",None
            model=self.solver_get_model(ctx,solver)
            self.model_inc_ref(ctx,model)
            try:
                result={}
                sort=self.mk_int_sort(ctx)
                for n in names:
                    ast=self.mk_const(ctx,self.mk_string_symbol(ctx,n.encode()),sort)
                    value=P()
                    if not self.model_eval(ctx,model,ast,1,byref(value)):
                        raise RuntimeError("Z3 did not evaluate model")
                    integer=I()
                    if not self.get_numeral_int(ctx,value,byref(integer)):
                        raise RuntimeError("expected integer model value")
                    result[n]=integer.value
                return "sat",result
            finally:
                self.model_dec_ref(ctx,model)
        finally:
            self.solver_dec_ref(ctx,solver)
            self.del_context(ctx)

def backend(logic=None):
    try:
        return PythonZ3(logic)
    except ImportError:
        try:
            return NativeZ3(logic)
        except (ImportError,OSError,AttributeError):
            raise RuntimeError("Z3 not available. Install: python -m pip install z3-solver") from None

def ambiguity(h1,h2,s,inputs=INPUTS,offsets=OFFSETS,engine=None,timeout_ms=5000):
    if timeout_ms <= 0:
        raise ValueError("positive timeout required")
    script,names=encode(h1,h2,s,inputs,offsets)
    engine=engine or backend()
    status,m=engine.solve(script,names,timeout_ms)
    if status != "sat":
        return status,None
    a,b=offsets[m["oa"]],offsets[m["ob"]]
    w={"offset_a":str(a),"offset_b":str(b),"observations":[
        {"input_uv":x,"adc_code_a":m[f"a{i}"],"adc_code_b":m[f"b{i}"],
         "output_code":convert(m[f"a{i}"],h1,s,a)} for i,x in enumerate(inputs)]}
    if not replay(w,h1,h2,s,inputs,offsets):
        raise AssertionError("solver witness failed replay")
    return status,w
