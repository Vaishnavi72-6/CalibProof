"""Continuous uncertainty experiment, proof checker, and optional Z3 comparison."""
import argparse
import csv
import json
from fractions import Fraction as F
from itertools import combinations,product
from pathlib import Path
from time import perf_counter
from .continuous import OffsetInterval,Problem,domain
from .continuous_smt import solve as smt_solve
from .measurement import MODELS,INPUTS
from .precision import PrecisionSetup
from .solver import backend
from .v03 import audit as sampled_audit

def audit(s,interval=OffsetInterval(),inputs=INPUTS,models=MODELS,engine=None,
          node_limit=100000,timeout_ms=5000):
    inputs=tuple(inputs)
    start=perf_counter()
    sampled=sampled_audit(s,inputs,models,interval.samples())
    sample_time=perf_counter()-start
    details=[]; tree_time=check_time=smt_time=0.0
    for (h1,h2),old in zip(combinations(models,2),sampled["details"],strict=True):
        p=Problem(h1,h2,s,interval,inputs)
        start=perf_counter()
        res=p.solve(node_limit)
        tree_time+=perf_counter()-start
        if res["status"]=="unsat":
            start=perf_counter()
            if not p.verify_certificate(res["certificate"]):
                raise AssertionError("invalid separation certificate")
            check_time+=perf_counter()-start
            if not old["joint"]:
                raise AssertionError("sampled ambiguity contradicts continuous separation")
        info={"pair":[h1.name,h2.name],"sampled_separated":old["joint"],
              "sampled_witness":old["witness"],**res,
              "raw_bias_pairs":p.ds[0].raw_size*p.ds[1].raw_size,
              "effective_bias_pairs":p.ds[0].size*p.ds[1].size}
        if engine:
            start=perf_counter()
            status,w=smt_solve(p,engine,timeout_ms)
            smt_time+=perf_counter()-start
            if status!="unknown" and res["status"]!="unknown" and status!=res["status"]:
                raise AssertionError(f"SMT disagreement: {info['pair']} {s}")
            info.update(smt_status=status,smt_witness=w)
        details.append(info)
    result={"adc_bits":s.adc_bits,"coefficient_fraction_bits":s.coefficient_fraction_bits,
            "output_fraction_bits":s.output_fraction_bits,"noise_uv":s.noise_uv,
            "offset_lower":str(interval.lower),"offset_upper":str(interval.upper),
            "candidate_inputs_uv":list(inputs),"pairs":len(details),"sampled_separated":sampled["joint"],
            "continuous_separated":sum(d["status"]=="unsat" for d in details),
            "continuous_ambiguous":sum(d["status"]=="sat" for d in details),
            "continuous_unknown":sum(d["status"]=="unknown" for d in details),
            "sampled_false_separation":sum(d["sampled_separated"] and d["status"]=="sat" for d in details),
            "max_raw_bias_pairs":max(d["raw_bias_pairs"] for d in details),
            "max_effective_bias_pairs":max(d["effective_bias_pairs"] for d in details),
            "tree_nodes":sum(d["nodes"] for d in details),"range_prunes":sum(d["range_prunes"] for d in details),
            "exact_point_rejections":sum(d["exact_point_rejections"] for d in details),"details":details}
    if engine:
        result.update(smt_backend=engine.name,
                      smt_checked=sum(d["smt_status"]!="unknown" and d["status"]!="unknown" for d in details),
                      smt_unknown=sum(d["smt_status"]=="unknown" for d in details))
    return result,{"sampled_seconds":sample_time,"tree_seconds":tree_time,
                   "certificate_seconds":check_time,"smt_seconds":smt_time if engine else None}

FIELDS=("adc_bits","coefficient_fraction_bits","output_fraction_bits","noise_uv","offset_lower","offset_upper",
        "pairs","sampled_separated","continuous_separated","continuous_ambiguous","continuous_unknown",
        "sampled_false_separation","max_raw_bias_pairs","max_effective_bias_pairs","tree_nodes","range_prunes",
        "exact_point_rejections","smt_backend","smt_checked","smt_unknown")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--adc-bits",type=int,nargs="+",default=[8,12])
    p.add_argument("--coefficient-bits",type=int,nargs="+",default=[4,6,8,10])
    p.add_argument("--output-bits",type=int,nargs="+",default=[2,3,4,6,8])
    p.add_argument("--noise-uv",type=int,nargs="+",default=[0,1000])
    p.add_argument("--offset-limit",type=F,default=F(1,32),help="symmetric normalized constant offset bound")
    p.add_argument("--offset-limits",type=F,nargs="+",help="sweep several symmetric offset bounds")
    p.add_argument("--summary-only",action="store_true",help="save CSVs and sampling counterexamples, not full certificates")
    p.add_argument("--engine",choices=["tree","compare"],default="tree")
    p.add_argument("--node-limit",type=int,default=100000)
    p.add_argument("--timeout-ms",type=int,default=5000)
    p.add_argument("--out",type=Path,default=Path("results_v04"))
    a=p.parse_args()
    limits=a.offset_limits or [a.offset_limit]
    if a.node_limit<1 or a.timeout_ms<1 or any(l<0 for l in limits): p.error("invalid limits")
    try: engine=backend("QF_LIA") if a.engine=="compare" else None
    except RuntimeError as exc: p.error(str(exc))
    rows=[]; timings=[]; counterexamples=[]
    print("CalibProof v0.4 - continuous offset certificate analysis",flush=True)
    print(f"Engine: tree{' + '+engine.name if engine else ''}",flush=True)
    print("ADC | coef frac | out frac | noise uV | offset | sampled | continuous | false sep | unknown | SMT",flush=True)
    for limit,bits,cf,of,noise in product(limits,a.adc_bits,a.coefficient_bits,a.output_bits,a.noise_uv):
        interval=OffsetInterval(-limit,limit)
        s=PrecisionSetup(bits,cf,of,noise)
        r,t=audit(s,interval,engine=engine,node_limit=a.node_limit,timeout_ms=a.timeout_ms)
        for d in r["details"]:
            if d["sampled_separated"] and d["status"]=="sat":
                counterexamples.append({"adc_bits":bits,"coefficient_fraction_bits":cf,
                    "output_fraction_bits":of,"noise_uv":noise,"offset_limit":str(limit),
                    "candidate_inputs_uv":r["candidate_inputs_uv"],"pair":d["pair"],"witness":d["witness"]})
        if a.summary_only: del r["details"]
        rows.append(r); timings.append({"adc_bits":bits,"coef_frac":cf,"out_frac":of,"noise_uv":noise,"offset_limit":str(limit),**t})
        z=f"{r['smt_checked']}/{r['pairs']}" if engine else "-"
        print(f"{bits:3} | {cf:9} | {of:8} | {noise:8} | {str(limit):>6} | {r['sampled_separated']:2}/{r['pairs']}   | "
              f"{r['continuous_separated']:2}/{r['pairs']}      | {r['sampled_false_separation']:9} | "
              f"{r['continuous_unknown']:7} | {z}",flush=True)
    a.out.mkdir(parents=True,exist_ok=True)
    if not a.summary_only:
        (a.out/"analysis.json").write_text(json.dumps(rows,indent=2)+"\n",encoding="utf-8")
    (a.out/"sampling_counterexamples.json").write_text(json.dumps(counterexamples,indent=2)+"\n",encoding="utf-8")
    for name,data,fields in (("summary.csv",rows,FIELDS),("timings.csv",timings,tuple(timings[0]))):
        with (a.out/name).open("w",newline="",encoding="utf-8") as f:
            writer=csv.DictWriter(f,fieldnames=fields)
            writer.writeheader()
            for r in data: writer.writerow({k:r.get(k,"") for k in fields})
    print(f"Saved {len(rows)} configurations to {a.out}")
    print("Sampled false separations:",sum(r["sampled_false_separation"] for r in rows))
    print("Tree UNKNOWN:",sum(r["continuous_unknown"] for r in rows))
    if engine:
        print(f"SMT agreement: {sum(r['smt_checked'] for r in rows)} conclusive checks, "
              f"{sum(r['smt_unknown'] for r in rows)} SMT UNKNOWN")
if __name__=="__main__": main()
