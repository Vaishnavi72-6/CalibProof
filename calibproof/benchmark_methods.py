"""Matched decision methods for the civilian fixed-point model.

Raw tree and compressed tree share one search implementation. The ablation
changes only the index representation; all decisions are exact or unresolved.
"""
from fractions import Fraction as F
from itertools import product
from .continuous import Problem,Domain,validate_witness
from .fixedpoint import round_ratio
from .continuous_smt import solve as smt_solve

class RawProblem(Problem):
    """Same search/certificate replay, but do not collapse effective biases."""
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.raw_multiplier=max(1,self.s.out.scale//self.s.coef.scale)
        self.raw_divisor=max(1,self.s.coef.scale//self.s.out.scale)
        self.ds=tuple(Domain(d.raw_lo,d.raw_hi,d.raw_lo,d.raw_hi,1) for d in self.ds)
        a,b=self.ds
        self.root=(a.lo,a.hi,b.lo,b.hi)
    def index_bias(self,side,index):
        if self.raw_divisor==1: return index*self.raw_multiplier
        return round_ratio(index,self.raw_divisor)
    def index_offset(self,side,index):
        d=self.ds[side]
        if not d.lo<=index<=d.hi: raise ValueError("raw index outside domain")
        h=self.hs[side]
        off=min(self.interval.upper,max(self.interval.lower,F(index,self.s.coef.scale)-h.bias))
        if self.s.coef.encode(h.bias+off)!=index:
            raise AssertionError("raw code representative invalid")
        return off

def exhaustive(p,max_pairs=10000):
    """Raw enumeration with precomputed output sets, early rejection and a bound.

    The bound is on the initial raw-pair domain size, not an elapsed timeout.
    Over-budget instances are marked skipped, not treated as solver failures.
    """
    if not isinstance(p,RawProblem): raise TypeError("raw coefficient domain required")
    a,b=p.ds
    if a.size*b.size>max_pairs:
        return {"status":"skipped","witness":None,"pairs_examined":0}
    maps=[]
    for side,d in enumerate((a,b)):
        vals={}
        for i in range(d.lo,d.hi+1):
            vals[i]=tuple(frozenset(p.point_map(side,i,t)) for t in range(len(p.inputs)))
        maps.append(vals)
    count=0
    for i,j in product(range(a.lo,a.hi+1),range(b.lo,b.hi+1)):
        count+=1
        if all(not x.isdisjoint(y) for x,y in zip(maps[0][i],maps[1][j],strict=True)):
            _,w=p.point(i,j)
            if w is None or not validate_witness(w,*p.hs,p.s,p.interval,p.inputs,p.ranges):
                raise AssertionError("exhaustive witness failed replay")
            return {"status":"sat","witness":w,"pairs_examined":count}
    return {"status":"unsat","witness":None,"pairs_examined":count}
