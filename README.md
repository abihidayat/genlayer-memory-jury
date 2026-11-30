# MemoryJury — an Internet Court jury for Collective Memory records

A GenLayer Intelligent Contract that judges disputed first-person records,
built for the **Internet Court: Partner Demo Lab** mission (GenLayer Builders
Working Group).

**Partner: Collective Memory** — a community-staked layer of geo- and
time-stamped first-person records of real-world events. Its most important
records are also its most contested. This contract is the GenLayer jury for
that layer: anyone submits a record (a claim + a public evidence URL) and a
panel of GenLayer validators fetches the evidence, judges whether it
supports the record, and records the verdict on-chain.

This is Internet Court's own published live use case #3, "Adjudicating a
disputed memory" (internetcourt.org/blog/internet-court-use-cases): *"A panel
of independent AI validators, run by GenLayer, weighs the conflicting
records and produces a neutral, auditable ruling on which memories hold up
as evidence."*

## Why GenLayer is essential, not decorative

Judging whether evidence supports a claim is subjective — no plain smart
contract can do it. The verdict comes from LLM validators reaching consensus
through the equivalence principle. Exact LLM prose can never reach
consensus, so — like a price band — the verdict is coarse-grained: one word
(`SUPPORTED` / `REFUTED` / `INCONCLUSIVE`) mapped to a small integer code.
Validators must agree on the code, not on the wording.

---

## v1 — ACCEPTED submission (type 41, submission `a859f136`)

v1 judged every record with ONE LLM call + `strict_eq`. It is **frozen**:
no upgrader was registered in its `__init__`, so v1 cannot be upgraded in
place — v2 is a new deployment with a new address and counters starting
at 0. State is NOT migrated; this milestone documents the v1 → v2 delta.

### Live deployment v1 (Studionet, chain 61999, wallet W2)

| Item | Value |
|---|---|
| Contract | `0xfe768d82fDd5F20C0F4126c94dd4cf86D45b36aF` |
| Deploy tx | `0x9e88c9879fd9c44c6c576bf57be74af9e406dcb05b8f9a4590f5d731d1ec8ce6` (SUCCESS) |
| Explorer | https://explorer-studio.genlayer.com/address/0xfe768d82fDd5F20C0F4126c94dd4cf86D45b36aF |
| Studio | https://studio.genlayer.com/?import-contract=0xfe768d82fDd5F20C0F4126c94dd4cf86D45b36aF |
| Deployer (W2) | `0xe24D5eCf8900D52DA853628AD10B1Afef880aDf4` |
| Submission | type 41 (Projects), id `a859f136` — **ACCEPTED** 29 Nov 2026 22:19 UTC (200 frozen global points; portal shows 4.000 PTS = 200 × multiplier 20) |

### Verified live verdicts (v1)

| # | Record | Evidence | Verdict | Tx |
|---|---|---|---|---|
| 1 | "The Eiffel Tower is located in Paris, France." | en.wikipedia.org/wiki/Eiffel_Tower | **SUPPORTED (1)** | deploy tx above (constructor judges the default record) |
| 2 | "The Great Wall of China is located in Egypt." | en.wikipedia.org/wiki/Great_Wall_of_China | **REFUTED (2)** | `0x135da7c641c303aad5c548abf58c55044cac59b1a9bf76ef139ab00f6520f4e1` (SUCCESS) |

State after record 2: `get_record_count() = 2`, `get_supported_count() = 1`,
`get_refuted_count() = 1`, `is_supported() = false`.

### The contract v1 — `memory_jury.py`

GenLayer v0.4.0 API (`gl.contract.Contract`, `gl.nondet.web.render`,
`gl.nondet.exec_prompt`, `gl.eq_principle.strict_eq`). Storage holds only
`gl.bigint` scalars (verdict codes + counters); claim text and evidence URLs
travel as transaction calldata, so they stay visible on the explorer.

- `__init__()` — judges the default record (Eiffel Tower / Paris) at deploy.
- `adjudicate(claim: str, evidence_url: str)` — judges any new record.
- `get_last_verdict() -> int` — 0 PENDING, 1 SUPPORTED, 2 REFUTED,
  3 INCONCLUSIVE.
- `get_record_count()`, `get_supported_count()`, `get_refuted_count()`,
  `is_supported() -> bool`.

Design notes: the jury prompt forces exactly one verdict word; the evidence
page is truncated to 4,000 chars to keep the prompt small; a verdict the
jury cannot parse defaults to INCONCLUSIVE (3), never to a false positive.

### v1 limitations (honest — and why v2 exists)

- The jury trusts the evidence URL: a page that itself states a falsehood
  can mislead the verdict. It judges *support by the cited evidence*, not
  ground truth.
- **One-word consensus is strict: if validators disagree on the verdict word,
  the transaction reverts and must be retried** — the same boundary-revert
  trade-off as any consensus-on-AI-output design. This is the failure mode
  v2 is built to fix.
- No per-record audit trail: v1 stores only counters, so a past verdict's
  reasoning cannot be inspected on-chain.
- No staking/slashing in this demo: it is the adjudication primitive, not
  the full Collective Memory staking layer.
- Studionet only (testnet). No mainnet, no real funds.

### v1 demo video

`memory-jury-demo.mp4` (in the v1 folder `~/workspace/genlayer/internet-court/`) —
37 seconds, 1280x720. Shows the problem, the three-step flow, both live
verdicts with their transaction hashes, and the reproduce commands. All
three logos appear on the title and closing cards: Internet Court, GenLayer,
Collective Memory (official logos from internetcourt.org and genlayer.com).

---

## v2 — "PanelJury" (Milestone, type 47)

v2 is a **new contract, not a repackage of v1**: the single judge is
replaced by a **panel of three jurors** inside one nondeterministic block,
and the 2-of-3 majority is the verdict.

### Panel design

| Juror | Role | Prompt stance |
|---|---|---|
| v1 — STRICT | Literalist | Only what the evidence page EXPLICITLY states counts; anything added, implied, or assumed → REFUTED; missing/unclear page → INCONCLUSIVE. |
| v2 — CONTEXT | Contextual | The page as a whole, including context and reasonable implication; SUPPORTED if the page as a whole backs the claim. |
| v3 — SKEPTIC | Skeptical | Actively hunts contradictions, qualifiers, exceptions, gaps; REFUTED on a real contradiction or material gap, SUPPORTED only if the claim survives scrutiny. |

- **One nondet block per adjudication, not three `strict_eq` blocks**
  (3× `strict_eq` would cube the failure probability: p³).
- `leader_fn` fetches the evidence page ONCE, runs the 3 role prompts with
  `response_format="json"`, packs `(majority, v1, v2, v3)` into one int
  (`majority + v1*10 + v2*100 + v3*1000`).
- `validator_fn` re-runs the same panel and **accepts iff the majority
  matches AND at least 2 of 3 individual votes match** — so ONE dissenting
  juror (or one flipped vote) no longer kills the adjudication.
- A malformed juror answer degrades to INCONCLUSIVE (3) for that juror
  only — it never raises inside the block, so one broken juror cannot kill
  the whole panel.
- Tie 1-1-1 (all three jurors disagree) → INCONCLUSIVE (3).
- Per-juror votes are stored on-chain (transparency — dissent is now
  visible, not hidden), every panel decision is recorded in an on-chain
  audit trail (`records` TreeMap), and dissent/unanimous counters track
  panel health.

### Delta vs v1

| Aspect | v1 | v2 PanelJury |
|---|---|---|
| Judges | 1 LLM call | 3 role prompts (STRICT / CONTEXT / SKEPTIC) |
| Consensus | `strict_eq` on one verdict word | `run_nondet`, majority + ≥2/3 vote match |
| 1 validator disagreement | tx reverts / rotates | tolerated (majority stands) |
| Per-juror votes | not stored | `get_last_v1/v2/v3`, `get_record` |
| Audit trail | counters only | `records` TreeMap, `get_record(id)` → `"majority,v1,v2,v3"` |
| Panel health | — | `get_dissent_count` / `get_unanimous_count` |
| Interface | v1 views | v1 views UNCHANGED + new panel views |
| Deployment | `0xfe76…36aF` (frozen) | `0xD6c8…296C` (live, see table below) |

### Honest limits (v2)

- The three roles run on the same model on the same node: the panel
  diversifies PROMPTS, not models or nodes. Do not claim full juror
  independence.
- The jury still trusts the cited evidence page (support by the cited
  evidence, not ground truth).
- v1 is FROZEN, so v2 starts with counters at 0; state is NOT migrated.
- Studionet only (testnet). No mainnet, no real funds.

### Contract v2 — `memory_jury_panel.py`

Same GenLayer v0.4.0 API as v1. Interface (do not change without
coordinator approval):

- **v1 views (compatible):** `get_last_verdict`, `get_record_count`,
  `get_supported_count`, `get_refuted_count` → bigint; `is_supported` → bool.
- **New views:** `get_last_v1` / `get_last_v2` / `get_last_v3` → bigint
  (juror vote: 1 SUPPORTED / 2 REFUTED / 3 INCONCLUSIVE);
  `get_dissent_count` / `get_unanimous_count` → bigint;
  `get_record(record_id: str)` → str, `"majority,v1,v2,v3"` or `""` if absent.
- **Write:** `adjudicate(claim: str, evidence_url: str)` — same signature as v1.
- `__init__()` judges the default record (Eiffel Tower / Paris) with the
  panel at deploy, so record #1 exists from the start.

**Fix applied to the coordinator's draft (30 Nov 2026, builder):**
`get_record` used `self.records[record_id]` — `TreeMap.__getitem__`
raises `KeyError` on a missing key (GenLayer SDK reference), so the view
would ERROR instead of returning `""` for an unknown id. Changed to
`self.records.get(record_id, "")`, the documented pattern
(docs: `get_name` uses `self.names.get(key, "")`). View-only change;
consensus logic untouched.

**TreeMap import — resolved at deploy (30 Nov 2026, coordinator):**
the bare `TreeMap[str, str]` annotation was rejected at deploy
(NameError), and `gl.TreeMap[str, str]` was also rejected
(AttributeError: module 'genlayer' has no attribute 'TreeMap').
The working import on the pinned v0.4.0 runner is
`from genlayer.storage import TreeMap` (proven by a live contract with
the same Depends hash). The annotation stays bare `TreeMap[str, str]`
with that import.

**Consensus call — resolved at deploy (30 Nov 2026, coordinator):**
`gl.vm.run_nondet_unsafe` does NOT exist on the pinned v0.4.0 runner
(AttributeError, deploy tx `0x536e…f798b`). Verified by an on-chain
probe (`probe_api.py`, `0x88A48433ac7EAFA708a83d57F0d71709719b4Dec`,
`get_flags()` = 1021): `gl.vm.run_nondet` EXISTS and is the correct
generic leader/validator call on v0.4.0; `run_nondet_default`,
`spawn_sandbox`, `strict_eq`, `prompt_comparative`,
`prompt_non_comparative`, `exec_prompt`, `Return`, `UserError` all exist.
The contract now uses `gl.vm.run_nondet(leader_fn, validator_fn)`.

### Deployment v2 (Studionet, chain 61999, wallet W2)

| Item | Value |
|---|---|
| Contract | `0xD6c810cCffFf605CE134aE65CF7A71D82b1E296C` |
| Deploy tx | `0x277caeafc9cfb23036d2fa64ab83a7a872f833805aba7e7de7f1e048228c6778` |
| Explorer | https://explorer-studio.genlayer.com/address/0xD6c810cCffFf605CE134aE65CF7A71D82b1E296C |
| Studio | https://studio.genlayer.com/?import-contract=0xD6c810cCffFf605CE134aE65CF7A71D82b1E296C |
| Deployer (W2) | `0xe24D5eCf8900D52DA853628AD10B1Afef880aDf4` |
| Submission | Milestone type 47 — draft; NOT submitted |

Deploy with `node deploy-panel.mjs <keyfile> studionet 0xe24D5eCf8900D52DA853628AD10B1Afef880aDf4 <out-prefix>`
(coordinator runs the deploy; this staging folder only holds the scripts).

---

## Reproduce it — `cli.mjs`

```bash
npm install
node cli.mjs verdict --contract 0x…               # v1 views + panel split (no key)
node cli.mjs panel --contract 0x…                 # verdict + 3-juror split + last 5 records
node cli.mjs adjudicate "Your claim here" "https://evidence-url" --key /path/to/key --contract 0x…
node cli.mjs demo --key /path/to/key --contract 0x…   # re-runs the false-record demo
```

- `--contract <address>` points the CLI at any deployment. The default
  contract is now the v2 deployment
  (`0xD6c810cCffFf605CE134aE65CF7A71D82b1E296C`); the v1 contract
  (`0xfe768d82fDd5F20C0F4126c94dd4cf86D45b36aF`) works for read-only checks,
  with panel views reported as unavailable (expected — v1 has no panel).
- `verdict` and `panel` never need a key. `adjudicate` / `demo` need
  `--key <path>` or `MEMORY_JURY_KEY`; the key is never printed.
- Deploys are gasless on Studionet (the fee is covered by the Studio fee
  policy — see `deploy-panel.mjs` / `deploy-jury.mjs`).

## Frontend dashboard — `index.html` + `app.js`

Static page, no build step: open `index.html` in a browser (serve the
folder over HTTP, e.g. `python3 -m http.server`, so the ES-module import
works). It reads live contract state via `genlayer-js` 2.1.0 from the
jsDelivr `+esm` CDN bundle
(`https://cdn.jsdelivr.net/npm/genlayer-js@2.1.0/+esm` — the `+esm`
endpoint rewrites the package's bare `viem` imports to CDN URLs; a plain
`dist/index.js` import would fail on the bare specifier in a browser).

- Contract address is configurable: `?contract=0x…` in the URL, or the
  input field + Load button; a "Load v1 contract" button is included.
- Shows: last verdict + 3-juror split (STRICT/CONTEXT/SKEPTIC), counters
  (records / supported / refuted), dissent vs unanimous, and the record
  history table (`get_record` 1..record_count, newest first, max 50 rows).
- **Read-only: there is NO private-key input anywhere in the frontend,
  and the page never signs anything.** Writing (`adjudicate`) is done
  from the CLI — the "Try it" section on the page says so and shows the
  exact commands.
- On a v1 contract the panel fields honestly report "not available"
  instead of inventing values.

## Files

| File | What it is |
|---|---|
| `memory_jury_panel.py` | The v2 PanelJury Intelligent Contract |
| `memory_jury.py` | The v1 contract (frozen, kept for reference) |
| `cli.mjs` | CLI v2 (verdict / panel / adjudicate / demo) |
| `deploy-panel.mjs` | v2 deploy script (genlayer-js, Studionet) |
| `deploy-jury.mjs` | v1 deploy script (kept for reference) |
| `call-jury.mjs`, `adjudicate-jury.mjs` | Low-level v1 deploy/verify helpers |
| `index.html`, `app.js` | Read-only dashboard (no build step) |
| `package.json` | `genlayer-js` + `viem` (v2.0.0) |

## Links

- Internet Court: https://www.internetcourt.org/
- Internet Court use cases (this integration = case #3):
  https://www.internetcourt.org/blog/internet-court-use-cases
- Collective Memory: https://collectivememory.ai/
- GenLayer docs: https://docs.genlayer.com/
- GenLayer portal (W2: riderr, GitHub abihidayat): https://portal.genlayer.foundation/
- Repo: https://github.com/abihidayat/genlayer-memory-jury (main = v1; v2 goes to the `panel-v2` branch + PR per the coordinator's plan — branch/push is a coordinator step, not done from staging).

## Live state (30 Nov 2026, after deploy + demo)

- v2 contract `0xD6c810cCffFf605CE134aE65CF7A71D82b1E296C`, deploy tx
  `0x277caeafc9cfb23036d2fa64ab83a7a872f833805aba7e7de7f1e048228c6778`
  (47,8s — constructor panel ran live consensus).
- Record #1 (constructor, Eiffel Tower/Paris): 3-0 SUPPORTED, unanimous.
- Record #2 (demo adjudication, Great Wall/Egypt vs Wikipedia):
  3-0 REFUTED, unanimous — tx
  `0xf72f6b827ea91bb335da6b61982f3ccecd61743a6b755c914b599f7202206c1c`
  (38s). State after: 2 records, 1 SUPPORTED / 1 REFUTED,
  dissent 0, unanimous 2.
- Record #3 (ambiguous test, "Coffee was first discovered in Ethiopia."
  vs Wikipedia): majority INCONCLUSIVE, split 2-1 DISSENT — STRICT REFUTED,
  CONTEXT + SKEPTIC INCONCLUSIVE — tx
  `0xfd02c88efb4dff9945943da3fb4878e0cf7b5788d073922e327c73f36c171123`
  (137,9s). State after: 3 records, 1 SUPPORTED / 1 REFUTED,
  dissent 1, unanimous 2. This is the first real dissent on-chain:
  the panel does not rubber-stamp unanimous verdicts, and the
  validator still accepted it (majority matched + 2/3 votes matched).
- Demo video v2: `memory-jury-panel-v2-demo.mp4` (37,1s, 1280x720,
  H.264, 6,7 MB) — 7 scenes, PIL frames + ffmpeg slow-zoom
  (`render_frames_v2.py` + `encode_video_v2.py`), same recipe as v1.
  NOT yet uploaded to YouTube (parent/browser step).

## Still TBD

- Upload demo video v2 to YouTube (parent/browser step).
- Push `panel-v2` branch to abihidayat/genlayer-memory-jury + open PR
  (parent/browser step).
- Milestone type-47 submission packet — see
  `~/workspace/genlayer/submission-packet-w2-milestone-memoryjury.md`
  (draft written; submit via portal = parent/browser step).
