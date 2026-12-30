"""Strong explicit-mask baseline and greedy set cover for finite test pools."""
from .continuous import Problem,domain
from .suite import pair_table,minimum_hit,classify
from .measurement import MODELS

def greedy_hit(n,masks):
    remaining=set(masks);chosen=[]
    while remaining:
        i=max(range(n),key=lambda j: (sum(bool(m&(1<<j)) for m in remaining),-j))
        covered={m for m in remaining if m&(1<<i)}
        if not covered: raise ValueError("uncoverable clause")
        chosen.append(i);remaining-=covered
    return sorted(chosen)

def explicit_cover(s,I,inputs,full,models=MODELS,ranges=None,
                   domain_limit=250000,master_limit=200000,node_limit=100000,include_greedy=True):
    """Materialize distinct necessary masks using every feasible effective pair.
    The budget counts all offset pairs across full-pool-separated hypotheses.
    A skipped/inconclusive baseline never implies nonexistence of an optimum.
    """
    if min(domain_limit,master_limit,node_limit)<1: raise ValueError("positive limits required")
    inputs=tuple(inputs);ps=pair_table(models)
    targets=[tuple(r["pair"]) for r in full if r["status"]=="unsat"]
    budget=sum(domain(ps[n][0],s,I).size*domain(ps[n][1],s,I).size for n in targets)
    def unresolved(status,reason,visited=0,clauses=None,checks=0):
        return {"status":status,"reason":reason,"selected_indices":None,"full":full,
                "clauses":clauses or [],"suite_proofs":[],"pairs_admitted":budget,
                "bias_pairs_visited":visited,"master_candidates_examined":checks,
                "pair_queries":0,"greedy":None}
    if any(r["status"]=="unknown" for r in full): return unresolved("unknown","full_pool_unknown")
    if budget>domain_limit: return unresolved("skipped","effective_pair_budget")
    visited=0; reps={}
    for names in targets:
        hs=ps[names];p=Problem(*hs,s,I,inputs,ranges=[ranges[x] for x in inputs] if ranges is not None else None)
        maps=[]
        for side,d in enumerate(p.ds):
            maps.append({i:tuple(frozenset(p.point_map(side,i,t)) for t in range(len(inputs)))
                         for i in range(d.lo,d.hi+1)})
        for a,ma in maps[0].items():
            for b,mb in maps[1].items():
                visited+=1
                m=0
                for t,(x,y) in enumerate(zip(ma,mb,strict=True)):
                    if x.isdisjoint(y): m|=1<<t
                if not m: raise AssertionError("full-pool separation contradicts explicit common vector")
                if m not in reps:
                    reps[m]={"pair":list(names),"offset_a":str(p.index_offset(0,a)),
                             "offset_b":str(p.index_offset(1,b)),
                             "rejecting_indices":[t for t in range(len(inputs)) if m&(1<<t)]}
    clauses=list(reps.values())
    chosen,checks=minimum_hit(len(inputs),reps,master_limit)
    if chosen is None: return unresolved("unknown","master_budget",visited,clauses,checks)
    def upper(selected):
        subset=tuple(inputs[i] for i in selected);proofs=[]
        for names in targets:
            r=classify(*ps[names],s,I,subset,node_limit,ranges)
            if r["status"]=="unknown": return None
            if r["status"]!="unsat": raise AssertionError("hitting set does not preserve target")
            proofs.append({"pair":list(names),"certificate":r["certificate"]})
        return proofs
    proofs=upper(chosen)
    if proofs is None: return unresolved("unknown","upper_bound_unknown",visited,clauses,checks)
    greedy=greedy_hit(len(inputs),reps) if include_greedy else None
    gp=upper(greedy) if greedy is not None else None
    return {"status":"optimal","reason":"","selected_indices":list(chosen),"full":full,
            "clauses":clauses,"suite_proofs":proofs,"pairs_admitted":budget,
            "bias_pairs_visited":visited,"master_candidates_examined":checks,"pair_queries":len(targets),
            "greedy":({"status":"feasible" if gp is not None else "unknown",
                      "selected_indices":greedy if gp is not None else None,"suite_proofs":gp or [],
                      "pair_queries":len(targets) if gp is not None else None} if include_greedy else None)}
