# pragma version ^0.4.0

"""
@title DeliveryReconciliation
@notice Level-2 Single-SKU Delivery Reconciliation with Single Replacement Policy and EIP-712 Signed Attestations.
@dev Group 04 - BIGBANG (IS355). Matches v3.0.1-level2 interface and schemas.
"""

# ---------------------------------------------------------------------------
# Status Constants (0..7)
# ---------------------------------------------------------------------------
STATUS_UNSET: public(constant(uint8)) = 0
STATUS_CREATED: public(constant(uint8)) = 1
STATUS_RECEIVED: public(constant(uint8)) = 2
STATUS_REPLACEMENT_PROPOSED: public(constant(uint8)) = 3
STATUS_REPLACEMENT_ACCEPTED: public(constant(uint8)) = 4
STATUS_REPLACEMENT_DISPATCHED: public(constant(uint8)) = 5
STATUS_PARTIAL_SHORTAGE: public(constant(uint8)) = 6
STATUS_CLOSED: public(constant(uint8)) = 7

# ---------------------------------------------------------------------------
# EIP-712 Constants
# ---------------------------------------------------------------------------
EIP712_DOMAIN_NAME: constant(String[22]) = "DeliveryReconciliation"
EIP712_DOMAIN_VERSION: constant(String[3]) = "1.0"

EIP712_DOMAIN_TYPEHASH: constant(bytes32) = keccak256(
    "EIP712Domain(string name,string version,uint256 chainId,address verifyingContract)"
)

DELIVERY_DISPATCH_TYPEHASH: constant(bytes32) = keccak256(
    "DeliveryDispatch(bytes32 deliveryId,address receiver,string itemCode,uint256 shippedQty,bytes32 docHash,uint256 nonce,uint256 deadline)"
)

RECEIVING_REPORT_TYPEHASH: constant(bytes32) = keccak256(
    "ReceivingReport(bytes32 deliveryId,uint256 receivedQty,uint256 round,bytes32 docHash,uint256 nonce,uint256 deadline)"
)

REPLACEMENT_DISPATCH_TYPEHASH: constant(bytes32) = keccak256(
    "ReplacementDispatch(bytes32 deliveryId,uint256 dispatchedQty,uint256 round,bytes32 docHash,uint256 nonce,uint256 deadline)"
)

REPLACEMENT_RECEIPT_TYPEHASH: constant(bytes32) = keccak256(
    "ReplacementReceipt(bytes32 deliveryId,uint256 actualReceivedQty,uint256 round,bytes32 docHash,uint256 nonce,uint256 deadline)"
)

# secp256k1n / 2 for low-S malleability protection
SECP256K1N_HALF: constant(bytes32) = 0x7FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF5D576E7357A4501DDFE92F46681B20A0

# ---------------------------------------------------------------------------
# Storage Structs & Mappings
# ---------------------------------------------------------------------------
struct Delivery:
    deliveryId: bytes32
    supplier: address
    receiver: address
    itemCode: String[32]
    shippedQty: uint256
    receivedQty: uint256
    proposedReplacementQty: uint256
    dispatchedReplacementQty: uint256
    confirmedReplacementQty: uint256
    remainingShortage: uint256
    dispatchDocHash: bytes32
    proposalDocHash: bytes32
    dispatchReplacementDocHash: bytes32
    receiptDocHashes: bytes32[2]
    status: uint8


deliveries: public(HashMap[bytes32, Delivery])
nonces: public(HashMap[address, uint256])

# ---------------------------------------------------------------------------
# Events
# ---------------------------------------------------------------------------
event DeliveryCreated:
    deliveryId: indexed(bytes32)
    supplier: indexed(address)
    receiver: indexed(address)
    itemCode: String[32]
    shippedQty: uint256
    dispatchDocHash: bytes32


event ReceiptConfirmed:
    deliveryId: indexed(bytes32)
    receiver: indexed(address)
    receivedQty: uint256
    remainingShortage: uint256
    receiptDocHash: bytes32


event ReplacementProposed:
    deliveryId: indexed(bytes32)
    supplier: indexed(address)
    proposedQty: uint256
    proposalDocHash: bytes32


event ReplacementAccepted:
    deliveryId: indexed(bytes32)
    receiver: indexed(address)
    proposedQty: uint256


event ReplacementDispatched:
    deliveryId: indexed(bytes32)
    supplier: indexed(address)
    dispatchedQty: uint256
    dispatchReplacementDocHash: bytes32


event PartialReplacementReceived:
    deliveryId: indexed(bytes32)
    receiver: indexed(address)
    actualReceivedQty: uint256
    remainingShortage: uint256
    receiptDocHash: bytes32


event DeliveryClosed:
    deliveryId: indexed(bytes32)
    receiver: indexed(address)
    totalReceivedQty: uint256
    round: uint256
    receiptDocHash: bytes32


# ---------------------------------------------------------------------------
# Internal EIP-712 Helpers
# ---------------------------------------------------------------------------
@internal
@view
def _domain_separator(chain_id: uint256, verifying_contract: address) -> bytes32:
    return keccak256(
        abi_encode(
            EIP712_DOMAIN_TYPEHASH,
            keccak256(EIP712_DOMAIN_NAME),
            keccak256(EIP712_DOMAIN_VERSION),
            chain_id,
            verifying_contract,
        )
    )


@internal
@view
def _hash_typed_data(struct_hash: bytes32) -> bytes32:
    domain_sep: bytes32 = self._domain_separator(chain.id, self)
    return keccak256(concat(b"\x19\x01", domain_sep, struct_hash))


@internal
@pure
def _verify_ecdsa(digest: bytes32, expected_signer: address, v: uint8, r: bytes32, s: bytes32):
    assert v == 27 or v == 28, "ERR_INVALID_SIGNATURE: Invalid v"
    assert convert(s, uint256) <= convert(SECP256K1N_HALF, uint256), "ERR_INVALID_SIGNATURE: Malleable s"
    recovered: address = ecrecover(digest, v, r, s)
    assert recovered != empty(address), "ERR_INVALID_SIGNATURE: Zero signer"
    assert recovered == expected_signer, "ERR_INVALID_SIGNATURE: ecrecover recovered wrong signer"


# ---------------------------------------------------------------------------
# View Functions
# ---------------------------------------------------------------------------
@external
@view
def DOMAIN_SEPARATOR() -> bytes32:
    return self._domain_separator(chain.id, self)


@external
@view
def computeDomainSeparator(chain_id: uint256, verifying_contract: address) -> bytes32:
    return self._domain_separator(chain_id, verifying_contract)


@external
@view
def recoverSignerForDomain(
    struct_hash: bytes32,
    chain_id: uint256,
    verifying_contract: address,
    v: uint8,
    r: bytes32,
    s: bytes32,
) -> address:
    domain_sep: bytes32 = self._domain_separator(chain_id, verifying_contract)
    digest: bytes32 = keccak256(concat(b"\x19\x01", domain_sep, struct_hash))
    assert v == 27 or v == 28, "ERR_INVALID_SIGNATURE: Invalid v"
    assert convert(s, uint256) <= convert(SECP256K1N_HALF, uint256), "ERR_INVALID_SIGNATURE: Malleable s"
    return ecrecover(digest, v, r, s)


@external
@view
def getNonce(signer: address) -> uint256:
    return self.nonces[signer]


@external
@view
def getDelivery(deliveryId: bytes32) -> Delivery:
    return self.deliveries[deliveryId]


# ---------------------------------------------------------------------------
# Workflow Functions (Level 2)
# ---------------------------------------------------------------------------
@external
def createDeliveryWithSig(
    deliveryId: bytes32,
    receiver: address,
    itemCode: String[32],
    shippedQty: uint256,
    docHash: bytes32,
    nonce: uint256,
    deadline: uint256,
    supplier: address,
    v: uint8,
    r: bytes32,
    s: bytes32,
):
    assert deliveryId != empty(bytes32), "ERR_INVALID_ID: deliveryId cannot be zero"
    assert supplier != empty(address), "ERR_INVALID_PARTICIPANT: Invalid supplier"
    assert receiver != empty(address) and receiver != supplier, "ERR_INVALID_PARTICIPANT: Invalid receiver"
    assert msg.sender == supplier, "ERR_UNAUTHORIZED_CALLER: Caller is not designated supplier"
    assert block.timestamp <= deadline, "ERR_DEADLINE_EXPIRED: EIP-712 signature deadline has expired"
    assert nonce == self.nonces[supplier], "ERR_SIGNATURE_REPLAY: Nonce mismatch"
    assert self.deliveries[deliveryId].status == STATUS_UNSET, "ERR_DUPLICATE_ID: Delivery ID already exists"
    assert shippedQty > 0, "ERR_ZERO_SHIPMENT: shippedQty must be greater than zero"
    assert len(itemCode) > 0, "ERR_INVALID_ITEM_CODE: itemCode cannot be empty"

    struct_hash: bytes32 = keccak256(
        abi_encode(
            DELIVERY_DISPATCH_TYPEHASH,
            deliveryId,
            receiver,
            keccak256(itemCode),
            shippedQty,
            docHash,
            nonce,
            deadline,
        )
    )
    digest: bytes32 = self._hash_typed_data(struct_hash)
    self._verify_ecdsa(digest, supplier, v, r, s)

    self.nonces[supplier] += 1

    self.deliveries[deliveryId] = Delivery(
        deliveryId=deliveryId,
        supplier=supplier,
        receiver=receiver,
        itemCode=itemCode,
        shippedQty=shippedQty,
        receivedQty=0,
        proposedReplacementQty=0,
        dispatchedReplacementQty=0,
        confirmedReplacementQty=0,
        remainingShortage=shippedQty,
        dispatchDocHash=docHash,
        proposalDocHash=empty(bytes32),
        dispatchReplacementDocHash=empty(bytes32),
        receiptDocHashes=[empty(bytes32), empty(bytes32)],
        status=STATUS_CREATED,
    )

    log DeliveryCreated(
        deliveryId=deliveryId,
        supplier=supplier,
        receiver=receiver,
        itemCode=itemCode,
        shippedQty=shippedQty,
        dispatchDocHash=docHash,
    )


@external
def confirmReceiptWithSig(
    deliveryId: bytes32,
    receivedQty: uint256,
    round: uint256,
    docHash: bytes32,
    nonce: uint256,
    deadline: uint256,
    receiver: address,
    v: uint8,
    r: bytes32,
    s: bytes32,
):
    d: Delivery = self.deliveries[deliveryId]
    assert d.status != STATUS_CLOSED, "ERR_MUTATION_ON_CLOSED: Cannot modify a closed delivery record"
    assert d.status == STATUS_CREATED, "ERR_INVALID_STATE_ORDER: Invalid state, expected Created"
    assert msg.sender == d.receiver and receiver == d.receiver, "ERR_UNAUTHORIZED_CALLER: Caller is not designated receiver"
    assert round == 1, "ERR_INVALID_ROUND: Expected round 1"
    assert receivedQty <= d.shippedQty, "ERR_OVERDELIVERY: receivedQty cannot exceed shippedQty"
    assert block.timestamp <= deadline, "ERR_DEADLINE_EXPIRED: EIP-712 signature deadline has expired"
    assert nonce == self.nonces[d.receiver], "ERR_SIGNATURE_REPLAY: Nonce mismatch"

    struct_hash: bytes32 = keccak256(
        abi_encode(
            RECEIVING_REPORT_TYPEHASH,
            deliveryId,
            receivedQty,
            round,
            docHash,
            nonce,
            deadline,
        )
    )
    digest: bytes32 = self._hash_typed_data(struct_hash)
    self._verify_ecdsa(digest, d.receiver, v, r, s)

    self.nonces[d.receiver] += 1

    shortage: uint256 = d.shippedQty - receivedQty
    self.deliveries[deliveryId].receivedQty = receivedQty
    self.deliveries[deliveryId].remainingShortage = shortage
    self.deliveries[deliveryId].receiptDocHashes[0] = docHash

    if receivedQty == d.shippedQty:
        self.deliveries[deliveryId].status = STATUS_CLOSED
        log DeliveryClosed(
            deliveryId=deliveryId,
            receiver=d.receiver,
            totalReceivedQty=receivedQty,
            round=1,
            receiptDocHash=docHash,
        )
    else:
        self.deliveries[deliveryId].status = STATUS_RECEIVED
        log ReceiptConfirmed(
            deliveryId=deliveryId,
            receiver=d.receiver,
            receivedQty=receivedQty,
            remainingShortage=shortage,
            receiptDocHash=docHash,
        )


@external
def proposeReplacement(
    deliveryId: bytes32,
    proposedQty: uint256,
    docHash: bytes32,
):
    d: Delivery = self.deliveries[deliveryId]
    assert d.status != STATUS_CLOSED, "ERR_MUTATION_ON_CLOSED: Cannot modify a closed delivery record"
    assert d.status != STATUS_PARTIAL_SHORTAGE, "ERR_SECOND_REPLACEMENT_NOT_ALLOWED: Second replacement round is not permitted under single-replacement policy"
    assert d.status == STATUS_RECEIVED, "ERR_INVALID_STATE_ORDER: Invalid state, expected Received"
    assert msg.sender == d.supplier, "ERR_UNAUTHORIZED_CALLER: Caller is not designated supplier"

    shortage: uint256 = d.shippedQty - d.receivedQty
    assert proposedQty == shortage, "ERR_INVALID_PROPOSAL_QTY: proposedQty must equal initial shortage"

    self.deliveries[deliveryId].proposedReplacementQty = proposedQty
    self.deliveries[deliveryId].proposalDocHash = docHash
    self.deliveries[deliveryId].status = STATUS_REPLACEMENT_PROPOSED

    log ReplacementProposed(
        deliveryId=deliveryId,
        supplier=d.supplier,
        proposedQty=proposedQty,
        proposalDocHash=docHash,
    )


@external
def acceptReplacement(deliveryId: bytes32):
    d: Delivery = self.deliveries[deliveryId]
    assert d.status != STATUS_CLOSED, "ERR_MUTATION_ON_CLOSED: Cannot modify a closed delivery record"
    assert d.status == STATUS_REPLACEMENT_PROPOSED, "ERR_INVALID_STATE_ORDER: Invalid state, expected ReplacementProposed"
    assert msg.sender == d.receiver, "ERR_UNAUTHORIZED_CALLER: Caller is not designated receiver"

    self.deliveries[deliveryId].status = STATUS_REPLACEMENT_ACCEPTED

    log ReplacementAccepted(
        deliveryId=deliveryId,
        receiver=d.receiver,
        proposedQty=d.proposedReplacementQty,
    )


@external
def dispatchReplacementWithSig(
    deliveryId: bytes32,
    dispatchedQty: uint256,
    round: uint256,
    docHash: bytes32,
    nonce: uint256,
    deadline: uint256,
    v: uint8,
    r: bytes32,
    s: bytes32,
):
    d: Delivery = self.deliveries[deliveryId]
    assert d.status != STATUS_CLOSED, "ERR_MUTATION_ON_CLOSED: Cannot modify a closed delivery record"
    assert d.status == STATUS_REPLACEMENT_ACCEPTED, "ERR_INVALID_STATE_ORDER: Invalid state, expected ReplacementAccepted"
    assert msg.sender == d.supplier, "ERR_UNAUTHORIZED_CALLER: Caller is not designated supplier"
    assert round == 2, "ERR_INVALID_ROUND: Expected round 2"
    assert dispatchedQty == d.proposedReplacementQty, "ERR_DISPATCH_QTY_MISMATCH: dispatchedQty must match accepted proposedReplacementQty"
    assert block.timestamp <= deadline, "ERR_DEADLINE_EXPIRED: EIP-712 signature deadline has expired"
    assert nonce == self.nonces[d.supplier], "ERR_SIGNATURE_REPLAY: Nonce mismatch"

    struct_hash: bytes32 = keccak256(
        abi_encode(
            REPLACEMENT_DISPATCH_TYPEHASH,
            deliveryId,
            dispatchedQty,
            round,
            docHash,
            nonce,
            deadline,
        )
    )
    digest: bytes32 = self._hash_typed_data(struct_hash)
    self._verify_ecdsa(digest, d.supplier, v, r, s)

    self.nonces[d.supplier] += 1

    self.deliveries[deliveryId].dispatchedReplacementQty = dispatchedQty
    self.deliveries[deliveryId].dispatchReplacementDocHash = docHash
    self.deliveries[deliveryId].status = STATUS_REPLACEMENT_DISPATCHED

    log ReplacementDispatched(
        deliveryId=deliveryId,
        supplier=d.supplier,
        dispatchedQty=dispatchedQty,
        dispatchReplacementDocHash=docHash,
    )


@external
def confirmReplacementReceiptWithSig(
    deliveryId: bytes32,
    actualReceivedQty: uint256,
    round: uint256,
    docHash: bytes32,
    nonce: uint256,
    deadline: uint256,
    v: uint8,
    r: bytes32,
    s: bytes32,
):
    d: Delivery = self.deliveries[deliveryId]
    assert d.status != STATUS_CLOSED, "ERR_MUTATION_ON_CLOSED: Cannot modify a closed delivery record"
    assert d.status == STATUS_REPLACEMENT_DISPATCHED, "ERR_INVALID_STATE_ORDER: Invalid state, expected ReplacementDispatched"
    assert msg.sender == d.receiver, "ERR_UNAUTHORIZED_CALLER: Caller is not designated receiver"
    assert round == 2, "ERR_INVALID_ROUND: Expected round 2"
    assert actualReceivedQty <= d.dispatchedReplacementQty, "ERR_OVERDELIVERY: actualReceivedQty exceeds dispatchedReplacementQty"
    assert block.timestamp <= deadline, "ERR_DEADLINE_EXPIRED: EIP-712 signature deadline has expired"
    assert nonce == self.nonces[d.receiver], "ERR_SIGNATURE_REPLAY: Nonce mismatch"

    struct_hash: bytes32 = keccak256(
        abi_encode(
            REPLACEMENT_RECEIPT_TYPEHASH,
            deliveryId,
            actualReceivedQty,
            round,
            docHash,
            nonce,
            deadline,
        )
    )
    digest: bytes32 = self._hash_typed_data(struct_hash)
    self._verify_ecdsa(digest, d.receiver, v, r, s)

    self.nonces[d.receiver] += 1

    total_received: uint256 = d.receivedQty + actualReceivedQty
    remaining: uint256 = d.shippedQty - total_received

    self.deliveries[deliveryId].confirmedReplacementQty = actualReceivedQty
    self.deliveries[deliveryId].remainingShortage = remaining
    self.deliveries[deliveryId].receiptDocHashes[1] = docHash

    if total_received == d.shippedQty:
        self.deliveries[deliveryId].status = STATUS_CLOSED
        log DeliveryClosed(
            deliveryId=deliveryId,
            receiver=d.receiver,
            totalReceivedQty=total_received,
            round=2,
            receiptDocHash=docHash,
        )
    else:
        self.deliveries[deliveryId].status = STATUS_PARTIAL_SHORTAGE
        log PartialReplacementReceived(
            deliveryId=deliveryId,
            receiver=d.receiver,
            actualReceivedQty=actualReceivedQty,
            remainingShortage=remaining,
            receiptDocHash=docHash,
        )
