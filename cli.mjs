// MemoryJury CLI — the reproducible interface for the Internet Court x
// Collective Memory demo integration (GenLayer Studionet, chain 61999).
//
// Setup: npm install   (installs genlayer-js + viem)
// Key:   set MEMORY_JURY_KEY to a file holding your deployer private key,
//        or pass --key <path>. The key is never printed.
//
// Usage:
//   node cli.mjs verdict [--contract <address>]
//   node cli.mjs adjudicate "<claim>" "<evidence_url>" [--contract <address>] [--key <path>]
//   node cli.mjs deploy [--key <path>]
//   node cli.mjs demo [--key <path>]     (runs the two-record demo: 1 true, 1 false)
//
// Default contract is the W2 deployment on Studionet. Anyone can point
// --contract at their own deployment and re-run the same demo.
import { createClient, createAccount, chains } from "genlayer-js";
import { TransactionStatus } from "genlayer-js/types";
import { readFileSync } from "fs";

const DEFAULT_CONTRACT = "0xfe768d82fDd5F20C0F4126c94dd4cf86D45b36aF";
const VERDICTS = ["PENDING", "SUPPORTED", "REFUTED", "INCONCLUSIVE"];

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
if (cmd === "verdict") await verdict(contract);
else if (cmd === "adjudicate") {
  const [claim, url] = process.argv.slice(3).filter((a) => !a.startsWith("--"));
  if (!claim || !url) { console.error('Usage: node cli.mjs adjudicate "<claim>" "<evidence_url>"'); process.exit(2); }
  await adjudicate(contract, claim, url);
} else if (cmd === "demo") {
  await adjudicate(contract, "The Great Wall of China is located in Egypt.", "https://en.wikipedia.org/wiki/Great_Wall_of_China");
} else {
  console.error("Usage: node cli.mjs <verdict|adjudicate|demo> [--contract <address>] [--key <path>]");
  process.exit(2);
}
