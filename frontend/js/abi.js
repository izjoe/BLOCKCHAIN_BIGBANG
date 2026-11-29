// ABI GIẢ ĐỊNH (dạng human-readable của ethers v6), dựng từ fixture_interface.json v3.0.1.
// Hàm ghi + getNonce theo đúng abiArgumentOrder của fixture. getDelivery và tham số event
// là phỏng đoán. Khi có ABI biên dịch từ `ape compile` (.build/), thay toàn bộ mảng này,
// rồi sửa CALL_ARGS và mapDelivery() trong config.js nếu khác.
// TODO(ABI)
export const ABI = [
  "function createDeliveryWithSig(bytes32 deliveryId, address receiver, string itemCode, uint256 shippedQty, bytes32 docHash, uint256 nonce, uint256 deadline, address supplier, uint8 v, bytes32 r, bytes32 s)",
  "function confirmReceiptWithSig(bytes32 deliveryId, uint256 receivedQty, uint256 round, bytes32 docHash, uint256 nonce, uint256 deadline, address receiver, uint8 v, bytes32 r, bytes32 s)",
  "function proposeReplacement(bytes32 deliveryId, uint256 proposedQty, bytes32 docHash)",
  "function acceptReplacement(bytes32 deliveryId)",
  "function dispatchReplacementWithSig(bytes32 deliveryId, uint256 dispatchedQty, uint256 round, bytes32 docHash, uint256 nonce, uint256 deadline, uint8 v, bytes32 r, bytes32 s)",
  "function confirmReplacementReceiptWithSig(bytes32 deliveryId, uint256 actualReceivedQty, uint256 round, bytes32 docHash, uint256 nonce, uint256 deadline, uint8 v, bytes32 r, bytes32 s)",

  "function getNonce(address signer) view returns (uint256)",
  "function getDelivery(bytes32 deliveryId) view returns (tuple(address supplier, address receiver, string itemCode, uint256 shippedQty, uint256 receivedQty, uint256 proposedReplacementQty, uint256 dispatchedReplacementQty, uint256 confirmedReplacementQty, bytes32 dispatchDocHash, bytes32[2] receiptDocHashes, bytes32 proposalDocHash, bytes32 dispatchReplacementDocHash, uint8 status, bool replacementUsed))",

  "event DeliveryCreated(bytes32 indexed deliveryId, address indexed supplier, uint256 shippedQty, bytes32 docHash)",
  "event ReceiptConfirmed(bytes32 indexed deliveryId, address indexed receiver, uint256 receivedQty, bytes32 docHash)",
  "event ReplacementProposed(bytes32 indexed deliveryId, address indexed supplier, uint256 proposedQty, bytes32 docHash)",
  "event ReplacementAccepted(bytes32 indexed deliveryId, address indexed receiver, uint256 proposedQty)",
  "event ReplacementDispatched(bytes32 indexed deliveryId, address indexed supplier, uint256 dispatchedQty, bytes32 docHash)",
  "event PartialReplacementReceived(bytes32 indexed deliveryId, address indexed receiver, uint256 actualReceivedQty, uint256 remainingShortage)",
  "event DeliveryClosed(bytes32 indexed deliveryId, address indexed receiver, uint256 totalReceivedQty)",
];
