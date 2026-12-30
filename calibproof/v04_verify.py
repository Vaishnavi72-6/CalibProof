"""Replay saved v0.4 decision artifacts without using Z3 or running tree search."""
import argparse
import json
from fractions import Fraction as F
from itertools import combinations
from pathlib import Path
from .continuous import Problem,OffsetInterval,validate_witness
from .measurement import MODELS
from .precision import PrecisionSetup
from .v03 import audit as sampled_audit

def verify_rows(rows):
    if not isinstance(rows,list) or not rows:
        raise ValueError("expected a nonempty result array")
    ns=na=nu=0
    pairs=list(combinations(MODELS,2))
    for row in rows:
        s=PrecisionSetup(*(row[k] for k in ("adc_bits","coefficient_fraction_bits","output_fraction_bits","noise_uv")))
        I=OffsetInterval(F(row["offset_lower"]),F(row["offset_upper"]))
        inputs=tuple(row["candidate_inputs_uv"])
        details=row["details"]
        old=sampled_audit(s,inputs,MODELS,I.samples())
        if len(details)!=len(pairs) or row["pairs"]!=len(pairs):
            raise ValueError("wrong number of model pairs")
        counts={"unsat":0,"sat":0,"unknown":0}
        false_sep=0
        for (h1,h2),d,base in zip(pairs,details,old["details"],strict=True):
            if d["pair"]!=[h1.name,h2.name] or d["sampled_separated"]!=base["joint"]:
                raise ValueError("model pair or sample decision mismatch")
            p=Problem(h1,h2,s,I,inputs)
            status=d["status"]
            if status=="unsat":
                if not p.verify_certificate(d["certificate"]) or d["witness"] is not None:
                    raise ValueError("invalid UNSAT certificate")
                if not base["joint"]: raise ValueError("sample counterexample contradicts UNSAT")
            elif status=="sat":
                if not validate_witness(d["witness"],h1,h2,s,I,inputs) or d["certificate"] is not None:
                    raise ValueError("invalid SAT witness")
                false_sep+=int(base["joint"])
            elif status=="unknown":
                if d["witness"] is not None or d["certificate"] is not None:
                    raise ValueError("unexpected proof for UNKNOWN")
            else: raise ValueError("unknown decision label")
            counts[status]+=1
            if d.get("smt_status")=="sat" and not validate_witness(d.get("smt_witness"),h1,h2,s,I,inputs):
                raise ValueError("invalid SMT witness")
        if (counts["unsat"],counts["sat"],counts["unknown"],old["joint"],false_sep)!=tuple(
            row[k] for k in ("continuous_separated","continuous_ambiguous","continuous_unknown",
                             "sampled_separated","sampled_false_separation")):
            raise ValueError("summary disagrees with proof artifacts")
        ns+=counts["unsat"]; na+=counts["sat"]; nu+=counts["unknown"]
    return ns,na,nu

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("file",type=Path)
    a=p.parse_args()
    try:
        rows=json.loads(a.file.read_text(encoding="utf-8"))
        ns,na,nu=verify_rows(rows)
    except (OSError,ValueError,KeyError,TypeError,IndexError) as exc:
        p.exit(1,f"Verification FAILED: {exc}\n")
    print(f"Verified {ns} separation certificates, {na} ambiguity witnesses; {nu} unresolved pairs (not proofs).")
if __name__=="__main__": main()
