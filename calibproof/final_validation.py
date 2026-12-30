"""Matched explicit/lazy suite validation and datasheet-informed ADC scenarios."""
import argparse,csv,gc,json,random,statistics,platform,sys
from pathlib import Path
from dataclasses import asdict
from fractions import Fraction as F
from itertools import product
from time import perf_counter
from .adc_profile import PROFILES,DIGITAL_MODELS,REF_UV,scaled_pool,profile_ranges,DATASHEET
from .measurement import MODELS
from .precision import PrecisionSetup
from .continuous import OffsetInterval
from .suite import pool,full_classification,optimize,pair_table,classify,mask_of
from .suite_verify import verify
from .explicit_cover import explicit_cover,greedy_hit
from .v06 import CASES,write_csv

def workload(quick=False):
    cases=[]
    for name,a,c,o,n,L in CASES[:2] if quick else CASES:
        for size in (9,) if quick else (9,17,25):
            cases.append({"case":f"{name}_p{size}","family":"synthetic","setup":asdict(PrecisionSetup(a,c,o,n)),
                          "offset_bound":L,"pool_size":size,"profile":"ideal_original"})
    for (c,o),n,profile in product(((12,10),) if quick else ((12,10),(16,12)),
                                      (1000,) if quick else (0,1000),PROFILES):
        cases.append({"case":f"MCP_C{c}_O{o}_N{n}_{profile}","family":"datasheet_informed",
                      "setup":asdict(PrecisionSetup(12,c,o,n,reference_uv=REF_UV)),
                      "offset_bound":"1/4096","pool_size":25,"profile":profile})
    return cases

def unpack(c):
    s=PrecisionSetup(**c["setup"]);L=F(c["offset_bound"]);I=OffsetInterval(-L,L)
    if c["family"]=="synthetic":
        return s,I,pool(c["pool_size"]),MODELS,None
    if c["family"]!="datasheet_informed": raise ValueError("unknown case family")
    inputs=scaled_pool(c["pool_size"])
    return s,I,inputs,DIGITAL_MODELS,profile_ranges(inputs,s.noise_uv,c["profile"])

def greedy_result(s,I,inputs,models,ranges,explicit,node_limit):
    if explicit["status"]!="optimal": return {"status":"not_run","selected_indices":None,"suite_proofs":[]}
    selected=greedy_hit(len(inputs),[mask_of(c["rejecting_indices"]) for c in explicit["clauses"]])
    subset=tuple(inputs[i] for i in selected);ps=pair_table(models);proofs=[]
    for r in explicit["full"]:
        if r["status"]!="unsat": continue
        names=tuple(r["pair"])
        p=classify(*ps[names],s,I,subset,node_limit,ranges)
        if p["status"]=="unknown": return {"status":"unknown","selected_indices":None,"suite_proofs":[]}
        if p["status"]!="unsat": raise AssertionError("greedy hitting set did not preserve target")
        proofs.append({"pair":list(names),"certificate":p["certificate"]})
    return {"status":"feasible","selected_indices":selected,"suite_proofs":proofs}

def proof_bytes(r):
    if r["status"]!="optimal": return None
    b={k:r[k] for k in ("selected_indices","clauses","suite_proofs")}
    return len(json.dumps(b,separators=(",",":")).encode("utf-8"))

def summary(row):
    c=row["case"];a=row["lazy"];b=row["explicit"];g=row["greedy"]
    size=c["pool_size"]
    n=len(a["selected_indices"]) if a["status"]=="optimal" else None
    return {"case":c["case"],"family":c["family"],"profile":c["profile"],
            "adc_bits":c["setup"]["adc_bits"],"coefficient_bits":c["setup"]["coefficient_fraction_bits"],
            "output_bits":c["setup"]["output_fraction_bits"],"noise_uv":c["setup"]["noise_uv"],
            "pool_size":size,"full_separated":sum(x["status"]=="unsat" for x in a["full"]),
            "full_ambiguous":sum(x["status"]=="sat" for x in a["full"]),
            "lazy_status":a["status"],"lazy_minimum":n,
            "selected_inputs_uv":" ".join(map(str,[row["inputs_uv"][i] for i in a["selected_indices"]])) if n is not None else "",
            "lazy_pair_queries":a["pair_queries"],"lazy_clauses":len(a["clauses"]),
            "lazy_master_checks":a["master_candidates_examined"],"lazy_proof_bytes":proof_bytes(a),
            "explicit_status":b["status"],"explicit_reason":b["reason"],
            "explicit_minimum":len(b["selected_indices"]) if b["status"]=="optimal" else None,
            "explicit_admitted_pairs":b["pairs_admitted"],"explicit_visited_pairs":b["bias_pairs_visited"],
            "explicit_pair_queries":b["pair_queries"],"explicit_clauses":len(b["clauses"]),
            "explicit_master_checks":b["master_candidates_examined"],"explicit_proof_bytes":proof_bytes(b),
            "greedy_status":g["status"],"greedy_size":len(g["selected_indices"]) if g["selected_indices"] is not None else None}

def experiment(c,repeats,domain_limit,node_limit,master_limit,rng):
    s,I,inputs,models,ranges=unpack(c)
    t=perf_counter();full=full_classification(s,I,inputs,models,node_limit,ranges);full_time=perf_counter()-t
    rows=[];ret={}
    for rep in range(1,repeats+1):
        order=["lazy","explicit"];rng.shuffle(order)
        for m in order:
            gc.collect();t=perf_counter()
            if m=="lazy":
                r=optimize(s,I,inputs,models,full,node_limit,master_limit,ranges=ranges)
            else:
                r=explicit_cover(s,I,inputs,full,models,ranges,domain_limit,master_limit,node_limit,False)
            sec=perf_counter()-t
            check=None;check_sec=None
            if r["status"]=="optimal":
                t=perf_counter();check=verify(s,I,inputs,r,models,ranges=ranges);check_sec=perf_counter()-t
            if m in ret and ret[m][0]!=r: raise AssertionError("repeat decision/proof disagreement")
            ret[m]=(r,check)
            rows.append({"case":c["case"],"repeat":rep,"method":m,"status":r["status"],
                         "decision_seconds":sec if r["status"]!="skipped" else None,"check_seconds":check_sec})
    a,va=ret["lazy"];b,vb=ret["explicit"]
    if a["status"]==b["status"]=="optimal" and a["selected_indices"]!=b["selected_indices"]:
        raise AssertionError("exact optimization disagreement")
    t=perf_counter();g=greedy_result(s,I,inputs,models,ranges,b,node_limit);gt=perf_counter()-t
    if a["status"]=="optimal" and g["status"]=="feasible" and len(g["selected_indices"])<len(a["selected_indices"]):
        raise AssertionError("greedy contradicts proved minimum")
    return {"case":c,"inputs_uv":list(inputs),"code_intervals":[[ranges[x].start,ranges[x].stop-1] for x in inputs] if ranges else None,
            "full_pool_seconds":full_time,"lazy":a,"lazy_verification":va,"explicit":b,
            "explicit_verification":vb,"greedy":g,"greedy_seconds_excluding_mask_construction":gt},rows

def comparison(rows):
    by={}
    for r in rows: by.setdefault((r["case"],r["method"]),[]).append(r)
    out=[]
    for case in dict.fromkeys(r["case"] for r in rows):
        a=by[case,"lazy"];b=by[case,"explicit"]
        if not all(r["status"]=="optimal" for r in a+b): continue
        l=statistics.median(r["decision_seconds"] for r in a)
        e=statistics.median(r["decision_seconds"] for r in b)
        out.append({"case":case,"lazy_median_seconds":l,"explicit_median_seconds":e,
                    "explicit_over_lazy":e/l,"lazy_checker_median_seconds":statistics.median(r["check_seconds"] for r in a),
                    "explicit_checker_median_seconds":statistics.median(r["check_seconds"] for r in b)})
    return out

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,default=Path("my_final_validation"))
    p.add_argument("--quick",action="store_true");p.add_argument("--repeats",type=int,default=3)
    p.add_argument("--explicit-limit",type=int,default=250000);p.add_argument("--node-limit",type=int,default=100000)
    p.add_argument("--master-limit",type=int,default=200000);p.add_argument("--seed",type=int,default=20261230)
    a=p.parse_args()
    if min(a.repeats,a.explicit_limit,a.node_limit,a.master_limit)<1: p.error("positive budgets required")
    cases=workload(a.quick);rng=random.Random(a.seed);results=[];timings=[]
    print(f"CalibProof final validation: {len(cases)} cases, {a.repeats} repeats",flush=True)
    for c in cases:
        row,t=experiment(c,a.repeats,a.explicit_limit,a.node_limit,a.master_limit,rng)
        results.append(row);timings.extend(t)
        q=summary(row)
        print(f"{q['case']} | separated {q['full_separated']}/15 | min {q['lazy_minimum']} | "
              f"explicit {q['explicit_status']} | greedy {q['greedy_size']}",flush=True)
    summaries=[summary(r) for r in results];matched=comparison(timings)
    a.out.mkdir(parents=True,exist_ok=True)
    (a.out/"proofs.json").write_text(json.dumps(results,indent=2)+"\n",encoding="utf-8")
    write_csv(a.out/"summary.csv",summaries);write_csv(a.out/"timings.csv",timings)
    if matched: write_csv(a.out/"matched_timings.csv",matched)
    meta={"machine":platform.platform(),"python":sys.version.split()[0],"datasheet":DATASHEET,
          "profiles":{k:list(v) for k,v in PROFILES.items()},"repeats":a.repeats,"seed":a.seed,
          "explicit_limit":a.explicit_limit,"node_limit":a.node_limit,"master_limit":a.master_limit,"cases":cases}
    (a.out/"metadata.json").write_text(json.dumps(meta,indent=2)+"\n",encoding="utf-8")
    print(f"Lazy optimal: {sum(r['lazy_status']=='optimal' for r in summaries)}/{len(cases)}")
    print(f"Explicit exact agreement: {len(matched)}/{len(cases)} | skipped: {sum(r['explicit_status']=='skipped' for r in summaries)}")
    print(f"Saved {a.out}",flush=True)
if __name__=="__main__":main()
