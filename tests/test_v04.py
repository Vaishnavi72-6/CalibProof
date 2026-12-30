import unittest
from fractions import Fraction as F
from itertools import product,combinations
from calibproof.continuous import OffsetInterval,domain,offset_for,envelopes,Problem,validate_witness
from calibproof.continuous_smt import solve
from calibproof.precision import PrecisionSetup,convert
from calibproof.measurement import Hypothesis,MODELS,INPUTS
from calibproof.fixedpoint import adc_candidates,round_ratio
from calibproof.solver import backend
from calibproof.v04 import audit

class TestContinuous(unittest.TestCase):
    def test_effective_domain_matches_all_raw_codes(self):
        for cf,of in product(range(0,9),range(0,9)):
            s=PrecisionSetup(8,cf,of,0)
            for h in (Hypothesis("neg",bias=F(-7,8)),MODELS[0],MODELS[2],Hypothesis("sat",bias=F(8))):
                I=OffsetInterval(F(-7,31),F(2,19))
                d=domain(h,s,I)
                exact={round_ratio(x*s.out.scale,s.coef.scale) for x in range(d.raw_lo,d.raw_hi+1)}
                self.assertEqual(exact,{x*d.stride for x in range(d.lo,d.hi+1)})
                for x in (d.lo,d.hi,(d.lo+d.hi)//2):
                    off=offset_for(x,h,s,I,d)
                    self.assertTrue(I.lower<=off<=I.upper)
                    self.assertEqual(round_ratio(s.coef.encode(h.bias+off)*s.out.scale,s.coef.scale),x*d.stride)

    def test_envelopes_exact_for_raw_intervals(self):
        for h in (MODELS[0],MODELS[4],MODELS[5],Hypothesis("clipwrap",clip_at=F(-1,4),overflow="wrap")):
            s=PrecisionSetup(3,3,2,0)
            for l in range(-14,15):
                for u in range(l,15):
                    actual=set()
                    for x in range(l,u+1):
                        if h.clip_at is not None: x=min(x,round(h.clip_at*s.out.scale))
                        actual.add(s.out.limit(x,h.overflow))
                    self.assertEqual(actual,{x for a,b in envelopes(l,u,h,s) for x in range(a,b+1)})

    def test_independent_raw_vector_oracle(self):
        # All raw coefficient codes and ADC combinations, no reduced-domain solver.
        I=OffsetInterval(F(-1,16),F(1,16))
        inputs=(0,250000,999999)
        models=MODELS+(Hypothesis("negative",gain=F(-9,8),bias=F(-1,8),overflow="wrap"),)
        for cf,of in ((3,2),(3,5),(5,3)):
            s=PrecisionSetup(3,cf,of,1000)
            def vectors(h):
                raws=range(s.coef.encode(h.bias+I.lower),s.coef.encode(h.bias+I.upper)+1)
                offs=[min(I.upper,max(I.lower,F(x,s.coef.scale)-h.bias)) for x in raws]
                return {tuple(convert(c,h,s,o) for c in codes) for o in offs
                        for codes in product(*(adc_candidates(t,s.noise_uv,s.adc_bits) for t in inputs))}
            oracle=[vectors(h) for h in models]
            for i,j in combinations(range(len(models)),2):
                p=Problem(models[i],models[j],s,I,inputs); r=p.solve()
                self.assertEqual(r["status"],"unsat" if oracle[i].isdisjoint(oracle[j]) else "sat")
                if r["status"]=="unsat": self.assertTrue(p.verify_certificate(r["certificate"]))
                else: self.assertTrue(validate_witness(r["witness"],*p.hs,s,I,inputs))

    def test_expansion_never_increases_distinguishability(self):
        s=PrecisionSetup(8,6,4,1000)
        narrow,_=audit(s,OffsetInterval(F(-1,64),F(1,64)))
        wide,_=audit(s,OffsetInterval(F(-1,16),F(1,16)))
        for a,b in zip(narrow["details"],wide["details"]):
            self.assertTrue(b["status"]!="unsat" or a["status"]=="unsat")

    def test_sampling_counterexample(self):
        # Constructed analytic control: two different constant biases, intersecting
        # offset intervals, but three sampled biases cannot coincide.
        h1=Hypothesis("bias_a")
        h2=Hypothesis("bias_b",bias=F(1,64))
        s=PrecisionSetup(8,8,8,0)
        r,_=audit(s,models=(h1,h2))
        self.assertEqual(r["sampled_false_separation"],1)
        self.assertEqual(r["continuous_separated"],0)

    def test_proof_replay_and_tamper(self):
        p=Problem(MODELS[1],MODELS[2],PrecisionSetup(8,6,2,1000))
        r=p.solve()
        self.assertEqual(r["status"],"unsat")
        cert=r["certificate"]
        self.assertTrue(p.verify_certificate(cert))
        self.assertFalse(p.verify_certificate(cert[:-1]))
        self.assertFalse(p.verify_certificate(cert+[["range",0]]))
        self.assertFalse(p.verify_certificate([["range",999]]))
        self.assertFalse(p.verify_certificate([["point",0]]))

    def test_node_limit_not_proof(self):
        p=Problem(MODELS[1],MODELS[2],PrecisionSetup(8,6,2,1000))
        r=p.solve(node_limit=1)
        self.assertEqual(r["status"],"unknown")
        self.assertIsNone(r["certificate"])

    def test_validation(self):
        with self.assertRaises(ValueError): OffsetInterval(F(1),F(0))
        with self.assertRaises(ValueError): Problem(MODELS[0],MODELS[1],PrecisionSetup(8,4,4,0),inputs=(0,0))

class TestContinuousSMT(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try: cls.engine=backend("QF_LIA")
        except RuntimeError as e: raise unittest.SkipTest(str(e))

    def test_crosscheck(self):
        for bits,cf,of,noise in ((8,4,8,0),(8,8,3,1000),(12,6,6,1000),(12,16,3,0)):
            r,_=audit(PrecisionSetup(bits,cf,of,noise),engine=self.engine,timeout_ms=30000)
            self.assertEqual(r["smt_checked"],15)
            self.assertEqual(r["smt_unknown"],0)

    def test_negative_gain(self):
        h1=Hypothesis("a",gain=F(-9,8),overflow="wrap")
        h2=Hypothesis("b",gain=F(-9,8),rounding="toward_zero",overflow="wrap",bias=F(-1,8))
        for cf,of in ((4,2),(2,4)):
            p=Problem(h1,h2,PrecisionSetup(5,cf,of,1000))
            r=p.solve(); status,w=solve(p,self.engine)
            self.assertEqual(status,r["status"])
            if status=="sat": self.assertTrue(validate_witness(w,*p.hs,p.s,p.interval,p.inputs))

class TestSavedResults(unittest.TestCase):
    def test_saved_result_tamper(self):
        from calibproof.v04_verify import verify_rows
        r,_=audit(PrecisionSetup(8,6,2,1000))
        ns,na,nu=verify_rows([r])
        self.assertEqual(ns+na+nu,15)
        r["continuous_separated"]+=1
        with self.assertRaises(ValueError): verify_rows([r])
