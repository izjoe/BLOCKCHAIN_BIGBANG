// Kiểm tra logic DApp bằng chính fixture của nhóm Dataset (không cần trình duyệt):
//
//   node tests/run_tests.mjs [thư-mục-fixture]
//
// Mặc định đọc ../data/snapshots/v3.0.1-level2 (khi DApp nằm trong frontend/ của repo nhóm).
//  A. Mã hóa: deliveryId 21 kịch bản, docHash 4 chứng từ mẫu, digest + chữ ký 4 test vector EIP-712
//  B. scenarios.json: chạy từng executionSteps trên contract giả lập, so trạng thái + event + số lượng cuối
//  C. negative_fixtures.json: dựng setupSteps, chạy attackStep theo signing.mode, so mã lỗi,
//     expectedPostState và nonce không đổi
//  D. Luật riêng của DApp chưa có trong fixture
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { ethers } from "../vendor/ethers.min.js";
import { MockBackend, MOCK_CHAIN_ID, MOCK_CONTRACT } from "../js/backend-mock.js";
import { ACTIONS, EIP712_DOMAIN } from "../js/config.js";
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

// ------------------------------------------------------------------ D. luật riêng của DApp
console.log("\nD. Luật DApp giả lập chưa có trong fixture");
{
  const b = fresh();
  const s11 = scenarios.scenarios.find((s) => s.scenarioId === "S11");
  await runStep(b, s11.executionSteps[0]); await runStep(b, s11.executionSteps[1]);
  const propose = { ...s11.executionSteps[2], parameters: { ...s11.executionSteps[2].parameters, proposedQty: 3 } };
  let code = null;
  try { await runStep(b, propose); } catch (e) { code = e.code; }
  ok("Đề xuất bù ít hơn lượng thiếu ban đầu bị từ chối (agent.md: phải bằng toàn bộ phần thiếu)", code === "ERR_INVALID_REPLACEMENT_QTY", `(nhận ${code})`);
  const round = { ...s11.executionSteps[2] };
  await runStep(b, round); await runStep(b, s11.executionSteps[3]);
  const wrongRound = { ...s11.executionSteps[4], parameters: { ...s11.executionSteps[4].parameters, round: 1 } };
  code = null;
  try { await runStep(b, wrongRound); } catch (e) { code = e.code; }
  ok("Xuất bù ký với round 1 thay vì 2 bị từ chối", code === "ERR_INVALID_STATE_ORDER", `(nhận ${code})`);
}

console.log(`\n${pass} đạt, ${fail} lỗi`);
process.exit(fail ? 1 : 0);
