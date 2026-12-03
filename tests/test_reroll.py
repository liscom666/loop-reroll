import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from benchmark import CASES, collect
from interpreter import simulate
from reroll import find_repeated_rounds, reroll_function
from verify import make_inputs, verify_all, verify_equivalence


class TestReroll(unittest.TestCase):
    def test_detects_axpy_round(self):
        length, reps, start = find_repeated_rounds(CASES[0][1].blocks[0].insts)
        self.assertEqual((length, reps, start), (4, 16, 0))

    def test_rejects_non_uniform_offsets(self):
        insts = [("load", "a+0", "A", 0), ("load", "a+7", "A", 7)]
        self.assertEqual(find_repeated_rounds(insts), (0, 0, 0))

    def test_instruction_counts(self):
        rows = collect()
        self.assertEqual(rows[0]["before"], 64)
        self.assertEqual(rows[0]["after"], 10)
        self.assertEqual(rows[1]["before"], 96)
        self.assertEqual(rows[1]["after"], 9)

    def test_rolled_loop_terminates_and_matches(self):
        for name, fn in CASES:
            rolled, info = reroll_function(fn)
            self.assertTrue(info["rerolled"])
            _, snapshots = simulate(rolled, make_inputs(name, info["repetitions"]),
                                    record=True)
            self.assertEqual(len(snapshots), info["repetitions"])
            ok, detail = verify_equivalence(fn, rolled, make_inputs(name, info["repetitions"]))
            self.assertTrue(ok, str(detail))

    def test_all_kernels_verify(self):
        self.assertTrue(verify_all(verbose=False))


if __name__ == "__main__":
    unittest.main()
