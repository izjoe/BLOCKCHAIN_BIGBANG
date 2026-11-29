// Tiện ích dùng chung: mã hóa deliveryId, JSON chuẩn hóa + docHash, dựng payload EIP-712.
// Không đụng tới window/DOM để chạy được cả trong trình duyệt lẫn Node (tests/).
import { ethers } from "../vendor/ethers.min.js";
import { EIP712_DOMAIN, EIP712_TYPES, DELIVERY_ID_PREFIX } from "./config.js";

// ---------- deliveryId ----------
// "S01", "STEEL-BOLT-M8", 1  ->  "BIGBANG-IS355-DELIVERY-S01-STEEL-BOLT-M8-0001"  ->  keccak256
export function deliveryIdPreimage(scenarioId, itemCode, batchNum = 1) {
  const s = String(scenarioId ?? "").trim();
  const c = String(itemCode ?? "").trim();
  const b = Number(batchNum);
  if (!s) throw new Error("Thiếu mã phiếu / mã kịch bản");
  if (!c) throw new Error("Thiếu mã hàng (SKU)");
  if (!Number.isInteger(b) || b < 0 || b > 9999) throw new Error("Số lô phải là số nguyên 0–9999");
  return `${DELIVERY_ID_PREFIX}-${s}-${c}-${String(b).padStart(4, "0")}`;
}

export function encodeDeliveryId(scenarioId, itemCode, batchNum = 1) {
  return ethers.keccak256(ethers.toUtf8Bytes(deliveryIdPreimage(scenarioId, itemCode, batchNum)));
}

export function checkItemCode(text) {
  const t = String(text ?? "").trim();
  const n = ethers.toUtf8Bytes(t).length;
  if (n < 1 || n > 32) throw new Error("Mã hàng (SKU) phải dài 1–32 byte");
  return t;
}

// ---------- JSON chuẩn hóa + docHash ----------
// Tương đương Python: json.dumps(doc, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
export function canonicalJson(value) {
  if (value === null || typeof value !== "object") {
    if (typeof value === "number" && !Number.isInteger(value)) {
      throw new Error("Chứng từ chỉ được chứa số nguyên (số thực có thể băm khác giữa Python và JS)");
    }
    return JSON.stringify(value);
  }
  if (Array.isArray(value)) return "[" + value.map(canonicalJson).join(",") + "]";
  const keys = Object.keys(value).sort((a, b) => (a < b ? -1 : a > b ? 1 : 0));
  return "{" + keys.map((k) => JSON.stringify(k) + ":" + canonicalJson(value[k])).join(",") + "}";
}

export function docHashOf(doc) {
  return ethers.keccak256(ethers.toUtf8Bytes(canonicalJson(doc)));
}

// Đọc file JSON người dùng chọn -> { doc, canonical, hash }
export async function hashJsonFile(file) {
  const text = await file.text();
  let doc;
  try { doc = JSON.parse(text); } catch { throw new Error(`File ${file.name} không phải JSON hợp lệ`); }
  const canonical = canonicalJson(doc);
  return { doc, canonical, hash: ethers.keccak256(ethers.toUtf8Bytes(canonical)) };
}

// ---------- EIP-712 ----------
export function buildDomain(chainId, verifyingContract) {
  return { ...EIP712_DOMAIN, chainId, verifyingContract };
}

// Trả về { domain, types, message, primary } để ví ký. Chỉ giữ đúng các trường trong kiểu.
export function buildTypedData(action, message, chainId, verifyingContract) {
  const types = EIP712_TYPES[action];
  if (!types) throw new Error(`Thao tác ${action} không có khai báo EIP-712`);
  const primary = Object.keys(types)[0];
  const value = {};
  for (const f of types[primary]) {
    if (message[f.name] === undefined) throw new Error(`Payload thiếu trường ${f.name}`);
    value[f.name] = message[f.name];
  }
  return { domain: buildDomain(chainId, verifyingContract), types, message: value, primary };
}

export function typedDigest(typed) {
  return ethers.TypedDataEncoder.hash(typed.domain, typed.types, typed.message);
}

export function recoverSigner(typed, signature) {
  return ethers.verifyTypedData(typed.domain, typed.types, typed.message, signature);
}
