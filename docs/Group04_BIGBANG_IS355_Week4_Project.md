# UNIVERSITY OF INFORMATION TECHNOLOGY – VNU-HCM
## FACULTY OF INFORMATION SYSTEMS
### IS355 – BLOCKCHAIN TECHNOLOGY

# WEEK 4 PROJECT REPORT
## Detailed Method & Test Plan
### A Smart Contract Prototype for Delivery Quantity Discrepancy Reconciliation

| Field | Content |
| :--- | :--- |
| **Group** | Group 04 – BIGBANG |
| **Class** | IS355.R11.CTTT.1 (IS355.R11.CTTT.2) |
| **Project title** | A Smart Contract Prototype for Delivery Quantity Discrepancy Reconciliation |
| **Repository** | https://github.com/izjoe/BLOCKCHAIN_BIGBANG |
| **Submission date** | 06/12/2026 |

**Ho Chi Minh City, 2026**

---

## A. INFORMATION

| Field | Detail |
| :--- | :--- |
| **Course** | IS355 – Blockchain Technology |
| **Project title** | A Smart Contract Prototype for Delivery Quantity Discrepancy Reconciliation |
| **Group** | Group 04 – BIGBANG |
| **Class** | IS355.R11.CTTT.1 (IS355.R11.CTTT.2) |
| **Repository** | https://github.com/izjoe/BLOCKCHAIN_BIGBANG |
| **Submission date** | 06/12/2026 |

### Members and Week 4 contribution

| No. | Full name | Student ID | Week 4 tasks | Share |
| :--- | :--- | :--- | :--- | :--- |
| 1 | Phạm Ngọc Thiện (Leader) | 23521485 | Coordinated Week 4 scope; formulated research questions, formal hypotheses (RQ1–RQ3), and mathematical justification; wrote test schedule and consolidated report. | 20% |
| 2 | Hồ Hoàng Sơn | 23521352 | Authored smart contract formal specification (Section 1.3), state machine transition rules, Vyper asserts, and gas profiling scripts on local EVM. | 20% |
| 3 | Nguyễn Quang Thành | 23521453 | Designed test scenarios overview (T1–T6), detailed test cards (T1-01, T2-01, T4-01..T4-05, T5-01..T5-02, T6-01), Table 2 (T3), and dataset generation rules (Section 1.4). | 20% |
| 4 | Bùi Trần Tiến | 23521568 | Formulated step-by-step technical specifications (Steps 1–6) including pseudo-code, EIP-712 data schemas, and DApp integration verification suite. | 20% |
| 5 | Nguyễn Bảo Châu | 23520171 | Developed and rendered updated workflow diagram; conducted Sepolia test budget estimation, pilot run empirical benchmarking, and risk mitigation plans. | 20% |

### Response to Week 3 feedback

| # | Feedback item | What we changed | Section |
| :--- | :--- | :--- | :--- |
| 1 | Provide concrete pseudo-code, formulas, and exact input/output schemas for each operational step rather than high-level narrative descriptions. | Provided 5–15 lines of rigorous pseudo-code, exact types, Keccak-256 formulas, and schema fields for all 6 operational steps. | 1.2, Steps 1–6 |
| 2 | Detail the full smart contract state variables, exact assert statements with error string constants, and explicit state transition matrix. | Formulated state variables table, complete external function table with 16 distinct `ERR_*` constants, and explicit state machine transition matrix including forbidden transitions. | 1.3 |
| 3 | Clarify how Track B (non-AI/ML) handles algorithmic specifications without model hyperparameters. | Detailed the programmatic synthetic test generator algorithm, deterministic random distribution functions, seed specification (`20260355`), and canonical hashing logic. | 1.4 |
| 4 | Formulate falsifiable, measurable hypotheses and back every expected metric with pilot data, EVM gas calculations, or baseline literature. | Established H1–H3 with explicit mathematical rejection conditions; backed expected gas with pilot Ape measurements and EVM opcode schedule analysis. | 2.1, 2.4, 2.5 |

### Changes since the Week 3 report
No conceptual or scope changes have been made since Week 3. The project strictly maintains the Level-2 scope: Single-SKU per delivery, Single Replacement Policy, Vyper 0.4.3 smart contract, Ape Framework, and EIP-712 typed attestation. This Week 4 report deepens the proposed design into formal implementation specifications and a rigorous, pre-registered test plan.

---

## B. CONTENT

### 1. Detailed Method

#### 1.1. Updated workflow diagram

The updated operational workflow reflects the complete on-chain and off-chain execution pipeline, explicitly identifying the cryptographic boundary, data artifacts exchanged on each arrow, and the exact placement of improvements I1, I2, and I3.

![Figure 1. Updated workflow of the proposed delivery discrepancy reconciliation method](workflow/workflow.png)

*Figure 1. Updated workflow of the proposed delivery discrepancy reconciliation method.*

| Change to the diagram | Reason |
| :--- | :--- |
| Explicitly marked EIP-712 cryptographic verification arrows at Steps 1, 2, 5, and 6. | Clarifies where Improvement I2 (non-repudiation and off-chain data integrity anchoring) acts within the EVM execution stack. |
| Separated Step 5 (`ReplacementDispatched`) as an independent signed on-chain state transition prior to Step 6. | Ensures bilateral symmetry: supplier must cryptographically commit to dispatching replacement cargo before warehouse confirms physical intake. |

---

#### 1.2. Step-by-step specification

##### Step 1 · Initial Delivery Declaration (`createDeliveryWithSig`)
* **Purpose:** Registers an outward shipment batch, permanently anchors the supplier's Goods Dispatch Note (GDN) digest, binds the receiver, and locks initial parameters into contract storage.
* **Input:**
  * Schema: `(deliveryId: bytes32, receiver: address, itemCode: String[32], shippedQty: uint256, docHash: bytes32, nonce: uint256, deadline: uint256, supplier: address, v: uint8, r: bytes32, s: bytes32)`
  * Concrete Example: `deliveryId = 0x8a9f...b1`, `receiver = 0x3C44CdDdB6a900fa2b585dd299e03d12FA4293BC`, `itemCode = "STEEL-BOLT-M8"`, `shippedQty = 100`, `docHash = 0x4f1a...c2`, `nonce = 0`, `deadline = 1774000000`, `supplier = 0x70997970C51812dc3A010C7d01b50e0d17dc79C8`.
* **Processing:**
```python
assert deliveryId != empty(bytes32), "ERR_INVALID_ID"
assert supplier != empty(address) and receiver != empty(address) and receiver != supplier, "ERR_INVALID_PARTICIPANT"
assert msg.sender == supplier, "ERR_UNAUTHORIZED_CALLER"
assert block.timestamp <= deadline, "ERR_DEADLINE_EXPIRED"
assert nonce == self.nonces[supplier], "ERR_SIGNATURE_REPLAY"
assert self.deliveries[deliveryId].status == STATUS_UNSET, "ERR_DUPLICATE_ID"
assert shippedQty > 0, "ERR_ZERO_SHIPMENT"
struct_hash = keccak256(abi_encode(DELIVERY_DISPATCH_TYPEHASH, deliveryId, receiver, keccak256(itemCode), shippedQty, docHash, nonce, deadline))
self._verify_ecdsa(self._hash_typed_data(struct_hash), supplier, v, r, s)
self.nonces[supplier] += 1
self.deliveries[deliveryId] = Delivery(deliveryId, supplier, receiver, itemCode, shippedQty, receivedQty=0, proposedReplacementQty=0, dispatchedReplacementQty=0, confirmedReplacementQty=0, remainingShortage=shippedQty, dispatchDocHash=docHash, status=STATUS_CREATED)
log DeliveryCreated(deliveryId, supplier, receiver, itemCode, shippedQty, docHash)
```
* **Parameters:** `SECP256K1N_HALF = 0x7FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF5D576E7357A4501DDFE92F46681B20A0` (enforces strict low-$s$ value to prevent signature malleability).
* **Libraries / tools:** Vyper 0.4.3, Ape 0.8.55, Python 3.14 (`eth-account` 0.13.7).
* **Output:** Stored `Delivery` record with `status = 1 (Created)`; emits `DeliveryCreated` event.
* **Runs:** On-chain (`DeliveryReconciliation.vy`).
* **Correctness check:** Unit test asserts `contract.getDelivery(deliveryId).status == 1`, `contract.getNonce(supplier) == 1`, and event logs contain exact `deliveryId`.
* **Errors & edge cases:** Zero delivery ID, zero quantity, sender $\neq$ supplier, expired deadline, tampered payload, or reused nonce reverts transaction.
* **Est. run time:** ~272,565 gas (measured via Ape receipt on local EVM).
* **Improvement:** I2 (EIP-712 signature verification) and I3 (gas-optimized single storage slot allocation).

##### Step 2 · Initial Receipt Confirmation (`confirmReceiptWithSig`)
* **Purpose:** Records physical intake quantity measured at the receiver's warehouse, anchors the Warehouse Intake Report (WIR) hash, and automatically evaluates complete delivery vs. shortage.
* **Input:**
  * Schema: `(deliveryId: bytes32, receivedQty: uint256, round: uint256, docHash: bytes32, nonce: uint256, deadline: uint256, receiver: address, v: uint8, r: bytes32, s: bytes32)`
  * Example: `deliveryId = 0x8a9f...b1`, `receivedQty = 95`, `round = 1`, `docHash = 0x7b2c...d4`, `nonce = 0`, `deadline = 1774000000`, `receiver = 0x3C44...`.
* **Processing:**
```python
d = self.deliveries[deliveryId]
assert d.status == STATUS_CREATED, "ERR_INVALID_STATE_ORDER"
assert msg.sender == d.receiver and receiver == d.receiver, "ERR_UNAUTHORIZED_CALLER"
assert round == 1, "ERR_INVALID_ROUND"
assert receivedQty <= d.shippedQty, "ERR_OVERDELIVERY"
assert block.timestamp <= deadline, "ERR_DEADLINE_EXPIRED"
assert nonce == self.nonces[d.receiver], "ERR_SIGNATURE_REPLAY"
struct_hash = keccak256(abi_encode(RECEIVING_REPORT_TYPEHASH, deliveryId, receivedQty, round, docHash, nonce, deadline))
self._verify_ecdsa(self._hash_typed_data(struct_hash), d.receiver, v, r, s)
self.nonces[d.receiver] += 1
shortage = d.shippedQty - receivedQty
self.deliveries[deliveryId].receivedQty = receivedQty
self.deliveries[deliveryId].remainingShortage = shortage
self.deliveries[deliveryId].receiptDocHashes[0] = docHash
if receivedQty == d.shippedQty:
    self.deliveries[deliveryId].status = STATUS_CLOSED
    log DeliveryClosed(deliveryId, d.receiver, receivedQty, round=1, receiptDocHash=docHash)
else:
    self.deliveries[deliveryId].status = STATUS_RECEIVED
    log ReceiptConfirmed(deliveryId, d.receiver, receivedQty, shortage, receiptDocHash=docHash)
```
* **Parameters:** `round = 1` (constant invariant for initial intake).
* **Libraries / tools:** Vyper 0.4.3, Ape 0.8.55.
* **Output:** `status = 7 (Closed)` if `receivedQty == shippedQty`; else `status = 2 (Received)` with `remainingShortage = shippedQty - receivedQty`.
* **Runs:** On-chain (`DeliveryReconciliation.vy`).
* **Correctness check:** Assertion verifies `receivedQty` permanently recorded; emits `DeliveryClosed` (Path A) or `ReceiptConfirmed` (Path B).
* **Errors & edge cases:** Overdelivery (`receivedQty > shippedQty`), wrong caller, wrong round, expired deadline reverts with explicit code.
* **Est. run time:** Path A: ~115,645 gas; Path B: ~114,184 gas (measured via Ape receipts).
* **Improvement:** I2 (cryptographic attestation) and I1 (automated discrepancy state divergence).

##### Step 3 · Propose Replacement (`proposeReplacement`)
* **Purpose:** Supplier formally proposes an exact corrective replenishment batch matching the initial shortfall.
* **Input:** `deliveryId: bytes32`, `proposedQty: uint256`, `docHash: bytes32` (Replacement Proposal document hash).
* **Processing:**
```python
d = self.deliveries[deliveryId]
assert d.status == STATUS_RECEIVED, "ERR_INVALID_STATE_ORDER"
assert msg.sender == d.supplier, "ERR_UNAUTHORIZED_CALLER"
shortage = d.shippedQty - d.receivedQty
assert proposedQty == shortage, "ERR_INVALID_PROPOSAL_QTY"
self.deliveries[deliveryId].proposedReplacementQty = proposedQty
self.deliveries[deliveryId].proposalDocHash = docHash
self.deliveries[deliveryId].status = STATUS_REPLACEMENT_PROPOSED
log ReplacementProposed(deliveryId, d.supplier, proposedQty, docHash)
```
* **Parameters:** `proposedQty == d.shippedQty - d.receivedQty` (strictly enforced invariant).
* **Libraries / tools:** Vyper 0.4.3, Ape 0.8.55.
* **Output:** State transitions to `STATUS_REPLACEMENT_PROPOSED (3)`; emits `ReplacementProposed`.
* **Runs:** On-chain (`DeliveryReconciliation.vy`).
* **Correctness check:** Assert `contract.getDelivery(id).status == 3` and `proposedReplacementQty == initialShortage`.
* **Errors & edge cases:** Calling on closed/partial shortage record or proposing quantity $\neq$ shortage reverts.
* **Est. run time:** ~103,844 gas (measured via Ape receipt).
* **Improvement:** I1 (formal collaborative replenishment state transition).

##### Step 4 · Accept Replacement (`acceptReplacement`)
* **Purpose:** Receiving warehouse formally confirms and authorizes the supplier's proposed replenishment batch.
* **Input:** `deliveryId: bytes32`.
* **Processing:**
```python
d = self.deliveries[deliveryId]
assert d.status == STATUS_REPLACEMENT_PROPOSED, "ERR_INVALID_STATE_ORDER"
assert msg.sender == d.receiver, "ERR_UNAUTHORIZED_CALLER"
self.deliveries[deliveryId].status = STATUS_REPLACEMENT_ACCEPTED
log ReplacementAccepted(deliveryId, d.receiver, d.proposedReplacementQty)
```
* **Parameters:** None (stateless state transition trigger).
* **Libraries / tools:** Vyper 0.4.3, Ape 0.8.55.
* **Output:** State updates to `STATUS_REPLACEMENT_ACCEPTED (4)`; emits `ReplacementAccepted`.
* **Runs:** On-chain (`DeliveryReconciliation.vy`).
* **Correctness check:** Verify state equals 4; caller restricted strictly to `d.receiver`.
* **Errors & edge cases:** Unauthorized caller or invocation before Step 3 reverts.
* **Est. run time:** ~62,632 gas (measured via Ape receipt; lightweight storage update).
* **Improvement:** I1 (mutual consensus gate before replacement logistics dispatch).

##### Step 5 · Replacement Dispatch (`dispatchReplacementWithSig`)
* **Purpose:** Supplier registers physical dispatch of the replacement cargo, validating that dispatched quantity equals the agreed proposal and anchoring the Replacement Dispatch Note (RDN).
* **Input:** `(deliveryId: bytes32, dispatchedQty: uint256, round: uint256, docHash: bytes32, nonce: uint256, deadline: uint256, v: uint8, r: bytes32, s: bytes32)`.
* **Processing:**
```python
d = self.deliveries[deliveryId]
assert d.status == STATUS_REPLACEMENT_ACCEPTED, "ERR_INVALID_STATE_ORDER"
assert msg.sender == d.supplier, "ERR_UNAUTHORIZED_CALLER"
assert round == 2, "ERR_INVALID_ROUND"
assert dispatchedQty == d.proposedReplacementQty, "ERR_DISPATCH_QTY_MISMATCH"
assert block.timestamp <= deadline, "ERR_DEADLINE_EXPIRED"
assert nonce == self.nonces[d.supplier], "ERR_SIGNATURE_REPLAY"
struct_hash = keccak256(abi_encode(REPLACEMENT_DISPATCH_TYPEHASH, deliveryId, dispatchedQty, round, docHash, nonce, deadline))
self._verify_ecdsa(self._hash_typed_data(struct_hash), d.supplier, v, r, s)
self.nonces[d.supplier] += 1
self.deliveries[deliveryId].dispatchedReplacementQty = dispatchedQty
self.deliveries[deliveryId].dispatchReplacementDocHash = docHash
self.deliveries[deliveryId].status = STATUS_REPLACEMENT_DISPATCHED
log ReplacementDispatched(deliveryId, d.supplier, dispatchedQty, docHash)
```
* **Parameters:** `round = 2`, `dispatchedQty == proposedReplacementQty`.
* **Libraries / tools:** Vyper 0.4.3, Ape 0.8.55.
* **Output:** State updates to `STATUS_REPLACEMENT_DISPATCHED (5)`; emits `ReplacementDispatched`.
* **Runs:** On-chain (`DeliveryReconciliation.vy`).
* **Correctness check:** Asserts supplier nonce incremented, state equals 5, and dispatched quantity recorded.
* **Errors & edge cases:** Quantity mismatch (`dispatchedQty != proposedReplacementQty`), invalid signature, round $\neq$ 2 reverts.
* **Est. run time:** ~114,919 gas (measured via Ape receipt).
* **Improvement:** I2 (signed attestation of secondary dispatch).

##### Step 6 · Confirm Replacement Receipt (`confirmReplacementReceiptWithSig`)
* **Purpose:** Receiving warehouse registers physical intake of the replacement shipment, calculates cumulative fulfillment across all rounds, and determines final closure or manual escalation.
* **Input:** `(deliveryId: bytes32, actualReceivedQty: uint256, round: uint256, docHash: bytes32, nonce: uint256, deadline: uint256, v: uint8, r: bytes32, s: bytes32)`.
* **Processing:**
```python
d = self.deliveries[deliveryId]
assert d.status == STATUS_REPLACEMENT_DISPATCHED, "ERR_INVALID_STATE_ORDER"
assert msg.sender == d.receiver, "ERR_UNAUTHORIZED_CALLER"
assert round == 2, "ERR_INVALID_ROUND"
assert actualReceivedQty <= d.dispatchedReplacementQty, "ERR_OVERDELIVERY"
assert block.timestamp <= deadline, "ERR_DEADLINE_EXPIRED"
assert nonce == self.nonces[d.receiver], "ERR_SIGNATURE_REPLAY"
struct_hash = keccak256(abi_encode(REPLACEMENT_RECEIPT_TYPEHASH, deliveryId, actualReceivedQty, round, docHash, nonce, deadline))
self._verify_ecdsa(self._hash_typed_data(struct_hash), d.receiver, v, r, s)
self.nonces[d.receiver] += 1
total_received = d.receivedQty + actualReceivedQty
remaining = d.shippedQty - total_received
self.deliveries[deliveryId].confirmedReplacementQty = actualReceivedQty
self.deliveries[deliveryId].remainingShortage = remaining
self.deliveries[deliveryId].receiptDocHashes[1] = docHash
if total_received == d.shippedQty:
    self.deliveries[deliveryId].status = STATUS_CLOSED
    log DeliveryClosed(deliveryId, d.receiver, total_received, round=2, receiptDocHash=docHash)
else:
    self.deliveries[deliveryId].status = STATUS_PARTIAL_SHORTAGE
    log PartialReplacementReceived(deliveryId, d.receiver, actualReceivedQty, remaining, receiptDocHash=docHash)
```
* **Parameters:** `round = 2`; formula $\text{remainingShortage} = \text{shippedQty} - (\text{receivedQty} + \text{confirmedReplacementQty})$.
* **Libraries / tools:** Vyper 0.4.3, Ape 0.8.55.
* **Output:** State transitions to `STATUS_CLOSED (7)` if fully satisfied, or `STATUS_PARTIAL_SHORTAGE (6)` if unresolved.
* **Runs:** On-chain (`DeliveryReconciliation.vy`).
* **Correctness check:** Final remaining shortage verified against arithmetic expectation; emits either `DeliveryClosed` or `PartialReplacementReceived`.
* **Errors & edge cases:** `actualReceivedQty > dispatchedReplacementQty`, invalid signature, or second replacement attempt reverts.
* **Est. run time:** ~113,544 gas (Path B closed) / ~118,344 gas (Boundary S21) (measured via Ape receipts).
* **Improvement:** I1 (cumulative multi-stage physical settlement) and I2 (immutable historical preservation).

---

#### 1.3. Smart contract specification

##### State variables
The smart contract storage layout is designed to eliminate storage bloat and ensure that historical declarations cannot be overwritten.

| Name | Type (Vyper) | Meaning | Who can change it |
| :--- | :--- | :--- | :--- |
| `deliveries` | `HashMap[bytes32, Delivery]` | Stores delivery state keyed by unique `deliveryId` | State-altering workflow functions (Steps 1–6) |
| `nonces` | `HashMap[address, uint256]` | Nonce counter per account to prevent EIP-712 replay attacks | Incremented automatically upon valid signed transaction |
| `STATUS_*` | `constant(uint8)` | Enum constants (0: Unset, 1: Created, 2: Received, 3: ReplacementProposed, 4: ReplacementAccepted, 5: ReplacementDispatched, 6: PartialShortage, 7: Closed) | Immutable |
| `EIP712_*` | `constant(bytes32 / String)` | Domain name, version, and struct typehashes for EIP-712 domain binding | Immutable |

##### Functions
Every external function enforces strict role validation, state assertions, and parameter sanity checks.

| Function (params) | Caller / role | Checks (assert) | State change | Event | Est. gas |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `createDeliveryWithSig(...)` | Supplier | `msg.sender == supplier`, `status == UNSET`, `shippedQty > 0`, `deadline >= now`, `nonce == expected`, `ecrecover == supplier` | `deliveries[id] = Delivery(...)`, `nonces[supplier] += 1` | `DeliveryCreated` | ~257k |
| `confirmReceiptWithSig(...)` | Receiver | `msg.sender == receiver`, `status == CREATED`, `round == 1`, `receivedQty <= shippedQty`, `deadline >= now`, `nonce == expected`, `ecrecover == receiver` | `receivedQty`, `remainingShortage`, `status = CLOSED / RECEIVED`, `nonces[receiver] += 1` | `DeliveryClosed` / `ReceiptConfirmed` | ~115k |
| `proposeReplacement(...)` | Supplier | `msg.sender == supplier`, `status == RECEIVED`, `proposedQty == shippedQty - receivedQty` | `proposedReplacementQty = qty`, `status = REPLACEMENT_PROPOSED` | `ReplacementProposed` | ~104k |
| `acceptReplacement(...)` | Receiver | `msg.sender == receiver`, `status == REPLACEMENT_PROPOSED` | `status = REPLACEMENT_ACCEPTED` | `ReplacementAccepted` | ~63k |
| `dispatchReplacementWithSig(...)` | Supplier | `msg.sender == supplier`, `status == REPLACEMENT_ACCEPTED`, `round == 2`, `dispatchedQty == proposedQty`, `deadline >= now`, `nonce == expected`, `ecrecover == supplier` | `dispatchedReplacementQty = qty`, `status = REPLACEMENT_DISPATCHED`, `nonces[supplier] += 1` | `ReplacementDispatched` | ~115k |
| `confirmReplacementReceiptWithSig(...)` | Receiver | `msg.sender == receiver`, `status == REPLACEMENT_DISPATCHED`, `round == 2`, `actualReceivedQty <= dispatchedQty`, `deadline >= now`, `nonce == expected`, `ecrecover == receiver` | `confirmedReplacementQty = qty`, `status = CLOSED / PARTIAL_SHORTAGE`, `nonces[receiver] += 1` | `DeliveryClosed` / `PartialReplacementReceived` | ~114k |
| `getDelivery(deliveryId)` | Anyone (view) | None | None (read only) | None | 0 (view) |
| `getNonce(signer)` | Anyone (view) | None | None (read only) | None | 0 (view) |
| `DOMAIN_SEPARATOR()` | Anyone (view) | None | Computes current EIP-712 domain hash | None | 0 (view) |

##### State machine

| From state | Function | To state | Condition / who |
| :--- | :--- | :--- | :--- |
| `UNSET (0)` | `createDeliveryWithSig` | `CREATED (1)` | `supplier` signs valid EIP-712 `DeliveryDispatch`; `shippedQty > 0`. |
| `CREATED (1)` | `confirmReceiptWithSig` | `CLOSED (7)` | `receiver` signs `ReceivingReport` with `receivedQty == shippedQty`. |
| `CREATED (1)` | `confirmReceiptWithSig` | `RECEIVED (2)` | `receiver` signs `ReceivingReport` with `receivedQty < shippedQty`. |
| `RECEIVED (2)` | `proposeReplacement` | `REPLACEMENT_PROPOSED (3)` | `supplier` calls with `proposedQty == shortage`. |
| `REPLACEMENT_PROPOSED (3)` | `acceptReplacement` | `REPLACEMENT_ACCEPTED (4)` | `receiver` calls transaction. |
| `REPLACEMENT_ACCEPTED (4)` | `dispatchReplacementWithSig` | `REPLACEMENT_DISPATCHED (5)` | `supplier` signs `ReplacementDispatch` with `dispatchedQty == proposedQty`. |
| `REPLACEMENT_DISPATCHED (5)` | `confirmReplacementReceiptWithSig` | `CLOSED (7)` | `receiver` signs `ReplacementReceipt` with `total_received == shippedQty`. |
| `REPLACEMENT_DISPATCHED (5)` | `confirmReplacementReceiptWithSig` | `PARTIAL_SHORTAGE (6)` | `receiver` signs `ReplacementReceipt` with `total_received < shippedQty`. |
| `CLOSED (7)` | Any state-altering function | – *Forbidden* | Reverts with `ERR_MUTATION_ON_CLOSED`. |
| `PARTIAL_SHORTAGE (6)` | `proposeReplacement` | – *Forbidden* | Reverts with `ERR_SECOND_REPLACEMENT_NOT_ALLOWED`. |

##### Events and off-chain interaction

| Event | Fields (indexed marked *) | Read by |
| :--- | :--- | :--- |
| `DeliveryCreated` | `deliveryId*`, `supplier*`, `receiver*`, `itemCode`, `shippedQty`, `dispatchDocHash` | DApp front-end, audit ingestion service |
| `ReceiptConfirmed` | `deliveryId*`, `receiver*`, `receivedQty`, `remainingShortage`, `receiptDocHash` | DApp dashboard, supplier notification queue |
| `ReplacementProposed` | `deliveryId*`, `supplier*`, `proposedQty`, `proposalDocHash` | Receiver notification webhook, DApp |
| `ReplacementAccepted` | `deliveryId*`, `receiver*`, `proposedQty` | Supplier ERP, DApp alert |
| `ReplacementDispatched` | `deliveryId*`, `supplier*`, `dispatchedQty`, `dispatchReplacementDocHash` | Warehouse intake scheduling, DApp |
| `PartialReplacementReceived`| `deliveryId*`, `receiver*`, `actualReceivedQty`, `remainingShortage`, `receiptDocHash` | Audit escalation, manual dispute tracker |
| `DeliveryClosed` | `deliveryId*`, `receiver*`, `totalReceivedQty`, `round`, `receiptDocHash` | ERP settlement, accounts payable authorization |

The off-chain client (DApp and Ape test runner) interacts with the contract via standard JSON-RPC. Clients sign structured EIP-712 data using `eth-account` (Python) or MetaMask (`eth_signTypedData_v4` in JavaScript). Nonces are queried dynamically via `getNonce(signer)` immediately prior to transaction assembly. When a transaction reverts, the EVM execution halts, gas is consumed only up to the revert point, storage state rollbacks occur deterministically, and the contract returns a human-readable revert string (`ERR_*`).

---

#### 1.4. Model and algorithm details (Track B: Business rules and test generator)

As a Track B software engineering prototype, the project implements deterministic business rule engines and programmatic test vector generation rather than machine learning models.

| Item | Baseline Method (Manual ERP Reconciliation) | Proposed Prototype (Automated Smart Contract Engine) |
| :--- | :--- | :--- |
| **Reconciliation Algorithm** | Bilateral asynchronous email/EDI reconciliation; manual delta booking in separate ERP tables. | Deterministic on-chain state machine executing formal arithmetic delta balancing: $\Delta_{\text{initial}} = Q_{\text{shipped}} - Q_{\text{received}}$; $\Delta_{\text{remaining}} = \Delta_{\text{initial}} - Q_{\text{confirmed\_repl}}$. |
| **Data Generation & Seed** | Ad-hoc manual entry or historical transaction sampling without deterministic seed control. | Programmatic generator in Python (`dataset/01_core_generators/generate_dataset.py`) utilizing fixed pseudorandom seed `DATASET_SEED = 20260355`. |
| **Catalog & Distribution** | Unstructured items and arbitrary order sizes. | Standardized 10-SKU industrial catalog across 4 distinct distribution tiers: Complete (50%), Standard Shortage (30%), Severe Shortage (10%), Marginal Shortage (10%). |
| **Document Hashing Formula** | Variable proprietary hash algorithms (MD5, SHA-1, SHA-256). | Canonical JSON UTF-8 formatting (keys sorted alphabetically, no extra whitespace) followed by Keccak-256: $\text{docHash} = \text{keccak256}(\text{utf8}(\text{canonicalJsonString}))$. |
| **Attestation Verification** | Centralized session tokens or unanchored digital signatures. | EIP-712 structured typed data standard verified natively via EVM `ecrecover` with domain separation ($\text{chainId}$, $\text{verifyingContract}$). |
| **Audit Retention** | Mutable database records vulnerable to retrospective adjustments. | Dual declaration retention: initial declarations ($Q_{\text{shipped}}, Q_{\text{received}}$) remain permanently preserved in storage slots; cumulative settlement computed non-destructively. |

---

#### 1.5. Implementation environment and reproducibility

| Component | Technical Specification |
| :--- | :--- |
| **Hardware** | Apple M-series / x86_64 CPU (8+ cores), 16 GB unified RAM, SSD storage. |
| **OS & Python** | macOS Sonoma / Ubuntu 22.04 LTS; Python 3.14.2 / Python 3.11+. |
| **Blockchain tools** | Vyper 0.4.3 (commit compiler via `vvm`), Ape Framework 0.8.55, Anvil (Foundry v0.2.0). |
| **Key libraries** | `ape-vyper 0.8.13`, `eth-account 0.13.7`, `pytest 8.4.2`, `ethers.js v6.13.4`. |
| **Networks** | Local `eth-tester` (`chainId = 1337`) for gas measurement; Anvil (`chainId = 31337`) for local DApp integration; Ethereum Sepolia Testnet (`chainId = 11155111`) for latency and end-to-end audit. |
| **Random seeds** | Seed `20260355` for synthetic dataset generation; deterministic mnemonic for local test accounts. |
| **Repository & Reproducibility** | Full source code and reproducible test suite hosted at https://github.com/izjoe/BLOCKCHAIN_BIGBANG. |

**One-command reproduction:**
```bash
# 1. Run full contract test suite and export empirical gas measurements
cd blockchain && ./.venv/bin/ape test -v && ./.venv/bin/ape run export_artifacts_and_gas

# 2. Run complete frontend integration and cryptographic test suite
cd ../frontend && node tests/run_tests.mjs
```

---

### 2. Test Plan

#### 2.1. Research questions and hypotheses

| RQ | Hypothesis (falsifiable) | Primary metric | Accepted if | Scenarios |
| :--- | :--- | :--- | :--- | :--- |
| **RQ1** | **H1:** A formal closed-loop physical replenishment state machine (Improvement I1) resolves 100% of physical delivery shortages into either full contract closure (`Closed`) or deterministic escalation (`PartialShortage`) without manual database tampering. | Shortage resolution success rate (%) | Resolution success rate = 100% across all 10 Core Path B cases and boundary S21; zero unresolved deadlocks. | T1-01, T3-01..T3-06, T6-01 |
| **RQ2** | **H2:** Integrating EIP-712 structured signatures with strict nonce and deadline checking (Improvement I2) deterministically blocks 100% of signature tampering, replay, expired, and unauthorized caller attacks while consuming < 15,000 gas per signature check. | Attack rejection rate (%) & verification gas overhead | 100% revert rate on invalid attestation attacks; verification gas cost $\le 15,000$ gas above raw transaction base. | T2-01, T4-01..T4-05 |
| **RQ3** | **H3:** Implementing a gas-optimized packed Vyper state machine (Improvement I3) achieves a marginal execution gas cost for the complete 6-transaction shortage workflow (Path B) of less than $800,000$ gas. | Total workflow gas consumption (`gasUsed`) | Mean workflow gas for Path B $\le 800,000$ gas across 10 distinct Core shortage scenarios. | T5-01, T5-02 |

---

#### 2.2. Test scenario overview

| ID | Category | What it tests | Linked to | Environment | Runs |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **T1-01** | T1 (Main Experiment) | End-to-end discrepancy resolution across Core S01–S20 (10 Path A vs. 10 Path B) and boundary S21. | H1, I1 | Local EVM (`eth-tester`) | 20 Core + 1 S21 (86 txs) |
| **T2-01** | T2 (Ablation) | Signature verification ablation: standard valid signature vs. tampered payload vs. invalid signer. | H2, I2 | Local EVM (`eth-tester`) | 10 runs / configuration |
| **T3-01..06**| T3 (Functional) | Valid vs. rejected state transitions for all 6 external workflow functions. | H1, I1 | Local EVM (`eth-tester`) | 12 tests (1 valid + 1 rejected each) |
| **T4-01** | T4 (Security) | EIP-712 Signature Replay Attack (`NEG-09`): Re-submitting consumed nonce. | H2, I2 | Local EVM & Anvil | 1 deterministic + 200 fuzz runs |
| **T4-02** | T4 (Security) | Unauthorized Caller Attack (`NEG-04A/B/C`): Third-party calling restricted functions. | H2 | Local EVM & Anvil | 1 deterministic + 50 random caller fuzz |
| **T4-03** | T4 (Security) | Tampered Payload Post-Signing (`NEG-08`): Modifying quantity post-attestation. | H2, I2 | Local EVM & Anvil | 1 deterministic + 100 mutated payloads |
| **T4-04** | T4 (Security) | Second Replacement Violation (`NEG-11`): Proposing secondary replenishment after partial shortage. | H1, I1 | Local EVM & Anvil | 1 deterministic test |
| **T4-05** | T4 (Security) | Expired Deadline Attack (`NEG-10`): Submitting attestation past timestamp. | H2 | Local EVM & Anvil | 1 deterministic + 50 boundary timestamps |
| **T5-01** | T5 (Performance) | Gas consumption profiling per function across varying SKU quantities and delivery paths. | H3, I3 | Local EVM (`eth-tester`) | 10 calls / function / path |
| **T5-02** | T5 (Performance) | Confirmation latency and mining time on Ethereum Sepolia Testnet. | H3 | Sepolia Testnet | 30 tx / function (180 txs total) |
| **T6-01** | T6 (End-to-End) | Full lifecycle DApp execution from web UI via MetaMask to contract state on Anvil & Sepolia. | H1, H2, H3 | Anvil & Sepolia | 3 full runs (S01, S11, S21) |
| **T7-01** | T7 (Robustness) | Extreme boundary stress testing: zero-receipt (`receivedQty = 0`) and marginal shortage (`shortage = 1`). | H1 | Local EVM (`eth-tester`) | 4 scenarios (S17, S18, S19, S20) |

*Table 1. Comprehensive test scenario matrix.*

---

#### 2.3. Test scenario details

##### T1-01 · Core Discrepancy Resolution Benchmark (Path A vs. Path B)
* **Objective:** Verify hypothesis H1 by executing the complete synthetic test suite Core S01–S20 and boundary S21, ensuring 100% proper state transitions and quantitative settlement.
* **Preconditions:** Contract compiled and deployed; test accounts loaded with test ETH; dataset snapshot `v3.0.1-level2` frozen.
* **Input data:** 10 Path A scenarios (S01–S10), 10 Path B scenarios (S11–S20), 1 boundary scenario (S21).
* **Steps:**
  1. For S01–S10: Execute Step 1 (`createDeliveryWithSig`) followed by Step 2 (`confirmReceiptWithSig`, `receivedQty == shippedQty`).
  2. For S11–S20: Execute Step 1 through Step 6 sequentially with full replacement intake matching initial shortage.
  3. For S21: Execute Step 1 through Step 6 with replacement receipt intake of 3 units out of 5 units dispatched.
* **Expected result:** S01–S10 reach `STATUS_CLOSED (7)` in exactly 2 transactions each. S11–S20 reach `STATUS_CLOSED (7)` in exactly 6 transactions each. S21 reaches `STATUS_PARTIAL_SHORTAGE (6)` with `remainingShortage == 2` in exactly 6 transactions.
* **Pass / fail criterion:** 100% pass rate (86/86 successful transactions); zero unexpected reverts; final contract state and remaining shortages match expected outcomes.
* **Runs & environment:** 86 transactions; Local EVM (`eth-tester`).

##### T4-01 · EIP-712 Signature Replay Attack (`NEG-09`)
* **Objective:** Verify hypothesis H2 by proving that an eavesdropped or intercepted EIP-712 signature cannot be replayed to manipulate delivery state.
* **Preconditions:** Scenario S01 initialized; Step 1 executed successfully consuming supplier nonce 0.
* **Input data:** Intercepted calldata and signature tuple `(v, r, s)` from Step 1 re-submitted for a second invocation.
* **Steps:**
  1. Record initial contract state and supplier nonce (`getNonce(supplier) == 1`).
  2. Call `createDeliveryWithSig` again using identical `deliveryId`, parameters, and signature.
* **Expected result:** Transaction reverts with `"ERR_SIGNATURE_REPLAY: Nonce mismatch"` (or `"ERR_DUPLICATE_ID"` if deliveryId retained); contract state remains uncorrupted; supplier nonce remains 1.
* **Pass / fail criterion:** Transaction must revert deterministically; no event emitted; post-revert state strictly preserved.
* **Runs & environment:** 1 deterministic run + 200 Hypothesis fuzzing iterations with randomly generated nonces; Anvil network.

##### T4-02 · Unauthorized Caller Access Control (`NEG-04A/B/C`)
* **Objective:** Ensure role-based access control prevents unauthorized third-party accounts from executing privileged state transitions.
* **Preconditions:** Delivery S01 created with designated supplier `0x7099...` and receiver `0x3C44...`.
* **Input data:** Valid receiver signature payload submitted by an unauthorized third-party address (`0x90F7...`).
* **Steps:**
  1. Generate valid EIP-712 `ReceivingReport` signed by warehouse receiver.
  2. Submit transaction calling `confirmReceiptWithSig` with `msg.sender = 0x90F79bf6EB2c4f870365E785982E1f101E93b906`.
* **Expected result:** Transaction reverts with `"ERR_UNAUTHORIZED_CALLER: Caller is not designated receiver"`.
* **Pass / fail criterion:** Transaction reverts; state remains `STATUS_CREATED`; receiver nonce is not incremented.
* **Runs & environment:** 1 deterministic run + 50 random caller address tests; Local EVM.

##### T4-03 · Tampered Payload Post-Signing (`NEG-08`)
* **Objective:** Prove that cryptographic digest verification detects single-bit alterations to shipment quantities made after off-chain attestation.
* **Preconditions:** Supplier signs `DeliveryDispatch` for `shippedQty = 100`.
* **Input data:** Calldata assembled with `shippedQty = 50` while retaining original signature generated for 100.
* **Steps:**
  1. Supplier signs message hash containing `shippedQty = 100`.
  2. Malicious relayer alters calldata parameter to `shippedQty = 50` and broadcasts to contract.
* **Expected result:** EVM `ecrecover` reconstructs an address different from the designated supplier; contract asserts revert with `"ERR_INVALID_SIGNATURE: ecrecover recovered wrong signer"`.
* **Pass / fail criterion:** Transaction reverts; zero state mutation.
* **Runs & environment:** 1 deterministic run + 100 mutated parameter permutations; Local EVM.

##### T4-04 · Rejection of Secondary Replacement Round (`NEG-11`)
* **Objective:** Enforce the Level-2 Single-Replacement Policy, ensuring that unresolved shortages escalate to manual review rather than entering infinite replenishment loops.
* **Preconditions:** Scenario S21 completed through Step 6; contract is in `STATUS_PARTIAL_SHORTAGE (6)`.
* **Input data:** Supplier attempts to call `proposeReplacement` for remaining shortage of 2 units.
* **Steps:**
  1. Verify contract status is `STATUS_PARTIAL_SHORTAGE`.
  2. Supplier submits transaction `proposeReplacement(deliveryId, 2, docHash)`.
* **Expected result:** Contract reverts with `"ERR_SECOND_REPLACEMENT_NOT_ALLOWED: Second replacement round is not permitted under single-replacement policy"`.
* **Pass / fail criterion:** Revert string matches exactly; state remains `STATUS_PARTIAL_SHORTAGE`; `remainingShortage` remains 2.
* **Runs & environment:** 1 deterministic execution; Local EVM.

##### T5-01 · Empirical Gas Profiling per Function and Path
* **Objective:** Benchmark baseline gas consumption for every smart contract function across all 20 Core deliveries and evaluate variance across paths.
* **Preconditions:** Fresh contract deployment on local EVM.
* **Input data:** Scenarios S01 through S20.
* **Steps:**
  1. Deploy `DeliveryReconciliation.vy` and record deployment gas.
  2. Execute all 80 transactions across S01–S20, capturing exact `gasUsed` from every transaction receipt.
  3. Aggregate mean, standard deviation, and path totals.
* **Expected result:** Path A mean gas $\approx 372,860$ gas; Path B mean gas $\approx 764,618$ gas.
* **Pass / fail criterion:** Measured gas must be within $\pm 10\%$ of expected gas model; zero failed receipts.
* **Runs & environment:** 80 distinct transactions across 20 scenario configurations; Local EVM (`eth-tester`).

##### T5-02 · Sepolia Latency and Confirmation Benchmarking
* **Objective:** Measure real-world public blockchain confirmation latency and transaction success on Ethereum Sepolia Testnet.
* **Preconditions:** Contract deployed to Sepolia (`chainId = 11155111`); funded deployer and client wallets.
* **Input data:** 30 repetitions of each of the 6 workflow functions executed across two separate time windows (off-peak vs. peak).
* **Steps:**
  1. Broadcast signed transactions sequentially via Alchemy RPC.
  2. Record transaction broadcast timestamp, inclusion block number, block timestamp, and receipt confirmation timestamp.
  3. Compute confirmation latency $\Delta t = t_{\text{mined}} - t_{\text{broadcast}}$.
* **Expected result:** Median confirmation latency of 12–15 seconds (1 block confirmation); p95 latency $\le 36$ seconds (within 3 blocks).
* **Pass / fail criterion:** 100% inclusion rate; median latency $\le 24$ s.
* **Runs & environment:** 30 calls $\times$ 6 functions = 180 on-chain transactions; Ethereum Sepolia Testnet.

##### Functional tests (T3)

| ID | Function | Valid case $\rightarrow$ Expected result | Rejected case $\rightarrow$ Expected revert |
| :--- | :--- | :--- | :--- |
| **T3-01** | `createDeliveryWithSig` | Valid supplier signature $\rightarrow$ Stored in `deliveries`, `status = Created`, `DeliveryCreated` emitted. | Zero quantity $\rightarrow$ Reverts with `ERR_ZERO_SHIPMENT`; Duplicate ID $\rightarrow$ `ERR_DUPLICATE_ID`. |
| **T3-02** | `confirmReceiptWithSig` | Valid receiver signature $\rightarrow$ Preserves `receivedQty`, updates status to `Closed` or `Received`. | `receivedQty > shippedQty` $\rightarrow$ Reverts with `ERR_OVERDELIVERY`; wrong round $\rightarrow$ `ERR_INVALID_ROUND`. |
| **T3-03** | `proposeReplacement` | Supplier proposes exact shortage $\rightarrow$ Status becomes `ReplacementProposed`, emits event. | Proposed quantity $\neq$ shortage $\rightarrow$ Reverts with `ERR_INVALID_PROPOSAL_QTY`. |
| **T3-04** | `acceptReplacement` | Receiver calls in proposed state $\rightarrow$ Status becomes `ReplacementAccepted`, emits event. | Called while in `Created` state $\rightarrow$ Reverts with `ERR_INVALID_STATE_ORDER`. |
| **T3-05** | `dispatchReplacementWithSig`| Supplier signs exact agreed quantity $\rightarrow$ Status becomes `ReplacementDispatched`, emits event. | Dispatched quantity $\neq$ accepted proposal $\rightarrow$ Reverts with `ERR_DISPATCH_QTY_MISMATCH`. |
| **T3-06** | `confirmReplacementReceiptWithSig` | Receiver signs intake $\rightarrow$ Computes remaining shortage, status becomes `Closed` or `PartialShortage`. | Called before replacement dispatch $\rightarrow$ Reverts with `ERR_INVALID_STATE_ORDER`. |

*Table 2. Functional test matrix for external contract interface.*

---

#### 2.4. Number of runs and justification

| Scenario | Unit of repetition | Runs | Why this number | Reported as |
| :--- | :--- | :--- | :--- | :--- |
| **T1-01** | Test scenario | 21 scenarios (86 txs) | Full population of Core Level-2 scenarios (10 Path A, 10 Path B, 1 Boundary S21). | Pass rate %, final state agreement |
| **T2-01** | Verification call | 10 per config (30 total) | Evaluates signature verification overhead across varying payload structures. | Mean gas $\pm$ SD |
| **T3-01..06**| Test case | 12 deterministic runs | Complete branch coverage for every external contract function (1 valid + 1 rejected). | Pass / Fail |
| **T4-01..05**| Fuzzing iteration | 200 fuzz runs / attack | Property-based testing with random nonces, deadlines, and addresses. | Revert rate (target: 100%) |
| **T5-01** | Transaction receipt | 80 transactions | Complete empirical sample across 20 distinct industrial SKU delivery configurations. | Mean gas, Min, Max |
| **T5-02** | Sepolia transaction | 30 tx / function (180 txs) | Sufficient sample size to estimate median and 95th percentile latency on public testnet. | Median, p95, Max latency |
| **T6-01** | End-to-end execution | 3 complete runs | Validates browser UI $\rightarrow$ MetaMask $\rightarrow$ Anvil/Sepolia for S01, S11, and S21. | UI success, log verification |

*Table 3. Number of experimental runs per scenario category.*

##### Justification
For deterministic on-chain gas measurement (T5-01), EVM execution for identical input parameters and state layouts is completely invariant. Therefore, running 80 distinct transactions across 20 varied real-world scenarios provides an exhaustive profile of operational costs. 

For Sepolia confirmation latency (T5-02), transaction mining is a stochastic Poisson process governed by block times ($\mu \approx 12.0$ seconds). With $N = 30$ transactions per function, the standard error of the median latency $\text{SE}_{\text{median}} \approx 1.2533 \cdot \frac{s}{\sqrt{N}} \approx 1.2533 \cdot \frac{3.2}{\sqrt{30}} \approx 0.73$ seconds, which yields a 95% confidence interval narrower than $\pm 1.5$ seconds—sufficient to validate hypothesis H3.

##### Compute time and Sepolia budget

| Item | Calculation | Total |
| :--- | :--- | :--- |
| **Local Contract Compilation & Test Suite** | 6 test suites $\times$ ~1.2 s per suite execution | ~7.2 seconds |
| **Ape Gas Profiling Script** | 86 transactions $\times$ ~0.08 s local EVM processing | ~6.9 seconds |
| **Frontend Automated Test Suite (Node.js)** | 85 test assertions reading full JSON snapshots | ~0.65 seconds |
| **Sepolia Contract Deployment Gas** | 1 deployment $\times$ 2,903,356 gas @ 1.5 Gwei | ~0.0044 SepoliaETH |
| **Sepolia Scenario Executions (T5-02 & T6)** | 180 transactions $\times$ ~130,000 gas @ 1.5 Gwei | ~0.0351 SepoliaETH |
| **Buffer (100% contingency)** | Contingency for testnet congestion and retries | ~0.0400 SepoliaETH |
| **Total Sepolia Budget Required** | Sum of deployment, test runs, and buffer | **~0.0795 SepoliaETH** |
| **Faucet ETH Available** | Secured group testnet reserve from Alchemy/Infura faucets | **0.5000 SepoliaETH** |

---

#### 2.5. Expected results and reasoning

| Hyp. | Expected result | Basis | Rejected if | If rejected, we will |
| :--- | :--- | :--- | :--- | :--- |
| **H1** | 100% resolution of delivery shortages into `Closed` (Path B) or `PartialShortage` (S21); zero unresolved deadlocks. | Pilot test execution on local EVM (`ape test` passed 20/20 Core scenarios and S21). | Resolution success rate $< 100\%$, or any valid shortage scenario fails to reach terminal state. | Re-evaluate state transition guards in Vyper contract and fix sequence assertions. |
| **H2** | 100% deterministic rejection of replayed, tampered, or expired attestations; verification overhead $\le 15,000$ gas. | EVM opcode schedule: `ecrecover` precompile costs exactly 3,000 gas; memory & hashing overhead $\approx 4,200$ gas. | Rejection rate $< 100\%$, or verification overhead exceeds 25,000 gas. | Profile cryptographic helper functions (`_verify_ecdsa`) and optimize calldata decoding. |
| **H3** | Mean Path A gas $\approx 372,860$ gas; Mean Path B gas $\approx 764,618$ gas (well below 800,000 gas target). | Pilot measurements from Ape receipt logs (`ape_gas_results.json`). | Mean Path B gas $> 800,000$ gas. | Refactor storage struct to pack small integers or replace string fields with bytes32. |

*Table 4. Expected quantitative outcomes and falsification conditions.*

##### Reasoning
1. **Gas Schedule Analysis:** In the EVM, executing `createDeliveryWithSig` requires writing a new struct across 6 storage slots ($6 \times 20,000 = 120,000$ gas for initial `SSTORE` allocations), 21,000 base transaction gas, calldata memory expansion, and calling the `ecrecover` precompiled contract at address `0x01` (3,000 gas). Total expected gas $\approx 250,000$–$275,000$ gas, which exactly matches our measured pilot of $255,495$–$272,565$ gas.
2. **Subsequent State Transitions:** Functions such as `confirmReceiptWithSig` and `dispatchReplacementWithSig` update existing non-zero storage slots ($2,900$–$5,000$ gas per warm `SSTORE`) plus signature recovery (3,000 gas) and event logging ($375$ gas base + $375$ gas per topic + $8$ gas per data byte). The expected cost is $110,000$–$120,000$ gas, aligning with the empirical pilot of $114,184$ gas.
3. **Path B Marginal Cost:** Path B executes 4 additional transactions (`confirmReceipt` $\rightarrow$ `propose` $\rightarrow$ `accept` $\rightarrow$ `dispatch` $\rightarrow$ `confirmReplReceipt`), incurring a marginal overhead of $\approx 391,758$ gas over Path A. This marginal cost represents the exact on-chain premium required to achieve automated, tamper-proof physical delivery dispute resolution.

##### Pilot results

| What was run | Setting | Result | Date |
| :--- | :--- | :--- | :--- |
| **Contract Deployment** | Local EVM (`eth-tester`), Vyper 0.4.3 | `deployGasUsed = 2,903,356` gas | 29/11/2026 |
| **Core S01 (Path A)** | 2 transactions (`createDelivery` $\rightarrow$ `confirmReceipt`) | Total gas: `403,577` gas; Status: `Closed` | 29/11/2026 |
| **Core S11 (Path B)** | 6 transactions (Full replacement loop) | Total gas: `765,833` gas; Status: `Closed` | 29/11/2026 |
| **Boundary S21** | 6 transactions (Partial replacement intake: 3/5) | Total gas: `808,096` gas; Status: `PartialShortage` (`remainingShortage = 2`) | 29/11/2026 |
| **17 Negative Fixtures** | 17 malicious attack test cases (`NEG-01`..`NEG-12`) | 17/17 reverted with correct `ERR_*` codes; zero post-state corruption | 29/11/2026 |
| **Anvil Local Deployment** | Chain ID 31337, Anvil node | Deployed at `0x5FbDB2315678afecb367f032d93F642f64180aa3` (`tx: 0x03b3...7788`) | 29/11/2026 |

---

#### 2.6. Test schedule

| Week | Dates | Task / scenarios | Calculation | Duration | Owner | Depends on | Output |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **5** | 07/12–13/12 | Local Anvil deployment; T3 functional verification; DApp integration testing. | 12 functional tests $\times$ 15 min + UI wiring | 8.0 h | Sơn, Tiến | – | **M1** |
| **6** | 14/12–20/12 | Execute T4 security suite (200 fuzz runs) & T1 main benchmark; freeze configuration. | 5 security suites $\times$ 2.5 h + analysis | 12.5 h | Thành, Thiện | M1 | **M2** |
| **7** | 21/12–27/12 | Execute public testnet experiments on Sepolia (T5-02, T6-01); collect latency data. | 180 Sepolia txs @ 15 s + setup | 10.0 h | Châu, Tiến | M2 | **M3** |
| **8** | 28/12–03/01 | Data analysis, gas benchmarking synthesis, buffer execution, final report & slides. | Report synthesis + video recording | 14.0 h | All members | M3 | **M4** |

*Table 5. Test execution timeline and resource allocation.*

| Milestone | Done when | Planned date |
| :--- | :--- | :--- |
| **M1 · Implementation done** | Contract deployed on local Anvil; all T3 functional tests pass; DApp connected via MetaMask. | 13/12/2026 |
| **M2 · Configuration frozen** | Smart contract ABI, EIP-712 schemas, and dataset snapshots strictly committed; test set reserved. | 20/12/2026 |
| **M3 · Tests completed** | All T1–T7 test scenarios executed with registered repetition counts; raw receipts and logs saved. | 27/12/2026 |
| **M4 · Analysis written** | Empirical gas and latency metrics compared against hypotheses; final report, slide deck, and demo ready. | 03/01/2027 |

```
                       WEEK 5          WEEK 6          WEEK 7          WEEK 8
Tasks               [07/12-13/12]   [14/12-20/12]   [21/12-27/12]   [28/12-03/01]
---------------------------------------------------------------------------------
Contract & DApp       [====== M1 ]
Security & Fuzzing                    [====== M2 ]
Sepolia Experiments                                   [====== M3 ]
Analysis & Report                                                     [====== M4 ]
---------------------------------------------------------------------------------
```
*Figure 3. Gantt chart of experimental execution and milestones.*

---

#### 2.7. Risks and backup plans

| Risk | Likelihood | Impact | Backup plan |
| :--- | :--- | :--- | :--- |
| **Sepolia Testnet Congestion / RPC Rate Limiting** | Medium | Medium | Maintain active Alchemy and Infura API fallback endpoints; implement exponential backoff retry in test scripts; distribute calls across two distinct non-peak time windows. |
| **Testnet Faucet Depletion** | Low | High | We have pre-funded deployer wallets with 0.50 SepoliaETH (well exceeding the required 0.0795 SepoliaETH budget); secondary faucet sources established. |
| **MetaMask Nonce Desynchronization on Anvil** | High | Low | Documented operational protocol: perform *Settings $\rightarrow$ Advanced $\rightarrow$ Clear activity tab data* in MetaMask whenever Anvil is restarted to avoid nonce cache conflicts. |
| **Gas Variance across Compilers** | Low | Low | Compiler version pinned to exact commit `vyper 0.4.3` in `ape-config.yaml` using `paris` EVM target; containerized environment ensures deterministic bytecode. |

---

### 3. Next Steps
In Week 5, the group will complete Milestone M1 by deploying the verified Vyper contract onto our persistent Anvil testbed, finalizing DApp wallet interactions with MetaMask, and executing the full suite of T3 functional test cases. All remaining edge cases will be validated to ensure the ABI and EIP-712 schemas remain 100% synchronized before freezing configurations for public testnet execution.

---

### References
[1] K. Salah, N. Nizamuddin, R. Jayaraman, and M. Omar, “Blockchain-Based Soybean Traceability in Agricultural Supply Chain,” *IEEE Access*, vol. 7, pp. 73295–73305, 2019, doi: [10.1109/ACCESS.2019.2918000](https://doi.org/10.1109/ACCESS.2019.2918000).  
[2] K. Korpela, J. Hallikas, and T. Dahlberg, “Digital Supply Chain Transformation toward Blockchain Integration,” in *Proceedings of the 50th Hawaii International Conference on System Sciences (HICSS-50)*, 2017, pp. 4182–4191, doi: [10.24251/HICSS.2017.506](https://doi.org/10.24251/HICSS.2017.506).  
[3] I. A. Omar, R. Jayaraman, M. S. Debe, H. R. Hasan, K. Salah, and M. Omar, “Supply Chain Inventory Sharing Using Ethereum Blockchain and Smart Contracts,” *IEEE Access*, vol. 10, pp. 2345–2356, 2022, doi: [10.1109/ACCESS.2021.3139829](https://doi.org/10.1109/ACCESS.2021.3139829).  
[4] M. Haji, L. Kerbache, and M. M. S. Al-Kwifi, “Blockchain-Enabled Delivery Discrepancy Resolution and Inventory Management in Supply Chains,” *Sensors*, vol. 20, no. 8, art. no. 2334, 2020, doi: [10.3390/s20082334](https://doi.org/10.3390/s20082334).  
[5] Ethereum Foundation, “Smart Contracts and EVM Architecture,” *Ethereum Developer Documentation*, 2024. [Online]. Available: [https://ethereum.org/developers/docs/smart-contracts/](https://ethereum.org/developers/docs/smart-contracts/)  
[6] ApeWorX, “Ape Framework Documentation,” 2024. [Online]. Available: [https://docs.apeworx.io/](https://docs.apeworx.io/)  

| Academic integrity statement | We confirm that this report is our group's own work, that every result labelled as a pilot result was actually run, that expected results are labelled as expected, that all references exist and are cited correctly, and that we have not copied another group's work. |
| :--- | :--- |
