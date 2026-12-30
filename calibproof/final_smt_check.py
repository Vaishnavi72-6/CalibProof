"""Optional direct SMT audit of datasheet-informed code-interval scenarios."""
import argparse,csv,json
from pathlib import Path
from .final_validation import unpack
from .suite import pair_table
from .continuous import Problem
from .continuous_smt import solve
from .solver import backend

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("folder",type=Path)
    p.add_argument("--timeout-ms",type=int,default=10000)
    a=p.parse_args()
    if a.timeout_ms<1:p.error("positive timeout required")
    try: eng=backend("QF_LIA")
    except RuntimeError as e:p.error(str(e))
    rows=json.loads((a.folder/"proofs.json").read_text(encoding="utf-8"));out=[]
    for row in rows:
        c=row["case"]
        if c["family"]!="datasheet_informed":continue
        s,I,inputs,models,ranges=unpack(c);ps=pair_table(models);lazy=row["lazy"]
        # Full-pool classification plus proof of separation for each selected target.
        for mode,data,stimuli in (("full",lazy["full"],inputs),
              ("selected",lazy["suite_proofs"],tuple(inputs[i] for i in lazy["selected_indices"]) if lazy["status"]=="optimal" else ())):
            for d in data:
                expected=d["status"] if mode=="full" else "unsat"
                hs=ps[tuple(d["pair"])]
                problem=Problem(*hs,s,I,stimuli,ranges=[ranges[x] for x in stimuli])
                status,w=solve(problem,eng,a.timeout_ms)
                if expected!="unknown" and status!="unknown" and status!=expected:
                    raise AssertionError(f"SMT disagreement: {c['case']} {d['pair']}")
                out.append({"case":c["case"],"scope":mode,"model_a":hs[0].name,"model_b":hs[1].name,
                            "expected":expected,"smt_status":status,"backend":eng.name,"timeout_ms":a.timeout_ms})
        print(f"{c['case']}: checked",flush=True)
    if not out: p.error("no datasheet-informed scenarios")
    with (a.folder/"smt_audit.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)
    print(f"SMT audit: {sum(r['smt_status']!='unknown' and r['expected']!='unknown' for r in out)} conclusive comparisons, "
          f"{sum(r['smt_status']=='unknown' for r in out)} SMT UNKNOWN (not proofs).")
if __name__=="__main__":main()
