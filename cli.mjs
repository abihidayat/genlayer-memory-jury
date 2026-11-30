// MemoryJury CLI v2 — the reproducible interface for the Internet Court x
// Collective Memory demo integration (GenLayer Studionet, chain 61999).
//
// v2 "PanelJury" (Milestone, type 47): the single-judge v1 is replaced by
// a panel of 3 jurors (STRICT / CONTEXT / SKEPTIC) whose 2-of-3 majority
// is the verdict. The v1 views (get_last_verdict, get_record_count,
// get_supported_count, get_refuted_count, is_supported) still work, and
// the panel adds per-juror votes, dissent/unanimous counters and an
// on-chain record trail (get_record).
//
// Setup: npm install   (installs genlayer-js + viem)
// Key:   set MEMORY_JURY_KEY to a file holding your deployer private key,
//        or pass --key <path>. The key is never printed.
//
// Usage:
//   node cli.mjs verdict [--contract <address>]       (v1 views + panel split when available)
//   node cli.mjs panel [--contract <address>]         (panel split + last 5 records)
//   node cli.mjs adjudicate "<claim>" "<evidence_url>" [--contract <address>] [--key <path>]
//   node cli.mjs demo [--key <path>]                  (runs the false-record demo: Great Wall in Egypt)
//
// Default contract is the v2 PanelJury deployment on Studionet. It is NOT
// deployed yet — until then, always pass --contract (e.g. the v1 contract
// below for read-only checks; panel views will report as unavailable on v1).
// Anyone can point --contract at their own deployment and re-run the same demo.
import { createClient, createAccount, chains } from "genlayer-js";
import { TransactionStatus } from "genlayer-js/types";
import { readFileSync } from "fs";

// v2 PanelJury contract (deployed 30 Nov 2026)
const DEFAULT_CONTRACT = "0xD6c810cCffFf605CE134aE65CF7A71D82b1E296C";
const V1_CONTRACT = "0xfe768d82fDd5F20C0F4126c94dd4cf86D45b36aF";
const VERDICTS = ["PENDING", "SUPPORTED", "REFUTED", "INCONCLUSIVE"];
const JURORS = ["STRICT", "CONTEXT", "SKEPTIC"];

function arg(name, fallback = null) {
  const i = process.argv.indexOf(name);
  return i >= 0 && process.argv[i + 1] ? process.argv[i + 1] : fallback;
}

function accountFromKey() {
  const keyPath = arg("--key") || process.env.MEMORY_JURY_KEY;
  if (!keyPath) {
    console.error("No key: pass --key <path> or set MEMORY_JURY_KEY.");
    process.exit(2);
  }
  const hex = readFileSync(keyPath, "utf8").trim().replace(/^0x/, "");
  return createAccount("0x" + hex);
}

function requireContract(contract) {
  if (!contract || contract.toLowerCase() === "0x0000000000000000000000000000000000000000") {
    console.error("No v2 contract deployed yet. Pass --contract <address> (e.g. the v1 contract");
    console.error(`  ${V1_CONTRACT} for read-only checks).`);
    process.exit(2);
  }
  return contract;
}

// A read that fails (e.g. a v2-only view called on the v1 contract)
// returns null instead of crashing the whole command.
async function tryRead(client, contract, functionName, args = []) {
  try {
    return await client.readContract({ address: contract, functionName, args });
  } catch {
    return null;
  }
}

function fmtVote(code) {
  return `${code} (${VERDICTS[code] ?? "?"})`;
}

async function readPanel(client, contract) {
  const v1 = await tryRead(client, contract, "get_last_v1");
  const v2 = await tryRead(client, contract, "get_last_v2");
  const v3 = await tryRead(client, contract, "get_last_v3");
  const dissent = await tryRead(client, contract, "get_dissent_count");
  const unanimous = await tryRead(client, contract, "get_unanimous_count");
  if (v1 === null && v2 === null && v3 === null && dissent === null && unanimous === null) {
    return null; // not a panel contract (e.g. v1)
  }
  return {
    votes: [v1 === null ? null : Number(v1), v2 === null ? null : Number(v2), v3 === null ? null : Number(v3)],
    dissent: dissent === null ? null : Number(dissent),
    unanimous: unanimous === null ? null : Number(unanimous),
  };
}

function printPanelSplit(panel) {
  if (!panel) {
    console.log("panel split: (not available on this contract — v1 has a single judge, no panel views)");
    return;
  }
  const split = JURORS.map((name, i) =>
    panel.votes[i] === null ? `${name}: ?` : `${name}: ${fmtVote(panel.votes[i])}`
  ).join(" | ");
  console.log(`panel split: ${split}`);
  const d = panel.dissent === null ? "?" : panel.dissent;
  const u = panel.unanimous === null ? "?" : panel.unanimous;
  console.log(`dissent: ${d} record(s) | unanimous: ${u} record(s)`);
}

async function verdict(contract) {
  const client = createClient({ chain: chains.studionet });
  const v = Number(await client.readContract({ address: contract, functionName: "get_last_verdict", args: [] }));
  const n = Number(await client.readContract({ address: contract, functionName: "get_record_count", args: [] }));
  const s = Number(await client.readContract({ address: contract, functionName: "get_supported_count", args: [] }));
  const r = Number(await client.readContract({ address: contract, functionName: "get_refuted_count", args: [] }));
  const ok = await client.readContract({ address: contract, functionName: "is_supported", args: [] });
  console.log(`contract: ${contract}`);
  console.log(`records judged: ${n} | supported: ${s} | refuted: ${r}`);
  console.log(`last verdict: ${v} (${VERDICTS[v] ?? "?"}) | is_supported: ${ok}`);
  const panel = await readPanel(client, contract);
  printPanelSplit(panel);
  return { client, n, panel };
}

async function panel(contract) {
  const { client, n } = await verdict(contract);
  if (n === 0) {
    console.log("no records yet.");
    return;
  }
  const from = Math.max(1, n - 4);
  console.log(`last ${n - from + 1} record(s) (id: majority,v1,v2,v3):`);
  for (let id = n; id >= from; id--) {
    const rec = await tryRead(client, contract, "get_record", [String(id)]);
    if (rec === null || rec === "") {
      console.log(`  #${id}: (record view not available on this contract)`);
      continue;
    }
    const [maj, j1, j2, j3] = rec.split(",").map((x) => Number(x));
    const votes = JURORS.map((name, i) => `${name}: ${VERDICTS[[j1, j2, j3][i]] ?? "?"}`).join(", ");
    const splitNote = j1 === j2 && j2 === j3 ? "unanimous" : "dissent";
    console.log(`  #${id}: majority ${VERDICTS[maj] ?? "?"} — ${votes} (${splitNote})`);
  }
}

async function adjudicate(contract, claim, url) {
  const account = accountFromKey();
  const client = createClient({ chain: chains.studionet, account });
  console.log(`caller: ${account.address}`);
  console.log(`claim: ${claim}`);
  console.log(`evidence: ${url}`);
  const est = await client.estimateTransactionFees();
  const hash = await client.writeContract({
    address: contract, functionName: "adjudicate", args: [claim, url],
    fees: { distribution: est.distribution, feeValue: est.feeValue },
  });
  console.log("tx hash:", hash);
  const receipt = await client.waitForTransactionReceipt({ hash, status: TransactionStatus.ACCEPTED, retries: 300 });
  const exec = receipt?.consensus_data?.leader_receipt?.[0]?.execution_result;
  console.log("execution_result:", exec);
  if (exec !== "SUCCESS") process.exit(1);
  await verdict(contract);
}

const cmd = process.argv[2];
const contract = arg("--contract") || DEFAULT_CONTRACT;
if (cmd === "verdict") {
  requireContract(contract);
  await verdict(contract);
} else if (cmd === "panel") {
  requireContract(contract);
  await panel(contract);
} else if (cmd === "adjudicate") {
  requireContract(contract);
  const [claim, url] = process.argv.slice(3).filter((a) => !a.startsWith("--"));
  if (!claim || !url) { console.error('Usage: node cli.mjs adjudicate "<claim>" "<evidence_url>"'); process.exit(2); }
  await adjudicate(contract, claim, url);
} else if (cmd === "demo") {
  requireContract(contract);
  await adjudicate(contract, "The Great Wall of China is located in Egypt.", "https://en.wikipedia.org/wiki/Great_Wall_of_China");
} else {
  console.error("Usage: node cli.mjs <verdict|panel|adjudicate|demo> [--contract <address>] [--key <path>]");
  process.exit(2);
}
