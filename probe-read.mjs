// Read get_flags() from the probe contract.
import { createClient, chains } from "genlayer-js";
const address = process.argv[2];
const client = createClient({ chain: chains.studionet });
const flags = Number(await client.readContract({ address, functionName: "get_flags", args: [] }));
const names = ["run_nondet","run_nondet_unsafe","run_nondet_default","spawn_sandbox","strict_eq","prompt_comparative","prompt_non_comparative","exec_prompt","Return","UserError"];
console.log("flags:", flags);
names.forEach((n, i) => console.log(`${(flags >> i) & 1 ? "YES" : "no "}  ${n}`));
