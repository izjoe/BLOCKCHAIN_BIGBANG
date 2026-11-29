// =====================================================================
//  CẤU HÌNH DAPP — luồng 6 bước, theo fixture v3.0.1-level2
//  (data/snapshots/v3.0.1-level2: fixture_interface.json, eip712_schemas.json)
//  Chỗ còn chờ ABI đã biên dịch đánh dấu TODO(ABI).
// =====================================================================

export const FIXTURE_VERSION = "3.0.1-level2";

// ---------- 1. Mạng ----------
export const NETWORKS = {
  sepolia: {
    chainId: 11155111, chainIdHex: "0xaa36a7", name: "Sepolia",
    explorer: "https://sepolia.etherscan.io",
    rpcUrls: ["https://rpc.sepolia.org"],
  },
  local: {   // mạng Ape cục bộ (anvil / hardhat node)
    chainId: 31337, chainIdHex: "0x7a69", name: "Local 31337",
    explorer: null,
    rpcUrls: ["http://127.0.0.1:8545"],
  },
};
export const ACTIVE_NETWORK = "local";            // TODO(ABI): "local" khi tích hợp cục bộ, "sepolia" khi demo
export const NETWORK = NETWORKS[ACTIVE_NETWORK];

// ---------- 2. Contract ----------
// Để trống CONTRACT_ADDRESS  => DApp chạy CHẾ ĐỘ GIẢ LẬP (không cần MetaMask).
// Điền địa chỉ được bàn giao  => DApp chạy CHẾ ĐỘ THẬT trên NETWORK ở trên.
export const CONTRACT_ADDRESS = "";  // TODO(ABI)
export const DEPLOY_BLOCK = 0;       // TODO(ABI): block lúc deploy, để đọc lịch sử event nhanh hơn

// Ví theo vai trò (để DApp hiện huy hiệu vai trò và báo lỗi sớm). Lớp bảo vệ thật là contract.
// ⚠️ Trên Sepolia KHÔNG dùng ví mẫu 0x7099… / 0x3C44… (khóa bí mật công khai).
export const ROLE_ADDRESSES = {
  supplier: [],                      // TODO(ABI)
  receiver: [],                      // TODO(ABI)
};

// ---------- 3. Trạng thái phiếu (DATASET_SPECIFICATION v3.0.1, mục 3.2) ----------
// uint8: 0 Unset, 1 Created, 2 Received, 3 ReplacementProposed, 4 ReplacementAccepted,
//        5 ReplacementDispatched, 6 PartialShortage, 7 Closed.   TODO(ABI): đối chiếu enum Vyper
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

// Chuẩn hóa dữ liệu getDelivery() trả về -> object DApp dùng (tên trường theo data dictionary v3.0.1).
// TODO(ABI): sửa theo đúng struct trong Vyper.
export function mapDelivery(raw) {
  const g = (name, i) => raw[name] ?? raw[i];
  const hashes = g("receiptDocHashes", 9) ?? [];
  return {
    supplier:                 g("supplier", 0),
    receiver:                 g("receiver", 1),
    itemCode:                 g("itemCode", 2),
    shippedQty:               Number(g("shippedQty", 3)),
    receivedQty:              Number(g("receivedQty", 4)),
    proposedReplacementQty:   Number(g("proposedReplacementQty", 5)),
    dispatchedReplacementQty: Number(g("dispatchedReplacementQty", 6)),
    confirmedReplacementQty:  Number(g("confirmedReplacementQty", 7)),
    dispatchDocHash:            g("dispatchDocHash", 8),
    receiptDocHashes:           [hashes[0], hashes[1]],
    proposalDocHash:            g("proposalDocHash", 10),
    dispatchReplacementDocHash: g("dispatchReplacementDocHash", 11),
    status:                   statusName(g("status", 12)),
    replacementUsed:          Boolean(g("replacementUsed", 13)),
    exists:                   statusName(g("status", 12)) !== null,
  };
}

// Hàm đọc nonce (fixture_interface.json: noncePolicy "getNonce(expectedSigner)")
export const NONCE_FUNCTION = "getNonce";

// ---------- 7. Mã lỗi revert -> câu tiếng Việt (negative_fixtures.json v3.0.1) ----------
export const ERROR_TEXT = {
  ERR_DUPLICATE_ID:                   "Mã phiếu đã tồn tại",
  ERR_ZERO_SHIPMENT:                  "Số lượng xuất phải lớn hơn 0",
  ERR_OVERDELIVERY:                   "Số nhận vượt số đã xuất (đề tài không xử lý giao dư)",
  ERR_UNAUTHORIZED_CALLER:            "Ví gửi giao dịch không đúng vai trò của phiếu",
  ERR_INVALID_STATE_ORDER:            "Sai thứ tự bước so với trạng thái hiện tại của phiếu",
  ERR_MUTATION_ON_CLOSED:             "Phiếu đã đóng, không thể thay đổi",
  ERR_INVALID_SIGNATURE:              "Chữ ký không khớp người gửi hoặc nội dung đã bị sửa",
  ERR_SIGNATURE_REPLAY:               "Nonce sai: chữ ký đã được dùng",
  ERR_DEADLINE_EXPIRED:               "Chữ ký đã quá hạn (deadline)",
  ERR_SECOND_REPLACEMENT_NOT_ALLOWED: "Đã dùng đợt bù duy nhất, không được đề xuất bù lần hai",
  ERR_DISPATCH_QTY_MISMATCH:          "Số xuất bù phải bằng số bù đã chấp nhận",
  // Hai mã dưới không có trong fixture: DApp giả lập tự đặt để báo lỗi rõ hơn.
  ERR_INVALID_REPLACEMENT_QTY:        "Số đề xuất bù phải bằng toàn bộ lượng thiếu ban đầu",
  ERR_DELIVERY_NOT_FOUND:             "Phiếu không tồn tại",
  ERR_INVALID_RECEIVER:               "Thiếu hoặc sai địa chỉ ví kho nhận",
};
