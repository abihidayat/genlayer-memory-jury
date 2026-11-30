# v0.4.0
# { "Depends": "py-genlayer:kzybg95x1gn21dw72m7hyg0maaap04n4nx55j9yt6fkdqxtz6bz0" }

import genlayer as gl

# API probe — deploys a trivial deterministic contract that records which
# consensus API names exist on the PINNED v0.4.0 runner, as a bitmask.
# No nondet calls, no LLM, no web. One deploy answers the question
# definitively instead of guessing names from docs of other versions.
#
# Bits: 1 run_nondet | 2 run_nondet_unsafe | 4 run_nondet_default |
# 8 spawn_sandbox | 16 strict_eq | 32 prompt_comparative |
# 64 prompt_non_comparative | 128 exec_prompt | 256 Return | 512 UserError


class Contract(gl.contract.Contract):
    flags: gl.bigint

    def __init__(self):
        f = 0
        if hasattr(gl.vm, "run_nondet"):
            f += 1
        if hasattr(gl.vm, "run_nondet_unsafe"):
            f += 2
        if hasattr(gl.vm, "run_nondet_default"):
            f += 4
        if hasattr(gl.vm, "spawn_sandbox"):
            f += 8
        if hasattr(gl.eq_principle, "strict_eq"):
            f += 16
        if hasattr(gl.eq_principle, "prompt_comparative"):
            f += 32
        if hasattr(gl.eq_principle, "prompt_non_comparative"):
            f += 64
        if hasattr(gl.nondet, "exec_prompt"):
            f += 128
        if hasattr(gl.vm, "Return"):
            f += 256
        if hasattr(gl.vm, "UserError"):
            f += 512
        self.flags = f

    @gl.public.view
    def get_flags(self) -> gl.bigint:
        return self.flags
