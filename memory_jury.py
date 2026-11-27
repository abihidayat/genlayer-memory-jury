# v0.4.0
# { "Depends": "py-genlayer:kzybg95x1gn21dw72m7hyg0maaap04n4nx55j9yt6fkdqxtz6bz0" }

import genlayer as gl

# MemoryJury — an Internet Court demo integration with Collective Memory.
#
# Use case (Internet Court live use case #3, "Adjudicating a disputed
# memory"): Collective Memory is a community-staked layer of geo- and
# time-stamped first-person records of real-world events. The most
# important records are also the most contested. This contract is the
# GenLayer jury for that layer: anyone submits a record (a claim plus a
# public evidence URL) and a panel of GenLayer validators fetches the
# evidence, judges whether it supports the record, and records the
# verdict on-chain.
#
# Why GenLayer is essential, not decorative: judging whether evidence
# supports a claim is subjective — no plain smart contract can do it.
# The verdict comes from LLM validators reaching consensus through the
# equivalence principle. Exact LLM prose can never reach consensus, so
# like a price band, the verdict is coarse-grained: one word
# (SUPPORTED / REFUTED / INCONCLUSIVE) mapped to a small integer code.
# Validators must agree on the code, not on the wording.
#
# Verdict codes: 0 = PENDING (no record judged yet), 1 = SUPPORTED,
# 2 = REFUTED, 3 = INCONCLUSIVE.
#
# Storage holds only small integers (the runner forbids plain int and
# this contract keeps no strings on-chain). The claim text and evidence
# URL travel as transaction calldata, so they stay visible on the
# explorer; the demo CLI prints them next to each verdict.

DEFAULT_CLAIM = "The Eiffel Tower is located in Paris, France."
DEFAULT_EVIDENCE = "https://en.wikipedia.org/wiki/Eiffel_Tower"


def _verdict_code(raw):
    text = raw.strip().upper()
    for ch in ".,!?:;\"'()[]":
        text = text.replace(ch, " ")
    words = text.split()
    if len(words) == 0:
        return 3
    first = words[0]
    if first == "SUPPORTED":
        return 1
    if first == "REFUTED":
        return 2
    return 3


def _judge(claim, evidence_url):
    page = gl.nondet.web.render(evidence_url)
    evidence = page[:4000]
    prompt = (
        "You are a strict, impartial jury member of the Internet Court. "
        "A Collective Memory record makes a claim. An evidence page was fetched. "
        "Decide whether the evidence page supports the claim. "
        "CLAIM: " + claim + " "
        "EVIDENCE: " + evidence + " "
        "Respond with EXACTLY ONE WORD and nothing else: "
        "SUPPORTED if the evidence clearly supports the claim, "
        "REFUTED if the evidence clearly contradicts the claim, "
        "INCONCLUSIVE if the evidence is missing, unclear, or does not settle it."
    )
    raw = gl.nondet.exec_prompt(prompt)
    return _verdict_code(raw)


class Contract(gl.contract.Contract):
    last_verdict: gl.bigint
    record_count: gl.bigint
    supported_count: gl.bigint
    refuted_count: gl.bigint

    def __init__(self):
        def judge_default():
            return _judge(DEFAULT_CLAIM, DEFAULT_EVIDENCE)
        verdict = gl.eq_principle.strict_eq(judge_default)
        self.last_verdict = verdict
        self.record_count = 1
        if verdict == 1:
            self.supported_count = 1
            self.refuted_count = 0
        elif verdict == 2:
            self.supported_count = 0
            self.refuted_count = 1
        else:
            self.supported_count = 0
            self.refuted_count = 0

    @gl.public.write
    def adjudicate(self, claim: str, evidence_url: str) -> None:
        def judge_this():
            return _judge(claim, evidence_url)
        verdict = gl.eq_principle.strict_eq(judge_this)
        self.last_verdict = verdict
        self.record_count += 1
        if verdict == 1:
            self.supported_count += 1
        elif verdict == 2:
            self.refuted_count += 1

    @gl.public.view
    def get_last_verdict(self) -> gl.bigint:
        return self.last_verdict

    @gl.public.view
    def get_record_count(self) -> gl.bigint:
        return self.record_count

    @gl.public.view
    def get_supported_count(self) -> gl.bigint:
        return self.supported_count

    @gl.public.view
    def get_refuted_count(self) -> gl.bigint:
        return self.refuted_count

    @gl.public.view
    def is_supported(self) -> bool:
        return self.last_verdict == 1
