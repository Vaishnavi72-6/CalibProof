import unittest
from fractions import Fraction as F
from itertools import combinations
from calibproof.benchmark_methods import RawProblem,exhaustive
from calibproof.continuous import Problem,OffsetInterval,validate_witness
from calibproof.measurement import MODELS
from calibproof.precision import PrecisionSetup,convert
from calibproof.v05 import Case,cases,run_method,summarize

class TestRawAblation(unittest.TestCase):
    def test_index_codes_and_witnesses(self):
        for cf,of in ((3,6),(6,2),(6,6)):
            s=PrecisionSetup(8,cf,of,1000)
            i=OffsetInterval(F(-3,32),F(3,32))
            p=RawProblem(MODELS[0],MODELS[2],s,i)
            for side,(h,d) in enumerate(zip(p.hs,p.ds)):
                for raw in range(d.lo,d.hi+1):
                    offset=p.index_offset(side,raw)
                    self.assertEqual(s.coef.encode(h.bias+offset),raw)
                    self.assertEqual(p.index_bias(side,raw),round(F(raw*s.out.scale,s.coef.scale)))
                    for t,x in enumerate(p.inputs[:2]):
                        expect={convert(c,h,s,offset) for c in p.ranges[t]}
                        self.assertEqual(set(p.point_map(side,raw,t)),expect)

    def test_raw_tree_and_enum_agree(self):
        for cf,of in ((4,2),(4,6),(6,2),(6,6)):
            s=PrecisionSetup(8,cf,of,1000)
            I=OffsetInterval(F(-3,32),F(3,32))
            for h1,h2 in combinations(MODELS,2):
                raw=RawProblem(h1,h2,s,I)
                r=raw.solve()
                c=Problem(h1,h2,s,I).solve()
                e=exhaustive(raw)
                self.assertEqual(r["status"],c["status"])
                self.assertEqual(r["status"],e["status"])
                if r["status"]=="unsat":
                    self.assertTrue(raw.verify_certificate(r["certificate"]))
                    self.assertFalse(raw.verify_certificate(r["certificate"][:-1]))
                else:
                    self.assertTrue(validate_witness(e["witness"],h1,h2,s,I))

    def test_budget_skips_not_unsat(self):
        p=RawProblem(MODELS[0],MODELS[1],PrecisionSetup(8,16,2,1000))
        self.assertEqual(exhaustive(p,max_pairs=100)["status"],"skipped")
        r=run_method("raw_enum",Case("stress",8,16,2,1000,"1/32"),*p.hs,None,100,100,100)
        self.assertEqual(r["status"],"skipped")
        self.assertIsNone(r["decision_seconds"])

class TestBenchmarkSummary(unittest.TestCase):
    def row(self,method,repeat,status,time,instance="c"):
        return {"case":instance,"model_a":"a","model_b":"b","method":method,
                "repeat":repeat,"status":status,"decision_seconds":time,"replay_seconds":None,
                "certificate_bytes":None,"tree_nodes":None,"raw_pairs":100,"effective_pairs":10}
    def test_matched_cohort_and_ratio(self):
        rows=[]
        for repeat,(c,b) in enumerate(((1,4),(2,6),(3,8)),1):
            rows.extend((self.row("compressed_tree",repeat,"unsat",c),
                         self.row("raw_tree",repeat,"unsat",b),
                         self.row("raw_enum",repeat,"skipped",None)))
            rows.extend((self.row("compressed_tree",repeat,"sat",c,"d"),
                         self.row("raw_tree",repeat,"unknown" if repeat==2 else "sat",b,"d"),
                         self.row("raw_enum",repeat,"sat",b,"d")))
        _,summary,matched,comparisons=summarize(rows,3)
        tree=next(r for r in comparisons if r["baseline"]=="raw_tree" and r["status"]=="all")
        self.assertEqual(tree["matched_instances"],1)
        self.assertEqual(tree["median_ratio"],3)
        self.assertEqual(len(matched),2)
        raw=next(r for r in summary if r["method"]=="raw_tree")
        self.assertEqual(raw["unknown"],1)
    def test_disagreement_raises(self):
        rows=[self.row("compressed_tree",1,"sat",1),self.row("raw_tree",1,"unsat",2)]
        with self.assertRaises(AssertionError): summarize(rows,1)
    def test_repetition_disagreement_raises(self):
        rows=[self.row("compressed_tree",1,"sat",1),self.row("compressed_tree",2,"unsat",1)]
        with self.assertRaises(AssertionError): summarize(rows,2)
    def test_case_matrix(self):
        self.assertEqual(len(cases()),16)
        self.assertEqual(len({c.name for c in cases()}),16)
        self.assertEqual(len(cases(True)),6)

class TestBenchmarkFileVerifier(unittest.TestCase):
    def test_replayed_tables_and_tamper(self):
        import csv,json,tempfile
        from dataclasses import asdict
        from pathlib import Path
        from calibproof.measurement import INPUTS
        from calibproof.v05 import write_csv
        from calibproof.v05_verify import verify
        c=Case("tiny",8,4,2,0,"1/32")
        methods=["raw_enum","compressed_tree"]
        rows=[]
        for h1,h2 in combinations(MODELS,2):
            for m in methods:
                r=run_method(m,c,h1,h2,None,100,100,100)
                r["repeat"]=1;rows.append(r)
        ag,ss,matched,cc=summarize(rows,1)
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)
            meta={"cases":[asdict(c)],"methods":methods,"repeats":1,
                  "models":[h.name for h in MODELS],"candidate_inputs_uv":list(INPUTS),"enum_limit":100}
            (p/"metadata.json").write_text(json.dumps(meta),encoding="utf-8")
            for name,data in (("raw_runs.csv",rows),("instance_medians.csv",ag),("method_summary.csv",ss),
                              ("matched_comparisons.csv",matched),("comparison_summary.csv",cc)):
                write_csv(p/name,data)
            self.assertEqual(verify(p),(30,15))
            rows[0]["raw_pairs"]+=1
            write_csv(p/"raw_runs.csv",rows)
            with self.assertRaises(ValueError): verify(p)
