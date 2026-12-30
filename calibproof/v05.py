"""Controlled, paired benchmark of CalibProof's continuous-offset decision methods."""
import argparse
import csv
import gc
import json
import platform
import random
import statistics as stats
import sys
from dataclasses import asdict,dataclass
from fractions import Fraction as F
from itertools import combinations,product
from pathlib import Path
from time import perf_counter
from types import SimpleNamespace
from .benchmark_methods import RawProblem,exhaustive
from .continuous import Problem,OffsetInterval,domain,validate_witness
from .continuous_smt import solve as smt_solve
from .measurement import MODELS,INPUTS
from .precision import PrecisionSetup
from .solver import backend

@dataclass(frozen=True)
class Case:
    name: str
    adc_bits: int
    coefficient_bits: int
    output_bits: int
    noise_uv: int
    offset_bound: str
    def setup(self): return PrecisionSetup(self.adc_bits,self.coefficient_bits,self.output_bits,self.noise_uv)
    def interval(self): return OffsetInterval(-F(self.offset_bound),F(self.offset_bound))

def cases(quick=False):
    # Predefined balanced matrix; not a preregistered research study.
    settings=(
        ("low_requant",6,2,1000,"1/32"),
        ("wide_offset",6,6,1000,"3/32"),
        ("equal_zero_noise",8,8,0,"1/32"),
        ("mid_requant",10,2,1000,"1/32"),
        ("mid_partial",10,6,1000,"1/32"),
        ("mid_equal",10,10,1000,"1/32"),
        ("large_requant",16,2,1000,"1/32"),
        ("large_partial",16,12,1000,"1/32"),
    )
    if quick: settings=(settings[0],settings[1],settings[6])
    return tuple(Case(f"A{a}_{label}",a,c,o,n,b) for a,(label,c,o,n,b) in product((8,12),settings))

CONCLUSIVE=("sat","unsat")

def run_method(method,case,h1,h2,engine,node_limit,enum_limit,timeout_ms,inputs=INPUTS):
    s=case.setup(); interval=case.interval()
    ds=[domain(h,s,interval) for h in (h1,h2)]
    raw=ds[0].raw_size*ds[1].raw_size
    effective=ds[0].size*ds[1].size
    base={"case":case.name,"adc_bits":case.adc_bits,"coefficient_bits":case.coefficient_bits,
          "output_bits":case.output_bits,"noise_uv":case.noise_uv,"offset_bound":case.offset_bound,
          "model_a":h1.name,"model_b":h2.name,"method":method,"raw_pairs":raw,"effective_pairs":effective}
    if method=="raw_enum" and raw>enum_limit:
        return {**base,"status":"skipped","decision_seconds":None,"replay_seconds":None,
                "certificate_bytes":None,"tree_nodes":None,"point_probes":None,
                "leaf_rejections":None,"range_prunes":None,"pairs_examined":0,
                "skip_reason":"raw_domain_exceeds_limit"}
    # Fresh objects and caches for every method and repetition. GC outside timed interval.
    gc.collect()
    p=None
    start=perf_counter()
    if method=="raw_enum":
        p=RawProblem(h1,h2,s,interval,inputs)
        r=exhaustive(p,enum_limit)
    elif method in ("raw_tree","compressed_tree"):
        p=(RawProblem if method=="raw_tree" else Problem)(h1,h2,s,interval,inputs)
        r=p.solve(node_limit)
    elif method=="smt":
        p=SimpleNamespace(hs=(h1,h2),s=s,interval=interval,inputs=tuple(inputs))
        status,w=smt_solve(p,engine,timeout_ms)
        r={"status":status,"witness":w}
    else: raise ValueError("unknown method")
    elapsed=perf_counter()-start
    status=r["status"]
    if status not in (*CONCLUSIVE,"unknown"): raise AssertionError("unexpected status")
    replay=None; size=None
    if status=="sat":
        start=perf_counter()
        if not validate_witness(r["witness"],h1,h2,s,interval,inputs):
            raise AssertionError("invalid SAT witness")
        replay=perf_counter()-start
    elif status=="unsat" and method in ("compressed_tree","raw_tree"):
        cert=r["certificate"]
        start=perf_counter()
        if not p.verify_certificate(cert): raise AssertionError("invalid UNSAT certificate")
        replay=perf_counter()-start
        size=len(json.dumps(cert,separators=(",",":")).encode("utf-8"))
    return {**base,"status":status,"decision_seconds":elapsed,"replay_seconds":replay,
            "certificate_bytes":size,"tree_nodes":r.get("nodes"),
            "point_probes":r.get("witness_probes"),"leaf_rejections":r.get("exact_point_rejections"),
            "range_prunes":r.get("range_prunes"),"pairs_examined":r.get("pairs_examined"),"skip_reason":""}

def key(row): return row["case"],row["model_a"],row["model_b"]

def median(values):
    v=[x for x in values if x is not None]
    return stats.median(v) if v else None

def summarize(rows,repeats):
    groups={}
    instances={}
    for row in rows:
        k=key(row); groups.setdefault((k,row["method"]),[]).append(row)
        instances.setdefault(k,set()).add(row["method"])
    aggregates={}
    for (k,m),rs in groups.items():
        if len(rs)!=repeats or len({r["repeat"] for r in rs})!=repeats:
            raise ValueError("incomplete/duplicate repetitions")
        statuses={r["status"] for r in rs}
        conclusive=statuses.intersection(CONCLUSIVE)
        if len(conclusive)>1: raise AssertionError("repeat disagreement")
        status=next(iter(conclusive)) if len(statuses)==1 and conclusive else (
            "skipped" if statuses=={"skipped"} else "unknown")
        aggregates[k,m]={**{x:rs[0][x] for x in ("case","model_a","model_b","method","raw_pairs","effective_pairs")},
                         "status":status,"median_decision_seconds":median(r["decision_seconds"] for r in rs)
                         if status in CONCLUSIVE else None,
                         "min_decision_seconds":min(r["decision_seconds"] for r in rs) if status in CONCLUSIVE else None,
                         "max_decision_seconds":max(r["decision_seconds"] for r in rs) if status in CONCLUSIVE else None,
                         "median_replay_seconds":median(r["replay_seconds"] for r in rs),
                         "median_certificate_bytes":median(r["certificate_bytes"] for r in rs),
                         "median_tree_nodes":median(r["tree_nodes"] for r in rs)}
    # Catch disagreements even when a method had an inconclusive repetition.
    for k,methods in instances.items():
        statuses={r["status"] for m in methods for r in groups[k,m] if r["status"] in CONCLUSIVE}
        if len(statuses)>1: raise AssertionError(f"method disagreement: {k}")
    methods=sorted({r["method"] for r in rows})
    summaries=[]
    for m in methods:
        rr=[v for (k,x),v in aggregates.items() if x==m]
        summaries.append({"method":m,"instances":len(rr),
                          "conclusive":sum(r["status"] in CONCLUSIVE for r in rr),
                          "sat":sum(r["status"]=="sat" for r in rr),"unsat":sum(r["status"]=="unsat" for r in rr),
                          "unknown":sum(r["status"]=="unknown" for r in rr),"skipped":sum(r["status"]=="skipped" for r in rr),
                          "median_of_instance_medians_seconds":median(r["median_decision_seconds"] for r in rr),
                          "median_unsat_certificate_bytes":median(r["median_certificate_bytes"] for r in rr if r["status"]=="unsat")})
    matched=[]
    for k,ms in instances.items():
        c=aggregates.get((k,"compressed_tree"))
        if not c or c["status"] not in CONCLUSIVE: continue
        for m in sorted(ms-{"compressed_tree"}):
            other=aggregates[k,m]
            if other["status"] not in CONCLUSIVE: continue
            a,b=other["median_decision_seconds"],c["median_decision_seconds"]
            if b<=0: raise AssertionError("nonpositive timer result")
            matched.append({"case":k[0],"model_a":k[1],"model_b":k[2],"baseline":m,
                            "status":c["status"],"baseline_median_seconds":a,
                            "compressed_median_seconds":b,"ratio_baseline_over_compressed":a/b,
                            "raw_pairs":c["raw_pairs"],"effective_pairs":c["effective_pairs"],
                            "baseline_median_nodes":other["median_tree_nodes"],
                            "compressed_median_nodes":c["median_tree_nodes"]})
    comparisons=[]
    for m in methods:
        if m=="compressed_tree": continue
        for status in ("all","sat","unsat"):
            cohort=[r for r in matched if r["baseline"]==m and (status=="all" or r["status"]==status)]
            ratios=[r["ratio_baseline_over_compressed"] for r in cohort]
            comparisons.append({"baseline":m,"status":status,"matched_instances":len(ratios),
                                "median_ratio":median(ratios),"min_ratio":min(ratios) if ratios else None,
                                "max_ratio":max(ratios) if ratios else None,
                                "compressed_faster":sum(x>1 for x in ratios),
                                "baseline_faster":sum(x<1 for x in ratios),
                                "equal":sum(x==1 for x in ratios)})
    return list(aggregates.values()),summaries,matched,comparisons

def write_csv(path,rows):
    if not rows: return
    with path.open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader();w.writerows(rows)

def report(summaries,comparisons,meta):
    lines=["# CalibProof v0.5 matched benchmark","",
           f"Machine: {meta['platform']}; Python {meta['python']}; SMT: {meta['smt_backend']}.",
           f"Cases: {len(meta['cases'])}; repetitions: {meta['repeats']}; fixed seed: {meta['seed']}.",
           "", "## Completed instances","",
           "| Method | Conclusive | SAT | UNSAT | Unknown | Skipped |",
           "|---|---:|---:|---:|---:|---:|"]
    for r in summaries:
        lines.append(f"| {r['method']} | {r['conclusive']}/{r['instances']} | {r['sat']} | {r['unsat']} | {r['unknown']} | {r['skipped']} |")
    lines.extend(["","## Matched timing comparisons",
                  "","Ratio = baseline median decision time / compressed-tree median decision time on the same instance.",
                  "Only instances conclusive on every repetition of both methods appear. Above 1 favors compression; below 1 favors baseline.",
                  "This is a one-machine synthetic workload comparison, not a general performance guarantee.","",
                  "| Baseline | Status | Matched | Median ratio | Compressed faster | Baseline faster |",
                  "|---|---|---:|---:|---:|---:|"])
    for r in comparisons:
        value=f"{r['median_ratio']:.3f}" if r["median_ratio"] is not None else "N/A"
        lines.append(f"| {r['baseline']} | {r['status']} | {r['matched_instances']} | {value} | {r['compressed_faster']} | {r['baseline_faster']} |")
    lines.extend(["","## Interpretation",
                  "",
                  "- Each query uses the same model pair, candidate inputs and uncertainty bounds.",
                  "- Decision time includes per-instance setup and SAT witness construction; standalone artifact checking is timed separately.",
                  "- Raw enumeration skips instances exceeding the predeclared raw pair budget. Tree node limits and SMT timeouts are different resource controls; unknown is not separated.",
                  "- For UNSAT, only the tree methods export an explicit replayable proof transcript. SMT UNSAT and enumeration UNSAT are algorithm decisions, not exported proof objects.",
                  "- The baseline and compressed methods share a fixed-point specification; this checks implementation agreement, not real device behavior or novelty.",
                  "- Runtime ratios are measured, not derived from representation-size ratios. Negative results and skipped instances remain visible.",
                  ""])
    return "\n".join(lines)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repeats",type=int,default=3)
    p.add_argument("--quick",action="store_true",help="six cases instead of sixteen")
    p.add_argument("--smt",choices=("auto","required","off"),default="auto")
    p.add_argument("--node-limit",type=int,default=20000)
    p.add_argument("--enum-limit",type=int,default=10000)
    p.add_argument("--timeout-ms",type=int,default=3000)
    p.add_argument("--seed",type=int,default=20261229)
    p.add_argument("--out",type=Path,default=Path("my_benchmark_v05"))
    a=p.parse_args()
    if min(a.repeats,a.node_limit,a.enum_limit,a.timeout_ms)<1: p.error("positive limits required")
    engine=None
    if a.smt!="off":
        try: engine=backend("QF_LIA")
        except RuntimeError as exc:
            if a.smt=="required": p.error(str(exc))
            print("Z3 unavailable; continuing without SMT.")
    methods=["raw_enum","raw_tree","compressed_tree"]+(["smt"] if engine else [])
    rng=random.Random(a.seed); rows=[]
    workload=cases(a.quick)
    meta={"platform":platform.platform(),"machine":platform.machine(),"processor":platform.processor(),
          "python":sys.version.split()[0],"smt_backend":engine.name if engine else "off",
          "repeats":a.repeats,"seed":a.seed,"node_limit":a.node_limit,"enum_limit":a.enum_limit,
          "timeout_ms":a.timeout_ms,"candidate_inputs_uv":list(INPUTS),
          "models":[h.name for h in MODELS],"methods":methods,"cases":[asdict(c) for c in workload]}
    print(f"CalibProof v0.5 | {len(workload)} cases, {a.repeats} repetitions | {', '.join(methods)}",flush=True)
    for case in workload:
        start=len(rows)
        for h1,h2 in combinations(MODELS,2):
            for repeat in range(1,a.repeats+1):
                order=methods[:];rng.shuffle(order)
                for m in order:
                    r=run_method(m,case,h1,h2,engine,a.node_limit,a.enum_limit,a.timeout_ms)
                    r["repeat"]=repeat;rows.append(r)
            # Detect contradictory answers immediately on this instance.
            rr=[r for r in rows[start:] if (r["model_a"],r["model_b"])==(h1.name,h2.name)]
            if len({r["status"] for r in rr if r["status"] in CONCLUSIVE})>1:
                raise AssertionError(f"disagreement in {case.name}: {h1.name} / {h2.name}")
        print(f"{case.name}: {sum(r['status'] in CONCLUSIVE for r in rows[start:])}/{len(rows[start:])} conclusive runs",flush=True)
    ag,ss,matched,cc=summarize(rows,a.repeats)
    a.out.mkdir(parents=True,exist_ok=True)
    for name,rs in (("raw_runs.csv",rows),("instance_medians.csv",ag),("method_summary.csv",ss),
                    ("matched_comparisons.csv",matched),("comparison_summary.csv",cc)):
        write_csv(a.out/name,rs)
    (a.out/"metadata.json").write_text(json.dumps(meta,indent=2)+"\n",encoding="utf-8")
    (a.out/"benchmark_report.md").write_text(report(ss,cc,meta),encoding="utf-8")
    print("No disagreements among conclusive decisions.")
    for r in ss: print(f"{r['method']}: {r['conclusive']}/{r['instances']} instances, {r['unknown']} unknown, {r['skipped']} skipped")
    print(f"Saved reproducible benchmark tables to {a.out}")
if __name__=="__main__": main()
