// =====================================================================
//  CẤU HÌNH DAPP — luồng 6 bước, khớp contract DeliveryReconciliation.vy
//  ABI + địa chỉ: js/abi.js, js/deployments.js (sinh bởi tools/sync_contract.mjs từ shared/)
//  Kiểu ký, chứng từ, ca demo: fixture v3.0.1-level2
// =====================================================================
import { DEPLOYMENTS } from "./deployments.js";

export const FIXTURE_VERSION = "3.0.1-level2";

// ---------- 1. Mạng & chế độ chạy ----------
// Mặc định: CHẾ ĐỘ GIẢ LẬP (contract mô phỏng trong trình duyệt, không cần MetaMask).
// Thêm ?network=anvil hoặc ?network=sepolia vào URL để chạy với contract thật qua MetaMask.
export const NETWORKS = {
  anvil: {
    chainId: 31337, chainIdHex: "0x7a69", name: "Anvil 31337",
    explorer: null,
    rpcUrls: [DEPLOYMENTS.anvil?.rpcUrl ?? "http://127.0.0.1:8545"],
    contractAddress: DEPLOYMENTS.anvil?.contractAddress ?? null,
    deployBlock: 0,
    // Gợi ý vai trò để hiện huy hiệu: tài khoản mặc định #1, #2 của Anvil (trùng fixture).
    // Contract KHÔNG có danh sách vai trò: ví nào khai xuất thì là nhà cung cấp của phiếu đó.
    roles: { supplier: ["0x70997970C51812dc3A010C7d01b50e0d17dc79C8"], receiver: ["0x3C44CdDdB6a900fa2b585dd299e03d12FA4293BC"] },
  },
  sepolia: {
    chainId: 11155111, chainIdHex: "0xaa36a7", name: "Sepolia",
    explorer: DEPLOYMENTS.sepolia?.explorer ?? "https://sepolia.etherscan.io",
    rpcUrls: ["https://rpc.sepolia.org"],
    contractAddress: DEPLOYMENTS.sepolia?.contractAddress ?? null,   // chờ deploy Sepolia
    deployBlock: 0,                                                   // TODO: block deploy Sepolia
    // ⚠️ KHÔNG dùng ví mẫu 0x7099… / 0x3C44… trên Sepolia (khóa bí mật công khai).
    roles: { supplier: [], receiver: [] },                            // TODO: ví test Sepolia của nhóm
  },
};

const urlNetwork = (() => {
  try { return new URLSearchParams(globalThis.location?.search ?? "").get("network"); } catch { return null; }
})();
// null = giả lập
export const ACTIVE_NETWORK = NETWORKS[urlNetwork] ? urlNetwork : null;
export const NETWORK = NETWORKS[ACTIVE_NETWORK ?? "anvil"];

// ---------- 2. Contract ----------
export const CONTRACT_ADDRESS = ACTIVE_NETWORK ? (NETWORK.contractAddress ?? "") : "";
export const NETWORK_NOT_DEPLOYED = !!ACTIVE_NETWORK && !CONTRACT_ADDRESS;
export const DEPLOY_BLOCK = NETWORK.deployBlock;
export const ROLE_ADDRESSES = NETWORK.roles;

// ---------- 3. Trạng thái phiếu (DATASET_SPECIFICATION v3.0.1, mục 3.2) ----------
// uint8: 0 Unset, 1 Created, 2 Received, 3 ReplacementProposed, 4 ReplacementAccepted,
//        5 ReplacementDispatched, 6 PartialShortage, 7 Closed  (= STATUS_* trong DeliveryReconciliation.vy)
export const STATUS = {
  Created:               { value: 1, label: "Đã khai xuất",       color: "blue"   },
  Received:              { value: 2, label: "Thiếu hàng",         color: "amber"  },
  ReplacementProposed:   { value: 3, label: "Đã đề xuất bù",      color: "orange" },
  ReplacementAccepted:   { value: 4, label: "Đã chấp nhận bù",    color: "purple" },
  ReplacementDispatched: { value: 5, label: "Đã xuất bù",         color: "teal"   },
  PartialShortage:       { value: 6, label: "Bù chưa đủ (mở)",    color: "red"    },
  Closed:                { value: 7, label: "Đã đóng",            color: "green"  },
};

export function statusName(value) {
  if (typeof value === "string" && STATUS[value]) return value;
  const n = Number(value);
  return Object.keys(STATUS).find((k) => STATUS[k].value === n) ?? null;
}

// ---------- 4. Sáu thao tác (khóa = tên hàm trong fixture_interface.json) ----------
// signed: có khai báo EIP-712 (bước 1, 2, 5, 6). Bước 3, 4 chỉ kiểm tra vai trò người gửi.
// round : 1 = giao ban đầu, 2 = giao bù.  qtyField: trường số lượng của bước.
export const ACTIONS = {
  createDeliveryWithSig:            { step: 1, role: "supplier", signed: true,  round: null, requires: null,
                                      qtyField: "shippedQty", label: "Khai xuất ban đầu" },
  confirmReceiptWithSig:            { step: 2, role: "receiver", signed: true,  round: 1, requires: "Created",
                                      qtyField: "receivedQty", label: "Xác nhận nhận ban đầu" },
  proposeReplacement:               { step: 3, role: "supplier", signed: false, round: 2, requires: "Received",
                                      qtyField: "proposedQty", label: "Đề xuất giao bù" },
  acceptReplacement:                { step: 4, role: "receiver", signed: false, round: 2, requires: "ReplacementProposed",
                                      qtyField: null, label: "Chấp nhận giao bù" },
  dispatchReplacementWithSig:       { step: 5, role: "supplier", signed: true,  round: 2, requires: "ReplacementAccepted",
                                      qtyField: "dispatchedQty", label: "Xác nhận xuất bù" },
  confirmReplacementReceiptWithSig: { step: 6, role: "receiver", signed: true,  round: 2, requires: "ReplacementDispatched",
                                      qtyField: "actualReceivedQty", label: "Xác nhận thực nhận bù" },
};

export const NEXT_ACTION = {
  Created: "confirmReceiptWithSig",
  Received: "proposeReplacement",
  ReplacementProposed: "acceptReplacement",
  ReplacementAccepted: "dispatchReplacementWithSig",
  ReplacementDispatched: "confirmReplacementReceiptWithSig",
};

// ---------- 5. Mã hóa ID & chứng từ ----------
// deliveryId = keccak256(utf8("BIGBANG-IS355-DELIVERY-{scenarioId}-{itemCode}-{batchNum:04d}"))
export const DELIVERY_ID_PREFIX = "BIGBANG-IS355-DELIVERY";
// docHash   = keccak256(utf8(json.dumps(doc, sort_keys=True, separators=(",", ":"), ensure_ascii=False)))

// ---------- 6. EIP-712 (eip712_schemas.json v3.0.1) ----------
// Domain thật dùng chainId + verifyingContract của bản deploy; name/version lấy từ schema.
export const EIP712_DOMAIN = { name: "DeliveryReconciliation", version: "1.0" };

export const EIP712_TYPES = {
  createDeliveryWithSig: {
    DeliveryDispatch: [
      { name: "deliveryId", type: "bytes32" },
      { name: "receiver",   type: "address" },
      { name: "itemCode",   type: "string"  },
      { name: "shippedQty", type: "uint256" },
      { name: "docHash",    type: "bytes32" },
      { name: "nonce",      type: "uint256" },
      { name: "deadline",   type: "uint256" },
    ],
  },
  confirmReceiptWithSig: {
    ReceivingReport: [
      { name: "deliveryId",  type: "bytes32" },
      { name: "receivedQty", type: "uint256" },
      { name: "round",       type: "uint256" },
      { name: "docHash",     type: "bytes32" },
      { name: "nonce",       type: "uint256" },
      { name: "deadline",    type: "uint256" },
    ],
  },
  dispatchReplacementWithSig: {
    ReplacementDispatch: [
      { name: "deliveryId",    type: "bytes32" },
      { name: "dispatchedQty", type: "uint256" },
      { name: "round",         type: "uint256" },
      { name: "docHash",       type: "bytes32" },
      { name: "nonce",         type: "uint256" },
      { name: "deadline",      type: "uint256" },
    ],
  },
  confirmReplacementReceiptWithSig: {
    ReplacementReceipt: [
      { name: "deliveryId",        type: "bytes32" },
      { name: "actualReceivedQty", type: "uint256" },
      { name: "round",             type: "uint256" },
      { name: "docHash",           type: "bytes32" },
      { name: "nonce",             type: "uint256" },
      { name: "deadline",          type: "uint256" },
    ],
  },
};

// deadline = timestamp block hiện tại + 3600 (fixture_interface.json: deadlinePolicy)
export const DEADLINE_SECONDS = 3600;

// Tham số gọi hàm theo abiArgumentOrder. m = message, s = {v, r, s}, signer = địa chỉ người ký.
export const CALL_ARGS = {
  createDeliveryWithSig: (m, s, signer) =>
    [m.deliveryId, m.receiver, m.itemCode, m.shippedQty, m.docHash, m.nonce, m.deadline, signer, s.v, s.r, s.s],
  confirmReceiptWithSig: (m, s, signer) =>
    [m.deliveryId, m.receivedQty, m.round, m.docHash, m.nonce, m.deadline, signer, s.v, s.r, s.s],
  proposeReplacement: (m) => [m.deliveryId, m.proposedQty, m.docHash],
  acceptReplacement: (m) => [m.deliveryId],
  dispatchReplacementWithSig: (m, s) =>
    [m.deliveryId, m.dispatchedQty, m.round, m.docHash, m.nonce, m.deadline, s.v, s.r, s.s],
  confirmReplacementReceiptWithSig: (m, s) =>
    [m.deliveryId, m.actualReceivedQty, m.round, m.docHash, m.nonce, m.deadline, s.v, s.r, s.s],
};

// Chuẩn hóa struct Delivery mà getDelivery() trả về -> object DApp dùng.
// Thứ tự trường theo DeliveryReconciliation.vy (struct Delivery).
export function mapDelivery(raw) {
  const g = (name, i) => raw[name] ?? raw[i];
  const hashes = g("receiptDocHashes", 13) ?? [];
  const status = statusName(g("status", 14));
  return {
    deliveryId:               g("deliveryId", 0),
    supplier:                 g("supplier", 1),
    receiver:                 g("receiver", 2),
    itemCode:                 g("itemCode", 3),
    shippedQty:               Number(g("shippedQty", 4)),
    receivedQty:              Number(g("receivedQty", 5)),
    proposedReplacementQty:   Number(g("proposedReplacementQty", 6)),
    dispatchedReplacementQty: Number(g("dispatchedReplacementQty", 7)),
    confirmedReplacementQty:  Number(g("confirmedReplacementQty", 8)),
    remainingShortage:        Number(g("remainingShortage", 9)),
    dispatchDocHash:            g("dispatchDocHash", 10),
    proposalDocHash:            g("proposalDocHash", 11),
    dispatchReplacementDocHash: g("dispatchReplacementDocHash", 12),
    receiptDocHashes:           [hashes[0], hashes[1]],
    status,
    exists:                   status !== null,   // STATUS_UNSET (0) = chưa có phiếu
  };
}

// Hàm đọc nonce: getNonce(signer)
export const NONCE_FUNCTION = "getNonce";

// ---------- 7. Mã lỗi revert -> câu tiếng Việt (chuỗi assert trong DeliveryReconciliation.vy) ----------
export const ERROR_TEXT = {
  ERR_INVALID_ID:                     "deliveryId không được bằng 0",
  ERR_INVALID_PARTICIPANT:            "Địa chỉ nhà cung cấp / kho nhận không hợp lệ (kho phải khác nhà cung cấp)",
  ERR_INVALID_ITEM_CODE:              "Mã hàng (SKU) không được để trống",
  ERR_DUPLICATE_ID:                   "Mã phiếu đã tồn tại",
  ERR_ZERO_SHIPMENT:                  "Số lượng xuất phải lớn hơn 0",
  ERR_OVERDELIVERY:                   "Số nhận vượt số đã xuất (đề tài không xử lý giao dư)",
  ERR_UNAUTHORIZED_CALLER:            "Ví gửi giao dịch không đúng vai trò của phiếu",
  ERR_INVALID_STATE_ORDER:            "Sai thứ tự bước so với trạng thái hiện tại của phiếu",
  ERR_INVALID_ROUND:                  "Sai đợt giao (round): giao ban đầu là 1, giao bù là 2",
  ERR_MUTATION_ON_CLOSED:             "Phiếu đã đóng, không thể thay đổi",
  ERR_INVALID_SIGNATURE:              "Chữ ký không khớp người gửi hoặc nội dung đã bị sửa",
  ERR_SIGNATURE_REPLAY:               "Nonce sai: chữ ký đã được dùng",
  ERR_DEADLINE_EXPIRED:               "Chữ ký đã quá hạn (deadline)",
  ERR_SECOND_REPLACEMENT_NOT_ALLOWED: "Đã dùng đợt bù duy nhất, không được đề xuất bù lần hai",
  ERR_INVALID_PROPOSAL_QTY:           "Số đề xuất bù phải bằng toàn bộ lượng thiếu ban đầu",
  ERR_DISPATCH_QTY_MISMATCH:          "Số xuất bù phải bằng số bù đã chấp nhận",
};
