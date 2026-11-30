// MemoryJury v2 "PanelJury" dashboard — read-only frontend (no build step).
//
// Reads live contract state via genlayer-js from the jsDelivr +esm CDN
// bundle (genlayer-js 2.1.0, same version as package.json). The +esm
// endpoint rewrites the package's bare "viem" imports to CDN URLs, which
// is what makes the browser import work — a plain
// cdn.jsdelivr.net/npm/genlayer-js@2.1.0/dist/index.js import would fail
// on the bare specifier.
//
// Read-only: there is NO private-key input anywhere in this frontend.
// Writing (adjudicate) is done from the CLI — see the "Try it" section
// on the page. This file never signs anything.
import { createClient, chains } from "https://cdn.jsdelivr.net/npm/genlayer-js@2.1.0/+esm";

export const V1_CONTRACT = "0xfe768d82fDd5F20C0F4126c94dd4cf86D45b36aF";
// v2 PanelJury contract (deployed 30 Nov 2026)
export const V2_CONTRACT = "0xD6c810cCffFf605CE134aE65CF7A71D82b1E296C";
export const ZERO_ADDRESS = "0x0000000000000000000000000000000000000000";
export const VERDICTS = ["PENDING", "SUPPORTED", "REFUTED", "INCONCLUSIVE"];
export const JURORS = ["STRICT", "CONTEXT", "SKEPTIC"];
export const EXPLORER = "https://explorer-studio.genlayer.com/address/";

const client = createClient({ chain: chains.studionet });

// A read that fails (e.g. a v2-only view called on the v1 contract)
// returns null instead of rejecting the whole dashboard load.
export async function tryRead(contract, functionName, args = []) {
  try {
    return await client.readContract({ address: contract, functionName, args });
  } catch (e) {
    console.warn(`read ${functionName} failed:`, e?.message ?? e);
    return null;
  }
}

// Full live state for one contract. Panel fields are null on v1.
export async function loadState(contract) {
  const verdict = await tryRead(contract, "get_last_verdict");
  const count = await tryRead(contract, "get_record_count");
  const supported = await tryRead(contract, "get_supported_count");
  const refuted = await tryRead(contract, "get_refuted_count");
  const isSupported = await tryRead(contract, "is_supported");
  const v1 = await tryRead(contract, "get_last_v1");
  const v2 = await tryRead(contract, "get_last_v2");
  const v3 = await tryRead(contract, "get_last_v3");
  const dissent = await tryRead(contract, "get_dissent_count");
  const unanimous = await tryRead(contract, "get_unanimous_count");

  const panel = (v1 === null && v2 === null && v3 === null && dissent === null && unanimous === null)
    ? null
    : {
        votes: [v1, v2, v3].map((x) => (x === null ? null : Number(x))),
        dissent: dissent === null ? null : Number(dissent),
        unanimous: unanimous === null ? null : Number(unanimous),
      };

  // History: loop get_record 1..record_count, newest first, capped at 50.
  const records = [];
  const n = count === null ? 0 : Number(count);
  for (let id = Math.min(n, 50); id >= 1; id--) {
    const raw = await tryRead(contract, "get_record", [String(id)]);
    if (raw === null || raw === "") continue;
    const [maj, j1, j2, j3] = raw.split(",").map((x) => Number(x));
    records.push({ id, majority: maj, votes: [j1, j2, j3] });
  }

  return {
    contract,
    verdict: verdict === null ? null : Number(verdict),
    count: n,
    supported: supported === null ? null : Number(supported),
    refuted: refuted === null ? null : Number(refuted),
    isSupported: isSupported === null ? null : Boolean(isSupported),
    panel,
    records,
  };
}

export function verdictName(code) {
  return VERDICTS[code] ?? "?";
}

// ---- DOM wiring (only runs when loaded in a browser page) ----
if (typeof document !== "undefined") {
  const $ = (id) => document.getElementById(id);

  function render(state) {
    $("contract-address").textContent = state.contract;
    $("contract-link").href = EXPLORER + state.contract;

    const v = state.verdict;
    $("last-verdict").textContent = v === null ? "—" : `${v} · ${verdictName(v)}`;
    $("last-verdict").dataset.verdict = v === null ? "" : verdictName(v);
    $("is-supported").textContent = state.isSupported === null ? "—" : String(state.isSupported);

    if (state.panel) {
      $("panel-split").innerHTML = JURORS.map((name, i) => {
        const vote = state.panel.votes[i];
        return `<span class="vote">${name}: <b>${vote === null ? "?" : `${vote} · ${verdictName(vote)}`}</b></span>`;
      }).join(" ");
      $("dissent-count").textContent = state.panel.dissent === null ? "—" : String(state.panel.dissent);
      $("unanimous-count").textContent = state.panel.unanimous === null ? "—" : String(state.panel.unanimous);
      $("panel-note").textContent = "";
    } else {
      $("panel-split").innerHTML = `<span class="muted">Panel views are not available on this contract — it is the v1 single-judge deployment. Point the dashboard at the v2 PanelJury contract to see the 3-juror split.</span>`;
      $("dissent-count").textContent = "—";
      $("unanimous-count").textContent = "—";
      $("panel-note").textContent = "v1 contract: no panel data.";
    }

    $("record-count").textContent = String(state.count);
    $("supported-count").textContent = state.supported === null ? "—" : String(state.supported);
    $("refuted-count").textContent = state.refuted === null ? "—" : String(state.refuted);

    const tbody = $("history-body");
    tbody.innerHTML = "";
    if (state.records.length === 0) {
      tbody.innerHTML = `<tr><td colspan="4" class="muted">${state.panel === null ? "No record trail on this contract (v1 stores no per-record votes)." : "No records yet."}</td></tr>`;
    } else {
      for (const rec of state.records) {
        const tr = document.createElement("tr");
        const split = JURORS.map((name, i) => `${name} ${verdictName(rec.votes[i])}`).join(" · ");
        const unan = rec.votes[0] === rec.votes[1] && rec.votes[1] === rec.votes[2];
        tr.innerHTML = `<td>#${rec.id}</td><td>${rec.majority} · ${verdictName(rec.majority)}</td><td>${split}</td><td>${unan ? "unanimous" : "dissent"}</td>`;
        tbody.appendChild(tr);
      }
    }
    $("status").textContent = `Loaded live from Studionet (chain 61999) at ${new Date().toLocaleTimeString()}.`;
  }

  function showError(msg) {
    $("status").textContent = `Error: ${msg}`;
    $("last-verdict").textContent = "—";
  }

  async function load(contract) {
    $("status").textContent = "Loading live state from Studionet…";
    try {
      const state = await loadState(contract);
      if (state.verdict === null && state.count === 0) {
        showError("no readable state at this address — is it a MemoryJury contract on Studionet?");
        return;
      }
      render(state);
    } catch (e) {
      showError(e?.message ?? String(e));
    }
  }

  function currentContract() {
    const params = new URLSearchParams(location.search);
    const q = params.get("contract");
    if (q) return q.trim();
    return V2_CONTRACT;
  }

  $("load-btn").addEventListener("click", () => {
    const addr = $("contract-input").value.trim();
    if (!/^0x[0-9a-fA-F]{40}$/.test(addr)) {
      showError("not a valid 0x address (40 hex chars).");
      return;
    }
    history.replaceState(null, "", `?contract=${addr}`);
    load(addr);
  });
  $("load-v1-btn").addEventListener("click", () => {
    $("contract-input").value = V1_CONTRACT;
    history.replaceState(null, "", `?contract=${V1_CONTRACT}`);
    load(V1_CONTRACT);
  });
  $("refresh-btn").addEventListener("click", () => load($("contract-input").value.trim()));

  const initial = currentContract();
  $("contract-input").value = initial;
  if (initial.toLowerCase() === ZERO_ADDRESS) {
    $("status").textContent = "v2 contract not deployed yet — the address above is a placeholder. Load the v1 contract to see live v1 state, or come back after the v2 deploy.";
    $("last-verdict").textContent = "—";
  } else {
    load(initial);
  }
}
