"""CalibProof v0.3: independent precision sweep and optional SMT cross-check."""
import argparse
import csv
import json
from itertools import combinations, product
from pathlib import Path
from time import perf_counter
from .precision import PrecisionSetup, convert, output_map, replay
from .fixedpoint import adc_code
from .measurement import MODELS, OFFSETS, INPUTS
from .solver import backend, ambiguity

def audit(s, inputs=INPUTS, models=MODELS, offsets=OFFSETS):
    inputs=tuple(inputs)
    if not inputs or len(inputs)>16 or len(set(inputs))!=len(inputs) or not offsets or len(models)<2:
        raise ValueError("1..16 unique inputs, nonempty offsets and >=2 models required")
    maps={(i,o,t):output_map(x,h,s,off) for i,h in enumerate(models)
          for o,off in enumerate(offsets) for t,x in enumerate(inputs)}
    variants=tuple(product(range(len(offsets)),repeat=2))
    all_bits=(1<<len(variants))-1
    pairs=[]
    targets=[]
    for i,j in combinations(range(len(models)),2):
        masks=[]
        for t in range(len(inputs)):
            mask=0
            for k,(a,b) in enumerate(variants):
                if not maps[i,a,t].keys().isdisjoint(maps[j,b,t]):
                    mask |= 1<<k
            masks.append(mask)
        remain=all_bits
        for m in masks:
            remain &= m
        joint=remain==0
        marginal=0 in masks
        nominal=any(convert(adc_code(x,s.adc_bits,s.reference_uv),models[i],s)
                    !=convert(adc_code(x,s.adc_bits,s.reference_uv),models[j],s) for x in inputs)
        witness=None
        if joint:
            targets.append(masks)
        else:
            a,b=variants[(remain & -remain).bit_length()-1]
            obs=[]
            for t,x in enumerate(inputs):
                ma,mb=maps[i,a,t],maps[j,b,t]
                y=min(ma.keys() & mb.keys())
                obs.append({"input_uv":x,"adc_code_a":ma[y],"adc_code_b":mb[y],"output_code":y})
            witness={"offset_a":str(offsets[a]),"offset_b":str(offsets[b]),"observations":obs}
            if not replay(witness,models[i],models[j],s,inputs,offsets):
                raise AssertionError("invalid enumerator witness")
        pairs.append({"pair":[models[i].name,models[j].name],"joint":joint,
                      "marginal":marginal,"nominal":nominal,"collision_masks":masks,"witness":witness})
    def separates(masks,indexes):
        remain=all_bits
        for t in indexes: remain &= masks[t]
        return remain==0
    suite=None
    for length in range(len(inputs)+1):
        for indexes in combinations(range(len(inputs)),length):
            if all(separates(m,indexes) for m in targets):
                suite=[inputs[t] for t in indexes]
                break
        if suite is not None: break
    return {"adc_bits":s.adc_bits,"coefficient_fraction_bits":s.coefficient_fraction_bits,
            "output_fraction_bits":s.output_fraction_bits,"output_width":s.out.width,
            "coefficient_width":s.coef.width,"noise_uv":s.noise_uv,"reference_uv":s.reference_uv,
            "candidate_inputs_uv":list(inputs),"offset_domain":[str(x) for x in offsets],
            "pairs":len(pairs),"joint":sum(p["joint"] for p in pairs),
            "marginal":sum(p["marginal"] for p in pairs),"nominal":sum(p["nominal"] for p in pairs),
            "nominal_false_certainty":sum(p["nominal"] and not p["joint"] for p in pairs),
            "marginal_missed_separation":sum(p["joint"] and not p["marginal"] for p in pairs),
            "minimum_test_count":len(suite),"min_suite_uv":suite,"details":pairs}

def compare(s,result,engine,inputs=INPUTS,models=MODELS,offsets=OFFSETS,timeout_ms=5000):
    """Check every pair independently; UNKNOWN is not a proof."""
    for detail,(i,j) in zip(result["details"],combinations(range(len(models)),2),strict=True):
        status,witness=ambiguity(models[i],models[j],s,inputs,offsets,engine,timeout_ms)
        if status not in ("sat","unsat","unknown"):
            raise RuntimeError("unexpected solver status")
        if status!="unknown" and (status=="unsat")!=detail["joint"]:
            raise AssertionError(f"solver disagreement: {detail['pair']}, {s}")
        detail["smt_status"]=status
        detail["smt_witness"]=witness
    result["smt_backend"]=engine.name
    result["smt_checked"]=sum(p["smt_status"]!="unknown" for p in result["details"])
    result["smt_unknown"]=sum(p["smt_status"]=="unknown" for p in result["details"])
    return result

FIELDS=("adc_bits","coefficient_fraction_bits","output_fraction_bits","coefficient_width",
        "output_width","noise_uv","pairs","joint","marginal","nominal","nominal_false_certainty",
        "marginal_missed_separation","minimum_test_count","min_suite_uv","smt_backend","smt_checked","smt_unknown")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--adc-bits",type=int,nargs="+",default=[8,12])
    p.add_argument("--coefficient-bits",type=int,nargs="+",default=[2,3,4,6],help="fractional bits")
    p.add_argument("--output-bits",type=int,nargs="+",default=[2,3,4,6],help="fractional bits")
    p.add_argument("--noise-uv",type=int,nargs="+",default=[0,1000])
    p.add_argument("--engine",choices=["enum","compare"],default="enum")
    p.add_argument("--timeout-ms",type=int,default=5000,help="per pair SMT timeout")
    p.add_argument("--out",type=Path,default=Path("results_v03"))
    a=p.parse_args()
    if a.timeout_ms<=0: p.error("--timeout-ms must be positive")
    try: engine=backend() if a.engine=="compare" else None
    except RuntimeError as exc: p.error(str(exc))
    rows=[]
    timings=[]
    print("CalibProof v0.3 - independent precision sweep",flush=True)
    print(f"Engine: enumeration{(' + '+engine.name) if engine else ''}",flush=True)
    print("ADC | coef frac | out frac | noise uV | exact | marginal | nominal | min tests | SMT checked",flush=True)
    for bits,cf,of,noise in product(a.adc_bits,a.coefficient_bits,a.output_bits,a.noise_uv):
        s=PrecisionSetup(bits,cf,of,noise)
        start=perf_counter()
        r=audit(s)
        enum_time=perf_counter()-start
        smt_time=None
        if engine:
            start=perf_counter()
            compare(s,r,engine,timeout_ms=a.timeout_ms)
            smt_time=perf_counter()-start
        rows.append(r)
        timings.append({"adc_bits":bits,"coef_frac":cf,"out_frac":of,"noise_uv":noise,
                        "enum_seconds":enum_time,"smt_seconds":smt_time})
        checked=f"{r['smt_checked']}/{r['pairs']}" if engine else "-"
        print(f"{bits:3} | {cf:9} | {of:8} | {noise:8} | {r['joint']:2}/{r['pairs']} | "
              f"{r['marginal']:2}/{r['pairs']}    | {r['nominal']:2}/{r['pairs']}   | "
              f"{r['minimum_test_count']:9} | {checked}",flush=True)
    a.out.mkdir(parents=True,exist_ok=True)
    (a.out/"analysis.json").write_text(json.dumps(rows,indent=2)+"\n",encoding="utf-8")
    with (a.out/"summary.csv").open("w",newline="",encoding="utf-8") as f:
        writer=csv.DictWriter(f,fieldnames=FIELDS)
        writer.writeheader()
        for r in rows:
            row={k:r.get(k,"") for k in FIELDS}
            row["min_suite_uv"]=" ".join(map(str,row["min_suite_uv"]))
            writer.writerow(row)
    with (a.out/"timings.csv").open("w",newline="",encoding="utf-8") as f:
        writer=csv.DictWriter(f,fieldnames=list(timings[0]))
        writer.writeheader()
        writer.writerows(timings)
    print(f"Saved {len(rows)} configurations to {a.out}")
    if engine:
        checked=sum(r["smt_checked"] for r in rows)
        unknown=sum(r["smt_unknown"] for r in rows)
        print(f"SMT agreement: {checked} conclusive checks, {unknown} UNKNOWN (not proofs)")
if __name__=="__main__": main()
