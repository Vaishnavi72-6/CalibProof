import copy
import tempfile
import unittest
from fractions import Fraction as F
from pathlib import Path
from itertools import combinations
from calibproof.adc_profile import PROFILES,REF_UV,DIGITAL_MODELS,scaled_pool,code_range,profile_ranges
from calibproof.continuous import Problem,OffsetInterval,validate_witness
from calibproof.precision import PrecisionSetup
from calibproof.fixedpoint import adc_candidates
from calibproof.measurement import MODELS
from calibproof.suite import pool,full_classification,optimize
from calibproof.suite_verify import verify
from calibproof.explicit_cover import explicit_cover,greedy_hit
from calibproof.final_validation import unpack,workload,experiment
from calibproof.final_verify import verify_folder
from calibproof.solver import backend
from calibproof.continuous_smt import solve

class TestADCProfile(unittest.TestCase):
    def test_ideal_and_endpoint_bounds(self):
        for x in scaled_pool(25):
            for n in (0,1000):
                self.assertEqual(code_range(x,n,"ideal"),adc_candidates(x,n,12,REF_UV))
                rs=[set(code_range(x,n,p)) for p in PROFILES]
                self.assertTrue(all(a<=b for a,b in zip(rs,rs[1:])))
        self.assertEqual(code_range(0,0,"B_envelope"),range(0,5))
        self.assertEqual(code_range(REF_UV,0,"B_envelope"),range(4087,4096))
        with self.assertRaises(ValueError):code_range(-1,0,"ideal")

    def test_profile_ranges_enforced_in_witness(self):
        s=PrecisionSetup(12,12,10,1000,reference_uv=REF_UV)
        I=OffsetInterval(F(-1,4096),F(1,4096))
        inputs=(0,1250000,REF_UV)
        ranges=profile_ranges(inputs,s.noise_uv,"B_envelope")
        p=Problem(DIGITAL_MODELS[0],DIGITAL_MODELS[0],s,I,inputs,ranges=list(ranges.values()))
        r=p.solve()
        self.assertEqual(r["status"],"sat")
        self.assertTrue(validate_witness(r["witness"],*p.hs,s,I,inputs,p.ranges))
        w=copy.deepcopy(r["witness"]);w["observations"][0]["adc_code_a"]=4095
        self.assertFalse(validate_witness(w,*p.hs,s,I,inputs,p.ranges))
        with self.assertRaises(ValueError): Problem(*p.hs,s,I,inputs,ranges=[range(0,2)])

    def test_full_separation_monotonic_with_profile(self):
        s=PrecisionSetup(12,12,10,1000,reference_uv=REF_UV)
        I=OffsetInterval(F(-1,4096),F(1,4096));inputs=scaled_pool(25)
        groups=[]
        for profile in PROFILES:
            ranges=profile_ranges(inputs,s.noise_uv,profile)
            r=full_classification(s,I,inputs,DIGITAL_MODELS,ranges=ranges)
            groups.append({tuple(x["pair"]) for x in r if x["status"]=="unsat"})
        self.assertEqual([len(g) for g in groups],[14,12,9,9])
        self.assertTrue(all(b<=a for a,b in zip(groups,groups[1:])))

class TestExplicitBaseline(unittest.TestCase):
    def test_explicit_and_lazy_agree(self):
        for c in workload(True):
            s,I,inputs,models,ranges=unpack(c)
            full=full_classification(s,I,inputs,models,ranges=ranges)
            a=optimize(s,I,inputs,models,full,ranges=ranges)
            b=explicit_cover(s,I,inputs,full,models,ranges)
            self.assertEqual(a["selected_indices"],b["selected_indices"])
            self.assertEqual(b["pairs_admitted"],b["bias_pairs_visited"])
            self.assertEqual(verify(s,I,inputs,a,models,ranges=ranges),verify(s,I,inputs,b,models,ranges=ranges))

    def test_greedy_suboptimal_control(self):
        c=next(c for c in workload() if c["case"]=="MCP_C16_O12_N0_offset_only")
        s,I,inputs,models,ranges=unpack(c)
        full=full_classification(s,I,inputs,models,ranges=ranges)
        b=explicit_cover(s,I,inputs,full,models,ranges)
        self.assertEqual(len(b["selected_indices"]),2)
        self.assertEqual(len(b["greedy"]["selected_indices"]),3)
        self.assertEqual(greedy_hit(3,[1,2,4]),[0,1,2])

    def test_explicit_budget_skip(self):
        s=PrecisionSetup(12,16,12,1000);I=OffsetInterval();inputs=pool(9)
        full=full_classification(s,I,inputs)
        b=explicit_cover(s,I,inputs,full,domain_limit=1)
        self.assertEqual(b["status"],"skipped")
        self.assertIsNone(b["selected_indices"])
        self.assertEqual(b["bias_pairs_visited"],0)

    def test_artifact_verifier(self):
        # Check a saved complete quick workload, then reject modified data.
        import json,random,csv
        from calibproof.final_validation import summary,comparison,write_csv
        from calibproof.adc_profile import DATASHEET
        rows=[];times=[];rng=random.Random(1)
        for c in workload(True):
            r,t=experiment(c,1,250000,100000,200000,rng);rows.append(r);times.extend(t)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            meta={"cases":workload(True),"profiles":{k:list(v) for k,v in PROFILES.items()},
                  "datasheet":DATASHEET,"repeats":1,"explicit_limit":250000}
            (p/"metadata.json").write_text(json.dumps(meta),encoding="utf-8")
            (p/"proofs.json").write_text(json.dumps(rows),encoding="utf-8")
            write_csv(p/"summary.csv",[summary(r) for r in rows])
            write_csv(p/"timings.csv",times)
            write_csv(p/"matched_timings.csv",comparison(times))
            self.assertEqual(verify_folder(p),(6,6,6,0,12))
            rows[-1]["code_intervals"][0][0]=999
            (p/"proofs.json").write_text(json.dumps(rows),encoding="utf-8")
            with self.assertRaises(ValueError):verify_folder(p)

class TestProfileSMT(unittest.TestCase):
    def test_custom_interval_direct_smt(self):
        try:e=backend("QF_LIA")
        except RuntimeError as ex:self.skipTest(str(ex))
        s=PrecisionSetup(12,12,10,1000,reference_uv=REF_UV)
        I=OffsetInterval(F(-1,4096),F(1,4096));inputs=scaled_pool(9)
        ranges=profile_ranges(inputs,s.noise_uv,"B_envelope")
        for a,b in ((DIGITAL_MODELS[0],DIGITAL_MODELS[1]),(DIGITAL_MODELS[0],DIGITAL_MODELS[5])):
            p=Problem(a,b,s,I,inputs,ranges=[ranges[x] for x in inputs])
            r=p.solve();status,w=solve(p,e,30000)
            self.assertEqual(r["status"],status)
            if status=="sat": self.assertTrue(validate_witness(w,a,b,s,I,inputs,p.ranges))
