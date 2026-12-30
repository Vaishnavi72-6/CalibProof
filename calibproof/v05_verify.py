"""Check a saved benchmark's coverage, classifications and aggregate calculations.

This verifies consistency of generated records, not whether wall-clock timings
were honestly measured or whether the underlying scientific model is correct.
"""
import argparse
import csv
import json
import math
from itertools import combinations,product
from pathlib import Path
from .continuous import domain
from .measurement import MODELS,INPUTS
from .v05 import Case,summarize

INT_FIELDS=("adc_bits","coefficient_bits","output_bits","noise_uv","raw_pairs","effective_pairs",
            "repeat","certificate_bytes","tree_nodes","point_probes","leaf_rejections","range_prunes","pairs_examined")
FLOAT_FIELDS=("decision_seconds","replay_seconds")

def parse_run(r):
    q=dict(r)
    for k in INT_FIELDS: q[k]=int(q[k]) if q[k]!="" else None
    for k in FLOAT_FIELDS: q[k]=float(q[k]) if q[k]!="" else None
    return q

def compare_csv(path,expected):
    def stringify(r): return {k:"" if v is None else str(v) for k,v in r.items()}
    with path.open(newline="",encoding="utf-8") as f:
        actual=list(csv.DictReader(f))
    if actual!=[stringify(r) for r in expected]:
        raise ValueError(f"aggregates differ: {path.name}")

def verify(folder):
    folder=Path(folder)
    meta=json.loads((folder/"metadata.json").read_text(encoding="utf-8"))
    cases={c["name"]:Case(**c) for c in meta["cases"]}
    methods=meta["methods"]; repeats=meta["repeats"]
    if not cases or len(cases)!=len(meta["cases"]) or repeats<1 or len(set(methods))!=len(methods):
        raise ValueError("invalid experiment metadata")
    if meta["models"]!=[h.name for h in MODELS] or meta["candidate_inputs_uv"]!=list(INPUTS):
        raise ValueError("unexpected model/input definitions")
    pairs={(a.name,b.name):(a,b) for a,b in combinations(MODELS,2)}
    required=set(product(cases,pairs,methods,range(1,repeats+1)))
    with (folder/"raw_runs.csv").open(newline="",encoding="utf-8") as f:
        rows=[parse_run(r) for r in csv.DictReader(f)]
    for r in rows:
        k=(r["case"],(r["model_a"],r["model_b"]),r["method"],r["repeat"])
        if k not in required: raise ValueError("extra or duplicate run")
        required.remove(k)
        c=cases[r["case"]]
        if any(r[x]!=getattr(c,x) for x in ("adc_bits","coefficient_bits","output_bits","noise_uv","offset_bound")):
            raise ValueError("case definition mismatch")
        s=c.setup(); I=c.interval()
        ds=[domain(h,s,I) for h in pairs[k[1]]]
        raw=ds[0].raw_size*ds[1].raw_size
        eff=ds[0].size*ds[1].size
        if (r["raw_pairs"],r["effective_pairs"])!=(raw,eff): raise ValueError("bias domain size mismatch")
        status=r["status"]
        skipped=r["method"]=="raw_enum" and raw>meta["enum_limit"]
        if skipped:
            if status!="skipped" or r["decision_seconds"] is not None:
                raise ValueError("invalid skipped result")
        else:
            if status not in ("sat","unsat","unknown"): raise ValueError("invalid decision")
            t=r["decision_seconds"]
            if t is None or not math.isfinite(t) or t<=0: raise ValueError("invalid timing")
        if status=="unsat" and r["method"] in ("raw_tree","compressed_tree"):
            if not r["certificate_bytes"] or r["replay_seconds"] is None:
                raise ValueError("missing certificate metrics")
        if r["replay_seconds"] is not None and (r["replay_seconds"]<0 or not math.isfinite(r["replay_seconds"])):
            raise ValueError("invalid replay time")
    if required: raise ValueError("missing runs")
    ag,ss,matched,cc=summarize(rows,repeats)
    for name,data in (("instance_medians.csv",ag),("method_summary.csv",ss),
                      ("matched_comparisons.csv",matched),("comparison_summary.csv",cc)):
        if data: compare_csv(folder/name,data)
    return len(rows),len(cases)*len(pairs)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",type=Path)
    a=p.parse_args()
    try: n,instances=verify(a.folder)
    except (OSError,KeyError,ValueError,TypeError,AssertionError) as exc:
        p.exit(1,f"Benchmark verification FAILED: {exc}\n")
    print(f"Verified {n} run records covering {instances} decision instances; all matched aggregate tables agree.")
if __name__=="__main__": main()
