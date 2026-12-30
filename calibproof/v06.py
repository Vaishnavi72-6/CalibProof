"""Run exact finite-pool minimum calibration-suite experiments."""
import argparse
import csv
import json
from dataclasses import asdict
from fractions import Fraction as F
from pathlib import Path
from time import perf_counter
from .continuous import OffsetInterval
from .precision import PrecisionSetup
from .suite import pool,full_classification,optimize,exhaustive_minimum
from .suite_verify import verify

CASES=(
    ("A8_low_requant",8,6,2,1000,"1/32"),
    ("A12_low_requant",12,6,2,1000,"1/32"),
    ("A8_wide_offset",8,6,6,1000,"3/32"),
    ("A8_equal_zero_noise",8,8,8,0,"1/32"),
    ("A12_mid_partial",12,10,6,1000,"1/32"),
    ("A12_large_partial",12,16,12,1000,"1/32"),
)

def experiment(name,s,I,inputs,node_limit=100000,master_limit=200000,
               iteration_limit=1000,baseline_limit=10000,compare=True):
    start=perf_counter()
    full=full_classification(s,I,inputs,node_limit=node_limit)
    full_time=perf_counter()-start
    start=perf_counter()
    result=optimize(s,I,inputs,full=full,node_limit=node_limit,master_limit=master_limit,iteration_limit=iteration_limit)
    opt_time=perf_counter()-start
    checked=None; check_time=None
    if result["status"]=="optimal":
        start=perf_counter()
        checked=verify(s,I,inputs,result)
        check_time=perf_counter()-start
    baseline=None;base_time=None
    if compare:
        start=perf_counter()
        baseline=exhaustive_minimum(s,I,inputs,full,node_limit=node_limit,candidate_limit=baseline_limit)
        base_time=perf_counter()-start
        if result["status"]==baseline["status"]=="optimal" and result["selected_indices"]!=baseline["selected_indices"]:
            raise AssertionError("cardinality/lexicographic suite disagreement")
    select=result["selected_indices"]
    row={"case":name,"setup":asdict(s),"offset_lower":str(I.lower),"offset_upper":str(I.upper),
         "candidate_inputs_uv":list(inputs),"optimization":result,
         "selected_inputs_uv":[inputs[i] for i in select] if select is not None else None,
         "verification":checked,"baseline":baseline}
    timing={"case":name,"pool_size":len(inputs),"full_pool_seconds":full_time,
            "cegis_seconds":opt_time,"certificate_check_seconds":check_time,"exhaustive_seconds":base_time}
    return row,timing

def summarize(row):
    r=row["optimization"];b=row["baseline"];size=len(row["candidate_inputs_uv"])
    selected=row["selected_inputs_uv"]
    return {"case":row["case"],"adc_bits":row["setup"]["adc_bits"],
            "coefficient_fraction_bits":row["setup"]["coefficient_fraction_bits"],
            "output_fraction_bits":row["setup"]["output_fraction_bits"],"noise_uv":row["setup"]["noise_uv"],
            "offset_lower":row["offset_lower"],"offset_upper":row["offset_upper"],"pool_size":size,
            "full_separated":sum(x["status"]=="unsat" for x in r["full"]),
            "full_ambiguous":sum(x["status"]=="sat" for x in r["full"]),
            "full_unknown":sum(x["status"]=="unknown" for x in r["full"]),
            "status":r["status"],"reason":r["reason"],"minimum_size":len(selected) if selected is not None else None,
            "selected_inputs_uv":" ".join(map(str,selected)) if selected is not None else "",
            "test_reduction_pct":100*(size-len(selected))/size if selected is not None else None,
            "cegis_pair_queries":r["pair_queries"],"master_candidates_examined":r["master_candidates_examined"],
            "clauses":len(r["clauses"]),"iterations":len(r["iterations"]),
            "lower_bound_checks":row["verification"]["lower_bound_subsets_checked"] if row["verification"] else None,
            "baseline_status":b["status"] if b else "not_run",
            "baseline_reason":b["reason"] if b else "",
            "baseline_pair_queries":b["pair_queries"] if b else None,
            "baseline_candidates_examined":b["candidates_examined"] if b else None}

def write_csv(path,rows):
    with path.open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--pool-sizes",type=int,nargs="+",choices=[9,17,25],default=[9,17,25])
    p.add_argument("--quick",action="store_true",help="first two cases only")
    p.add_argument("--case",choices=[x[0] for x in CASES])
    p.add_argument("--node-limit",type=int,default=100000)
    p.add_argument("--master-limit",type=int,default=200000)
    p.add_argument("--iteration-limit",type=int,default=1000)
    p.add_argument("--baseline-limit",type=int,default=10000)
    p.add_argument("--no-baseline",action="store_true")
    p.add_argument("--out",type=Path,default=Path("my_results_v06"))
    a=p.parse_args()
    if min(a.node_limit,a.master_limit,a.iteration_limit,a.baseline_limit)<1: p.error("positive limits required")
    if len(set(a.pool_sizes))!=len(a.pool_sizes): p.error("duplicate pool sizes")
    cases=[x for x in CASES if x[0]==a.case] if a.case else CASES[:2] if a.quick else CASES
    rows=[];times=[]
    print("CalibProof v0.6 - exact minimum calibration test suite")
    print("Case | pool | separated | minimum | CEGIS queries | exhaustive queries",flush=True)
    for name,adc,c,o,n,L in cases:
        s=PrecisionSetup(adc,c,o,n);I=OffsetInterval(-F(L),F(L))
        for size in a.pool_sizes:
            r,t=experiment(name,s,I,pool(size),a.node_limit,a.master_limit,a.iteration_limit,a.baseline_limit,not a.no_baseline)
            rows.append(r);times.append(t)
            q=summarize(r)
            print(f"{name} | {size:2} | {q['full_separated']:2}/15 | {str(q['minimum_size']):>4} | "
                  f"{q['cegis_pair_queries']:6} | {q['baseline_pair_queries']} ({q['baseline_status']})",flush=True)
    summaries=[summarize(r) for r in rows]
    a.out.mkdir(parents=True,exist_ok=True)
    (a.out/"suite_results.json").write_text(json.dumps(rows,indent=2)+"\n",encoding="utf-8")
    write_csv(a.out/"summary.csv",summaries);write_csv(a.out/"timings.csv",times)
    optimal=[q for q in summaries if q["status"]=="optimal"]
    matched=[q for q in optimal if q["baseline_status"]=="optimal"]
    print(f"Verified optimal suites: {len(optimal)}/{len(rows)}")
    print(f"Exhaustive agreement: {len(matched)}/{len(rows)} configurations; {len(rows)-len(matched)} not compared conclusively")
    print(f"Matched pair queries: CEGIS={sum(q['cegis_pair_queries'] for q in matched)}, exhaustive={sum(q['baseline_pair_queries'] for q in matched)}")
    print(f"Saved {len(rows)} configurations to {a.out}")
if __name__=="__main__": main()
