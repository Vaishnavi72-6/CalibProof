"""Replay v0.6 upper- and lower-bound certificates, independently of search."""
from fractions import Fraction as F
from itertools import combinations
from .continuous import Problem,validate_witness
from .fixedpoint import adc_candidates
from .measurement import MODELS
from .precision import convert
from .suite import pair_table

def verify(s,I,inputs,result,models=MODELS,lower_limit=1000000,ranges=None):
    inputs=tuple(inputs);ps=pair_table(models)
    full_ranges=[ranges[x] for x in inputs] if ranges is not None else None
    if not 1<=len(inputs)<=25 or len(set(inputs))!=len(inputs): raise ValueError("invalid inputs")
    if result["status"]!="optimal": raise ValueError("no optimality claim to verify")
    full=result["full"]
    if [tuple(r["pair"]) for r in full]!=list(ps): raise ValueError("full pair list mismatch")
    target=[]
    for r in full:
        hs=ps[tuple(r["pair"])]
        if r["status"]=="unsat":
            if r["witness"] is not None or not Problem(*hs,s,I,inputs,ranges=full_ranges).verify_certificate(r["certificate"]):
                raise ValueError("invalid full-pool separation proof")
            target.append(tuple(r["pair"]))
        elif r["status"]=="sat":
            if r["certificate"] is not None or not validate_witness(r["witness"],*hs,s,I,inputs,full_ranges):
                raise ValueError("invalid full-pool ambiguity witness")
        else: raise ValueError("unresolved full-pool pair")
    selected=result["selected_indices"]
    if not isinstance(selected,list) or any(type(i) is not int or not 0<=i<len(inputs) for i in selected):
        raise ValueError("invalid selection")
    if sorted(set(selected))!=selected: raise ValueError("duplicate/unsorted indices")
    subset=tuple(inputs[i] for i in selected)
    selected_ranges=[ranges[x] for x in subset] if ranges is not None else None
    proofs=result["suite_proofs"]
    if [tuple(r["pair"]) for r in proofs]!=target: raise ValueError("suite proof coverage mismatch")
    if target and not subset: raise ValueError("empty suite cannot separate")
    for r in proofs:
        if not Problem(*ps[tuple(r["pair"])],s,I,subset,ranges=selected_ranges).verify_certificate(r["certificate"]):
            raise ValueError("invalid selected-suite separation proof")
    # Recompute each clause directly; no reliance on master/hitting-set code.
    constraints=[]
    for c in result["clauses"]:
        names=tuple(c["pair"])
        if names not in target: raise ValueError("clause must refer to full-pool separated pair")
        a,b=F(c["offset_a"]),F(c["offset_b"])
        if not (I.lower<=a<=I.upper and I.lower<=b<=I.upper): raise ValueError("infeasible clause offsets")
        h1,h2=ps[names]; exact=[]
        for i,x in enumerate(inputs):
            codes=ranges[x] if ranges is not None else adc_candidates(x,s.noise_uv,s.adc_bits,s.reference_uv)
            va={convert(j,h1,s,a) for j in codes}
            vb={convert(j,h2,s,b) for j in codes}
            if va.isdisjoint(vb): exact.append(i)
        if not exact or exact!=c["rejecting_indices"]: raise ValueError("invalid counterexample rejection clause")
        if not set(exact).intersection(selected): raise ValueError("selected suite misses necessary clause")
        constraints.append(set(exact))
    # Directly enumerate smaller subsets; each must miss a sound clause.
    checks=0
    for k in range(len(selected)):
        for c in combinations(range(len(inputs)),k):
            if checks>=lower_limit: raise ValueError("lower-bound verification budget exhausted")
            checks+=1
            if all(set(c)&r for r in constraints): raise ValueError("smaller hitting set exists")
    return {"preserved_pairs":len(target),"full_ambiguous_pairs":len(full)-len(target),
            "minimum_size":len(selected),"lower_bound_subsets_checked":checks}
