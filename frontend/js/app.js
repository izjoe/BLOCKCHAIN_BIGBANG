// =====================================================================
//  APP — giao diện + luồng 6 bước (fixture v3.0.1-level2):
//  kiểm tra mạng/vai trò/trạng thái → (bước 1,2,5,6: ký EIP-712) → gửi giao dịch
// =====================================================================
import { ethers } from "../vendor/ethers.min.js";
import * as C from "./config.js";
import { encodeDeliveryId, deliveryIdPreimage, checkItemCode, canonicalJson, docHashOf, hashJsonFile } from "./eip712.js";
import { buildDocument } from "./docs.js";
import { DEMO_SCENARIOS, DEMO_FIXTURE_VERSION } from "./fixture-demo.js";
import { MockBackend } from "./backend-mock.js";
import { ChainBackend } from "./backend-chain.js";

const $ = (s, el = document) => el.querySelector(s);
const S = { backend: null, account: null, chainOk: false, currentId: null, currentLabel: null, currentDelivery: null, lastSigned: null };

const ROLE_LABEL = { supplier: "Nhà cung cấp", receiver: "Kho nhận" };
const STEP_LABEL = ["① Khai xuất", "② Nhận ban đầu", "③ Đề xuất bù", "④ Chấp nhận bù", "⑤ Xuất bù", "⑥ Nhận bù"];
const STEPS_DONE = { Created: 1, Received: 2, ReplacementProposed: 3, ReplacementAccepted: 4, ReplacementDispatched: 5, PartialShortage: 6 };
const EVENT_LABEL = {
  DeliveryCreated: "① Nhà cung cấp khai xuất",
  ReceiptConfirmed: "② Kho xác nhận nhận ban đầu (thiếu hàng)",
  ReplacementProposed: "③ Nhà cung cấp đề xuất bù",
  ReplacementAccepted: "④ Kho chấp nhận phương án bù",
  ReplacementDispatched: "⑤ Nhà cung cấp xác nhận xuất bù",
  PartialReplacementReceived: "⑥ Kho nhận bù chưa đủ (phiếu vẫn mở)",
  DeliveryClosed: "✅ Phiếu đóng (đủ số lượng)",
};
const DEMO_HINT = {
  S01: "S01 · Path A: kho nhận 100 → phiếu đóng sau 2 giao dịch.",
  S11: "S11 · Path B: nhận 95 → đề xuất bù 5 → chấp nhận → xuất bù 5 → nhận bù 5 → đóng sau 6 giao dịch.",
  S21: "S21: nhận 95 → bù 5 → chấp nhận → xuất bù 5 → nhận bù 3 → PartialShortage, còn thiếu 2.",
};

const short = (a) => (a ? `${a.slice(0, 6)}…${a.slice(-4)}` : "—");
const same = (a, b) => !!a && !!b && a.toLowerCase() === b.toLowerCase();
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const json = (o) => JSON.stringify(o, (_, v) => (typeof v === "bigint" ? v.toString() : v), 2);
const isZero = (h) => !h || /^0x0*$/i.test(h);

// Tên hiển thị của ví. MetaMask không cho trang web đọc tên tài khoản (chỉ địa chỉ),
// nên người dùng tự đặt tên một lần; lưu trong trình duyệt (localStorage), không gửi đi đâu.
const NAME_KEY = "bigbang-dapp-wallet-names-v1";
function loadNames() { try { return JSON.parse(localStorage.getItem(NAME_KEY)) ?? {}; } catch { return {}; } }
function nameOf(addr) {
  if (!addr) return null;
  const custom = loadNames()[addr.toLowerCase()];
  return custom ?? null;
}
function setName(addr, name) {
  const all = loadNames();
  if (name) all[addr.toLowerCase()] = name; else delete all[addr.toLowerCase()];
  try { localStorage.setItem(NAME_KEY, JSON.stringify(all)); } catch { /* bỏ qua */ }
}

// Vai trò: contract không có danh sách vai trò, nên ưu tiên vai trò trên PHIẾU ĐANG MỞ.
function roleOnDelivery(addr, d = S.currentDelivery) {
  if (!d) return null;
  if (same(d.supplier, addr)) return "supplier";
  if (same(d.receiver, addr)) return "receiver";
  return null;
}
function roleOf(addr) {
  const onDelivery = roleOnDelivery(addr);
  if (onDelivery) return onDelivery;
  const r = S.backend.roleAddresses;
  if (r.supplier.some((x) => same(x, addr))) return "supplier";
  if (r.receiver.some((x) => same(x, addr))) return "receiver";
  return null;
}
function testFlags() {
  return { skip: $("#tSkipCheck").checked, tamper: $("#tTamper").checked, replay: $("#tReplay").checked,
           expired: $("#tExpired").checked, force: $("#tForce").checked };
}
function dappError(msg) { const e = new Error(msg); e.dappCheck = true; return e; }
const autoBatch = (scenario) => { const m = /^S(\d{1,4})$/i.exec(String(scenario).trim()); return m ? Number(m[1]) : 1; };
const labelFor = (scenario, sku, batch) => `${scenario} · ${sku} · ${String(batch).padStart(4, "0")}`;

// ---------------------------------------------------------------- khởi động
async function boot() {
  renderModeSwitch();
  if (C.NETWORK_NOT_DEPLOYED) {
    showBanner(`⚠️ Contract chưa được deploy trên <b>${esc(C.NETWORK.name)}</b> (chưa có địa chỉ trong <code>shared/network_config.json</code>). ` +
      `Chạy <code>node tools/sync_contract.mjs</code> sau khi có địa chỉ, hoặc dùng chế độ giả lập / Anvil.`, "error");
    $("#connectBtn").disabled = true;
    return;
  }
  S.backend = C.CONTRACT_ADDRESS ? new ChainBackend() : new MockBackend();
  const mock = S.backend.mode === "mock";
  document.querySelectorAll(mock ? ".chain-only" : ".mock-only").forEach((el) => el.classList.add("hidden"));
  $("#modeBadge").textContent = mock ? `🧪 Giả lập · fixture ${C.FIXTURE_VERSION}` : `📜 ${C.NETWORK.name} · ${short(C.CONTRACT_ADDRESS)}`;
  $("#modeBadge").className = "badge info";

  try { await S.backend.init(); } catch (e) {
    showBanner(esc(e.message), "error");
    $("#connectBtn").disabled = true;
    return;
  }

  if (mock) {
    $("#connectBtn").classList.add("hidden");
    const sel = $("#mockAccount");
    sel.classList.remove("hidden");
    sel.innerHTML = S.backend.accounts.map((a, i) => `<option value="${i}">${a.name} · ${short(a.address)}</option>`).join("");
    sel.value = String(S.backend.state.accountIndex);
    sel.onchange = async () => { S.backend.setAccount(Number(sel.value)); await refreshWallet(); };
    showBanner(`<b>Chế độ giả lập</b> (fixture ${esc(DEMO_FIXTURE_VERSION)}): contract được mô phỏng trong trình duyệt theo đúng luật của ` +
      "<code>DeliveryReconciliation.vy</code>; chữ ký EIP-712 là thật (domain Anvil 31337), nhưng <b>số gas là giả</b>. " +
      "Chọn <b>Anvil</b> ở thanh trên để chạy với contract thật qua MetaMask.", "info");
  } else {
    const btn = $("#connectBtn");
    btn.onclick = async () => {
      btn.disabled = true;
      try {
        await S.backend.connect();
        await refreshWallet();
      } catch (e) {
        logError("Kết nối ví", e);
        showBanner(`Kết nối ví chưa thành công. ${esc(e.message)}`, "error");
      } finally {
        btn.disabled = false;
      }
    };
    S.backend.onWalletChange(() => refreshWallet());
  }

  $("#accountBadge").onclick = () => {
    if (!S.account) return;
    const cur = loadNames()[S.account.toLowerCase()] ?? nameOf(S.account) ?? "";
    const v = prompt(`Tên hiển thị cho ví ${S.account}\n(vd. "Kho Sepolia"; để trống để xóa tên)`, cur);
    if (v === null) return;
    setName(S.account, v.trim().slice(0, 32));
    renderHeader();
    if (S.currentId) renderDelivery();
  };

  bindForms();
  await refreshWallet();
  await refreshList();
}

async function refreshWallet() {
  const b = S.backend;
  if (b.mode === "mock") {
    S.account = await b.connect();
    S.chainOk = true;
    const recv = $("#createForm [name=receiver]");
    if (!recv.value) recv.value = b.accounts[1].address;
  } else {
    S.account = await b.currentAccount();
    const recv = $("#createForm [name=receiver]");
    const hint = b.roleAddresses.receiver?.[0];
    if (!recv.value && hint && !same(hint, S.account)) recv.value = hint;
    const chainId = await b.getChainId();
    S.chainOk = chainId === C.NETWORK.chainId;
    if (!S.chainOk) {
      showBanner(`⚠️ <b>Sai mạng.</b> MetaMask đang ở chainId ${chainId}, DApp cần <b>${C.NETWORK.name}</b> (chainId ${C.NETWORK.chainId}).`, "error",
        [{ text: `Chuyển sang ${C.NETWORK.name}`, onClick: () => b.switchNetwork().catch((e) => logError("Đổi mạng", e)) }]);
    } else if (!S.account) {
      showBanner(b.usesMobileWallet
        ? "Kết nối MetaMask Mobile để ký và gửi giao dịch Sepolia."
        : "Chưa kết nối ví. Bấm <b>Kết nối MetaMask</b> để bắt đầu.", "info");
    } else hideBanner();
  }
  renderHeader();
  refreshCreateDoc();
  if (S.currentId) await renderDelivery();
}

function renderHeader() {
  const net = $("#netBadge");
  const mock = S.backend.mode === "mock";
  net.textContent = mock ? `🌐 Giả lập · chainId ${S.backend.chainId}` : S.chainOk ? `🌐 ${C.NETWORK.name}` : "🌐 Sai mạng";
  net.className = `badge ${S.chainOk ? "ok" : "warn"}`;
  const acc = $("#accountBadge");
  if (!S.account) {
    acc.textContent = "Chưa kết nối";
    acc.className = "badge";
    if (!mock) $("#connectBtn").textContent = S.backend.usesMobileWallet
      ? "Kết nối MetaMask Mobile"
      : "Kết nối MetaMask";
    return;
  }
  const role = roleOf(S.account);
  const name = nameOf(S.account);
  const onDelivery = !!roleOnDelivery(S.account);
  const roleText = role ? `${ROLE_LABEL[role]}${onDelivery ? " của phiếu" : ""}`
    : S.currentDelivery ? "Không thuộc phiếu này" : null;
  acc.textContent = [name ?? short(S.account), name ? short(S.account) : null, roleText].filter(Boolean).join(" · ");
  acc.className = `badge account ${role ? "ok" : S.currentDelivery ? "warn" : ""}`;
  acc.title = `${S.account}\nBấm để đặt tên hiển thị cho ví này (chỉ lưu trong trình duyệt)`;
  if (!mock) {
    $("#connectBtn").textContent = S.backend.usesMobileWallet ? "Mở MetaMask Mobile" : "Chọn tài khoản";
    $("#connectBtn").title = "Mở MetaMask để cấp quyền / đổi tài khoản cho trang này";
  }
}

// ---------------------------------------------------------------- chọn chế độ
function renderModeSwitch() {
  const el = $("#modeSwitch");
  if (!el) return;
  const items = [["", "Giả lập"], ["anvil", "Anvil"], ["sepolia", "Sepolia"]];
  el.innerHTML = items.map(([k, t]) => {
    const on = (C.ACTIVE_NETWORK ?? "") === k;
    const dim = k && !C.NETWORKS[k].contractAddress ? " title=\"Chưa deploy\"" : "";
    return `<a class="${on ? "on" : ""}" href="?${k ? "network=" + k : ""}"${dim}>${t}${k && !C.NETWORKS[k].contractAddress ? " ·  chưa deploy" : ""}</a>`;
  }).join("");
}

// ---------------------------------------------------------------- banner
function showBanner(html, kind = "info", actions = []) {
  const el = $("#banner");
  el.className = `banner ${kind === "error" ? "error" : ""}`;
  el.innerHTML = `<div>${html}</div>`;
  for (const a of actions) {
    const btn = document.createElement("button");
    btn.className = "btn"; btn.textContent = a.text; btn.onclick = a.onClick;
    el.appendChild(btn);
  }
}
function hideBanner() { $("#banner").className = "banner hidden"; }

// ---------------------------------------------------------------- ô chứng từ JSON
// DApp chỉ đưa keccak256(JSON chuẩn hóa) lên chain; file gốc tải về để bên lập lưu off-chain.
function mountDocEditor(container, action, ctxFn) {
  container.innerHTML = `
    <div class="doc-head">
      <span>Chứng từ off-chain (JSON)</span>
      <span class="doc-btns">
        <label class="btn small filebtn">Chọn file JSON<input type="file" accept=".json,application/json" hidden /></label>
        <button type="button" class="btn small" data-act="regen">Tạo lại từ form</button>
        <button type="button" class="btn small" data-act="download">Tải JSON</button>
      </span>
    </div>
    <textarea class="mono" rows="7" spellcheck="false"></textarea>
    <div class="hint mono" data-role="hash">docHash: —</div>`;
  const ta = $("textarea", container);
  const hashEl = $("[data-role=hash]", container);
  const st = { dirty: false };
  const update = () => {
    try {
      const doc = JSON.parse(ta.value);
      const h = docHashOf(doc);
      hashEl.textContent = `docHash = keccak256(JSON chuẩn hóa) = ${h}`;
      hashEl.classList.remove("bad-text");
      container.dataset.hash = h;
      container.dataset.canonical = canonicalJson(doc);
      container.dataset.name = (doc.documentNumber || action) + ".json";
    } catch (e) {
      hashEl.textContent = `⚠️ JSON không hợp lệ: ${e.message}`;
      hashEl.classList.add("bad-text");
      delete container.dataset.hash;
    }
  };
  const regen = () => {
    const ctx = ctxFn();
    if (!ctx) { ta.value = ""; update(); return; }
    ta.value = JSON.stringify(buildDocument(action, ctx), null, 2);
    st.dirty = false;
    update();
  };
  ta.oninput = () => { st.dirty = true; update(); };
  $("input[type=file]", container).onchange = async (ev) => {
    const f = ev.target.files[0];
    if (!f) return;
    try {
      const { doc } = await hashJsonFile(f);
      ta.value = JSON.stringify(doc, null, 2);
      st.dirty = true;
      update();
    } catch (e) { logError("Đọc chứng từ", e); }
    ev.target.value = "";
  };
  $("[data-act=regen]", container).onclick = regen;
  $("[data-act=download]", container).onclick = () => {
    if (!container.dataset.hash) return logError("Tải chứng từ", dappError("JSON đang lỗi"));
    // tải đúng bytes đã băm (JSON chuẩn hóa) để đối chiếu lại được
    const blob = new Blob([container.dataset.canonical], { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob); a.download = container.dataset.name; a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  };
  container.refresh = () => { if (!st.dirty) regen(); };
  container.getHash = () => {
    if (!container.dataset.hash) throw dappError("Chứng từ JSON không hợp lệ");
    return container.dataset.hash;
  };
  regen();
  return container;
}

// ---------------------------------------------------------------- form khai xuất
function createCtx() {
  const f = $("#createForm");
  const scenario = f.scenario.value.trim();
  const sku = f.sku.value.trim();
  const batch = f.batch.value === "" ? autoBatch(scenario) : Number(f.batch.value);
  let deliveryId = null;
  try { deliveryId = encodeDeliveryId(scenario, sku, batch); } catch { /* chưa đủ thông tin */ }
  return { f, scenario, sku, batch, deliveryId, label: labelFor(scenario || "?", sku || "?", batch) };
}

function refreshCreateDoc() {
  const c = createCtx();
  $("#idPreview").textContent = c.deliveryId
    ? `deliveryId = keccak256("${deliveryIdPreimage(c.scenario, c.sku, c.batch)}") = ${c.deliveryId}`
    : "deliveryId: nhập mã phiếu và SKU";
  $("#createForm .doc").refresh?.();
}

function bindForms() {
  const cf = $("#createForm");
  mountDocEditor($("#createForm .doc"), "createDeliveryWithSig", () => {
    const c = createCtx();
    return { label: c.scenario, supplier: S.account ?? S.backend.roleAddresses.supplier[0],
             receiver: cf.receiver.value.trim(), itemCode: c.sku, qty: Number(cf.qty.value || 0) };
  });
  ["scenario", "batch", "sku", "receiver", "qty"].forEach((n) => (cf[n].oninput = refreshCreateDoc));
  document.querySelectorAll("[data-fill]").forEach((b) => (b.onclick = () => {
    const d = DEMO_SCENARIOS[b.dataset.fill];
    cf.scenario.value = b.dataset.fill; cf.batch.value = ""; cf.sku.value = d.itemCode; cf.qty.value = d.quantities.shippedQty;
    cf.receiver.value = d.steps[0].parameters.receiver;
    $("#fillHint").textContent = DEMO_HINT[b.dataset.fill]; $("#fillHint").classList.remove("hidden");
    refreshCreateDoc();
  }));

  cf.onsubmit = async (ev) => {
    ev.preventDefault();
    const t = testFlags();
    try {
      const c = createCtx();
      if (!ethers.isAddress(cf.receiver.value.trim())) throw dappError("Địa chỉ ví kho nhận không hợp lệ");
      const fields = {
        deliveryId: encodeDeliveryId(c.scenario, checkItemCode(c.sku), c.batch),
        receiver: ethers.getAddress(cf.receiver.value.trim()),
        itemCode: c.sku,
        shippedQty: BigInt(cf.qty.value || 0),
        docHash: $("#createForm .doc").getHash(),
      };
      if (!t.skip && fields.shippedQty <= 0n) throw dappError("Số lượng xuất phải lớn hơn 0");
      S.backend.rememberLabel(fields.deliveryId, c.label);
      const ok = await performAction("createDeliveryWithSig", fields, null, c.label);
      if (ok) await openDelivery(fields.deliveryId, c.label);
    } catch (e) { logError("Khai xuất", e); }
  };

  $("#lookupForm").onsubmit = async (ev) => {
    ev.preventDefault();
    const f = ev.target;
    const first = f.scenario.value.trim();
    try {
      if (/^0x[0-9a-f]{64}$/i.test(first)) {
        await openDelivery(first, S.backend.labelOf(first));
        return;
      }
      const sku = f.sku.value.trim();
      if (!sku) throw dappError("Nhập SKU, hoặc dán deliveryId 0x… vào ô đầu");
      const batch = f.batch.value === "" ? autoBatch(first) : Number(f.batch.value);
      const id = encodeDeliveryId(first, sku, batch);
      const label = labelFor(first, sku, batch);
      S.backend.rememberLabel(id, label);
      await openDelivery(id, label);
    } catch (e) { logError("Tra cứu", e); }
  };

  ["#tSkipCheck", "#tTamper", "#tReplay", "#tExpired", "#tForce"].forEach((s) => ($(s).onchange = () => S.currentId && renderDelivery()));
  $("#resetMock").onclick = async () => {
    if (S.backend.mode !== "mock") return;
    S.backend.reset(); S.currentId = null; S.currentDelivery = null; S.lastSigned = null; renderHeader();
    $("#deliveryCard").innerHTML = `<div class="empty">Đã xóa dữ liệu giả lập.</div>`;
    await refreshList();
  };
  $("#seedMock").onclick = seedMock;
}

// ---------------------------------------------------------------- luồng chính
// kiểm tra → (nếu có ký: lấy nonce, đặt deadline + round, ký EIP-712) → gửi giao dịch
async function performAction(action, fields, delivery, label) {
  const t = testFlags();
  const b = S.backend;
  const spec = C.ACTIONS[action];
  let entry = null;
  try {
    if (!S.account) throw dappError("Chưa kết nối ví");
    if (!S.chainOk) throw dappError(`Sai mạng: hãy chuyển MetaMask sang ${C.NETWORK.name}`);
    if (!t.skip) precheck(action, fields, delivery);

    let msg, signature;
    if (t.replay) {
      if (!S.lastSigned) throw dappError("Chưa có chữ ký nào trước đó để gửi lại");
      ({ action, label } = S.lastSigned);
      label = `${label} (gửi lại chữ ký cũ)`;
      msg = S.lastSigned.message;
      signature = S.lastSigned.signature;
    } else if (spec.signed) {
      const nonce = await b.getNonce(S.account);
      const now = await b.now();
      const deadline = BigInt(t.expired ? now - 1 : now + C.DEADLINE_SECONDS);
      const message = { ...fields, nonce, deadline, ...(spec.round !== null ? { round: BigInt(spec.round) } : {}) };
      if (b.mode === "mock") await mockWalletConfirm(action, message, true);
      const signed = await b.sign(action, message);
      msg = signed.typed.message;
      signature = signed.signature;
      S.lastSigned = { action, label, message: msg, signature };
    } else {
      if (b.mode === "mock") await mockWalletConfirm(action, fields, false);
      msg = fields;
      signature = null;
    }

    if (t.tamper && signature) {
      msg = { ...msg };
      const f = C.ACTIONS[action].qtyField;
      if (f) msg[f] = BigInt(msg[f]) + 1n;
    }

    const kind = signature ? "Đã ký EIP-712" : "Không cần chữ ký";
    entry = logTx("pending", `${C.ACTIONS[action].label} · ${label}`, `${kind}. Đang gửi giao dịch…`);
    const res = await b.send(action, msg, signature, {
      forceSend: t.force,
      onSubmitted: (h) => updateTx(entry, "pending", `Đã gửi ${txLink(h)}. Đang chờ vào block…`),
    });
    updateTx(entry, "ok", `✅ Thành công${res.event ? ` · event <b>${res.event}</b>` : ""} · gasUsed: <b>${res.gasUsed.toLocaleString("vi-VN")}</b>${res.fake ? " (số giả lập)" : ""} · ${txLink(res.txHash)}`);
    return true;
  } catch (e) {
    const { title, reason } = explainError(e);
    const html = `❌ <b>${title}</b>: ${reason}${e.txHash ? ` · ${txLink(e.txHash)}` : ""}`;
    if (entry) updateTx(entry, "err", html); else logTx("err", `${C.ACTIONS[action].label} · ${label}`, html);
    return false;
  } finally {
    if (S.currentId) await renderDelivery();
    await refreshList();
  }
}

// Báo lỗi sớm ở DApp (cùng luật với contract dự kiến). Bật "Bỏ kiểm tra" để contract tự từ chối.
function precheck(action, fields, d) {
  const spec = C.ACTIONS[action];
  // Contract không có danh sách vai trò: ví khai xuất chính là nhà cung cấp của phiếu.
  if (action === "createDeliveryWithSig") {
    if (same(fields.receiver, S.account)) throw dappError("Ví kho nhận phải khác ví nhà cung cấp");
    return;
  }
  if (!d) throw dappError("Phiếu không tồn tại");
  if (d.status === "Closed") throw dappError("Phiếu đã đóng, không thể thay đổi");
  if (action === "proposeReplacement" && d.status === "PartialShortage") {
    throw dappError("Phiếu đã dùng đợt bù duy nhất; phần còn thiếu chuyển theo dõi thủ công");
  }
  if (d.status !== spec.requires) throw dappError(`Phiếu đang ở "${C.STATUS[d.status]?.label}", cần "${C.STATUS[spec.requires].label}"`);
  const owner = spec.role === "supplier" ? d.supplier : d.receiver;
  if (!same(owner, S.account)) throw dappError(`Chỉ ${ROLE_LABEL[spec.role]} của phiếu này (${short(owner)}) mới được ${spec.label.toLowerCase()}`);
  const shortage = d.shippedQty - d.receivedQty;
  const q = (k) => Number(fields[k]);
  if (action === "confirmReceiptWithSig" && q("receivedQty") > d.shippedQty) throw dappError("Số nhận lớn hơn số xuất (đề tài không xử lý giao dư)");
  if (action === "proposeReplacement" && q("proposedQty") !== shortage) throw dappError(`Số đề xuất bù phải bằng toàn bộ lượng thiếu ban đầu (${shortage})`);
  if (action === "dispatchReplacementWithSig" && q("dispatchedQty") !== d.proposedReplacementQty) throw dappError(`Số xuất bù phải bằng số bù đã chấp nhận (${d.proposedReplacementQty})`);
  if (action === "confirmReplacementReceiptWithSig" && q("actualReceivedQty") > d.dispatchedReplacementQty) throw dappError(`Số nhận bù lớn hơn số xuất bù (${d.dispatchedReplacementQty})`);
}

function explainError(e) {
  if (e?.dappCheck) return { title: "DApp chặn trước khi gửi", reason: esc(e.message) };
  if (e?.code === "ACTION_REJECTED" || e?.code === 4001 || e?.rejected) return { title: "Đã từ chối", reason: "Bạn đã bấm Từ chối trên ví" };
  const raw = e?.reason || e?.revert?.args?.[0] || e?.info?.error?.message || e?.shortMessage || e?.message || String(e);
  const code = /ERR_[A-Z0-9_]+/.exec(raw)?.[0];
  const isRevert = e?.isRevert || e?.code === "CALL_EXCEPTION" || !!code;
  if (code) {
    const vi = C.ERROR_TEXT[code] ?? "Lỗi chưa có bản dịch";
    return { title: "Contract từ chối (revert)", reason: `${esc(vi)} <span class="mono muted">${esc(raw)}</span>` };
  }
  return { title: isRevert ? "Contract từ chối (revert)" : "Lỗi", reason: esc(raw) };
}

// hộp thoại "MetaMask giả lập" — thấy rõ đang ký gì / gửi gì
function mockWalletConfirm(action, message, signed) {
  return new Promise((resolve, reject) => {
    const readable = { ...message };
    if ("deliveryId" in readable) readable.deliveryId = `${message.deliveryId}  (= ${S.backend.labelOf(message.deliveryId)})`;
    const spec = C.ACTIONS[action];
    $("#signTitle").textContent = signed ? "🦊 Giả lập MetaMask · Yêu cầu chữ ký EIP-712" : "🦊 Giả lập MetaMask · Xác nhận giao dịch";
    $("#signKind").textContent = signed ? "Nội dung ký (EIP-712)" : "Giao dịch (không có chữ ký EIP-712)";
    $("#signApprove").textContent = signed ? "Ký" : "Xác nhận";
    $("#signAccount").textContent = `${S.account}  ·  ${ROLE_LABEL[roleOf(S.account)] ?? "Không có vai trò"}`;
    $("#signContent").textContent = signed
      ? `Bước ${spec.step}: ${spec.label}\nHàm: ${action}\nKiểu: ${Object.keys(C.EIP712_TYPES[action])[0]}\n\n` +
        `domain: ${json({ ...C.EIP712_DOMAIN, chainId: S.backend.chainId, verifyingContract: S.backend.contractAddress })}\n\nmessage: ${json(readable)}`
      : `Bước ${spec.step}: ${spec.label}\nHàm: ${action}\n\nTham số: ${json(readable)}\n\n` +
        "Bước này không ký khai báo; contract chỉ kiểm tra ví gửi có đúng vai trò của phiếu.";
    const modal = $("#signModal");
    modal.classList.remove("hidden");
    const done = (ok) => {
      modal.classList.add("hidden");
      ok ? resolve() : reject(Object.assign(new Error("rejected"), { rejected: true }));
    };
    $("#signApprove").onclick = () => done(true);
    $("#signReject").onclick = () => done(false);
  });
}

// ---------------------------------------------------------------- thẻ phiếu
async function openDelivery(id, label) {
  S.currentId = id; S.currentLabel = label;
  await renderDelivery();
}

function stepperHtml(d) {
  const pathA = d.status === "Closed" && d.proposedReplacementQty === 0;
  const done = d.status === "Closed" ? (pathA ? 2 : 6) : STEPS_DONE[d.status] ?? 0;
  const cells = STEP_LABEL.map((s, i) => {
    let cls = i < done ? "done" : i === done && !["Closed", "PartialShortage"].includes(d.status) ? "now" : "";
    if (pathA && i >= 2) cls = "skip";
    return `<div class="${cls}">${s}</div>`;
  });
  const end = d.status === "Closed" ? `<div class="end ok">Closed${pathA ? " · Path A" : " · Path B"}</div>`
    : d.status === "PartialShortage" ? `<div class="end bad">PartialShortage</div>` : `<div class="end">Kết quả</div>`;
  return cells.join("") + end;
}

async function renderDelivery() {
  const card = $("#deliveryCard");
  const id = S.currentId, label = S.currentLabel;
  let d, history = [];
  try {
    d = await S.backend.getDelivery(id);
    if (d) history = await S.backend.getHistory(id);
  } catch (e) {
    card.innerHTML = `<div class="empty">Không đọc được phiếu ${esc(label)}: ${explainError(e).reason}</div>`;
    return;
  }
  S.currentDelivery = d ?? null;
  renderHeader();
  if (!d) { card.innerHTML = `<div class="empty">Không tìm thấy phiếu <b>${esc(label)}</b>.</div>`; return; }

  const st = C.STATUS[d.status] ?? { label: `Không rõ (${d.status})`, color: "blue" };
  const received = d.status !== "Created";
  const shortage0 = d.shippedQty - d.receivedQty;
  const remaining = d.shippedQty - d.receivedQty - d.confirmedReplacementQty;
  const total = d.receivedQty + d.confirmedReplacementQty;
  const finished = ["PartialShortage", "Closed"].includes(d.status);
  const dash = (v, show = received) => (show ? v : "—");
  const you = (a) => (nameOf(a) ? `<span class="nick">${esc(nameOf(a))}</span>` : "") +
    (same(a, S.account) ? `<span class="you">BẠN</span>` : "");
  const hashRow = (k, h) => `<div class="k">${k}</div><div class="mono">${isZero(h) ? "—" : h}</div>`;

  card.innerHTML = `
    <div class="d-head">
      <h2>Phiếu ${esc(label)}</h2>
      <span class="st ${st.color}">${st.label}</span>
    </div>
    <div class="stepper">${stepperHtml(d)}</div>
    <div class="nums">
      <div class="num"><div class="k">① Xuất ban đầu</div><div class="v">${d.shippedQty}</div></div>
      <div class="num"><div class="k">② Nhận ban đầu</div><div class="v">${dash(d.receivedQty)}</div></div>
      <div class="num ${received && shortage0 > 0 ? "alert" : ""}"><div class="k">Thiếu ban đầu</div><div class="v">${dash(shortage0)}</div></div>
      <div class="num ${received ? (remaining > 0 ? "alert" : "good") : ""}"><div class="k">Thiếu còn lại</div><div class="v">${dash(remaining)}</div></div>
      <div class="num"><div class="k">③ Đề xuất bù</div><div class="v">${dash(d.proposedReplacementQty, d.proposedReplacementQty > 0)}</div></div>
      <div class="num"><div class="k">⑤ Xuất bù</div><div class="v">${dash(d.dispatchedReplacementQty, d.dispatchedReplacementQty > 0)}</div></div>
      <div class="num"><div class="k">⑥ Thực nhận bù</div><div class="v">${dash(d.confirmedReplacementQty, finished && d.proposedReplacementQty > 0)}</div></div>
      <div class="num ${d.status === "Closed" ? "good" : ""}"><div class="k">Tổng đã nhận</div><div class="v">${dash(total)}</div></div>
    </div>
    <div class="kv">
      <div class="k">Mã hàng</div><div>${esc(d.itemCode)}</div>
      <div class="k">Nhà cung cấp</div><div class="mono">${d.supplier}${you(d.supplier)}</div>
      <div class="k">Kho nhận</div><div class="mono">${d.receiver}${you(d.receiver)}</div>
      <div class="k">deliveryId</div><div class="mono">${id}</div>
      ${hashRow("dispatchDocHash (r1)", d.dispatchDocHash)}
      ${hashRow("receiptDocHashes[0] (r1)", d.receiptDocHashes?.[0])}
      ${hashRow("proposalDocHash (r2)", d.proposalDocHash)}
      ${hashRow("dispatchReplacementDocHash (r2)", d.dispatchReplacementDocHash)}
      ${hashRow("receiptDocHashes[1] (r2)", d.receiptDocHashes?.[1])}
    </div>
    <div class="verify">
      <span>🔍 Đối chiếu chứng từ JSON off-chain với hash on-chain:</span>
      <label class="btn small filebtn">Chọn file JSON<input type="file" id="verifyFile" accept=".json,application/json" hidden /></label>
      <span id="verifyResult"></span>
    </div>
    <div id="actionBox"></div>
    <h2>Lịch sử sự kiện</h2>
    <ul class="history">${history.length ? history.map(renderEvent).join("") : `<li class="muted">Chưa có sự kiện</li>`}</ul>`;

  $("#verifyFile").onchange = async (ev) => {
    const f = ev.target.files[0];
    if (!f) return;
    try {
      const { hash } = await hashJsonFile(f);
      const slots = [["phiếu xuất (round 1)", d.dispatchDocHash], ["biên bản nhận (round 1)", d.receiptDocHashes?.[0]],
                     ["đề xuất bù", d.proposalDocHash], ["phiếu xuất bù (round 2)", d.dispatchReplacementDocHash],
                     ["biên bản nhận bù (round 2)", d.receiptDocHashes?.[1]]];
      const hit = slots.find(([, h]) => same(h, hash));
      $("#verifyResult").innerHTML = hit
        ? `<span class="ok-text">✅ Khớp ${hit[0]} — file chưa bị sửa</span>`
        : `<span class="bad-text">❌ Không khớp hash nào của phiếu — file khác hoặc đã bị sửa</span> <span class="mono muted">${short(hash)}</span>`;
    } catch (e) {
      $("#verifyResult").innerHTML = `<span class="bad-text">❌ ${esc(e.message)}</span>`;
    }
    ev.target.value = "";
  };
  renderActionBox(d);
}

function renderEvent(e) {
  const fmt = (k, v) => (typeof v === "string" && v.length > 20 ? short(v) : v);
  const args = Object.entries(e.args ?? {}).map(([k, v]) => `${k}=${esc(fmt(k, v))}`).join(", ");
  const tx = e.txHash ? ` · ${txLink(e.txHash)}` : "";
  return `<li><b>${EVENT_LABEL[e.name] ?? e.name}</b> <span class="muted">${esc(e.name)} · bởi ${esc(nameOf(e.actor) ?? short(e.actor))}${args ? " · " + args : ""}${tx}</span></li>`;
}

function renderActionBox(d) {
  const box = $("#actionBox");
  const t = testFlags();
  const remaining = d.shippedQty - d.receivedQty - d.confirmedReplacementQty;
  let action = C.NEXT_ACTION[d.status];
  let notice = "";
  if (d.status === "Closed") {
    notice = `<div class="action done"><b>✅ Phiếu đã đóng.</b> Tổng nhận = ${d.receivedQty}${d.proposedReplacementQty ? ` + ${d.confirmedReplacementQty}` : ""} = ${d.receivedQty + d.confirmedReplacementQty} = số xuất ban đầu. Số khai ban đầu được giữ nguyên.</div>`;
  } else if (d.status === "PartialShortage") {
    notice = `<div class="action partial"><b>⚠️ Bù chưa đủ — phiếu vẫn mở.</b> Còn thiếu <b>${remaining}</b> đơn vị.
      Đã dùng đợt bù duy nhất: phần thiếu chuyển <b>theo dõi thủ công</b>, mọi đề xuất bù tiếp theo bị từ chối.</div>`;
  }
  if (!action) {
    if (!t.skip) { box.innerHTML = notice; return; }
    action = "proposeReplacement";  // chế độ kiểm thử: thử sửa phiếu đã đóng / bù lần 2
    notice += `<div class="bad-text" style="margin:-6px 0 8px">Chế độ kiểm thử: gửi thử đề xuất bù để contract từ chối.</div>`;
  }
  const spec = C.ACTIONS[action];
  const owner = spec.role === "supplier" ? d.supplier : d.receiver;
  const mine = same(owner, S.account);

  if (!mine && !t.skip) {
    box.innerHTML = `<div class="action wait">⏳ Đang chờ <b>${ROLE_LABEL[spec.role]}</b> (${short(owner)}) thực hiện bước ${spec.step}: <b>${spec.label}</b>.
      ${S.backend.mode === "mock" ? "<br>Đổi vai ở góc trên bên phải để tiếp tục." : "<br>Hãy chuyển sang đúng tài khoản trong MetaMask."}</div>`;
    return;
  }

  const shortage = d.shippedQty - d.receivedQty;
  const warn = !mine ? `<div class="bad-text" style="margin-bottom:6px">⚠️ Ví này không phải ${ROLE_LABEL[spec.role]} của phiếu — chế độ kiểm thử, contract sẽ từ chối.</div>` : "";
  const signNote = spec.signed
    ? `<div class="muted">Hàm <code>${action}</code> · ký EIP-712${spec.round ? ` · round ${spec.round}` : ""} · kèm nonce và deadline</div>`
    : `<div class="muted">Hàm <code>${action}</code> · không ký EIP-712, contract chỉ kiểm tra ví gửi đúng vai trò</div>`;
  const forms = {
    confirmReceiptWithSig: `<label>Số thực nhận <input name="qty" type="number" min="0" step="1" value="${d.shippedQty}" /></label>`,
    proposeReplacement: `<label>Số đề xuất bù <input name="qty" type="number" min="0" step="1" value="${Math.max(shortage, 0)}" /></label>
      <div class="muted">Phạm vi mức 2: một đợt bù, số bù = toàn bộ thiếu ban đầu (${shortage}).</div>`,
    acceptReplacement: `<div>Nhà cung cấp đề xuất giao bù <b>${d.proposedReplacementQty}</b> đơn vị (đúng phần thiếu ban đầu ${shortage}).</div>`,
    dispatchReplacementWithSig: `<label>Số xuất bù <input name="qty" type="number" min="0" step="1" value="${d.proposedReplacementQty}" /></label>`,
    confirmReplacementReceiptWithSig: `<label>Số thực nhận bù <input name="qty" type="number" min="0" step="1" value="${d.dispatchedReplacementQty}" /></label>
      <div class="muted">Có thể nhận ít hơn số xuất bù; khi đó phiếu chuyển PartialShortage.</div>`,
  };
  const hasDoc = action !== "acceptReplacement";
  box.innerHTML = `${notice}
    <form class="action form" id="actionForm">
      <h3>Bước ${spec.step} · ${spec.label} <span class="role-tag ${spec.role}">${ROLE_LABEL[spec.role]}</span></h3>
      ${warn}${signNote}${forms[action]}
      ${hasDoc ? `<div class="doc" data-doc="${action}"></div>` : ""}
      <button class="btn primary" type="submit">${spec.signed ? "Ký &amp; gửi" : "Gửi giao dịch"}</button>
    </form>`;

  const form = $("#actionForm");
  const docBox = $(".doc", form);
  if (docBox) {
    mountDocEditor(docBox, action, () => ({
      label: S.currentLabel, deliveryId: S.currentId, supplier: d.supplier, receiver: d.receiver,
      itemCode: d.itemCode, shippedQty: d.shippedQty, receivedQty: d.receivedQty,
      proposedQty: d.proposedReplacementQty, dispatchedQty: d.dispatchedReplacementQty,
      qty: Number(form.qty?.value || 0),
    }));
    if (form.qty) form.qty.oninput = () => docBox.refresh();
  }

  form.onsubmit = async (ev) => {
    ev.preventDefault();
    try {
      const fields = { deliveryId: S.currentId };
      if (spec.qtyField) fields[spec.qtyField] = BigInt(form.qty.value || 0);
      if (docBox) fields.docHash = docBox.getHash();
      await performAction(action, fields, d, S.currentLabel);
    } catch (e) { logError(spec.label, e); }
  };
}

// ---------------------------------------------------------------- danh sách + nhật ký
async function refreshList() {
  const list = await S.backend.listDeliveries();
  $("#deliveryList").innerHTML = list.length
    ? list.map((x) => `<button class="chip" data-id="${x.id}" data-label="${esc(x.label)}">${esc(x.label)}${x.status ? " · " + C.STATUS[x.status].label : ""}</button>`).join("")
    : `<span class="muted">Chưa có phiếu nào.</span>`;
  document.querySelectorAll("#deliveryList .chip").forEach((c) => (c.onclick = () => openDelivery(c.dataset.id, c.dataset.label)));
}

function txLink(h) {
  const url = S.backend.explorerTx(h);
  return url ? `<a href="${url}" target="_blank" rel="noopener">${short(h)} ↗</a>` : `<span class="mono">${short(h)}</span>`;
}
function logTx(kind, title, html) {
  const li = document.createElement("li");
  li.className = kind;
  li.innerHTML = `<div><b>${esc(title)}</b></div><div class="body">${html}</div><div class="meta">${new Date().toLocaleTimeString("vi-VN")} · ${short(S.account)}</div>`;
  $("#txLog").prepend(li);
  return li;
}
function updateTx(li, kind, html) { li.className = kind; $(".body", li).innerHTML = html; }
function logError(title, e) { const { title: t, reason } = explainError(e); logTx("err", title, `❌ <b>${t}</b>: ${reason}`); }

// ---------------------------------------------------------------- dữ liệu mẫu (giả lập)
// Chạy nguyên executionSteps của S01, S11, S21 trong fixture (đúng deliveryId, số lượng, docHash).
async function seedMock() {
  const b = S.backend;
  if (b.mode !== "mock") return;
  const keep = b.state.accountIndex;
  const made = [];
  try {
    for (const [sid, sc] of Object.entries(DEMO_SCENARIOS)) {
      if (await b.getDelivery(sc.deliveryId)) continue;
      b.rememberLabel(sc.deliveryId, labelFor(sid, sc.itemCode, autoBatch(sid)));
      for (const st of sc.steps) {
        const spec = C.ACTIONS[st.functionName];
        b.setAccountByAddress(st.callerAddress);
        let msg = { ...st.parameters }, sig = null;
        if (spec.signed) {
          const signed = await b.sign(st.functionName, { ...msg, nonce: await b.getNonce(b.sender), deadline: BigInt((await b.now()) + C.DEADLINE_SECONDS) });
          msg = signed.typed.message; sig = signed.signature;
        }
        const res = await b.send(st.functionName, msg, sig);
        const after = (await b.getDelivery(sc.deliveryId)).status;
        if (after !== st.expectedStateAfter || res.event !== st.emitsEvent) {
          throw new Error(`${sid} bước ${st.stepNumber}: được ${after}/${res.event}, fixture kỳ vọng ${st.expectedStateAfter}/${st.emitsEvent}`);
        }
      }
      made.push(sid);
    }
    logTx("ok", "Nạp dữ liệu mẫu từ fixture", made.length
      ? `Đã chạy ${made.join(", ")} theo executionSteps của fixture ${esc(DEMO_FIXTURE_VERSION)}: S01 Closed sau 2 giao dịch, S11 Closed sau 6, S21 PartialShortage còn thiếu 2.`
      : "Ba phiếu mẫu đã có sẵn. Bấm “Xóa dữ liệu giả lập” nếu muốn chạy lại từ đầu.");
  } catch (e) { logError("Nạp dữ liệu mẫu", e); }
  b.setAccount(keep);
  await refreshWallet();
  await refreshList();
}

boot();
