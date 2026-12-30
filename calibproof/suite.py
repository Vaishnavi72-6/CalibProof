"""Exact minimum finite stimulus pool selection by counterexample-guided hitting sets.

Preserves exactly the separations attainable using the full pool. Constant offset
per hypothesis, independent per-test noise, synthetic civilian measurement model.
"""
from fractions import Fraction as F
from itertools import combinations
from .continuous import Problem,OffsetInterval,validate_witness
from .measurement import MODELS,INPUTS
from .precision import output_map,convert

def pool(size):
    if size==9: return tuple(INPUTS)
    midpoints=tuple(31250+62500*i for i in range(16))
    if size==17: extra=midpoints[::2]
    elif size==25: extra=midpoints
    else: raise ValueError("pool size must be 9, 17 or 25")
    return tuple(sorted((*INPUTS,*extra)))

def mask_of(indices):
    return sum(1<<i for i in indices)

def minimum_hit(n,masks,limit=200000):
    """Exact cardinality/lexicographic master search with explicit budget."""
    if n<0 or n>25 or limit<1 or any(m<=0 or m>=(1<<n) for m in masks):
        raise ValueError("invalid hitting set instance")
    checks=0
    masks=tuple(sorted(set(masks),key=int.bit_count))
    for k in range(n+1):
        for c in combinations(range(n),k):
            if checks>=limit: return None,checks
            checks+=1
            selected=mask_of(c)
            if all(selected&m for m in masks): return c,checks
    raise AssertionError("nonempty clauses always feasible with full pool")

def pair_table(models=MODELS):
    return {(a.name,b.name):(a,b) for a,b in combinations(models,2)}

def classify(h1,h2,s,I,inputs,node_limit,ranges=None):
    inputs=tuple(inputs)
    if not inputs:
        return {"status":"sat","witness":{"offset_a":str(I.lower),"offset_b":str(I.lower),
                 "observations":[]},"certificate":None}
    selected_ranges=[ranges[x] for x in inputs] if ranges is not None else None
    p=Problem(h1,h2,s,I,inputs,ranges=selected_ranges)
    r=p.solve(node_limit)
    if r["status"]=="unsat" and not p.verify_certificate(r["certificate"]):
        raise AssertionError("invalid proof")
    if r["status"]=="sat" and not validate_witness(r["witness"],h1,h2,s,I,inputs,selected_ranges):
        raise AssertionError("invalid witness")
    return {k:r[k] for k in ("status","witness","certificate")}

def rejection_mask(h1,h2,s,I,inputs,w,ranges=None):
    """For a fixed admissible offset pair, identify stimuli preventing equality."""
    a,b=F(w["offset_a"]),F(w["offset_b"])
    if not (I.lower<=a<=I.upper and I.lower<=b<=I.upper):
        raise ValueError("offset outside uncertainty interval")
    m=0
    for i,x in enumerate(inputs):
        if ranges is None:
            sep=output_map(x,h1,s,a).keys().isdisjoint(output_map(x,h2,s,b))
        else:
            sep={convert(c,h1,s,a) for c in ranges[x]}.isdisjoint({convert(c,h2,s,b) for c in ranges[x]})
        if sep: m |= 1<<i
    return m

def full_classification(s,I,inputs,models=MODELS,node_limit=100000,ranges=None):
    return [{"pair":list(names),**classify(*hs,s,I,inputs,node_limit,ranges)}
            for names,hs in pair_table(models).items()]

def optimize(s,I=OffsetInterval(),inputs=INPUTS,models=MODELS,full=None,
             node_limit=100000,master_limit=200000,iteration_limit=1000,ranges=None):
    inputs=tuple(inputs)
    if not 1<=len(inputs)<=25 or len(set(inputs))!=len(inputs):
        raise ValueError("candidate pool needs 1..25 distinct stimuli")
    if min(node_limit,master_limit,iteration_limit)<1:
        raise ValueError("positive budgets required")
    ps=pair_table(models)
    full=full if full is not None else full_classification(s,I,inputs,models,node_limit,ranges)
    targets=[tuple(d["pair"]) for d in full if d["status"]=="unsat"]
    clauses=[]; masks=set(); trace=[]; calls=checks=0
    def unknown(reason):
        return {"status":"unknown","reason":reason,"selected_indices":None,"full":full,
                "clauses":clauses,"iterations":trace,"suite_proofs":[],"pair_queries":calls,
                "master_candidates_examined":checks}
    if any(d["status"]=="unknown" for d in full): return unknown("full_pool_unknown")
    for _ in range(iteration_limit):
        cand,n=minimum_hit(len(inputs),masks,master_limit)
        checks+=n
        if cand is None: return unknown("master_budget")
        selected=mask_of(cand); subset=tuple(inputs[i] for i in cand)
        proofs=[]; added=0
        for names in targets:
            hs=ps[names]
            r=classify(*hs,s,I,subset,node_limit,ranges); calls+=1
            if r["status"]=="unknown": return unknown("subset_query_unknown")
            if r["status"]=="unsat":
                proofs.append({"pair":list(names),"certificate":r["certificate"]})
                continue
            w=r["witness"]
            m=rejection_mask(*hs,s,I,inputs,w,ranges)
            if m==0 or m&selected: raise AssertionError("invalid counterexample clause")
            if m not in masks:
                masks.add(m);added+=1
                clauses.append({"pair":list(names),"offset_a":w["offset_a"],"offset_b":w["offset_b"],
                                "rejecting_indices":[i for i in range(len(inputs)) if m&(1<<i)]})
        trace.append({"candidate_indices":list(cand),"clauses_added":added})
        if len(proofs)==len(targets):
            return {"status":"optimal","reason":"","selected_indices":list(cand),"full":full,
                    "clauses":clauses,"iterations":trace,"suite_proofs":proofs,"pair_queries":calls,
                    "master_candidates_examined":checks}
        if not added: raise AssertionError("failed candidate must add a new necessary constraint")
    return unknown("iteration_budget")

def exhaustive_minimum(s,I,inputs,full,models=MODELS,node_limit=100000,candidate_limit=100000,ranges=None):
    """Independent cardinality-ordered subset oracle; stop at the first valid suite."""
    inputs=tuple(inputs)
    if candidate_limit<1: raise ValueError("positive candidate budget required")
    if any(r["status"]=="unknown" for r in full):
        return {"status":"unknown","reason":"full_pool_unknown","selected_indices":None,"pair_queries":0,"candidates_examined":0}
    ps=pair_table(models)
    target=[tuple(r["pair"]) for r in full if r["status"]=="unsat"]
    calls=checks=0
    def result(status,why,selected=None):
        return {"status":status,"reason":why,"selected_indices":list(selected) if selected is not None else None,
                "pair_queries":calls,"candidates_examined":checks}
    for k in range(len(inputs)+1):
        for c in combinations(range(len(inputs)),k):
            if checks>=candidate_limit: return result("unknown","candidate_budget")
            checks+=1
            subset=tuple(inputs[i] for i in c)
            valid=True
            for names in target:
                r=classify(*ps[names],s,I,subset,node_limit,ranges);calls+=1
                if r["status"]=="unknown": return result("unknown","subset_query_unknown")
                if r["status"]=="sat":
                    valid=False;break
            if valid: return result("optimal","",c)
    raise AssertionError("full pool must preserve its own separations")
