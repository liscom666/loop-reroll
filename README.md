# Loop Rerolling for a Small SSA IR

A reference implementation of the loop-rerolling idea from Sisco et al.,
"Loop Rerolling for Hardware Decompilation" (PLDI 2023). Given a fully
unrolled straight-line basic block, the tool detects the repeated instruction
round and reconstructs a compact, bounded loop with an induction variable.

## Files

- `ir.py` -- minimal SSA-like IR, including `br_loop` for bounded loops.
- `reroll.py` -- repeated-round detection (opcodes match AND every operand is
  either identical or steps by exactly one, e.g. `a+0, a+1, ...`) and loop
  reconstruction with a phi node, trip count and increment.
- `interpreter.py` -- interpreter for the toy IR, used as an oracle.
- `verify.py` -- checks equivalence of unrolled and rerolled versions over
  random concrete inputs, iteration by iteration.
- `benchmark.py` -- three unrolled kernels and instruction counts; writes
  `results.csv`.
- `tests/test_reroll.py` -- unit tests (stdlib `unittest`).

## How to run

```
python benchmark.py
python verify.py
python -m unittest discover -s tests -v
```

No third-party dependencies.

## Results (recorded run)

| Case | before | after | reduction | rounds |
|---|---|---|---|---|
| axpy | 64 | 10 | 84.4% | 16 |
| dot | 96 | 9 | 90.6% | 32 |
| accumulate | 8 | 7 | 12.5% | 8 |
| **Total** | **168** | **26** | **84.5%** | |

Equivalence verification passes for all three kernels over five random input
sets each. The single-instruction `accumulate` case gains little because loop
control overhead (phi, trip count, increment, branch) dominates a
one-instruction body: rerolling is profitable only when the round body is
large enough to amortise the control logic.

## Current limitations

- Only the entry block is considered; multi-block loops are future work.
- Induction-variable recovery is limited to `name+constant` or integer offsets.
- No aliasing analysis; memory operands are treated syntactically.
