import copy
import unittest
from fractions import Fraction as F
from itertools import combinations,product
from calibproof.continuous import OffsetInterval
from calibproof.measurement import MODELS,Hypothesis
from calibproof.precision import PrecisionSetup,convert
from calibproof.fixedpoint import adc_candidates
from calibproof.suite import pool,minimum_hit,optimize,exhaustive_minimum,full_classification
from calibproof.suite_verify import verify

class TestMinimumSuite(unittest.TestCase):
    def test_master(self):
        self.assertEqual(minimum_hit(5,[0b00110,0b11000])[0],(1,3))
        self.assertEqual(minimum_hit(5,[])[0],())
        self.assertIsNone(minimum_hit(5,[0b10000],limit=1)[0])
        with self.assertRaises(ValueError): minimum_hit(5,[0])

    def test_pool_nested(self):
        self.assertEqual([len(pool(i)) for i in (9,17,25)],[9,17,25])
        self.assertTrue(set(pool(9))<set(pool(17))<set(pool(25)))

    def test_known_optimum(self):
        s=PrecisionSetup(8,6,2,1000);I=OffsetInterval();inputs=pool(9)
        r=optimize(s,I,inputs)
        check=verify(s,I,inputs,r)
        self.assertEqual(check["minimum_size"],3)
        self.assertEqual(check["preserved_pairs"],12)
        b=exhaustive_minimum(s,I,inputs,r["full"])
        self.assertEqual(r["selected_indices"],b["selected_indices"])

    def test_nested_pool_preservation(self):
        s=PrecisionSetup(12,6,2,1000);I=OffsetInterval()
        small=optimize(s,I,pool(9));large=optimize(s,I,pool(25))
        self.assertEqual(verify(s,I,pool(9),small)["preserved_pairs"],10)
        self.assertEqual(verify(s,I,pool(25),large)["preserved_pairs"],14)

    def test_independent_explicit_vector_oracle(self):
        s=PrecisionSetup(3,4,3,2000)
        I=OffsetInterval(F(-1,16),F(1,16))
        inputs=(0,125000,500000,750000,1000000)
        models=MODELS+(Hypothesis("negative",gain=F(-9,8),overflow="wrap"),)
        vectors=[]
        for h in models:
            l=s.coef.encode(h.bias+I.lower);u=s.coef.encode(h.bias+I.upper)
            offs=[min(I.upper,max(I.lower,F(raw,s.coef.scale)-h.bias)) for raw in range(l,u+1)]
            codes=[adc_candidates(x,s.noise_uv,s.adc_bits) for x in inputs]
            vectors.append({tuple(convert(c,h,s,o) for c in cs) for o in offs for cs in product(*codes)})
        target=[(i,j) for i,j in combinations(range(len(models)),2) if vectors[i].isdisjoint(vectors[j])]
        best=None
        for k in range(len(inputs)+1):
            for ix in combinations(range(len(inputs)),k):
                subv=[{tuple(v[i] for i in ix) for v in vs} for vs in vectors]
                if all(subv[i].isdisjoint(subv[j]) for i,j in target): best=list(ix);break
            if best is not None: break
        r=optimize(s,I,inputs,models=models)
        self.assertEqual(r["selected_indices"],best)
        self.assertEqual(verify(s,I,inputs,r,models)["preserved_pairs"],len(target))

    def test_empty_target(self):
        h=(Hypothesis("same_a"),Hypothesis("same_b"))
        s=PrecisionSetup(8,6,2,0);I=OffsetInterval();inputs=(0,125000,1000000)
        r=optimize(s,I,inputs,models=h)
        self.assertEqual(r["selected_indices"],[])
        self.assertEqual(verify(s,I,inputs,r,h)["minimum_size"],0)

    def test_budgets_do_not_claim_optimum(self):
        s=PrecisionSetup(8,6,2,1000);I=OffsetInterval();inputs=pool(9)
        for kwargs in ({"master_limit":1},{"iteration_limit":1}):
            r=optimize(s,I,inputs,**kwargs)
            self.assertEqual(r["status"],"unknown")
            self.assertIsNone(r["selected_indices"])
            with self.assertRaises(ValueError): verify(s,I,inputs,r)
        full=full_classification(s,I,inputs)
        b=exhaustive_minimum(s,I,inputs,full,candidate_limit=1)
        self.assertEqual(b["status"],"unknown")

    def test_certificate_tampering(self):
        s=PrecisionSetup(8,6,2,1000);I=OffsetInterval();inputs=pool(9)
        r=optimize(s,I,inputs)
        mutations=[]
        q=copy.deepcopy(r);q["clauses"]=[];mutations.append(q)
        q=copy.deepcopy(r);q["clauses"][0]["offset_a"]="10";mutations.append(q)
        q=copy.deepcopy(r);q["clauses"][0]["rejecting_indices"]=[];mutations.append(q)
        q=copy.deepcopy(r);q["suite_proofs"].pop();mutations.append(q)
        q=copy.deepcopy(r);q["full"].pop();mutations.append(q)
        for i,q in enumerate(mutations):
            with self.subTest(i=i),self.assertRaises(ValueError): verify(s,I,inputs,q)

    def test_saved_summary_tamper(self):
        import tempfile,json
        from pathlib import Path
        from calibproof.v06 import experiment,summarize,write_csv
        from calibproof.v06_verify import verify_file
        s=PrecisionSetup(8,6,2,1000);I=OffsetInterval()
        r,_=experiment("tiny",s,I,pool(9))
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);f=p/"suite_results.json"
            f.write_text(json.dumps([r]),encoding="utf-8")
            summ=summarize(r);write_csv(p/"summary.csv",[summ])
            self.assertEqual(verify_file(f)[0],1)
            summ["minimum_size"]=999;write_csv(p/"summary.csv",[summ])
            with self.assertRaises(ValueError): verify_file(f)
