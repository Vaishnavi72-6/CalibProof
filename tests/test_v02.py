import unittest
from fractions import Fraction as F
from itertools import combinations, product
from calibproof.fixedpoint import FixedFormat, round_ratio, adc_code, adc_candidates
from calibproof.measurement import Setup, MODELS, OFFSETS, INPUTS, convert_code, output_map, audit

class TestFixedPoint(unittest.TestCase):
    def test_adc_boundaries(self):
        self.assertEqual([adc_code(x,8) for x in (-1,0,500000,999999,1000000,2000000)],
                         [0,0,128,255,255,255])
        self.assertEqual(adc_code(500000,12),2048)
        self.assertEqual(adc_code(500000,16),32768)

    def test_ties_against_fraction(self):
        for n in range(-30,31):
            for d in range(1,9):
                self.assertEqual(round_ratio(n,d),round(F(n,d)))
                self.assertEqual(round_ratio(n,d,"toward_zero"),int(F(n,d)))
                self.assertEqual(round_ratio(n,d,"floor"),n//d)

    def test_signed_output(self):
        fmt=FixedFormat(1,3)
        self.assertEqual((fmt.width,fmt.minimum,fmt.maximum), (4,-8,7))
        self.assertEqual(fmt.encode(F(1)),7)
        self.assertEqual(fmt.encode(F(1),overflow="wrap"),-8)
        self.assertEqual(fmt.decode(-8),F(-1))
        self.assertEqual(fmt.limit(-9,"saturate"),-8)
        self.assertEqual(fmt.limit(-9,"wrap"),7)

    def test_multiplication(self):
        fmt=FixedFormat(2,4)
        self.assertEqual(fmt.multiply(fmt.encode(F(3,4)),fmt.encode(F(1,2))),
                         fmt.encode(F(3,8)))

    def test_conversion_reference(self):
        setup=Setup(8,5,0)
        for h in MODELS:
            for u in OFFSETS:
                for c in range(256):
                    g=setup.coef.decode(setup.coef.encode(h.gain))
                    b=setup.coef.encode(h.bias+u)
                    value=g*F(c,256)*(1<<setup.fraction_bits)
                    raw=(round(value) if h.rounding=="nearest_even" else int(value))+b
                    if h.clip_at is not None:
                        raw=min(raw,setup.coef.encode(h.clip_at))
                    self.assertEqual(convert_code(c,h,setup,u),setup.out.limit(raw,h.overflow))

    def test_codes_and_witnesses(self):
        setup=Setup(8,4,1000)
        result=audit(setup)
        by_name={h.name:h for h in MODELS}
        for pair in result["details"]:
            if pair["joint"]:
                self.assertIsNone(pair["witness"])
                continue
            w=pair["witness"]
            for obs in w["observations"]:
                for side,name in zip(("a","b"),pair["pair"]):
                    c=obs["adc_code_"+side]
                    self.assertIn(c,adc_candidates(obs["input_uv"],setup.noise_uv,setup.adc_bits))
                    self.assertEqual(convert_code(c,by_name[name],setup,F(w["offset_"+side])),
                                     obs["output_code"])

    def test_joint_against_explicit_vectors(self):
        setup=Setup(4,3,10000)
        tests=(125000,500000,999999)
        result=audit(setup,inputs=tests)
        def vectors(h):
            return {seq for u in OFFSETS
                    for seq in product(*(output_map(x,h,setup,u) for x in tests))}
        for (a,b),detail in zip(combinations(MODELS,2),result["details"]):
            self.assertEqual(detail["joint"],vectors(a).isdisjoint(vectors(b)))

    def test_minimum_suite(self):
        s=Setup(8,3,0)
        inputs=INPUTS[:5]
        full=audit(s,inputs=inputs)
        def resolved(t):
            if not t: return 0
            return audit(s,inputs=t)["joint"]
        self.assertEqual(resolved(full["min_suite_uv"]),full["joint"])
        for n in range(full["minimum_test_count"]):
            for t in combinations(inputs,n):
                self.assertLess(resolved(t),full["joint"])

    def test_baselines_and_noise_monotonicity(self):
        clean=audit(Setup(8,4,0))
        noisy=audit(Setup(8,4,1000))
        self.assertGreaterEqual(clean["joint"],noisy["joint"])
        self.assertGreaterEqual(noisy["joint"],noisy["marginal"])
        self.assertEqual(noisy["pairs"],15)

    def test_invalid(self):
        with self.assertRaises(ValueError): Setup(17,4,0)
        with self.assertRaises(ValueError): FixedFormat(0,4)
        with self.assertRaises(ValueError): adc_candidates(1,-1,8)
        with self.assertRaises(ValueError): convert_code(256,MODELS[0],Setup(8,4,0))

if __name__ == "__main__":
    unittest.main()
