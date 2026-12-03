"""Equivalence checking for loop rerolling by concrete interpretation."""

import random

from benchmark import CASES
from interpreter import simulate
from reroll import reroll_function


def make_inputs(name, length, seed=1):
    """Build deterministic input arrays / scalars for a kernel."""
    rng = random.Random(seed)
    return {
        "A": [rng.randint(0, 9) for _ in range(length)],
        "B": [rng.randint(0, 9) for _ in range(length)],
        "x": rng.randint(1, 5),
        "s": rng.randint(0, 5),
        "one": 1,
    }


def verify_equivalence(unrolled, rerolled, inputs):
    """Compare every round of the unrolled code with the corresponding
    iteration of the rolled loop, using fresh copies of the inputs."""
    original_env, _ = simulate(unrolled, dict(inputs))
    _, snapshots = simulate(rerolled, dict(inputs), record=True)

    for k, snap in enumerate(snapshots):
        suffix = "+%d" % k
        for key, value in original_env.items():
            if "+" not in key:
                continue
            base, tail = key.rsplit("+", 1)
            if tail != str(k):
                continue
            rolled_key = base + "+i"
            if rolled_key not in snap or snap[rolled_key] != value:
                return False, (k, key, value, snap.get(rolled_key))
    return True, None


def verify_all(verbose=True):
    """Check all three kernels over several random input sets."""
    all_ok = True
    for name, fn in CASES:
        rolled, info = reroll_function(fn)
        rounds = info.get("repetitions", 0)
        ok = info.get("rerolled", False)
        detail = ""
        for seed in range(5):
            if not ok:
                break
            inputs = make_inputs(name, rounds, seed)
            ok, detail = verify_equivalence(fn, rolled, inputs)
            if not ok:
                break
        all_ok = all_ok and ok
        if verbose:
            status = "PASS" if ok else "FAIL"
            print("  %-12s %s %s" % (name, status, "" if ok else detail))
    return all_ok


if __name__ == "__main__":
    print("=== Equivalence of unrolled and rerolled versions ===")
    print("Verification:", "PASS" if verify_all() else "FAIL")
