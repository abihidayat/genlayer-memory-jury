# v0.4.0
# { "Depends": "py-genlayer:kzybg95x1gn21dw72m7hyg0maaap04n4nx55j9yt6fkdqxtz6bz0" }

import json

import genlayer as gl
from genlayer.storage import TreeMap

# MemoryJury v2 — PanelJury. Milestone (type 47) on the ACCEPTED v1
# (submission a859f136, contract 0xfe768d82fDd5F20C0F4126c94dd4cf86D45b36aF).
#
# WHAT CHANGED vs v1, and why it is new work, not a repackage:
# v1 judged every record with ONE LLM call + strict_eq. Its README admits
# the failure mode: if validators disagree on the one verdict word, the
# transaction cannot reach consensus (rotates, then goes undetermined).
# v2 replaces the single judge with a PANEL OF THREE jurors (three
# different roles/perspectives) inside ONE run_nondet block.
# The 2-of-3 majority is computed deterministically, and each validator
# re-runs all three jurors and accepts iff the majority matches AND at
# least 2 of 3 individual votes match — so ONE dissenting juror (or one
# flipped vote) no longer kills the adjudication. Per-juror votes are
# stored on-chain (transparency + dissent is now visible, not hidden),
# every panel decision is recorded in an on-chain audit trail
# (records TreeMap), and dissent/unanimous counters track panel health.
#
# Consensus design (docs: Equivalence Principle is contract code, not a
# network threshold; strict_eq is NOT suitable for LLM calls):
# - ONE nondet block per adjudication, not three strict_eq blocks
#   (3x strict_eq would cube the failure probability: p^3).
# - leader_fn fetches the evidence page ONCE, runs 3 role prompts with
#   response_format="json", packs (majority, v1, v2, v3) into one int.
# - validator_fn re-runs the same panel and tolerates exactly one
#   flipped vote (Preflight precedent: accept on >=80% per-rule match;
#   for 3 jurors, >=2 is the equivalent threshold).
# - A malformed juror answer degrades to INCONCLUSIVE (3) for that juror
#   only — it never raises inside the block, so one broken juror cannot
#   kill the whole panel.
# - Tie 1-1-1 (all three jurors disagree) -> INCONCLUSIVE (3).
#
# Honest limits (same as v1, plus panel-specific ones):
# - The three roles run on the same model on the same node: the panel
#   diversifies PROMPTS, not models or nodes. Do not claim full juror
#   independence.
# - The jury still trusts the cited evidence page (support by the cited
#   evidence, not ground truth).
# - v1 is FROZEN (no upgrader was registered in its __init__), so v2 is
#   a NEW deployment with a new address and counters starting at 0.
#   State is NOT migrated; the milestone documents the v1 -> v2 delta.
#
# Verdict codes: 0 = PENDING (no record judged yet), 1 = SUPPORTED,
# 2 = REFUTED, 3 = INCONCLUSIVE.
#
# Storage holds small integers + one TreeMap audit trail. Claim text and
# evidence URLs travel as transaction calldata (visible on the explorer).

DEFAULT_CLAIM = "The Eiffel Tower is located in Paris, France."
DEFAULT_EVIDENCE = "https://en.wikipedia.org/wiki/Eiffel_Tower"

ROLE_STRICT = (
    "You are a STRICT literalist judge of the Internet Court. "
    "Only what the evidence page EXPLICITLY states counts. "
    "If the claim adds, implies, or assumes anything the page does not "
    "explicitly state, vote REFUTED. "
    "If the page is missing or unclear, vote INCONCLUSIVE."
)

ROLE_CONTEXT = (
    "You are a CONTEXTUAL judge of the Internet Court. "
    "Consider the evidence page as a whole, including its context and "
    "reasonable implication, not just isolated sentences. "
    "Vote SUPPORTED if the page as a whole backs the claim, REFUTED if "
    "it contradicts the claim, INCONCLUSIVE if it does not settle it."
)

ROLE_SKEPTIC = (
    "You are a SKEPTICAL judge of the Internet Court. "
    "Actively look for contradictions, qualifiers, exceptions, or missing "
    "pieces that undermine the claim. "
    "Vote REFUTED if you find a real contradiction or a material gap, "
    "SUPPORTED only if the claim survives scrutiny, INCONCLUSIVE if the "
    "evidence is too thin to decide either way."
)


def _code_from_verdict(value):
    # value: dict {"verdict": "..."} (response_format="json") or a raw str.
    # Anything unparseable degrades to INCONCLUSIVE (3) — never raises.
    word = ""
    try:
        if isinstance(value, dict):
            word = str(value.get("verdict", ""))
        elif isinstance(value, str):
            word = value
        else:
            word = str(value)
    except Exception:
        return 3
    text = word.strip().upper()
    for ch in ".,!?:;\"'()[]{}":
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


def _majority(v1, v2, v3):
    if v1 == v2 or v1 == v3:
        return v1
    if v2 == v3:
        return v2
    return 3


def _pack(majority, v1, v2, v3):
    return majority + v1 * 10 + v2 * 100 + v3 * 1000


def _unpack(packed):
    majority = packed % 10
    v1 = (packed // 10) % 10
    v2 = (packed // 100) % 10
    v3 = (packed // 1000) % 10
    return majority, v1, v2, v3


def _ask_juror(role_prompt, claim, evidence):
    prompt = (
        role_prompt + " "
        "A Collective Memory record makes a claim. An evidence page was fetched. "
        "Decide whether the evidence page supports the claim. "
        "CLAIM: " + claim + " "
        "EVIDENCE: " + evidence + " "
        "Respond with EXACTLY ONE JSON object and nothing else: "
        '{"verdict": "SUPPORTED"} if the evidence supports the claim, '
        '{"verdict": "REFUTED"} if the evidence contradicts the claim, '
        '{"verdict": "INCONCLUSIVE"} if the evidence is missing, unclear, '
        "or does not settle it."
    )
    raw = gl.nondet.exec_prompt(prompt, response_format="json")
    if isinstance(raw, dict):
        return _code_from_verdict(raw)
    try:
        return _code_from_verdict(json.loads(raw))
    except Exception:
        return _code_from_verdict(raw)


def _panel_judge(claim, evidence_url):
    # Runs on the leader AND on every validator (inside run_nondet).
    # Fetches the evidence once per node, runs the three jurors, returns
    # one packed int: majority + v1*10 + v2*100 + v3*1000.
    page = gl.nondet.web.render(evidence_url)
    evidence = page[:4000]
    v1 = _ask_juror(ROLE_STRICT, claim, evidence)
    v2 = _ask_juror(ROLE_CONTEXT, claim, evidence)
    v3 = _ask_juror(ROLE_SKEPTIC, claim, evidence)
    return _pack(_majority(v1, v2, v3), v1, v2, v3)


def _make_validator(claim, evidence_url):
    # Returns a validator closure capturing the same claim/evidence the
    # leader judged (closures are the documented pattern — PromptGuard,
    # fact-checking tutorial — because validator_fn runs sandboxed and
    # must not depend on module-level globals set by outer code).
    def validate(leaders_res):
        # Accept iff the majority matches AND at least 2 of 3 votes match.
        # One flipped juror vote is tolerated; a different majority is not.
        if not isinstance(leaders_res, gl.vm.Return):
            return False
        packed = leaders_res.calldata
        try:
            lm, lv1, lv2, lv3 = _unpack(packed)
        except Exception:
            return False
        mine = _panel_judge(claim, evidence_url)
        mm, mv1, mv2, mv3 = _unpack(mine)
        if mm != lm:
            return False
        matches = 0
        if mv1 == lv1:
            matches += 1
        if mv2 == lv2:
            matches += 1
        if mv3 == lv3:
            matches += 1
        return matches >= 2

    return validate


class Contract(gl.contract.Contract):
    last_verdict: gl.bigint
    record_count: gl.bigint
    supported_count: gl.bigint
    refuted_count: gl.bigint
    last_v1: gl.bigint
    last_v2: gl.bigint
    last_v3: gl.bigint
    dissent_count: gl.bigint
    unanimous_count: gl.bigint
    records: TreeMap[str, str]

    def __init__(self):
        def judge_panel():
            return _panel_judge(DEFAULT_CLAIM, DEFAULT_EVIDENCE)

        packed = gl.vm.run_nondet(
            judge_panel,
            _make_validator(DEFAULT_CLAIM, DEFAULT_EVIDENCE),
        )
        majority, v1, v2, v3 = _unpack(packed)
        self.last_verdict = majority
        self.last_v1 = v1
        self.last_v2 = v2
        self.last_v3 = v3
        self.record_count = 1
        self.records["1"] = str(majority) + "," + str(v1) + "," + str(v2) + "," + str(v3)
        if majority == 1:
            self.supported_count = 1
            self.refuted_count = 0
        elif majority == 2:
            self.supported_count = 0
            self.refuted_count = 1
        else:
            self.supported_count = 0
            self.refuted_count = 0
        if v1 == v2 and v2 == v3:
            self.unanimous_count = 1
            self.dissent_count = 0
        else:
            self.unanimous_count = 0
            self.dissent_count = 1

    @gl.public.write
    def adjudicate(self, claim: str, evidence_url: str) -> None:
        def judge_panel():
            return _panel_judge(claim, evidence_url)

        packed = gl.vm.run_nondet(
            judge_panel,
            _make_validator(claim, evidence_url),
        )
        majority, v1, v2, v3 = _unpack(packed)
        self.last_verdict = majority
        self.last_v1 = v1
        self.last_v2 = v2
        self.last_v3 = v3
        self.record_count += 1
        self.records[str(self.record_count)] = (
            str(majority) + "," + str(v1) + "," + str(v2) + "," + str(v3)
        )
        if majority == 1:
            self.supported_count += 1
        elif majority == 2:
            self.refuted_count += 1
        if v1 == v2 and v2 == v3:
            self.unanimous_count += 1
        else:
            self.dissent_count += 1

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

    @gl.public.view
    def get_last_v1(self) -> gl.bigint:
        return self.last_v1

    @gl.public.view
    def get_last_v2(self) -> gl.bigint:
        return self.last_v2

    @gl.public.view
    def get_last_v3(self) -> gl.bigint:
        return self.last_v3

    @gl.public.view
    def get_dissent_count(self) -> gl.bigint:
        return self.dissent_count

    @gl.public.view
    def get_unanimous_count(self) -> gl.bigint:
        return self.unanimous_count

    @gl.public.view
    def get_record(self, record_id: str) -> str:
        # TreeMap.__getitem__ raises KeyError on a missing key
        # (sdk.genlayer.com: "__getitem__ ... Raises: KeyError – when key
        # is not found"), so a direct self.records[record_id] would make
        # this view ERROR instead of returning "" for an unknown id.
        # .get(key, "") is the documented pattern (docs: get_name uses
        # self.names.get(key, "")) and matches this contract's interface
        # ("majority,v1,v2,v3" or "" if absent).
        return self.records.get(record_id, "")
