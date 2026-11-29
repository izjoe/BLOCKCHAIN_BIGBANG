// Mẫu chứng từ off-chain theo sampleCommercialDocuments trong eip712_schemas.json v3.0.1.
// Với S21 (cùng năm 2026), các mẫu bước 1, 2, 5, 6 cho ra ĐÚNG docHash của fixture (xem tests/).
// Bước 3 (đề xuất bù) có docHash nhưng fixture chưa có mẫu chứng từ: tạm dựng theo cùng kiểu.
// Chỉ docHash = keccak256(JSON chuẩn hóa) được đưa lên chain; file JSON gốc do bên lập lưu.

export const DOC_TYPE = {
  createDeliveryWithSig: "GoodsDispatchNote",
  confirmReceiptWithSig: "WarehouseIntakeReport",
  proposeReplacement: "ReplacementProposal",
  dispatchReplacementWithSig: "ReplacementDispatchNote",
  confirmReplacementReceiptWithSig: "ReplacementIntakeReport",
};

// "S21" -> "021"; nhãn khác giữ nguyên
const poNumber = (tag) => { const m = /^S(\d{1,3})$/i.exec(tag); return m ? m[1].padStart(3, "0") : tag; };

// ctx: { label, deliveryId, supplier, receiver, itemCode, shippedQty, receivedQty,
//        proposedQty, dispatchedQty, qty (số lượng của bước hiện tại), year?, warehouseCode?, unit? }
export function buildDocument(action, ctx) {
  const tag = String(ctx.label ?? "").split("·")[0].trim() || "DOC";
  const year = ctx.year ?? new Date().getFullYear();
  const unit = ctx.unit ?? "PCS";
  const warehouseCode = ctx.warehouseCode ?? "WH-MFG-02";
  switch (action) {
    case "createDeliveryWithSig":
      return {
        documentType: "GoodsDispatchNote",
        documentNumber: `GDN-${year}-${tag}`,
        round: 1,
        poReference: `PO-UIT-${year}-${poNumber(tag)}`,
        supplierAddress: ctx.supplier,
        receiverAddress: ctx.receiver,
        itemCode: ctx.itemCode,
        shippedQty: ctx.qty,
        unit,
      };
    case "confirmReceiptWithSig":
      return {
        documentType: "WarehouseIntakeReport",
        documentNumber: `WIR-${year}-${tag}-R1`,
        linkedDeliveryId: ctx.deliveryId,
        round: 1,
        warehouseCode,
        declaredShippedQty: ctx.shippedQty,
        actualReceivedQty: ctx.qty,
        shortageQty: ctx.shippedQty - ctx.qty,
      };
    case "proposeReplacement":   // TODO(SCHEMA): chưa có mẫu chính thức
      return {
        documentType: "ReplacementProposal",
        documentNumber: `RPL-${year}-${tag}-R2`,
        linkedDeliveryId: ctx.deliveryId,
        round: 2,
        supplierAddress: ctx.supplier,
        itemCode: ctx.itemCode,
        initialShortageQty: ctx.shippedQty - ctx.receivedQty,
        proposedQty: ctx.qty,
        unit,
      };
    case "dispatchReplacementWithSig":
      return {
        documentType: "ReplacementDispatchNote",
        documentNumber: `RDN-${year}-${tag}-R2`,
        linkedDeliveryId: ctx.deliveryId,
        round: 2,
        supplierAddress: ctx.supplier,
        itemCode: ctx.itemCode,
        dispatchedQty: ctx.qty,
        unit,
      };
    case "confirmReplacementReceiptWithSig":
      return {
        documentType: "ReplacementIntakeReport",
        documentNumber: `WIR-${year}-${tag}-R2`,
        linkedDeliveryId: ctx.deliveryId,
        round: 2,
        warehouseCode,
        dispatchedReplacementQty: ctx.dispatchedQty,
        actualReplacementReceivedQty: ctx.qty,
        remainingOpenShortageQty: ctx.shippedQty - ctx.receivedQty - ctx.qty,
      };
    default:
      return null;
  }
}
