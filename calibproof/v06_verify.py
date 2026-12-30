"""Independently check saved v0.6 suite proofs, lower bounds and summaries."""
import argparse
import csv
import json
from fractions import Fraction as F
from pathlib import Path
from .continuous import OffsetInterval
from .precision import PrecisionSetup
from .suite_verify import verify
from .v06 import summarize

def verify_file(path):
    path=Path(path)
    rows=json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(rows,list) or not rows: raise ValueError("expected result rows")
    count=pairs=checks=unknown=0;keys=set()
    for r in rows:
        s=PrecisionSetup(**r["setup"]);I=OffsetInterval(F(r["offset_lower"]),F(r["offset_upper"]))
        inputs=r["candidate_inputs_uv"];q=r["optimization"]
        key=(r["case"],s,I,tuple(inputs))
        if key in keys: raise ValueError("duplicate experiment")
        keys.add(key)
        if q["status"]=="unknown":
            if r["selected_inputs_uv"] is not None or r["verification"] is not None or q["selected_indices"] is not None:
                raise ValueError("unknown row claims optimality")
            unknown+=1;continue
        verified=verify(s,I,inputs,q)
        if verified!=r["verification"]: raise ValueError("verification summary mismatch")
        selected=[inputs[i] for i in q["selected_indices"]]
        if selected!=r["selected_inputs_uv"]: raise ValueError("selected stimulus list mismatch")
        b=r["baseline"]
        if b and b["status"]=="optimal" and b["selected_indices"]!=q["selected_indices"]:
            raise ValueError("recorded exhaustive result disagrees")
        count+=1;pairs+=verified["preserved_pairs"];checks+=verified["lower_bound_subsets_checked"]
    with (path.parent/"summary.csv").open(newline="",encoding="utf-8") as f:
        actual=list(csv.DictReader(f))
    expected=[{k:"" if v is None else str(v) for k,v in summarize(r).items()} for r in rows]
    if actual!=expected: raise ValueError("summary CSV disagrees with proof records")
    return count,pairs,checks,unknown

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("file",type=Path);a=p.parse_args()
    try: n,sep,checks,unknown=verify_file(a.file)
    except (OSError,KeyError,ValueError,TypeError,IndexError,AssertionError) as e:
        p.exit(1,f"Verification FAILED: {e}\n")
    print(f"Verified {n} minimum suites, {sep} preserved pair separations, {checks} smaller-subset exclusions; {unknown} unresolved configurations (not proofs).")
if __name__=="__main__":main()
