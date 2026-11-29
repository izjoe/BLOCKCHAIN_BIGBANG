// =====================================================================
//  BACKEND GIẢ LẬP — mô phỏng DeliveryReconciliation.vy ngay trong trình duyệt:
//  cùng tên hàm, trạng thái, event, mã lỗi và THỨ TỰ KIỂM TRA như contract.
//  Ký EIP-712 THẬT; domain = Anvil 31337 + địa chỉ deploy đầu tiên (trùng test vector).
//  tests/run_tests.mjs chạy toàn bộ scenarios.json + negative_fixtures.json qua backend này.
//  ⚠️ Số gas ở chế độ này là số GIẢ, không dùng cho báo cáo.
// =====================================================================
import { ethers } from "../vendor/ethers.min.js";
import { NETWORKS, ACTIONS } from "./config.js";
import { buildTypedData, recoverSigner } from "./eip712.js";

const STORE_KEY = "bigbang-dapp-mock-v4";
const ZERO = ethers.ZeroHash;

// Domain giống hệt test vector của fixture (mạng cục bộ 31337, contract deploy đầu tiên),
// nên chữ ký tạo ở đây so được trực tiếp với signedTestVectors.
export const MOCK_CHAIN_ID = NETWORKS.anvil.chainId;
export const MOCK_CONTRACT = "0x5FbDB2315678afecb367f032d93F642f64180aa3";

// Khóa mặc định CÔNG KHAI của Hardhat/Anvil (tài khoản #1, #2, #3), trùng địa chỉ trong fixture.
// Không phải ví của ai; chỉ dùng cho giả lập / mạng cục bộ. TUYỆT ĐỐI không dùng trên Sepolia.
const PUBLIC_TEST_KEYS = [
  "0x59c6995e998f97a5a0044966f0945389dc9e86dae88c7a8412f4603b6b78690d", // 0x7099…79C8 nhà cung cấp
  "0x5de4111afa1a4b94908f83103eb1f1706367c2e68ca870fc3fb9a804cdab365a", // 0x3C44…93BC kho nhận
  "0x7c852118294e51e653712a81e05800f419141751be58f605c371e15141b007a6", // 0x90F7…b906 người lạ
];

const FAKE_GAS = {
  createDeliveryWithSig: 168000, confirmReceiptWithSig: 76000, proposeReplacement: 52000,
  acceptReplacement: 33000, dispatchReplacementWithSig: 74000, confirmReplacementReceiptWithSig: 71000,
};

function revert(code, detail) {
  const e = new Error(`${code}: ${detail}`);
  e.reason = `${code}: ${detail}`;
  e.code = code;
  e.isRevert = true;
  throw e;
}

function hasStorage() {
  try { return typeof localStorage !== "undefined" && localStorage !== null; } catch { return false; }
}
function load() {
  if (!hasStorage()) return null;
  try { return JSON.parse(localStorage.getItem(STORE_KEY)) ?? null; } catch { return null; }
}
function save(state) {
  if (!hasStorage()) return;
  try { localStorage.setItem(STORE_KEY, JSON.stringify(state)); } catch { /* bỏ qua */ }
}

const emptyState = () => ({ deliveries: {}, nonces: {}, events: [], labels: {}, accountIndex: 0 });

export class MockBackend {
  mode = "mock";
  contractAddress = MOCK_CONTRACT;
  chainId = MOCK_CHAIN_ID;

  constructor({ persist = true } = {}) {
    this.persist = persist;
    this.state = { ...emptyState(), ...((persist && load()) || {}) };
    this.wallets = PUBLIC_TEST_KEYS.map((k) => new ethers.Wallet(k));
    this.clock = null;   // test có thể gán số giây cố định
  }

  save() { if (this.persist) save(this.state); }
  async now() { return this.clock ?? Math.floor(Date.now() / 1000); }

  // ----- tài khoản giả lập -----
  get accounts() {
    const names = ["Nhà cung cấp", "Kho nhận", "Người lạ"];
    return this.wallets.map((w, i) => ({ address: w.address, name: names[i] }));
  }
  get roleAddresses() {
    return { supplier: [this.wallets[0].address], receiver: [this.wallets[1].address] };
  }
  get sender() { return this.wallets[this.state.accountIndex].address; }
  setAccount(i) { this.state.accountIndex = i; this.save(); }
  setAccountByAddress(addr) {
    const i = this.wallets.findIndex((w) => w.address.toLowerCase() === String(addr).toLowerCase());
    if (i < 0) throw new Error(`Ví ${addr} không có trong giả lập`);
    this.setAccount(i);
  }
  async init() {}
  async connect() { return this.sender; }
  async getChainId() { return this.chainId; }
  explorerTx() { return null; }

  reset() {
    const idx = this.state.accountIndex;
    this.state = { ...emptyState(), accountIndex: idx };
    this.save();
  }

  rememberLabel(idHex, label) { this.state.labels[idHex] = label; this.save(); }
  labelOf(idHex) { return this.state.labels[idHex] ?? idHex.slice(0, 10) + "…"; }

  // ----- đọc -----
  async getNonce(addr) { return BigInt(this.state.nonces[addr.toLowerCase()] ?? 0); }

  async getDelivery(id) {
    const d = this.state.deliveries[id];
    return d ? { ...d, exists: true } : null;
  }

  async getHistory(id) {
    return this.state.events.filter((e) => e.deliveryId === id);
  }

  async listDeliveries() {
    return Object.keys(this.state.deliveries).map((id) => ({
      id, label: this.labelOf(id), status: this.state.deliveries[id].status,
    }));
  }

  // ----- ký: ví giả lập ký EIP-712 thật -----
  async sign(action, message) {
    const typed = buildTypedData(action, message, this.chainId, this.contractAddress);
    const w = this.wallets[this.state.accountIndex];
    const signature = await w.signTypedData(typed.domain, typed.types, typed.message);
    return { typed, signature };
  }

  // ----- gửi "giao dịch": chạy đúng luật của DeliveryReconciliation.vy -----
  // Thứ tự kiểm tra chép theo từng hàm của contract để lỗi hiện ra giống hệt khi chạy thật.
  async send(action, message, signature) {
    const spec = ACTIONS[action];
    if (!spec) revert("ERR_UNKNOWN_ACTION", action);
    const sender = this.sender;
    const id = message.deliveryId;
    const d = this.state.deliveries[id];
    const status = d?.status ?? "Unset";
    const now = BigInt(await this.now());
    const need = (cond, code, detail) => { if (!cond) revert(code, detail); };
    const sameAddr = (a, b) => !!a && !!b && a.toLowerCase() === b.toLowerCase();
    const checkSig = (expectedSigner) => {
      const typed = buildTypedData(action, message, this.chainId, this.contractAddress);
      let signer = null;
      try { signer = recoverSigner(typed, signature); } catch { revert("ERR_INVALID_SIGNATURE", "Signature cannot be recovered"); }
      need(sameAddr(signer, expectedSigner), "ERR_INVALID_SIGNATURE", "ecrecover recovered wrong signer");
    };
    const timeAndNonce = (signer) => {
      need(now <= BigInt(message.deadline), "ERR_DEADLINE_EXPIRED", "EIP-712 signature deadline has expired");
      need(BigInt(message.nonce) === BigInt(this.state.nonces[signer.toLowerCase()] ?? 0), "ERR_SIGNATURE_REPLAY", "Nonce mismatch");
    };
    const openAnd = (expected) => {
      need(status !== "Closed", "ERR_MUTATION_ON_CLOSED", "Cannot modify a closed delivery record");
      if (action === "proposeReplacement") {
        need(status !== "PartialShortage", "ERR_SECOND_REPLACEMENT_NOT_ALLOWED", "Second replacement round is not permitted under single-replacement policy");
      }
      need(status === expected, "ERR_INVALID_STATE_ORDER", `Invalid state, expected ${expected}`);
    };

    let nd, event, signer = null;
    const ev = (name, args) => ({ name, args, actor: sender, deliveryId: id });
    switch (action) {
      case "createDeliveryWithSig": {
        // contract nhận `supplier` làm tham số; DApp luôn truyền đúng ví đang gửi
        const supplier = message.supplier ?? sender;
        need(id && !/^0x0*$/i.test(id), "ERR_INVALID_ID", "deliveryId cannot be zero");
        need(ethers.isAddress(supplier) && supplier !== ethers.ZeroAddress, "ERR_INVALID_PARTICIPANT", "Invalid supplier");
        need(ethers.isAddress(message.receiver) && message.receiver !== ethers.ZeroAddress && !sameAddr(message.receiver, supplier),
          "ERR_INVALID_PARTICIPANT", "Invalid receiver");
        need(sameAddr(sender, supplier), "ERR_UNAUTHORIZED_CALLER", "Caller is not designated supplier");
        timeAndNonce(supplier);
        need(status === "Unset", "ERR_DUPLICATE_ID", "Delivery ID already exists");
        need(BigInt(message.shippedQty) > 0n, "ERR_ZERO_SHIPMENT", "shippedQty must be greater than zero");
        need(String(message.itemCode ?? "").length > 0, "ERR_INVALID_ITEM_CODE", "itemCode cannot be empty");
        checkSig(supplier);
        signer = supplier;
        const q = Number(message.shippedQty);
        nd = {
          deliveryId: id, supplier: ethers.getAddress(supplier), receiver: ethers.getAddress(message.receiver), itemCode: message.itemCode,
          shippedQty: q, receivedQty: 0, proposedReplacementQty: 0, dispatchedReplacementQty: 0, confirmedReplacementQty: 0,
          remainingShortage: 0, dispatchDocHash: message.docHash, proposalDocHash: ZERO, dispatchReplacementDocHash: ZERO,
          receiptDocHashes: [ZERO, ZERO], status: "Created",
        };
        event = ev("DeliveryCreated", { receiver: nd.receiver, itemCode: nd.itemCode, shippedQty: q, dispatchDocHash: message.docHash });
        break;
      }
      case "confirmReceiptWithSig": {
        openAnd("Created");
        need(sameAddr(sender, d.receiver), "ERR_UNAUTHORIZED_CALLER", "Caller is not designated receiver");
        need(BigInt(message.round) === 1n, "ERR_INVALID_ROUND", "Expected round 1");
        const q = Number(message.receivedQty);
        need(q <= d.shippedQty, "ERR_OVERDELIVERY", "receivedQty cannot exceed shippedQty");
        timeAndNonce(d.receiver);
        checkSig(d.receiver);
        signer = d.receiver;
        const shortage = d.shippedQty - q;
        const closed = shortage === 0;
        nd = { ...d, receivedQty: q, remainingShortage: shortage, receiptDocHashes: [message.docHash, d.receiptDocHashes[1]],
               status: closed ? "Closed" : "Received" };
        event = closed ? ev("DeliveryClosed", { totalReceivedQty: q, round: 1, receiptDocHash: message.docHash })
                       : ev("ReceiptConfirmed", { receivedQty: q, remainingShortage: shortage, receiptDocHash: message.docHash });
        break;
      }
      case "proposeReplacement": {
        openAnd("Received");
        need(sameAddr(sender, d.supplier), "ERR_UNAUTHORIZED_CALLER", "Caller is not designated supplier");
        const shortage = d.shippedQty - d.receivedQty;
        const q = Number(message.proposedQty);
        need(q === shortage, "ERR_INVALID_PROPOSAL_QTY", "proposedQty must equal initial shortage");
        const docHash = message.docHash ?? ZERO;
        nd = { ...d, proposedReplacementQty: q, proposalDocHash: docHash, status: "ReplacementProposed" };
        event = ev("ReplacementProposed", { proposedQty: q, proposalDocHash: docHash });
        break;
      }
      case "acceptReplacement":
        openAnd("ReplacementProposed");
        need(sameAddr(sender, d.receiver), "ERR_UNAUTHORIZED_CALLER", "Caller is not designated receiver");
        nd = { ...d, status: "ReplacementAccepted" };
        event = ev("ReplacementAccepted", { proposedQty: d.proposedReplacementQty });
        break;
      case "dispatchReplacementWithSig": {
        openAnd("ReplacementAccepted");
        need(sameAddr(sender, d.supplier), "ERR_UNAUTHORIZED_CALLER", "Caller is not designated supplier");
        need(BigInt(message.round) === 2n, "ERR_INVALID_ROUND", "Expected round 2");
        const q = Number(message.dispatchedQty);
        need(q === d.proposedReplacementQty, "ERR_DISPATCH_QTY_MISMATCH", "dispatchedQty must match accepted proposedReplacementQty");
        timeAndNonce(d.supplier);
        checkSig(d.supplier);
        signer = d.supplier;
        nd = { ...d, dispatchedReplacementQty: q, dispatchReplacementDocHash: message.docHash, status: "ReplacementDispatched" };
        event = ev("ReplacementDispatched", { dispatchedQty: q, dispatchReplacementDocHash: message.docHash });
        break;
      }
      case "confirmReplacementReceiptWithSig": {
        openAnd("ReplacementDispatched");
        need(sameAddr(sender, d.receiver), "ERR_UNAUTHORIZED_CALLER", "Caller is not designated receiver");
        need(BigInt(message.round) === 2n, "ERR_INVALID_ROUND", "Expected round 2");
        const q = Number(message.actualReceivedQty);
        need(q <= d.dispatchedReplacementQty, "ERR_OVERDELIVERY", "actualReceivedQty exceeds dispatchedReplacementQty");
        timeAndNonce(d.receiver);
        checkSig(d.receiver);
        signer = d.receiver;
        const total = d.receivedQty + q;
        const remaining = d.shippedQty - total;
        nd = { ...d, confirmedReplacementQty: q, remainingShortage: remaining,
               receiptDocHashes: [d.receiptDocHashes[0], message.docHash], status: remaining === 0 ? "Closed" : "PartialShortage" };
        event = remaining === 0 ? ev("DeliveryClosed", { totalReceivedQty: total, round: 2, receiptDocHash: message.docHash })
                                : ev("PartialReplacementReceived", { actualReceivedQty: q, remainingShortage: remaining, receiptDocHash: message.docHash });
        break;
      }
      default: revert("ERR_UNKNOWN_ACTION", action);
    }

    // thành công: mới đánh dấu nonce đã dùng
    if (signer) this.state.nonces[signer.toLowerCase()] = Number(message.nonce) + 1;
    this.state.deliveries[id] = nd;
    const txHash = ethers.hexlify(ethers.randomBytes(32));
    this.state.events.push({ ...event, txHash, time: Date.now() });
    this.save();
    return { txHash, gasUsed: FAKE_GAS[action], fake: true, event: event.name };
  }
}
