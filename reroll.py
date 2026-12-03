"""Detect consecutive repeated instruction patterns and roll them into a loop.

The algorithm works on a straight-line block:
  1. Find the longest tail that consists of k identical "rounds" (same opcodes,
     operands either identical or increasing by one in the form 'base+k').
  2. Replace the rounds by one loop body whose addresses use a phi-like
     induction variable, plus a trip count and a bounded loop branch.
  3. Verify equivalence by interpreting both versions over concrete inputs
     (see interpreter.py and verify.py).
"""

from ir import Function, Block

OPS_WITH_DEST = {"const", "add", "mul", "load", "phi"}
BINARY = {"add", "mul"}


def _round_shape(insts, start, length):
    """Return a canonical shape signature for a candidate round."""
    return tuple(ins[0] for ins in insts[start:start + length])


def _offset_of(value):
    """Return (base, numeric_offset) for names like 'a+3'."""
    if isinstance(value, str) and "+" in value:
        base, suffix = value.rsplit("+", 1)
        if suffix.isdigit():
            return base, int(suffix)
    return value, 0


def _operand_compatible(values):
    """Check one operand slot: identical, or stepping by exactly one."""
    if all(v == values[0] for v in values):
        return True
    if all(isinstance(v, int) for v in values):
        return values == list(range(values[0], values[0] + len(values)))
    parsed = [_offset_of(v) for v in values]
    if len({base for base, _ in parsed}) != 1:
        return False
    if any(not isinstance(v, str) or "+" not in v for v in values):
        return False
    offsets = [off for _, off in parsed]
    return offsets == list(range(offsets[0], offsets[0] + len(offsets)))


def find_repeated_rounds(insts):
    """Find (round_length, repetitions, start_index) of the longest tail repeat.

    A candidate is accepted only when every round has the same opcode shape
    AND every operand slot is either identical across rounds or increases by
    exactly one in the form 'base+k' (or as an integer offset).
    """
    n = len(insts)
    best = (0, 0, 0)
    for length in range(1, n // 2 + 1):
        if n % length != 0:
            continue
        reps = n // length
        if reps < 2:
            continue
        rounds = [insts[r * length:(r + 1) * length] for r in range(reps)]
        if len({_round_shape(r, 0, length) for r in rounds}) != 1:
            continue
        compatible = True
        for pos in range(length):
            for slot in range(len(rounds[0][pos])):
                values = [round[pos][slot] for round in rounds]
                if not _operand_compatible(values):
                    compatible = False
                    break
            if not compatible:
                break
        if not compatible:
            continue
        if reps * length > best[1] * best[0]:
            best = (length, reps, 0)
    return best


def reroll_function(fn):
    """Try to reroll the entry block of a function. Returns (new_fn, info)."""
    block = fn.blocks[0]
    length, reps, start = find_repeated_rounds(block.insts)
    if reps < 2:
        return fn, {"rerolled": False, "reason": "no repeated round found"}

    rounds = [block.insts[r * length:(r + 1) * length] for r in range(reps)]
    template = rounds[0]

    # Build a rolled body: replace '+k' offsets by '+i' using induction var i.
    body = []
    for ins in template:
        new_ins = []
        for pos, operand in enumerate(ins):
            if isinstance(operand, str) and "+" in operand:
                base, _off = _offset_of(operand)
                new_ins.append("%s+i" % base)
            elif ins[0] == "load" and pos == 3 and isinstance(operand, int):
                new_ins.append("i")
            else:
                new_ins.append(operand)
        body.append(tuple(new_ins))

    prologue = [
        ("const", "i", 0),
        ("const", "N", reps),
    ]
    loop_header = Block("loop", [
        ("phi", "i", [("i.next", "loop"), (0, "entry")]),
    ] + body + [
        ("add", "i.next", "i", 1),
        ("br_loop", "i.next", "N", "loop", "exit"),
    ])
    exit_block = Block("exit", [])

    new_fn = Function(fn.name + "_rerolled", [
        Block("entry", prologue + [("br", "loop")]),
        loop_header,
        exit_block,
    ])

    info = {
        "rerolled": True,
        "round_length": length,
        "repetitions": reps,
        "original_insts": fn.instruction_count(),
        "new_insts": new_fn.instruction_count(),
    }
    return new_fn, info
