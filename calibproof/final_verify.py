"""Replay final validation proof artifacts and check reported aggregate records."""
import argparse,csv,json,math
from pathlib import Path
from itertools import product
from .adc_profile import PROFILES,DATASHEET
from .continuous import Problem,domain
from .suite import pair_table,mask_of
from .suite_verify import verify
from .explicit_cover import greedy_hit
from .final_validation import unpack,workload,summary,comparison

def same_csv(path,rows):
    with path.open(newline="",encoding="utf-8") as f: actual=list(csv.DictReader(f))
    expected=[{k:"" if v is None else str(v) for k,v in r.items()} for r in rows]
    if actual!=expected: raise ValueError(f"mismatching {path.name}")

def verify_folder(folder):
    folder=Path(folder)
    meta=json.loads((folder/"metadata.json").read_text(encoding="utf-8"))
    rows=json.loads((folder/"proofs.json").read_text(encoding="utf-8"))
    if [r["case"] for r in rows]!=meta["cases"] or meta["cases"] not in (workload(),workload(True)):
        raise ValueError("unexpected workload or incomplete records")
    if meta["profiles"]!={k:list(v) for k,v in PROFILES.items()} or meta["datasheet"]!=DATASHEET:
        raise ValueError("profile definitions changed")
    count=matched=greedy_count=skipped=0
    for row in rows:
        c=row["case"];s,I,inputs,models,ranges=unpack(c)
        if row["inputs_uv"]!=list(inputs): raise ValueError("candidate pool mismatch")
        codes=[[ranges[x].start,ranges[x].stop-1] for x in inputs] if ranges else None
        if row["code_intervals"]!=codes: raise ValueError("ADC interval mismatch")
        a,b,g=row["lazy"],row["explicit"],row["greedy"]
        if a["full"]!=b["full"]: raise ValueError("different full-pool classification")
        ps=pair_table(models)
        budget=sum(domain(ps[tuple(r["pair"])][0],s,I).size*domain(ps[tuple(r["pair"])][1],s,I).size
                   for r in a["full"] if r["status"]=="unsat")
        if budget!=b["pairs_admitted"]: raise ValueError("explicit admission size mismatch")
        for m in ("lazy","explicit"):
            q=row[m]
            if q["status"]=="optimal":
                if verify(s,I,inputs,q,models,ranges=ranges)!=row[m+"_verification"]:
                    raise ValueError("incorrect proof verification summary")
            elif q["status"] in ("unknown","skipped"):
                if q["selected_indices"] is not None or row[m+"_verification"] is not None:
                    raise ValueError("unresolved result claims optimality")
            else: raise ValueError("invalid status")
        if a["status"]=="optimal": count+=1
        if b["status"]=="skipped":
            if budget<=meta["explicit_limit"] or b["bias_pairs_visited"]!=0: raise ValueError("invalid explicit skip")
            skipped+=1
        if b["status"]=="optimal":
            if b["bias_pairs_visited"]!=budget or budget>meta["explicit_limit"]: raise ValueError("incorrect explicit coverage count")
            if a["status"]=="optimal":
                if a["selected_indices"]!=b["selected_indices"]: raise ValueError("exact optimal suites disagree")
                matched+=1
        if g["status"]=="feasible":
            if b["status"]!="optimal" or g["selected_indices"]!=greedy_hit(len(inputs),[mask_of(x["rejecting_indices"]) for x in b["clauses"]]):
                raise ValueError("greedy suite mismatch")
            sel=g["selected_indices"];subset=tuple(inputs[i] for i in sel)
            target=[r["pair"] for r in a["full"] if r["status"]=="unsat"]
            if [r["pair"] for r in g["suite_proofs"]]!=target: raise ValueError("greedy certificate coverage")
            for r in g["suite_proofs"]:
                p=Problem(*ps[tuple(r["pair"])],s,I,subset,ranges=[ranges[x] for x in subset] if ranges else None)
                if not p.verify_certificate(r["certificate"]): raise ValueError("invalid greedy certificate")
            if a["status"]=="optimal" and len(sel)<len(a["selected_indices"]): raise ValueError("greedy beats optimum")
            greedy_count+=1
        elif g["status"] not in ("unknown","not_run") or g["selected_indices"] is not None:
            raise ValueError("invalid greedy status")
    same_csv(folder/"summary.csv",[summary(r) for r in rows])
    # Verify every repeat record and its matched aggregate; not a measurement
    # authenticity check. Only compare pairs with all repeats conclusive.
    expected=set(product([r["case"]["case"] for r in rows],range(1,meta["repeats"]+1),("lazy","explicit")))
    status={(r["case"]["case"],m):r[m]["status"] for r in rows for m in ("lazy","explicit")}
    runs=[]
    with (folder/"timings.csv").open(newline="",encoding="utf-8") as f:
        for r in csv.DictReader(f):
            r["repeat"]=int(r["repeat"]);k=(r["case"],r["repeat"],r["method"])
            if k not in expected or r["status"]!=status[r["case"],r["method"]]: raise ValueError("wrong repeat")
            expected.remove(k)
            for field in ("decision_seconds","check_seconds"):
                r[field]=float(r[field]) if r[field] else None
                if r[field] is not None and (r[field]<0 or not math.isfinite(r[field])):
                    raise ValueError("invalid timing")
            if r["status"]=="optimal" and (r["decision_seconds"] is None or r["decision_seconds"]<=0 or r["check_seconds"] is None):
                raise ValueError("missing timing")
            runs.append(r)
    if expected: raise ValueError("missing repeats")
    aggregate=comparison(runs)
    if aggregate: same_csv(folder/"matched_timings.csv",aggregate)
    return count,matched,greedy_count,skipped,len(runs)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("folder",type=Path);a=p.parse_args()
    try: n,m,g,s,t=verify_folder(a.folder)
    except (OSError,ValueError,KeyError,TypeError,AssertionError,IndexError) as e:
        p.exit(1,f"Verification FAILED: {e}\n")
    print(f"Verified {n} optimal lazy suites, {m} matched exact explicit suites, {g} feasible greedy suites, {s} explicit budget skips, {t} timing records.")
if __name__=="__main__": main()
