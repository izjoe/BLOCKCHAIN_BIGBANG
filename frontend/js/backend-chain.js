// =====================================================================
//  BACKEND THẬT — MetaMask + contract trên NETWORK (Sepolia hoặc mạng cục bộ).
//  Bật khi CONTRACT_ADDRESS trong config.js được điền.
// =====================================================================
import { ethers } from "../vendor/ethers.min.js";
import { ABI } from "./abi.js";
import {
  ACTIVE_NETWORK, NETWORK, CONTRACT_ADDRESS, DEPLOY_BLOCK, ROLE_ADDRESSES,
  CALL_ARGS, mapDelivery, NONCE_FUNCTION,
} from "./config.js";
import { buildTypedData } from "./eip712.js";

const LABEL_KEY = "bigbang-dapp-labels-v3";

export class ChainBackend {
  mode = "chain";
  contractAddress = CONTRACT_ADDRESS;
  roleAddresses = ROLE_ADDRESSES;
  chainId = NETWORK.chainId;

  async init() {
    this.wallet = window.ethereum;
    this.provider = this.wallet
      ? new ethers.BrowserProvider(this.wallet)
      : new ethers.JsonRpcProvider(NETWORK.rpcUrls[0], NETWORK.chainId);
    this.read = new ethers.Contract(CONTRACT_ADDRESS, ABI, this.provider);
    try { this.labels = JSON.parse(localStorage.getItem(LABEL_KEY)) ?? {}; } catch { this.labels = {}; }
  }

  get usesMobileWallet() {
    return !!this.mobileClient || (!this.wallet && ACTIVE_NETWORK === "sepolia");
  }

  onWalletChange(cb) {
    this.walletChange = cb;
    this.watchWallet();
  }

  watchWallet() {
    this.wallet?.on?.("accountsChanged", this.walletChange);
    this.wallet?.on?.("chainChanged", this.walletChange);
  }

  async connectMobileWallet() {
    if (!this.mobileClient) {
      const { createEVMClient } = await import("https://esm.sh/@metamask/connect-evm@2.1.1?bundle");
      this.mobileClient = await createEVMClient({
        dapp: { name: "BIGBANG · Đối soát giao hàng" },
        api: { supportedNetworks: { [NETWORK.chainIdHex]: NETWORK.rpcUrls[0] } },
      });
    }
    await this.mobileClient.connect({ chainIds: [NETWORK.chainIdHex] });
    if (!this.wallet) {
      this.wallet = this.mobileClient.getProvider();
      this.watchWallet();
    }
    await this.getChainId();
    return this.currentAccount();
  }

  // Mở bảng chọn tài khoản của MetaMask (cả khi trang đã kết nối) để cấp quyền thêm tài khoản,
  // vd. các tài khoản Anvil vừa nhập. Ví không hỗ trợ thì dùng eth_requestAccounts như cũ.
  async connect() {
    if (this.usesMobileWallet) return this.connectMobileWallet();
    if (!this.wallet) throw new Error("Hãy mở Anvil trong trình duyệt có ví Ethereum.");
    try {
      await this.wallet.request({ method: "wallet_requestPermissions", params: [{ eth_accounts: {} }] });
    } catch (e) {
      if (e?.code === 4001) throw e;   // người dùng bấm Hủy
    }
    await this.provider.send("eth_requestAccounts", []);
    this.signer = await this.provider.getSigner();
    return this.signer.getAddress();
  }

  async currentAccount() {
    if (!this.wallet) return null;
    const accs = await this.provider.send("eth_accounts", []);
    if (!accs.length) {
      this.signer = null;
      return null;
    }
    this.signer = await this.provider.getSigner();
    return ethers.getAddress(accs[0]);
  }

  async getChainId() {
    if (!this.wallet) return NETWORK.chainId;
    // tạo provider mới để không bị cache mạng cũ sau khi người dùng đổi mạng
    this.provider = new ethers.BrowserProvider(this.wallet);
    this.read = new ethers.Contract(CONTRACT_ADDRESS, ABI, this.provider);
    const n = await this.provider.getNetwork();
    return Number(n.chainId);
  }

  async switchNetwork() {
    try {
      await this.wallet.request({ method: "wallet_switchEthereumChain", params: [{ chainId: NETWORK.chainIdHex }] });
    } catch (e) {
      if (e?.code !== 4902) throw e;   // ví chưa có mạng này -> thêm vào
      await this.wallet.request({
        method: "wallet_addEthereumChain",
        params: [{
          chainId: NETWORK.chainIdHex, chainName: NETWORK.name, rpcUrls: NETWORK.rpcUrls,
          nativeCurrency: { name: "ETH", symbol: "ETH", decimals: 18 },
          ...(NETWORK.explorer ? { blockExplorerUrls: [NETWORK.explorer] } : {}),
        }],
      });
    }
  }

  explorerTx(hash) { return NETWORK.explorer ? `${NETWORK.explorer}/tx/${hash}` : null; }

  rememberLabel(idHex, label) {
    this.labels[idHex] = label;
    try { localStorage.setItem(LABEL_KEY, JSON.stringify(this.labels)); } catch { /* bỏ qua */ }
  }
  labelOf(idHex) { return this.labels[idHex] ?? idHex.slice(0, 10) + "…"; }

  // ----- đọc -----
  async getNonce(addr) {
    try { return await this.read[NONCE_FUNCTION](addr); } catch { return 0n; }
  }

  async getDelivery(id) {
    const raw = await this.read.getDelivery(id);
    const d = mapDelivery(raw);
    return d.exists ? d : null;
  }

  async getHistory(id) {
    const names = this.read.interface.fragments.filter((f) => f.type === "event").map((f) => f.name);
    const out = [];
    for (const name of names) {
      try {
        const logs = await this.read.queryFilter(this.read.filters[name](id), DEPLOY_BLOCK);
        for (const l of logs) {
          const args = {};
          l.fragment.inputs.forEach((inp, i) => { if (i > 1) args[inp.name] = String(l.args[i]); });
          out.push({ name, args, actor: l.args[1] ?? "", txHash: l.transactionHash, block: l.blockNumber, idx: l.index });
        }
      } catch { /* event không có trong contract thật — bỏ qua */ }
    }
    return out.sort((a, b) => a.block - b.block || a.idx - b.idx);
  }

  async listDeliveries() {
    try {
      const logs = await this.read.queryFilter(this.read.filters.DeliveryCreated(), DEPLOY_BLOCK);
      return logs.map((l) => ({ id: l.args[0], label: this.labelOf(l.args[0]) }));
    } catch { return []; }
  }

  // ----- ký: MetaMask hiện popup "Ký" -----
  async sign(action, message) {
    const typed = buildTypedData(action, message, await this.getChainId(), CONTRACT_ADDRESS);
    const signature = await this.signer.signTypedData(typed.domain, typed.types, typed.message);
    return { typed, signature };
  }

  // deadline lấy theo timestamp block mới nhất (fixture_interface.json: deadlinePolicy)
  async now() {
    const b = await this.provider.getBlock("latest");
    return Number(b?.timestamp ?? Math.floor(Date.now() / 1000));
  }

  // ----- gửi giao dịch: MetaMask hiện popup "Xác nhận" + phí gas -----
  // Chữ ký 65 byte được tách thành (v, r, s) theo abiArgumentOrder.
  // forceSend: đặt gasLimit cố định để giao dịch sai VẪN lên chain và revert
  // (bình thường ethers ước lượng gas trước và chặn luôn, không có tx trên Etherscan).
  async send(action, message, signature, { forceSend = false, onSubmitted } = {}) {
    const c = this.read.connect(this.signer);
    const split = signature ? ethers.Signature.from(signature) : null;
    const vrs = split ? { v: split.v, r: split.r, s: split.s } : null;
    const args = CALL_ARGS[action](message, vrs, await this.signer.getAddress());
    const overrides = forceSend ? { gasLimit: 500000n } : {};
    let tx;
    try {
      tx = await c[action](...args, overrides);
      onSubmitted?.(tx.hash);
      const r = await tx.wait();
      return { txHash: tx.hash, gasUsed: Number(r.gasUsed), block: r.blockNumber };
    } catch (e) {
      if (tx) e.txHash = tx.hash;
      throw e;
    }
  }
}
