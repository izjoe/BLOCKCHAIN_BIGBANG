// =====================================================================
//  BACKEND GIẢ LẬP — mô phỏng contract 6 bước ngay trong trình duyệt,
//  theo fixture v3.0.1-level2 (tên hàm, trạng thái, event, mã lỗi).
//  Ký EIP-712 THẬT và kiểm tra vai trò, chữ ký, nonce, hạn ký, thứ tự bước, số lượng.
//  tests/run_tests.mjs chạy toàn bộ scenarios.json + negative_fixtures.json qua backend này.
//  ⚠️ Số gas ở chế độ này là số GIẢ, không dùng cho báo cáo.
// =====================================================================
import { ethers } from "../vendor/ethers.min.js";
import { NETWORKS, ACTIONS } from "./config.js";
import { buildTypedData, recoverSigner } from "./eip712.js";

const STORE_KEY = "bigbang-dapp-mock-v3";
const ZERO = ethers.ZeroHash;

// Domain giống hệt test vector của fixture (mạng cục bộ 31337, contract deploy đầu tiên),
// nên chữ ký tạo ở đây so được trực tiếp với signedTestVectors.
export const MOCK_CHAIN_ID = NETWORKS.local.chainId;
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

  // ----- gửi "giao dịch": luật giống contract dự kiến -----
  // Thứ tự kiểm tra chọn để khớp mã lỗi trong negative_fixtures.json v3.0.1:
  // phiếu tồn tại → vai trò người gửi → chữ ký/nonce/hạn ký → phiếu đã đóng / đã dùng đợt bù
  // → thứ tự bước → số lượng. Với khai xuất: vai trò → chữ ký → trùng mã → số lượng.
  async send(action, message, signature) {
    const spec = ACTIONS[action];
    if (!spec) revert("ERR_UNKNOWN_ACTION", action);
    const sender = this.sender;
    const id = message.deliveryId;
    const d = this.state.deliveries[id];
    const isCreate = action === "createDeliveryWithSig";

    // 1) phiếu + vai trò người gửi
    if (isCreate) {
      if (!this.roleAddresses.supplier.includes(sender)) revert("ERR_UNAUTHORIZED_CALLER", "Caller is not a registered supplier");
    } else {
      if (!d) revert("ERR_DELIVERY_NOT_FOUND", "Delivery does not exist");
      const owner = spec.role === "supplier" ? d.supplier : d.receiver;
      if (sender !== owner) {
        revert("ERR_UNAUTHORIZED_CALLER", spec.role === "supplier" ? "Caller is not designated supplier" : "Caller is not designated receiver");
      }
    }

    // 2) khai báo có ký: người ký = người gửi, nonce, hạn ký, đợt
    let signer = null;
    if (spec.signed) {
      let typed;
      try { typed = buildTypedData(action, message, this.chainId, this.contractAddress); }
      catch { revert("ERR_INVALID_SIGNATURE", "Malformed EIP-712 payload"); }
      try { signer = recoverSigner(typed, signature); } catch { revert("ERR_INVALID_SIGNATURE", "EIP-712 digest mismatch causes ecrecover failure"); }
      if (signer !== sender) revert("ERR_INVALID_SIGNATURE", "ecrecover recovered wrong signer");
      const expected = BigInt(this.state.nonces[signer.toLowerCase()] ?? 0);
      if (BigInt(message.nonce) !== expected) revert("ERR_SIGNATURE_REPLAY", `Nonce mismatch: expected ${expected}, got ${message.nonce}`);
      const deadline = BigInt(message.deadline);
      if (deadline !== 0n && deadline < BigInt(await this.now())) revert("ERR_DEADLINE_EXPIRED", "EIP-712 signature deadline has expired");
      if (spec.round !== null && BigInt(message.round) !== BigInt(spec.round)) {
        revert("ERR_INVALID_STATE_ORDER", `Invalid round ${message.round}, expected ${spec.round}`);
      }
    }

    // 3) trạng thái phiếu
    if (isCreate) {
      if (d) revert("ERR_DUPLICATE_ID", "Delivery ID already exists");
    } else {
      if (d.status === "Closed") revert("ERR_MUTATION_ON_CLOSED", "Cannot modify a closed delivery record");
      if (action === "proposeReplacement" && (d.replacementUsed || d.status === "PartialShortage")) {
        revert("ERR_SECOND_REPLACEMENT_NOT_ALLOWED", "Second replacement round is not permitted under single-replacement policy");
      }
      if (d.status !== spec.requires) revert("ERR_INVALID_STATE_ORDER", `Invalid state ${d.status}, expected ${spec.requires}`);
    }

    // 4) số lượng + chuyển trạng thái
    let nd, event;
    const ev = (name, args) => ({ name, args, actor: sender, deliveryId: id });
    switch (action) {
      case "createDeliveryWithSig": {
        const q = Number(message.shippedQty);
        if (q <= 0) revert("ERR_ZERO_SHIPMENT", "shippedQty must be greater than zero");
        if (!ethers.isAddress(message.receiver) || message.receiver === ethers.ZeroAddress || message.receiver === sender) {
          revert("ERR_INVALID_RECEIVER", "Receiver must be a non-zero address different from supplier");
        }
        nd = {
          supplier: sender, receiver: ethers.getAddress(message.receiver), itemCode: message.itemCode,
          shippedQty: q, receivedQty: 0, proposedReplacementQty: 0, dispatchedReplacementQty: 0, confirmedReplacementQty: 0,
          dispatchDocHash: message.docHash, receiptDocHashes: [ZERO, ZERO], proposalDocHash: ZERO,
          dispatchReplacementDocHash: ZERO, status: "Created", replacementUsed: false,
        };
        event = ev("DeliveryCreated", { shippedQty: q, docHash: message.docHash });
        break;
      }
      case "confirmReceiptWithSig": {
        const q = Number(message.receivedQty);
        if (q > d.shippedQty) revert("ERR_OVERDELIVERY", "receivedQty cannot exceed shippedQty");
        const closed = q === d.shippedQty;
        nd = { ...d, receivedQty: q, receiptDocHashes: [message.docHash, ZERO], status: closed ? "Closed" : "Received" };
        event = closed ? ev("DeliveryClosed", { totalReceivedQty: q })
                       : ev("ReceiptConfirmed", { receivedQty: q, docHash: message.docHash });
        break;
      }
      case "proposeReplacement": {
        const shortage = d.shippedQty - d.receivedQty;
        const q = Number(message.proposedQty);
        // agent.md: số bù = toàn bộ thiếu ban đầu (data dictionary v3.0.1 ghi 1 ≤ q ≤ thiếu; mọi fixture đều dùng = thiếu)
        if (q !== shortage) revert("ERR_INVALID_REPLACEMENT_QTY", `proposedQty (${q}) must equal initial shortage (${shortage})`);
        nd = { ...d, proposedReplacementQty: q, proposalDocHash: message.docHash ?? ZERO, replacementUsed: true, status: "ReplacementProposed" };
        event = ev("ReplacementProposed", { proposedQty: q, docHash: message.docHash ?? ZERO });
        break;
      }
      case "acceptReplacement":
        nd = { ...d, status: "ReplacementAccepted" };
        event = ev("ReplacementAccepted", { proposedQty: d.proposedReplacementQty });
        break;
      case "dispatchReplacementWithSig": {
        const q = Number(message.dispatchedQty);
        if (q !== d.proposedReplacementQty) {
          revert("ERR_DISPATCH_QTY_MISMATCH", `dispatchedQty (${q}) must match accepted proposedReplacementQty (${d.proposedReplacementQty})`);
        }
        nd = { ...d, dispatchedReplacementQty: q, dispatchReplacementDocHash: message.docHash, status: "ReplacementDispatched" };
        event = ev("ReplacementDispatched", { dispatchedQty: q, docHash: message.docHash });
        break;
      }
      case "confirmReplacementReceiptWithSig": {
        const q = Number(message.actualReceivedQty);
        if (q > d.dispatchedReplacementQty) {
          revert("ERR_OVERDELIVERY", `actualReceivedQty (${q}) exceeds dispatchedReplacementQty (${d.dispatchedReplacementQty})`);
        }
        const remaining = d.shippedQty - d.receivedQty - q;
        nd = { ...d, confirmedReplacementQty: q, receiptDocHashes: [d.receiptDocHashes[0], message.docHash],
               status: remaining === 0 ? "Closed" : "PartialShortage" };
        event = remaining === 0 ? ev("DeliveryClosed", { totalReceivedQty: d.receivedQty + q })
                                : ev("PartialReplacementReceived", { actualReceivedQty: q, remainingShortage: remaining });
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
