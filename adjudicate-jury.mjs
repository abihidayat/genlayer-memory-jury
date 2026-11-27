// Call adjudicate(claim, evidence_url) on MemoryJury with the W2 key.
// Usage: node adjudicate-jury.mjs <contract-address> "<claim>" "<evidence_url>" <out-prefix>
// Never prints keys. Writes receipt JSON.
import { createClient, createAccount, chains } from "genlayer-js";
import { TransactionStatus } from "genlayer-js/types";
import { readFileSync, writeFileSync } from "fs";
const [address, claim, evidenceUrl, outPrefix] = process.argv.slice(2);
const hex = readFileSync("/home/hatch/.hotwallet/eoa-sparring.key", "utf8").trim().replace(/^0x/, "");
const account = createAccount("0x" + hex);
if (account.address.toLowerCase() !== "0xe24d5ecf8900d52da853628ad10b1afef880adf4") {
  console.error("ADDRESS MISMATCH — abort. derived:", account.address);
  process.exit(2);
}
const chain = chains.studionet;
const client = createClient({ chain, account });
console.log("caller:", account.address, "| contract:", address);
console.log("claim:", claim);
console.log("evidence:", evidenceUrl);
console.log("estimating fees...");
const est = await client.estimateTransactionFees();
const hash = await client.writeContract({
  address, functionName: "adjudicate", args: [claim, evidenceUrl],
  fees: { distribution: est.distribution, feeValue: est.feeValue },
});
console.log("tx hash:", hash);
const receipt = await client.waitForTransactionReceipt({ hash, status: TransactionStatus.ACCEPTED, retries: 300 });
const execResult = receipt?.consensus_data?.leader_receipt?.[0]?.execution_result;
console.log("receipt status:", receipt?.status);
console.log("execution_result:", execResult);
writeFileSync(`${outPrefix}.receipt.json`, JSON.stringify(receipt, (k, v) => typeof v === "bigint" ? v.toString() : v, 2));
console.log("receipt saved to:", `${outPrefix}.receipt.json`);
if (execResult !== "SUCCESS") { console.error("CALL NOT SUCCESSFUL"); process.exit(1); }
console.log("ADJUDICATE SUCCESS");
