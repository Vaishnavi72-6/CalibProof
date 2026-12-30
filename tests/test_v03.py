import unittest
from fractions import Fraction as F
from itertools import combinations, product
from calibproof.measurement import MODELS,OFFSETS,INPUTS,Setup,convert_code,audit as old_audit,Hypothesis
from calibproof.precision import PrecisionSetup,convert,replay
from calibproof.fixedpoint import adc_candidates
from calibproof.solver import backend,ambiguity,encode
from calibproof.v03 import audit,compare

class TestIndependentPrecision(unittest.TestCase):
    def test_v02_diagonal_equivalence(self):
        for bits,frac,noise in product((8,12,16),(2,3,4,6,8),(0,1000)):
            new=audit(PrecisionSetup(bits,frac,frac,noise))
            old=old_audit(Setup(bits,frac,noise))
            for key in ("joint","marginal","nominal","min_suite_uv"):
                self.assertEqual(new[key],old[key])
            self.assertEqual([p["joint"] for p in new["details"]],[p["joint"] for p in old["details"]])

    def test_independent_fraction_reference(self):
        for cf,of,h,u in product((0,2,3,6),(0,2,4,6),MODELS,OFFSETS):
            s=PrecisionSetup(4,cf,of,0)
            for code in range(16):
                cs,os=2**cf,2**of
                gain=F(round(h.gain*cs),cs)
                bias=F(round((h.bias+u)*cs),cs)
                val=gain*F(code,16)*os
                y=(round(val) if h.rounding=="nearest_even" else int(val))+round(bias*os)
                if h.clip_at is not None: y=min(y,round(h.clip_at*os))
                if h.overflow=="wrap": y=(y+os)%(2*os)-os
                else: y=min(os-1,max(-os,y))
                self.assertEqual(y,convert(code,h,s,u))

    def test_bruteforce_vector_oracle(self):
        # Independent explicit products; tiny two-test space.
        s=PrecisionSetup(3,5,3,1000)
        inputs=(125000,1000000)
        result=audit(s,inputs)
        for (h1,h2),row in zip(combinations(MODELS,2),result["details"]):
            def vectors(h):
                return {tuple(convert(c,h,s,u) for c in codes)
                        for u in OFFSETS for codes in product(*(adc_candidates(x,s.noise_uv,s.adc_bits) for x in inputs))}
            self.assertEqual(row["joint"],vectors(h1).isdisjoint(vectors(h2)))

    def test_minimal_suite(self):
        s=PrecisionSetup(12,6,3,1000)
        r=audit(s)
        target={tuple(p["pair"]) for p in r["details"] if p["joint"]}
        def coverage(xs): return {tuple(p["pair"]) for p in audit(s,xs)["details"] if p["joint"]}
        self.assertEqual(coverage(r["min_suite_uv"]),target)
        for k in range(1,r["minimum_test_count"]):
            for suite in combinations(INPUTS,k): self.assertNotEqual(coverage(suite),target)
        self.assertTrue(target)

    def test_joint_marginal_and_noise(self):
        for cf,of in product((2,3,4,6),repeat=2):
            r0=audit(PrecisionSetup(8,cf,of,0))
            r1=audit(PrecisionSetup(8,cf,of,1000))
            for a,b in zip(r0["details"],r1["details"]):
                self.assertTrue(not b["joint"] or a["joint"])
                self.assertTrue(not b["marginal"] or b["joint"])

    def test_replay_and_tamper(self):
        s=PrecisionSetup(8,2,4,1000)
        for (h1,h2),p in zip(combinations(MODELS,2),audit(s)["details"]):
            if not p["joint"]:
                w=p["witness"]
                self.assertTrue(replay(w,h1,h2,s))
                w["observations"][0]["adc_code_a"]=-1
                self.assertFalse(replay(w,h1,h2,s))

    def test_invalid(self):
        for args in ((0,3,4,0),(8,-1,4,0),(8,3,17,0),(8,3,4,-1)):
            with self.assertRaises(ValueError): PrecisionSetup(*args)
        with self.assertRaises(ValueError): audit(PrecisionSetup(8,3,4,0),(0,0))

class TestSMT(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try: cls.engine=backend()
        except RuntimeError as e: raise unittest.SkipTest(str(e))

    def test_compare_grid(self):
        for bits,cf,of,n in ((8,2,4,1000),(12,3,3,0),(8,6,2,0),(16,4,3,1000)):
            s=PrecisionSetup(bits,cf,of,n)
            r=compare(s,audit(s),self.engine)
            self.assertEqual(r["smt_checked"],15)
            self.assertEqual(r["smt_unknown"],0)

    def test_negative_gain_round_and_wrap(self):
        # Extra non-default test model, including signed rounding and wrap.
        models=(Hypothesis("negative",gain=F(-9,8),overflow="wrap"),
                Hypothesis("negative_trunc",gain=F(-9,8),rounding="toward_zero",overflow="wrap"))
        for cf,of in ((3,5),(6,2),(0,0)):
            s=PrecisionSetup(5,cf,of,2000)
            r=compare(s,audit(s,models=models),self.engine,models=models)
            self.assertEqual(r["smt_checked"],1)

    def test_constraint_size_not_adc_domain_size(self):
        a,_=encode(MODELS[0],MODELS[1],PrecisionSetup(8,4,4,100000))
        b,_=encode(MODELS[0],MODELS[1],PrecisionSetup(16,4,4,100000))
        self.assertLess(len(b),2*len(a))

class TestUnknown(unittest.TestCase):
    def test_unknown_is_not_separation(self):
        class Unknown:
            name="test-unknown"
            def solve(self,*args): return "unknown",None
        s=PrecisionSetup(8,3,4,0)
        r=compare(s,audit(s),Unknown())
        self.assertEqual(r["smt_unknown"],15)
        self.assertEqual(r["smt_checked"],0)
        self.assertTrue(all(p["smt_witness"] is None for p in r["details"]))
