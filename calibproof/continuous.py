"""Exact offset-domain reduction and a checkable rectangle branch/prune solver.

This is a synthetic civilian measurement model. Unknown means unresolved,
never separated. Bias variables are constant across the complete test suite.
"""
from dataclasses import dataclass
from fractions import Fraction as F
from functools import lru_cache
from itertools import product
from .fixedpoint import round_ratio, adc_candidates
from .precision import convert
from .measurement import INPUTS

@dataclass(frozen=True)
class OffsetInterval:
    lower: F = F(-1,32)
    upper: F = F(1,32)

    def __post_init__(self):
        object.__setattr__(self,"lower",F(self.lower))
        object.__setattr__(self,"upper",F(self.upper))
        if self.lower > self.upper:
            raise ValueError("inverted offset interval")
    def samples(self):
        return tuple(dict.fromkeys((self.lower,(self.lower+self.upper)/2,self.upper)))

@dataclass(frozen=True)
class Domain:
    raw_lo: int
    raw_hi: int
    lo: int
    hi: int
    stride: int

    @property
    def size(self): return self.hi-self.lo+1
    @property
    def raw_size(self): return self.raw_hi-self.raw_lo+1

def domain(h,s,interval):
    """Every integer in [lo,hi] is feasible; actual output bias is stride*x."""
    l=s.coef.encode(h.bias+interval.lower)
    u=s.coef.encode(h.bias+interval.upper)
    if s.out.scale >= s.coef.scale:
        return Domain(l,u,l,u,s.out.scale//s.coef.scale)
    return Domain(l,u,round_ratio(l*s.out.scale,s.coef.scale),
                  round_ratio(u*s.out.scale,s.coef.scale),1)

def offset_for(index,h,s,interval,d):
    if not d.lo <= index <= d.hi:
        raise ValueError("index outside interval")
    # Find the first feasible raw code whose effective bias is target.
    target=index*d.stride
    lo,hi=d.raw_lo,d.raw_hi
    while lo<hi:
        mid=(lo+hi)//2
        if round_ratio(mid*s.out.scale,s.coef.scale)<target: lo=mid+1
        else: hi=mid
    off=min(interval.upper,max(interval.lower,F(lo,s.coef.scale)-h.bias))
    raw=s.coef.encode(h.bias+off)
    if round_ratio(raw*s.out.scale,s.coef.scale)!=target:
        raise AssertionError("domain invariant violated")
    return off

def product_code(code,h,s):
    g=s.coef.encode(h.gain)
    return round_ratio(g*code*s.out.scale,(1<<s.adc_bits)*s.coef.scale,h.rounding)

def limited(raw,h,s):
    if h.clip_at is not None:
        cut=F(h.clip_at)*s.out.scale
        raw=min(raw,round_ratio(cut.numerator,cut.denominator))
    return s.out.limit(raw,h.overflow)

def envelopes(lo,hi,h,s):
    """Sound one/two closed output intervals for an integer raw range."""
    if h.clip_at is not None:
        cut=F(h.clip_at)*s.out.scale
        c=round_ratio(cut.numerator,cut.denominator)
        lo,hi=min(lo,c),min(hi,c)
    if h.overflow=="saturate":
        return ((s.out.limit(lo),s.out.limit(hi)),)
    if h.overflow!="wrap":
        raise ValueError("unsupported overflow")
    m=1<<s.out.width
    low,high=s.out.minimum,s.out.maximum
    if hi-lo>=m-1: return ((low,high),)
    a,b=s.out.limit(lo,"wrap"),s.out.limit(hi,"wrap")
    if (lo-low)//m==(hi-low)//m: return ((a,b),)
    return ((low,b),(a,high))

def disjoint(a,b):
    return all(xhi<ylo or yhi<xlo for xlo,xhi in a for ylo,yhi in b)

def split(box,axis):
    al,ah,bl,bh=box
    if axis=="a" and al<ah:
        m=(al+ah)//2
        return (al,m,bl,bh),(m+1,ah,bl,bh)
    if axis=="b" and bl<bh:
        m=(bl+bh)//2
        return (al,ah,bl,m),(al,ah,m+1,bh)
    raise ValueError("invalid split")

def validate_witness(w,h1,h2,s,interval,inputs=INPUTS,ranges=None):
    try:
        a,b=F(w["offset_a"]),F(w["offset_b"])
        if not all(interval.lower<=x<=interval.upper for x in (a,b)): return False
        obs=w["observations"]
        if [p["input_uv"] for p in obs]!=list(inputs): return False
        if ranges is not None and len(ranges)!=len(inputs): return False
        for t,p in enumerate(obs):
            codes=ranges[t] if ranges is not None else adc_candidates(p["input_uv"],s.noise_uv,s.adc_bits,s.reference_uv)
            ca,cb=p["adc_code_a"],p["adc_code_b"]
            if ca not in codes or cb not in codes: return False
            if convert(ca,h1,s,a)!=p["output_code"] or convert(cb,h2,s,b)!=p["output_code"]: return False
        return True
    except (KeyError,TypeError,ValueError,ZeroDivisionError):
        return False

class Problem:
    def __init__(self,h1,h2,s,interval=OffsetInterval(),inputs=INPUTS,*,ranges=None):
        self.hs=(h1,h2)
        self.s=s
        self.interval=interval
        self.inputs=tuple(inputs)
        if not self.inputs or len(set(self.inputs))!=len(self.inputs):
            raise ValueError("unique nonempty inputs required")
        self.ds=tuple(domain(h,s,interval) for h in self.hs)
        a,b=self.ds
        self.root=(a.lo,a.hi,b.lo,b.hi)
        self.ranges=list(ranges) if ranges is not None else [adc_candidates(x,s.noise_uv,s.adc_bits,s.reference_uv) for x in self.inputs]
        if len(self.ranges)!=len(self.inputs) or any(not isinstance(r,range) or r.step!=1 or not 0<=r.start<r.stop<=1<<s.adc_bits for r in self.ranges):
            raise ValueError("each stimulus requires a nonempty contiguous ADC-code interval")
        self.bounds=[]
        self.products={}
        for h in self.hs:
            bb=[]
            for r in self.ranges:
                l,u=sorted((product_code(r.start,h,s),product_code(r.stop-1,h,s)))
                bb.append((l,u))
            self.bounds.append(bb)
        # Cache local to each problem, bounded to avoid retaining old problems.
        self.point_map=lru_cache(maxsize=128)(self._point_map)

    def index_bias(self,side,index):
        return index*self.ds[side].stride

    def index_offset(self,side,index):
        return offset_for(index,self.hs[side],self.s,self.interval,self.ds[side])

    def _point_map(self,side,index,t):
        h=self.hs[side]
        bias=self.index_bias(side,index)
        key=(side,t)
        if key not in self.products:
            vals={}
            for c in self.ranges[t]: vals.setdefault(product_code(c,h,self.s),c)
            self.products[key]=vals
        out={}
        for p,c in self.products[key].items():
            out.setdefault(limited(p+bias,h,self.s),c)
        return out

    def range_for(self,side,l,u,t):
        p,q=self.bounds[side][t]
        return envelopes(p+self.index_bias(side,l),q+self.index_bias(side,u),self.hs[side],self.s)

    def range_failure(self,box):
        al,ah,bl,bh=box
        for t in range(len(self.inputs)):
            if disjoint(self.range_for(0,al,ah,t),self.range_for(1,bl,bh,t)): return t
        return None

    def point(self,a,b):
        # Return exact failing test or a common vector.
        obs=[]
        for t,x in enumerate(self.inputs):
            ma,mb=self.point_map(0,a,t),self.point_map(1,b,t)
            ys=ma.keys() & mb.keys()
            if not ys: return t,None
            y=min(ys)
            obs.append({"input_uv":x,"adc_code_a":ma[y],"adc_code_b":mb[y],"output_code":y})
        offa=self.index_offset(0,a)
        offb=self.index_offset(1,b)
        w={"offset_a":str(offa),"offset_b":str(offb),"observations":obs}
        if not validate_witness(w,*self.hs,self.s,self.interval,self.inputs,self.ranges):
            raise AssertionError("invalid witness")
        return None,w

    def solve(self,node_limit=100000,certificate=True):
        if node_limit<1: raise ValueError("positive node limit required")
        stack=[self.root]; transcript=[]; nodes=prunes=leaves=probes=0
        def result(status,w=None):
            return {"status":status,"witness":w,"nodes":nodes,"range_prunes":prunes,
                    "exact_point_rejections":leaves,"witness_probes":probes,
                    "certificate":transcript if certificate and status=="unsat" else None}
        # A quick exact witness probe at the center, then corners (no proof shortcut).
        al,ah,bl,bh=self.root
        candidates=dict.fromkeys([((al+ah)//2,(bl+bh)//2),*product((al,ah),(bl,bh))])
        for a,b in candidates:
            probes+=1
            _,w=self.point(a,b)
            if w is not None: return result("sat",w)
        while stack:
            if nodes>=node_limit: return result("unknown")
            box=stack.pop(); nodes+=1
            t=self.range_failure(box)
            if t is not None:
                prunes+=1
                if certificate: transcript.append(["range",t])
                continue
            al,ah,bl,bh=box
            if al==ah and bl==bh:
                t,w=self.point(al,bl)
                if w is not None: return result("sat",w)
                leaves+=1
                if certificate: transcript.append(["point",t])
                continue
            axis="a" if ah-al>=bh-bl else "b"
            if certificate: transcript.append(["split",axis])
            left,right=split(box,axis)
            stack.extend((right,left))
        return result("unsat")

    def verify_certificate(self,cert):
        """Replay a complete partition; every leaf must be independently rejected."""
        if not isinstance(cert,list): return False
        stack=[self.root]
        try:
            for e in cert:
                if not stack or len(e)!=2: return False
                box=stack.pop(); al,ah,bl,bh=box
                kind,arg=e
                if kind=="split":
                    left,right=split(box,arg)
                    stack.extend((right,left))
                    continue
                if type(arg) is not int or not 0<=arg<len(self.inputs): return False
                if kind=="range":
                    if not disjoint(self.range_for(0,al,ah,arg),self.range_for(1,bl,bh,arg)): return False
                elif kind=="point":
                    if al!=ah or bl!=bh: return False
                    # Direct v0.3 conversion, rather than the cached search maps.
                    oa=self.index_offset(0,al)
                    ob=self.index_offset(1,bl)
                    r=self.ranges[arg]
                    ma={convert(c,self.hs[0],self.s,oa) for c in r}
                    mb={convert(c,self.hs[1],self.s,ob) for c in r}
                    if not ma.isdisjoint(mb): return False
                else: return False
            return not stack
        except (TypeError,ValueError,IndexError):
            return False

    def brute_force(self,max_pairs=100000):
        """Independent finite rectangle oracle; limited to small domains."""
        a,b=self.ds
        if a.size*b.size>max_pairs: raise ValueError("brute-force pair limit exceeded")
        for x in range(a.lo,a.hi+1):
            for y in range(b.lo,b.hi+1):
                _,w=self.point(x,y)
                if w is not None: return "sat",w
        return "unsat",None
