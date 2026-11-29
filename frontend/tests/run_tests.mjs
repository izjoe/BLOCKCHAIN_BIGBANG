// Kiểm tra logic DApp bằng chính fixture của nhóm Dataset (không cần trình duyệt):
//
//   node tests/run_tests.mjs [thư-mục-fixture]
//
// Mặc định đọc ../data/snapshots/v3.0.1-level2 (khi DApp nằm trong frontend/ của repo nhóm).
//  A. Mã hóa: deliveryId 21 kịch bản, docHash 4 chứng từ mẫu, digest + chữ ký 4 test vector EIP-712
//  B. scenarios.json: chạy từng executionSteps trên contract giả lập, so trạng thái + event + số lượng cuối
//  C. negative_fixtures.json: dựng setupSteps, chạy attackStep theo signing.mode, so mã lỗi,
//     expectedPostState và nonce không đổi
//  D. Luật của contract chưa có ca trong fixture: giả lập phải xử lý giống DeliveryReconciliation.vy
//  E. Khớp contract đã phát hành: ABI, TYPEHASH, hằng STATUS_*, mã lỗi, tham số gọi hàm, struct, event
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { ethers } from "../vendor/ethers.min.js";
import { MockBackend, MOCK_CHAIN_ID, MOCK_CONTRACT } from "../js/backend-mock.js";
import { ACTIONS, EIP712_DOMAIN, EIP712_TYPES, STATUS, ERROR_TEXT, CALL_ARGS, mapDelivery } from "../js/config.js";
import { ABI } from "../js/abi.js";
import { DEPLOYMENTS } from "../js/deployments.js";
import { encodeDeliveryId, docHashOf, buildTypedData, typedDigest, recoverSigner } from "../js/eip712.js";
import { buildDocument } from "../js/docs.js";
import { findFixtureDir } from "../tools/build_demo_fixture.mjs";

const DIR = findFixtureDir(process.argv[2]);
const load = (f) => JSON.parse(readFileSync(join(DIR, f), "utf8"));
const schema = load("eip712_schemas.json");
const scenarios = load("scenarios.json");
const negatives = load("negative_fixtures.json");
console.log(`Fixture: ${DIR}\n  scenarios ${scenarios.version} (${scenarios.scenarios.length} ca), negatives ${negatives.suite} (${negatives.fixtures.length} ca)\n`);

let pass = 0, fail = 0;
const ok = (name, cond, extra = "") => {
  if (cond) { pass++; console.log(`  ✔ ${name}`); }
  else { fail++; console.log(`  ✘ ${name} ${extra}`); }
};

// ------------------------------------------------------------------ A. mã hóa
console.log("A. Mã hóa khớp eip712_schemas.json + scenarios.json");
ok(`domain name/version = ${schema.domain.name}/${schema.domain.version}`,
  EIP712_DOMAIN.name === schema.domain.name && EIP712_DOMAIN.version === schema.domain.version);
ok("domain giả lập = domain của test vector", MOCK_CHAIN_ID === schema.domain.chainId && MOCK_CONTRACT === schema.domain.verifyingContract);
const badIds = scenarios.scenarios.filter((s) => encodeDeliveryId(s.scenarioId, s.itemCode, Number(s.scenarioId.slice(1))) !== s.deliveryId);
ok(`deliveryId của ${scenarios.scenarios.length} kịch bản`, badIds.length === 0, badIds.map((s) => s.scenarioId).join(","));

for (const [name, v] of Object.entries(schema.sampleCommercialDocuments)) {
  ok(`docHash chứng từ mẫu ${name}`, docHashOf(v.document) === v.docHash);
}
// Mẫu chứng từ của DApp (docs.js) phải dựng lại đúng chứng từ mẫu S21
const S21 = scenarios.scenarios.find((s) => s.scenarioId === "S21");
const ctx = { label: "S21", deliveryId: S21.deliveryId, supplier: S21.participants.supplier, receiver: S21.participants.receiver,
  itemCode: S21.itemCode, shippedQty: 100, receivedQty: 95, proposedQty: 5, dispatchedQty: 5, year: 2026 };
const docs = schema.sampleCommercialDocuments;
ok("docs.js dựng lại đúng phiếu xuất S21", docHashOf(buildDocument("createDeliveryWithSig", { ...ctx, qty: 100 })) === docs.goodsDispatchNoteRound1.docHash);
ok("docs.js dựng lại đúng biên bản nhận S21", docHashOf(buildDocument("confirmReceiptWithSig", { ...ctx, qty: 95 })) === docs.warehouseIntakeReportRound1.docHash);
ok("docs.js dựng lại đúng phiếu xuất bù S21", docHashOf(buildDocument("dispatchReplacementWithSig", { ...ctx, qty: 5 })) === docs.replacementDispatchNoteRound2.docHash);
ok("docs.js dựng lại đúng biên bản nhận bù S21", docHashOf(buildDocument("confirmReplacementReceiptWithSig", { ...ctx, qty: 3 })) === docs.replacementIntakeReportRound2.docHash);

const ACTION_OF_TYPE = Object.fromEntries(Object.entries(ACTIONS).filter(([, s]) => s.signed)
  .map(([a]) => [Object.keys(buildTypedData(a, new Proxy({}, { get: () => 0 }), 1, MOCK_CONTRACT).types)[0], a]));
const vecMock = new MockBackend({ persist: false });
for (const [name, v] of Object.entries(schema.signedTestVectors)) {
  const action = ACTION_OF_TYPE[v.primaryType];
  const typed = buildTypedData(action, v.message, schema.domain.chainId, schema.domain.verifyingContract);
  ok(`vector ${name}: digest`, typedDigest(typed) === v.eip712Digest);
  ok(`vector ${name}: khôi phục đúng signer`, recoverSigner(typed, v.signature.signature) === v.signer);
  vecMock.setAccountByAddress(v.signer);
  const mine = await vecMock.sign(action, v.message);
  ok(`vector ${name}: ví giả lập ký ra đúng chữ ký`, mine.signature === v.signature.signature);
}

// ------------------------------------------------------------------ tiện ích chạy fixture
const NOW = 1796000000;   // block.timestamp trong NEG-10
const fresh = () => { const b = new MockBackend({ persist: false }); b.clock = NOW; return b; };
const attacker = ethers.Wallet.createRandom();

async function signAs(b, wallet, action, message) {
  const typed = buildTypedData(action, message, b.chainId, b.contractAddress);
  return wallet.signTypedData(typed.domain, typed.types, typed.message);
}
const walletOf = (b, addr) => b.wallets.find((w) => w.address.toLowerCase() === addr.toLowerCase());

// Chạy 1 bước fixture. Trả về { msg, sig, res } để ca replay dùng lại.
async function runStep(b, step, mode = step.signing?.mode ?? null, extra = {}) {
  const action = step.functionName;
  const spec = ACTIONS[action];
  if (!spec) throw new Error(`DApp chưa có hàm ${action}`);
  const params = { ...step.parameters };
  let msg = params, sig = null;
  if (mode === "reuseSetupSignature") {
    ({ msg, sig } = extra.reuse);
  } else if (spec.signed) {
    const signerAddr = step.signing?.expectedSignerAddress ?? step.callerAddress;
    const nonce = await b.getNonce(signerAddr);
    const deadline = BigInt(mode === "expiredDeadline" ? NOW - 1 : NOW + 3600);
    const toSign = { ...params, ...(mode === "tamperAfterSigning" ? step.signing.signValueOverrides : {}), nonce, deadline };
    const wallet = mode === "wrongSigner" ? attacker : walletOf(b, signerAddr);
    sig = await signAs(b, wallet, action, toSign);
    msg = { ...params, nonce, deadline };
  }
  b.setAccountByAddress(step.callerAddress);
  const res = await b.send(action, msg, sig);
  return { msg, sig, res };
}

const QTY_KEYS = ["shippedQty", "receivedQty", "proposedReplacementQty", "dispatchedReplacementQty", "confirmedReplacementQty"];

// ------------------------------------------------------------------ B. kịch bản hợp lệ
console.log("\nB. scenarios.json: từng bước đúng trạng thái + event, số lượng cuối khớp");
for (const sc of scenarios.scenarios) {
  const b = fresh();
  const problems = [];
  try {
    for (const st of sc.executionSteps) {
      const { res } = await runStep(b, st);
      const now = (await b.getDelivery(sc.deliveryId)).status;
      if (now !== st.expectedStateAfter) problems.push(`bước ${st.stepNumber}: ${now} ≠ ${st.expectedStateAfter}`);
      if (res.event !== st.emitsEvent) problems.push(`bước ${st.stepNumber}: event ${res.event} ≠ ${st.emitsEvent}`);
    }
    const d = await b.getDelivery(sc.deliveryId);
    const q = sc.quantities;
    for (const k of QTY_KEYS) if (d[k] !== q[k]) problems.push(`${k} ${d[k]} ≠ ${q[k]}`);
    if (d.shippedQty - d.receivedQty - d.confirmedReplacementQty !== q.remainingShortageQty) problems.push("remainingShortage lệch");
    if (d.status !== sc.expectedOutcome.finalStatus) problems.push(`kết thúc ${d.status}`);
    if (b.state.events.length !== sc.expectedOutcome.totalTransactions) problems.push(`${b.state.events.length} giao dịch`);
  } catch (e) { problems.push(`revert ${e.code ?? e.message}`); }
  ok(`${sc.scenarioId} ${sc.path} → ${sc.expectedOutcome.finalStatus}, ${sc.expectedOutcome.totalTransactions} giao dịch`, problems.length === 0, problems.join("; "));
}

// ------------------------------------------------------------------ C. ca bị từ chối
console.log("\nC. negative_fixtures.json: mã lỗi + trạng thái sau revert + nonce không đổi");
for (const f of negatives.fixtures) {
  const b = fresh();
  const problems = [];
  const setupOut = [];
  try {
    for (const st of f.setupSteps) setupOut.push(await runStep(b, st));
  } catch (e) { problems.push(`setup revert ${e.code ?? e.message}`); }
  const atk = f.attackStep;
  const id = atk.parameters.deliveryId;
  const before = { nonces: JSON.stringify(b.state.nonces), events: b.state.events.length };
  let code = null;
  if (!problems.length) {
    try {
      await runStep(b, atk, atk.signing?.mode ?? null, { reuse: setupOut[atk.signing?.reuseSetupStepIndex ?? 0] });
      problems.push("không revert");
    } catch (e) { code = e.code ?? e.message; }
  }
  if (code !== null && code !== f.expectedErrorCode) problems.push(`nhận ${code}`);
  const d = await b.getDelivery(id);
  const post = f.expectedPostState;
  if (post.status === "Unset") { if (d) problems.push("phiếu bị tạo"); }
  else {
    if (!d || d.status !== post.status) problems.push(`trạng thái ${d?.status}`);
    for (const k of QTY_KEYS) if (k in post && d && d[k] !== post[k]) problems.push(`${k} ${d[k]} ≠ ${post[k]}`);
  }
  if (JSON.stringify(b.state.nonces) !== before.nonces || b.state.events.length !== before.events) problems.push("nonce/event bị đổi");
  ok(`${f.fixtureId} ${f.name} → ${f.expectedErrorCode}`, problems.length === 0, problems.join("; "));
}

// ------------------------------------------------------------------ D. luật contract chưa có ca trong fixture
console.log("\nD. Luật của DeliveryReconciliation.vy chưa có ca trong fixture (giả lập phải khớp)");
const codeOf = async (fn) => { try { await fn(); return null; } catch (e) { return e.code ?? e.message; } };
{
  const b = fresh();
  const s11 = scenarios.scenarios.find((s) => s.scenarioId === "S11");
  await runStep(b, s11.executionSteps[0]); await runStep(b, s11.executionSteps[1]);
  const propose = { ...s11.executionSteps[2], parameters: { ...s11.executionSteps[2].parameters, proposedQty: 3 } };
  let code = await codeOf(() => runStep(b, propose));
  ok("Đề xuất bù khác lượng thiếu ban đầu → ERR_INVALID_PROPOSAL_QTY", code === "ERR_INVALID_PROPOSAL_QTY", `(nhận ${code})`);
  await runStep(b, s11.executionSteps[2]); await runStep(b, s11.executionSteps[3]);
  const wrongRound = { ...s11.executionSteps[4], parameters: { ...s11.executionSteps[4].parameters, round: 1 } };
  code = await codeOf(() => runStep(b, wrongRound));
  ok("Xuất bù với round 1 → ERR_INVALID_ROUND", code === "ERR_INVALID_ROUND", `(nhận ${code})`);
}
{
  const b = fresh();
  const s01 = scenarios.scenarios.find((s) => s.scenarioId === "S01").executionSteps[0];
  // contract không có danh sách nhà cung cấp: ví nào khai xuất thì là nhà cung cấp của phiếu đó
  const asStranger = { ...s01, callerAddress: b.accounts[2].address, signing: { ...s01.signing, expectedSignerAddress: b.accounts[2].address } };
  let code = await codeOf(() => runStep(b, asStranger));
  ok("Ví bất kỳ được khai xuất và trở thành nhà cung cấp của phiếu", code === null && (await b.getDelivery(s01.parameters.deliveryId)).supplier === b.accounts[2].address, `(nhận ${code})`);
  const b2 = fresh();
  const selfReceiver = { ...s01, parameters: { ...s01.parameters, receiver: s01.callerAddress } };
  code = await codeOf(() => runStep(b2, selfReceiver));
  ok("Kho nhận trùng nhà cung cấp → ERR_INVALID_PARTICIPANT", code === "ERR_INVALID_PARTICIPANT", `(nhận ${code})`);
  b2.setAccountByAddress(s01.callerAddress);
  code = await codeOf(async () => {
    const m = { ...s01.parameters, nonce: 0n, deadline: 0n };
    const sig = await signAs(b2, walletOf(b2, s01.callerAddress), s01.functionName, m);
    await b2.send(s01.functionName, m, sig);
  });
  ok("deadline = 0 bị từ chối (contract yêu cầu block.timestamp ≤ deadline)", code === "ERR_DEADLINE_EXPIRED", `(nhận ${code})`);
  code = await codeOf(() => runStep(b2, { ...s01, parameters: { ...s01.parameters, itemCode: "" } }));
  ok("itemCode rỗng → ERR_INVALID_ITEM_CODE", code === "ERR_INVALID_ITEM_CODE", `(nhận ${code})`);
}

// ------------------------------------------------------------------ E. khớp contract đã phát hành
console.log("\nE. Khớp contract đã phát hành (shared/ + blockchain/contracts/)");
{
  const repo = join(DIR, "..", "..", "..");
  const sharedAbi = JSON.parse(readFileSync(join(repo, "shared", "DeliveryReconciliation.abi.json"), "utf8"));
  const realAbi = Array.isArray(sharedAbi) ? sharedAbi : sharedAbi.abi;
  ok("js/abi.js trùng shared/DeliveryReconciliation.abi.json (đã chạy tools/sync_contract.mjs)", JSON.stringify(ABI) === JSON.stringify(realAbi));
  const vy = readFileSync(join(repo, "blockchain", "contracts", "DeliveryReconciliation.vy"), "utf8");
  const iface = new ethers.Interface(ABI);

  // kiểu ký EIP-712: chuỗi TYPEHASH trong contract = encodeType của DApp
  for (const [action, types] of Object.entries(EIP712_TYPES)) {
    const enc = ethers.TypedDataEncoder.from(types).encodeType(Object.keys(types)[0]);
    ok(`TYPEHASH ${Object.keys(types)[0]} trùng contract`, vy.includes(`"${enc}"`));
  }
  ok(`domain name/version trùng contract`, vy.includes(`= "${EIP712_DOMAIN.name}"`) && vy.includes(`= "${EIP712_DOMAIN.version}"`));

  // trạng thái: hằng STATUS_* trong contract
  const vyStatus = Object.fromEntries([...vy.matchAll(/STATUS_([A-Z_]+): public\(constant\(uint8\)\) = (\d+)/g)].map((m) => [m[1], Number(m[2])]));
  const snake = (k) => k.replace(/([a-z])([A-Z])/g, "$1_$2").toUpperCase();
  ok("giá trị STATUS trùng hằng STATUS_* của contract", Object.entries(STATUS).every(([k, v]) => vyStatus[snake(k)] === v.value), JSON.stringify(vyStatus));

  // mã lỗi: mọi ERR_* trong contract đều có câu tiếng Việt
  const vyErr = [...new Set([...vy.matchAll(/"(ERR_[A-Z0-9_]+):/g)].map((m) => m[1]))];
  const missing = vyErr.filter((c) => !ERROR_TEXT[c]);
  ok(`có câu tiếng Việt cho ${vyErr.length} mã lỗi của contract`, missing.length === 0, missing.join(","));

  // CALL_ARGS mã hóa được calldata đúng thứ tự tham số của ABI
  const sample = { deliveryId: S21.deliveryId, receiver: S21.participants.receiver, itemCode: "STEEL-BOLT-M8",
    shippedQty: 100n, receivedQty: 95n, proposedQty: 5n, dispatchedQty: 5n, actualReceivedQty: 3n,
    docHash: docs.goodsDispatchNoteRound1.docHash, nonce: 7n, deadline: 1893456000n, round: 2n };
  const vrs = { v: 27, r: "0x" + "11".repeat(32), s: "0x" + "22".repeat(32) };
  for (const action of Object.keys(ACTIONS)) {
    const args = CALL_ARGS[action](sample, vrs, S21.participants.supplier);
    let decoded = null;
    try { decoded = iface.decodeFunctionData(action, iface.encodeFunctionData(action, args)); } catch (e) { decoded = e.message; }
    const fn = iface.getFunction(action);
    const good = Array.isArray(decoded) || typeof decoded?.length === "number";
    const named = good && fn.inputs.every((inp, i) => {
      const want = { supplier: S21.participants.supplier, receiver: inp.name === "receiver" && action === "confirmReceiptWithSig" ? S21.participants.supplier : undefined }[inp.name];
      return want === undefined || String(decoded[i]).toLowerCase() === String(want).toLowerCase();
    });
    ok(`CALL_ARGS ${action}: ${fn.inputs.length} tham số mã hóa được theo ABI`, good && named, typeof decoded === "string" ? decoded : "");
  }
  // mapDelivery đọc đúng struct Delivery trả về từ getDelivery
  const fake = [S21.deliveryId, S21.participants.supplier, S21.participants.receiver, "STEEL-BOLT-M8", 100, 95, 5, 5, 3, 2,
    docs.goodsDispatchNoteRound1.docHash, ethers.ZeroHash, docs.replacementDispatchNoteRound2.docHash,
    [docs.warehouseIntakeReportRound1.docHash, docs.replacementIntakeReportRound2.docHash], 6];
  const ret = iface.decodeFunctionResult("getDelivery", iface.encodeFunctionResult("getDelivery", [fake]))[0];
  const m = mapDelivery(ret);
  ok("mapDelivery đọc đúng struct getDelivery", m.status === "PartialShortage" && m.shippedQty === 100 && m.receivedQty === 95 &&
    m.confirmedReplacementQty === 3 && m.remainingShortage === 2 && m.itemCode === "STEEL-BOLT-M8" && m.exists &&
    m.receiptDocHashes[1] === docs.replacementIntakeReportRound2.docHash && m.supplier === S21.participants.supplier);
  const empty = mapDelivery(iface.decodeFunctionResult("getDelivery", iface.encodeFunctionResult("getDelivery",
    [[ethers.ZeroHash, ethers.ZeroAddress, ethers.ZeroAddress, "", 0, 0, 0, 0, 0, 0, ethers.ZeroHash, ethers.ZeroHash, ethers.ZeroHash, [ethers.ZeroHash, ethers.ZeroHash], 0]]))[0]);
  ok("mapDelivery: status 0 (Unset) = phiếu chưa tồn tại", empty.exists === false);
  // event mà giả lập phát ra có trong ABI, và tên tham số trùng ABI
  const evNames = new Set(iface.fragments.filter((f) => f.type === "event").map((f) => f.name));
  const b = fresh();
  for (const st of S21.executionSteps) await runStep(b, st);
  const s11 = scenarios.scenarios.find((s) => s.scenarioId === "S11");
  for (const st of s11.executionSteps) await runStep(b, st);
  const badEv = b.state.events.filter((e) => {
    if (!evNames.has(e.name)) return true;
    const inputs = iface.getEvent(e.name).inputs.map((i) => i.name);
    return Object.keys(e.args).some((k) => !inputs.includes(k));
  });
  ok("event của giả lập có trong ABI, tên tham số trùng ABI", badEv.length === 0, badEv.map((e) => e.name).join(","));
  ok("địa chỉ Anvil trong js/deployments.js = shared/network_config.json",
    DEPLOYMENTS.anvil.contractAddress === JSON.parse(readFileSync(join(repo, "shared", "network_config.json"), "utf8")).networks.anvil.contractAddress);
}

console.log(`\n${pass} đạt, ${fail} lỗi`);
process.exit(fail ? 1 : 0);
