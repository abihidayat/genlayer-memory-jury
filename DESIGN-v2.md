# MemoryJury v2 "PanelJury" — design + delta vs accepted v1

Milestone (type 47) on MemoryJury W2, submission `a859f136` (type 41
Projects, ACCEPTED 29 Nov 2026 22:19 UTC, frozen_global_points 200,
portal shows 4.000 PTS = 200 x multiplier 20).

## Accepted v1 — what it is (frozen, do not touch)

- Contract (Studionet 61999): `0xfe768d82fDd5F20C0F4126c94dd4cf86D45b36aF`
- One LLM call + `gl.eq_principle.strict_eq` per adjudication.
- Live state (verified 30 Nov): 2 records judged (1 SUPPORTED, 1 REFUTED).
- Admitted limitation (README): if validators disagree on the one
  verdict word, the transaction cannot reach consensus (leader rotates,
  then the tx goes undetermined). Docs confirm: "Never use
  `gl.eq_principle.strict_eq()` for LLM calls."
- Repo: https://github.com/abihidayat/genlayer-memory-jury (main)
- CLI-only interface (no web frontend — rubric Frontend/UX scored 0).

## v2 delta — what is NEW (this milestone)

### 1. Panel jury: 3 jurors + 2-of-3 majority (major contract functionality)

- Three juror roles, three different prompts over the SAME evidence slice
  (page fetched once per node, truncated to 4.000 chars):
  - STRICT (literalist): only what the page EXPLICITLY states counts.
  - CONTEXT (contextualist): the page as a whole, including reasonable
    implication.
  - SKEPTIC: actively hunts contradictions, qualifiers, material gaps.
- ONE `gl.vm.run_nondet` block per adjudication (NOT 3x strict_eq
  — that would cube the failure probability to p^3 and defeat the point).
- Majority computed deterministically inside the block; the block returns
  one packed int: `majority + v1*10 + v2*100 + v3*1000`.
- Validator re-runs all three jurors and accepts iff (a) the majority
  matches AND (b) at least 2 of 3 individual votes match. One flipped
  juror vote is tolerated (Preflight precedent: accept on >=80% match).
- Malformed juror answer degrades to INCONCLUSIVE (3) for that juror
  only — it never raises inside the block. Tie 1-1-1 -> INCONCLUSIVE.
- Per-juror votes stored on-chain: `get_last_v1/v2/v3`,
  `get_dissent_count`, `get_unanimous_count`.

### 2. On-chain audit trail (real state)

- `records: TreeMap[str, str]` — every panel decision recorded as
  `"majority,v1,v2,v3"` under its record id. Readable via
  `get_record(record_id)`. Every verdict is inspectable after the fact.

### 3. Real web frontend (closes the rubric Frontend/UX gap)

- Static dashboard (`index.html` + `app.js`, no build step) wired to the
  panel contract via genlayer-js: live verdict + per-juror split,
  dissent vs unanimous, full record history from the TreeMap.
- Read-only (no private keys anywhere); writes go through the CLI.
- v1 was CLI-only, so Frontend/UX could score 0. This is the second
  scored improvement, not a cosmetic add-on.

### 4. CLI extended

- `node cli.mjs panel` — full split + dissent stats + last 5 records.
- `verdict` now also shows the panel split.
- `adjudicate` / `demo` unchanged in signature, targeting the v2 contract.

### 5. New deployment (v1 is frozen)

- v1 registered no upgrader in `__init__`, so it is frozen (GenLayer
  upgradability docs: locked slots with no upgraders = irreversible).
- v2 = NEW contract address on Studionet, counters restart at 0.
  The submission documents this explicitly; no state is migrated.
- v1 stays live as the accepted reference deployment.

## What v2 does NOT claim (honest limits)

- The three roles run on the same model on the same node: the panel
  diversifies PROMPTS, not models or nodes. No claim of full juror
  independence.
- The jury still trusts the cited evidence page (support by the cited
  evidence, not ground truth).
- ~3x LLM calls per node per adjudication (~15 LLM calls + 5 page
  renders per tx across 5 validators); wall-time to be measured live.

## Files (staging: ~/workspace/genlayer/milestone-memoryjury-w2/)

- `memory_jury_panel.py` — v2 contract (written by coordinator)
- `deploy-panel.mjs` — deploy script for the v2 contract
- `cli.mjs` — extended CLI (panel command)
- `index.html`, `app.js` — dashboard frontend
- `README.md` — v1 history preserved + v2 section
- `package.json` — version 2.0.0

## Deploy notes — pinned-runner API verified live (30 Nov 2026, UTC 08:0x)

The research (docs of OTHER versions) said the panel pattern was
`gl.vm.run_nondet_unsafe` — WRONG for the pinned v0.4.0 runner.
Verified by an on-chain probe contract
(`probe_api.py`, deployed 30 Nov, `0x88A48433ac7EAFA708a83d57F0d71709719b4Dec`,
tx `0x0362582994c1f83d2f82db147d61b9991b93dec28c5e972cbec70763a15b30d7`,
`get_flags()` = 1021):

- `gl.vm.run_nondet` EXISTS — the correct generic leader/validator call
  on v0.4.0. `gl.vm.run_nondet_unsafe` does NOT exist (AttributeError).
- `gl.vm.run_nondet_default`, `gl.vm.spawn_sandbox`, `gl.vm.Return`,
  `gl.vm.UserError` exist. `gl.eq_principle.strict_eq`,
  `prompt_comparative`, `prompt_non_comparative` exist.
  `gl.nondet.exec_prompt` exists.
- `TreeMap` import MUST be `from genlayer.storage import TreeMap`
  (proven by a live contract with the same Depends hash).
  Bare `TreeMap` fails (NameError) and `gl.TreeMap` fails
  (AttributeError: module 'genlayer' has no attribute 'TreeMap').
- Failed deploys before the fix (all gasless, no funds lost):
  - tx `0x8b200fe120a6c8c15d78d90ab874c0422293910cf8cccf9db25561cdb7430f61`
    → `0x5728B3CCe6272777210333443Edc00bDef8b025b` (TreeMap NameError).
  - tx `0x993120e47e54abb34fd68ed3f6318022df7730148b92221e5e870bb4d9199e67`
    → `0x681381804Ce8B0436f84DA2f6C6c86b0EfBfB2E0` (gl.TreeMap AttributeError).
  - tx `0x536ebd282833dd6e2934765a409d3db61b5281d1915adcc558228d4c7caf798b`
    → `0x8594B54Da96b66Da56365eCFBaA076d21905847A`
    (run_nondet_unsafe AttributeError — this is what forced the probe).

## Deployment + demo plan (coordinator, after builder returns)

1. Deploy v2 to Studionet (gasless, W2 key via deploy script).
   Constructor panel-judges the default record (Eiffel Tower/Paris,
   expect 3-0 SUPPORTED).
2. Live adjudications on the v2 contract:
   a. False record (Great Wall/Egypt, expect 3-0 REFUTED).
   b. Ambiguous record (candidate: "Coffee was first discovered in
      Ethiopia." vs Wikipedia — genuinely mixed evidence, may split
      the panel 2-1; report the honest result whatever it is).
3. Record on-chain evidence (contract address, deploy tx, adjudicate
   txs, panel splits, dissent counters).
4. Video demo (<=45s, PIL frames + ffmpeg, v1 recipe): problem ->
   panel (3 jurors) -> live verdicts with tx hashes -> dissent/unanimous
   stats -> reproduce commands.
5. Push `panel-v2` branch to abihidayat/genlayer-memory-jury + open PR
   (parent/browser step) — the PR diff is the milestone's "what changed"
   evidence.
6. Write submission packet
   (~/workspace/genlayer/submission-packet-w2-milestone-memoryjury.md)
   + report to parent (submit via portal = parent/browser step).

## Status (30 Nov 2026, ~08:20 UTC) — steps 1–4 + 6 DONE

- Deploy + 3 live adjudications + video + packet: DONE (see README
  "Live state" and the submission packet for addresses/txs).
- Remaining: step 5 (push `panel-v2` + PR) and the portal submit —
  both parent/browser steps. DO NOT re-deploy the v2 contract.
