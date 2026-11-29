// Chạy DApp (chính backend-chain.js mà giao diện dùng) với contract THẬT trên Anvil, không cần MetaMask.
// Thay MetaMask bằng một "ví" EIP-1193 nhỏ chuyển tiếp lệnh tới Anvil: các tài khoản mặc định của Anvil
// đã mở khóa nên Anvil tự ký eth_signTypedData_v4 và eth_sendTransaction.
//
//   anvil --chain-id 31337                                    # cửa sổ khác
//   node tests/e2e_anvil.mjs [--deploy artifact.json] [--rpc http://127.0.0.1:8545]
//
// --deploy: deploy bytecode trước khi chạy (artifact = {"abi": [...], "bytecode": "0x..."}, sinh bằng
//   python -m vyper -f abi,bytecode --evm-version paris ../blockchain/contracts/DeliveryReconciliation.vy
// ). Không có --deploy thì dùng contract đã deploy ở địa chỉ trong js/deployments.js.
// Nên chạy trên Anvil mới bật: các ca dùng deliveryId của S01, S11, S21.
import { readFileSync } from "node:fs";

const argv = process.argv.slice(2);
const opt = (k, d) => { const i = argv.indexOf(k); return i >= 0 ? argv[i + 1] : d; };
const RPC = opt("--rpc", "http://127.0.0.1:8545");

// ---------------------------------------------------------------- ví giả MetaMask
let rpcId = 0;
async function rpc(method, params = []) {
  const res = await fetch(RPC, { method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ jsonrpc: "2.0", id: ++rpcId, method, params }) });
  const j = await res.json();
  if (j.error) { const e = new Error(j.error.message); e.code = j.error.code; e.data = j.error.data; throw e; }
  return j.result;
}
const wallet = {
  current: null,
  async request({ method, params }) {
    if (method === "eth_requestAccounts" || method === "eth_accounts") return this.current ? [this.current] : [];
    if (method === "wallet_switchEthereumChain" || method === "wallet_addEthereumChain") return null;
    return rpc(method, params ?? []);
  },
  on() {},
};
globalThis.window = { ethereum: wallet };
globalThis.location = { search: "?network=anvil" };   // chế độ Anvil như khi mở ?network=anvil

const { ethers } = await import("../vendor/ethers.min.js");
const C = await import("../js/config.js");
const { ChainBackend } = await import("../js/backend-chain.js");
const { DEMO_SCENARIOS } = await import("../js/fixture-demo.js");

let pass = 0, fail = 0;
const ok = (name, cond, extra = "") => {
  if (cond) { pass++; console.log(`  ✔ ${name}`); } else { fail++; console.log(`  ✘ ${name} ${extra}`); }
};

// ---------------------------------------------------------------- deploy (tùy chọn)
const chainId = Number(await rpc("eth_chainId"));
const [deployer, supplier, receiver, stranger] = await rpc("eth_accounts");
console.log(`Anvil ${RPC} · chainId ${chainId} · contract dự kiến ${C.CONTRACT_ADDRESS}`);
if (opt("--deploy")) {
  // nhận JSON {"abi","bytecode"} hoặc thẳng đầu ra 2 dòng của `vyper -f abi,bytecode`
  const raw = readFileSync(opt("--deploy"), "utf8").trim();
  let art;
  try { art = JSON.parse(raw); } catch { const [abiLine, bc] = raw.split(/\r?\n/); art = { abi: JSON.parse(abiLine), bytecode: bc.trim() }; }
  if (Array.isArray(art)) throw new Error("Tệp --deploy cần có bytecode, không chỉ ABI");
  const hash = await rpc("eth_sendTransaction", [{ from: deployer, data: art.bytecode.startsWith("0x") ? art.bytecode : "0x" + art.bytecode, gas: "0x" + (6_000_000).toString(16) }]);
  const rc = await rpc("eth_getTransactionReceipt", [hash]);
  console.log(`  deploy tx ${hash} → ${rc.contractAddress} (gasUsed ${Number(rc.gasUsed)})`);
  ok("contract deploy đúng địa chỉ trong shared/network_config.json", ethers.getAddress(rc.contractAddress) === C.CONTRACT_ADDRESS);
}
if (argv.includes("--deploy-only")) {   // chỉ deploy để demo tay trên giao diện
  console.log(`\n${pass} đạt, ${fail} lỗi · đã deploy, bỏ qua phần chạy ca`);
  process.exit(fail ? 1 : 0);
}
const code = await rpc("eth_getCode", [C.CONTRACT_ADDRESS, "latest"]);
if (code === "0x") { console.log("  ✘ Không có contract ở địa chỉ trên. Deploy trước hoặc dùng --deploy."); process.exit(1); }
ok(`đúng mạng ${C.NETWORK.name}`, chainId === C.NETWORK.chainId);

const b = new ChainBackend();
await b.init();
async function as(addr) { wallet.current = addr; await b.connect(); }
const errCode = (e) => /ERR_[A-Z0-9_]+/.exec([e?.reason, e?.shortMessage, e?.info?.error?.message, e?.message].filter(Boolean).join(" "))?.[0] ?? (e?.message ?? String(e));

// Làm đúng như performAction() của app.js: lấy nonce → deadline theo block → ký EIP-712 → gửi
async function act(action, fields, o = {}) {
  const spec = C.ACTIONS[action];
  let msg = fields, sig = null;
  if (o.reuse) ({ msg, sig } = o.reuse);
  else if (spec.signed) {
    const nonce = await b.getNonce(wallet.current);
    const now = await b.now();
    const deadline = BigInt(o.expired ? now - 1 : now + C.DEADLINE_SECONDS);
    const s = await b.sign(action, { ...fields, nonce, deadline, ...(spec.round !== null ? { round: BigInt(spec.round) } : {}) });
    msg = s.typed.message; sig = s.signature;
  }
  if (o.tamper) { msg = { ...msg, [spec.qtyField]: BigInt(msg[spec.qtyField]) + 1n }; }
  const res = await b.send(action, msg, sig);
  return { res, msg, sig };
}
const roleAddr = { Supplier: supplier, Receiver: receiver };

// ---------------------------------------------------------------- S01, S11, S21
const existing = [];
for (const [sid, sc] of Object.entries(DEMO_SCENARIOS)) if (await b.getDelivery(sc.deliveryId)) existing.push(sid);
if (existing.length) {
  console.log(`\n  ✘ Contract đã có ${existing.join(", ")} (Anvil đã chạy demo trước đó). Bật lại Anvil rồi chạy với --deploy.`);
  process.exit(1);
}
console.log("\nA. Luồng hợp lệ S01, S11, S21 trên contract thật");
const gas = {};
for (const [sid, sc] of Object.entries(DEMO_SCENARIOS)) {
  const problems = [];
  let total = 0;
  for (const st of sc.steps) {
    await as(ethers.getAddress(st.callerAddress));
    try {
      const { res } = await act(st.functionName, { ...st.parameters });
      total += res.gasUsed;
      (gas[st.functionName] ??= []).push(res.gasUsed);
      const d = await b.getDelivery(sc.deliveryId);
      if (d.status !== st.expectedStateAfter) problems.push(`bước ${st.stepNumber}: ${d.status} ≠ ${st.expectedStateAfter}`);
    } catch (e) { problems.push(`bước ${st.stepNumber} revert ${errCode(e)}`); break; }
  }
  const d = await b.getDelivery(sc.deliveryId);
  const q = sc.quantities;
  for (const k of ["shippedQty", "receivedQty", "proposedReplacementQty", "dispatchedReplacementQty", "confirmedReplacementQty", "remainingShortage"]) {
    const want = k === "remainingShortage" ? q.remainingShortageQty : q[k];
    if (d?.[k] !== want) problems.push(`${k} ${d?.[k]} ≠ ${want}`);
  }
  const events = (await b.getHistory(sc.deliveryId)).map((e) => e.name);
  const wantEvents = sc.steps.map((s) => s.emitsEvent);
  if (JSON.stringify(events) !== JSON.stringify(wantEvents)) problems.push(`event ${events.join(">")} ≠ ${wantEvents.join(">")}`);
  ok(`${sid} → ${sc.expectedOutcome.finalStatus} sau ${sc.steps.length} giao dịch, ${total.toLocaleString("en-US")} gas`, problems.length === 0, problems.join("; "));
}
const listed = (await b.listDeliveries()).map((x) => x.id);
ok("listDeliveries đọc được 3 phiếu từ event DeliveryCreated", Object.values(DEMO_SCENARIOS).every((s) => listed.includes(s.deliveryId)));

// ---------------------------------------------------------------- ca bị từ chối
console.log("\nB. Ca bị từ chối trên contract thật (mã lỗi + trạng thái và nonce không đổi)");
async function expectRevert(name, code, fn, id) {
  const before = id ? JSON.stringify(await b.getDelivery(id), (_, v) => (typeof v === "bigint" ? String(v) : v)) : null;
  const nonces = [String(await b.getNonce(supplier)), String(await b.getNonce(receiver))].join("/");
  let got = null;
  try { await fn(); got = "không revert"; } catch (e) { got = errCode(e); }
  const after = id ? JSON.stringify(await b.getDelivery(id), (_, v) => (typeof v === "bigint" ? String(v) : v)) : null;
  const nonces2 = [String(await b.getNonce(supplier)), String(await b.getNonce(receiver))].join("/");
  ok(`${name} → ${code}`, got === code && before === after && nonces === nonces2,
    `(nhận ${got}${before !== after ? ", phiếu bị đổi" : ""}${nonces !== nonces2 ? ", nonce bị đổi" : ""})`);
}
const S21 = DEMO_SCENARIOS.S21, S01 = DEMO_SCENARIOS.S01;
const freshId = (tag) => ethers.keccak256(ethers.toUtf8Bytes(`BIGBANG-IS355-E2E-${tag}-${Date.now()}`));
const newDelivery = async (id, qty = 100) => { await as(supplier); return act("createDeliveryWithSig", { deliveryId: id, receiver, itemCode: "STEEL-BOLT-M8", shippedQty: BigInt(qty), docHash: S01.steps[0].parameters.docHash }); };

await as(supplier);
await expectRevert("NEG-11 đề xuất bù lần 2 trên S21", "ERR_SECOND_REPLACEMENT_NOT_ALLOWED",
  () => act("proposeReplacement", { deliveryId: S21.deliveryId, proposedQty: 2n, docHash: ethers.ZeroHash }), S21.deliveryId);
await expectRevert("NEG-06 sửa phiếu đã đóng S01", "ERR_MUTATION_ON_CLOSED",
  () => act("proposeReplacement", { deliveryId: S01.deliveryId, proposedQty: 1n, docHash: ethers.ZeroHash }), S01.deliveryId);
await expectRevert("NEG-01 trùng mã phiếu S01", "ERR_DUPLICATE_ID",
  () => newDelivery(S01.deliveryId), S01.deliveryId);

const idA = freshId("A");
const first = await newDelivery(idA);
await as(stranger);
await expectRevert("NEG-04A người lạ xác nhận nhận hàng", "ERR_UNAUTHORIZED_CALLER",
  () => act("confirmReceiptWithSig", { deliveryId: idA, receivedQty: 100n, docHash: ethers.ZeroHash }), idA);
await as(supplier);
await expectRevert("NEG-04B nhà cung cấp tự xác nhận nhận", "ERR_UNAUTHORIZED_CALLER",
  () => act("confirmReceiptWithSig", { deliveryId: idA, receivedQty: 100n, docHash: ethers.ZeroHash }), idA);
await as(receiver);
await expectRevert("NEG-03A nhận vượt số xuất", "ERR_OVERDELIVERY",
  () => act("confirmReceiptWithSig", { deliveryId: idA, receivedQty: 120n, docHash: ethers.ZeroHash }), idA);
await expectRevert("NEG-08 sửa số lượng sau khi ký", "ERR_INVALID_SIGNATURE",
  () => act("confirmReceiptWithSig", { deliveryId: idA, receivedQty: 90n, docHash: ethers.ZeroHash }, { tamper: true }), idA);
await expectRevert("NEG-10 chữ ký quá hạn", "ERR_DEADLINE_EXPIRED",
  () => act("confirmReceiptWithSig", { deliveryId: idA, receivedQty: 90n, docHash: ethers.ZeroHash }, { expired: true }), idA);
await expectRevert("NEG-05A chấp nhận bù khi chưa có đề xuất", "ERR_INVALID_STATE_ORDER",
  () => act("acceptReplacement", { deliveryId: idA }), idA);
await as(supplier);
await expectRevert("NEG-09 gửi lại chữ ký khai xuất đã dùng", "ERR_SIGNATURE_REPLAY",
  () => act("createDeliveryWithSig", null, { reuse: { msg: { ...first.msg, deliveryId: idA }, sig: first.sig } }), idA);
// đi tiếp tới bước xuất bù để thử NEG-12 và NEG-04C
await as(receiver); await act("confirmReceiptWithSig", { deliveryId: idA, receivedQty: 95n, docHash: ethers.ZeroHash });
await as(supplier); await act("proposeReplacement", { deliveryId: idA, proposedQty: 5n, docHash: ethers.ZeroHash });
await as(receiver); await act("acceptReplacement", { deliveryId: idA });
await as(supplier);
await expectRevert("NEG-12 số xuất bù lệch đề xuất đã chấp nhận", "ERR_DISPATCH_QTY_MISMATCH",
  () => act("dispatchReplacementWithSig", { deliveryId: idA, dispatchedQty: 4n, docHash: ethers.ZeroHash }), idA);
await as(receiver);
await expectRevert("NEG-04C kho ký xác nhận xuất bù", "ERR_UNAUTHORIZED_CALLER",
  () => act("dispatchReplacementWithSig", { deliveryId: idA, dispatchedQty: 5n, docHash: ethers.ZeroHash }), idA);
await expectRevert("NEG-05B kho xác nhận nhận bù trước khi xuất bù", "ERR_INVALID_STATE_ORDER",
  () => act("confirmReplacementReceiptWithSig", { deliveryId: idA, actualReceivedQty: 5n, docHash: ethers.ZeroHash }), idA);

// ---------------------------------------------------------------- gas
console.log("\nC. gasUsed theo hàm (Anvil, từ receipt)");
for (const [fn, list] of Object.entries(gas)) {
  console.log(`  ${fn.padEnd(34)} ${list.map((g) => g.toLocaleString("en-US")).join(", ")}`);
}

console.log(`\n${pass} đạt, ${fail} lỗi`);
process.exit(fail ? 1 : 0);
