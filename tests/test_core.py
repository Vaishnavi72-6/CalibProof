import unittest
from itertools import combinations, product
from calibproof.core import (
    CalibrationModel, DEFAULT_MODELS, DEFAULT_INPUTS, DEFAULT_OFFSETS,
    quantize, output_range, collision, pair_separates, marginal_separates,
    minimum_suite, analyze,
)

class CalibrationTests(unittest.TestCase):
    def test_quantization(self):
        self.assertEqual(quantize(7, 2), 3)
        self.assertEqual(quantize(-1, 2), -1)
        with self.assertRaises(ValueError):
            quantize(1, 0)

    def test_toy_example(self):
        a = CalibrationModel("A", 1)
        b = CalibrationModel("B", 2)
        self.assertTrue(pair_separates(a, b, [0, 1], 1))
        self.assertFalse(marginal_separates(a, b, [0, 1], 1))
        self.assertIsNotNone(collision(a, b, [0, 1], 2))
        self.assertTrue(pair_separates(a, b, [0, 1, 2], 2))

    def test_full_pilot(self):
        actual = [analyze(q) for q in (1, 2, 4, 8)]
        self.assertEqual([r["joint"] for r in actual], [6, 5, 5, 4])
        self.assertEqual([r["marginal"] for r in actual], [6, 5, 5, 3])
        self.assertEqual([len(r["min_suite"]) for r in actual], [1, 1, 1, 4])
        self.assertEqual([r["nominal_false_certainty"] for r in actual], [0, 1, 1, 1])

    def test_witnesses_are_feasible(self):
        for a,b in combinations(DEFAULT_MODELS,2):
            for q,n in product((1,2,4,8),(0,1,2)):
                witness = collision(a,b,DEFAULT_INPUTS,q,noise=n)
                if witness:
                    for x,y in zip(DEFAULT_INPUTS,witness.outputs):
                        for m,o in [(a,witness.offset_a),(b,witness.offset_b)]:
                            possible={quantize(m.raw(x,o)+e,q) for e in range(-n,n+1)}
                            self.assertIn(y,possible)

    def test_exact_vs_independent_enumeration(self):
        # Independent oracle enumerates noise sequences, not output intervals.
        X=(0,1,2)
        def sequences(model, q, n):
            return {tuple(quantize(model.raw(x,b)+e,q) for x,e in zip(X,E))
                    for b in DEFAULT_OFFSETS
                    for E in product(range(-n,n+1), repeat=len(X))}
        for a,b in combinations(DEFAULT_MODELS,2):
            for q,n in product((1,2,4,8),(0,1,2)):
                self.assertEqual(pair_separates(a,b,X,q,noise=n),
                                 not bool(sequences(a,q,n)&sequences(b,q,n)))

    def test_minimum_suite_preservation(self):
        for q,n in product((1,2,4,8),(0,1)):
            suite = minimum_suite(DEFAULT_MODELS,DEFAULT_INPUTS,q,noise=n)
            targets = [(a,b) for a,b in combinations(DEFAULT_MODELS,2)
                       if pair_separates(a,b,DEFAULT_INPUTS,q,noise=n)]
            self.assertTrue(all(pair_separates(a,b,suite,q,noise=n) for a,b in targets))
            for size in range(len(suite)):
                for t in combinations(DEFAULT_INPUTS,size):
                    self.assertFalse(all(pair_separates(a,b,t,q,noise=n) for a,b in targets))

    def test_marginal_is_sound_and_noise_monotonic(self):
        for q in (1,2,4,8):
            for a,b in combinations(DEFAULT_MODELS,2):
                if marginal_separates(a,b,DEFAULT_INPUTS,q,noise=1):
                    self.assertTrue(pair_separates(a,b,DEFAULT_INPUTS,q,noise=1))
                if pair_separates(a,b,DEFAULT_INPUTS,q,noise=1):
                    self.assertTrue(pair_separates(a,b,DEFAULT_INPUTS,q,noise=0))

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            output_range(DEFAULT_MODELS[0],1,0,1,-1)
        with self.assertRaises(ValueError):
            collision(*DEFAULT_MODELS[:2], [1], 1, offsets=())
        with self.assertRaises(ValueError):
            minimum_suite(DEFAULT_MODELS,range(17),1)

if __name__ == "__main__":
    unittest.main()
