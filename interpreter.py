"""A small interpreter for the toy IR, used to check rerolling equivalence."""


def simulate(fn, inputs, record=False, step_limit=10000):
    """Interpret a function and return (final_env, snapshots).

    Variables resolve from the running environment first, then from the
    supplied inputs (e.g. scalar 'x' or array 'A'); literals pass through.

    When `record` is True, a snapshot of the environment is taken at each
    `br_loop`, i.e. once per iteration of a rolled loop.  This lets us compare
    iteration k of the rolled loop with round k of the unrolled version.
    """
    env = {}
    blocks = {b.label: b for b in fn.blocks}
    prev = fn.blocks[0].label
    pc = prev
    snapshots = []

    def resolve(value):
        if isinstance(value, str):
            if value in env:
                return env[value]
            if value in inputs:
                return inputs[value]
        return value

    for _ in range(step_limit):
        if pc not in blocks:
            break
        current = pc
        nxt = None
        for ins in blocks[current].insts:
            op = ins[0]
            if op == "const":
                env[ins[1]] = ins[2]
            elif op == "add":
                env[ins[1]] = resolve(ins[2]) + resolve(ins[3])
            elif op == "mul":
                env[ins[1]] = resolve(ins[2]) * resolve(ins[3])
            elif op == "load":
                env[ins[1]] = inputs[ins[2]][resolve(ins[3])]
            elif op == "store":
                inputs[ins[1]][resolve(ins[2])] = resolve(ins[3])
            elif op == "phi":
                chosen = None
                for value, label in ins[2]:
                    if label == prev:
                        chosen = value
                env[ins[1]] = resolve(chosen) if chosen is not None else None
            elif op == "br":
                nxt = ins[1]
            elif op == "br_loop":
                if record:
                    snapshots.append(dict(env))
                nxt = ins[3] if env[ins[1]] < env[ins[2]] else ins[4]
        prev = current
        if nxt is None:
            break
        pc = nxt

    return env, snapshots
