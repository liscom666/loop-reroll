"""A tiny SSA-like IR used by the loop-rerolling reference implementation.

Instructions are represented as tuples:
    ('const',   dest, value)
    ('add',     dest, lhs, rhs)
    ('mul',     dest, lhs, rhs)
    ('load',    dest, base, offset)     offset may be an int or a variable
    ('store',   base, offset, value)
    ('br',      label)
    ('br_loop', counter, limit, body_label, exit_label)
    ('phi',     dest, [(value, predecessor_label), ...])

A basic block is a Block(label, insts); a Function holds blocks and a name.
`br_loop` makes rerolled loops terminate, which is required for equivalence
checking by interpretation.
"""


class Block:
    def __init__(self, label, insts=None):
        self.label = label
        self.insts = insts if insts is not None else []

    def __repr__(self):
        return "Block(%s, %d insts)" % (self.label, len(self.insts))


class Function:
    def __init__(self, name, blocks):
        self.name = name
        self.blocks = blocks

    def instruction_count(self):
        return sum(len(b.insts) for b in self.blocks)

    def __repr__(self):
        return "Function(%s, %d blocks, %d insts)" % (
            self.name, len(self.blocks), self.instruction_count())


def make_unrolled_loop(name, trip_count, body_template):
    """Build a fully unrolled straight-line function from a body template.

    body_template(i) returns a list of instructions with the iteration index
    substituted into names such as 'a+3' and into load offsets.
    """
    insts = []
    for i in range(trip_count):
        insts.extend(body_template(i))
    return Function(name, [Block("entry", insts)])
