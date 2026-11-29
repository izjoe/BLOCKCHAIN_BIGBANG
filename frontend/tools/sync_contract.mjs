// Chép ABI và cấu hình mạng do nhóm Smart contract, Ape và Sepolia phát hành trong shared/
// vào frontend/js/ (trình duyệt không đọc được tệp ngoài thư mục web).
//
//   node tools/sync_contract.mjs
//
// Đọc:  ../shared/DeliveryReconciliation.abi.json, ../shared/network_config.json
// Ghi:  js/abi.js, js/deployments.js   (TỰ SINH, không sửa tay)
import { readFileSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const root = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const shared = join(root, "..", "shared");

const abiRaw = JSON.parse(readFileSync(join(shared, "DeliveryReconciliation.abi.json"), "utf8"));
const abi = Array.isArray(abiRaw) ? abiRaw : abiRaw.abi;
const net = JSON.parse(readFileSync(join(shared, "network_config.json"), "utf8"));

const header = "// TỰ SINH bởi tools/sync_contract.mjs từ shared/. Không sửa tay — sửa ở shared/ rồi chạy lại.\n";
writeFileSync(join(root, "js", "abi.js"),
  `${header}export const ABI = ${JSON.stringify(abi, null, 2)};\n`);

const pick = (n) => n && {
  chainId: n.chainId,
  contractAddress: n.contractAddress ?? null,
  rpcUrl: n.rpcUrl ?? null,
  explorer: n.explorerBaseUrl ?? null,
  deployTxHash: n.deployTxHash ?? null,
  status: n.status ?? null,
};
const deployments = {
  contractName: net.contractName,
  eip712Domain: net.eip712Domain,
  anvil: pick(net.networks.anvil),
  sepolia: pick(net.networks.sepolia),
};
writeFileSync(join(root, "js", "deployments.js"),
  `${header}export const DEPLOYMENTS = ${JSON.stringify(deployments, null, 2)};\n`);

const fns = abi.filter((x) => x.type === "function").length;
console.log(`OK: js/abi.js (${fns} hàm, ${abi.filter((x) => x.type === "event").length} event), js/deployments.js`);
console.log(`    anvil: ${deployments.anvil?.contractAddress ?? "—"} · sepolia: ${deployments.sepolia?.contractAddress ?? "chưa deploy"}`);
