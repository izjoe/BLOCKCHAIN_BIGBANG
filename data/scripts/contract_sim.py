#!/usr/bin/env python3
"""Pure-Python state machine simulator for DeliveryReconciliation.vy (v3.0.1-level2).

Mirrors the 8-state finite state machine, 6 external workflow functions, EIP-712
signature verification, nonce/deadline checks, and ERR_* revert conditions of
`blockchain/contracts/DeliveryReconciliation.vy`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from crypto_eip712 import compute_eip712_digest, ecrecover

STATUS_UNSET = 0
STATUS_CREATED = 1
STATUS_RECEIVED = 2
STATUS_REPLACEMENT_PROPOSED = 3
STATUS_REPLACEMENT_ACCEPTED = 4
STATUS_REPLACEMENT_DISPATCHED = 5
STATUS_PARTIAL_SHORTAGE = 6
STATUS_CLOSED = 7

STATUS_NAMES = {
    STATUS_UNSET: "Unset",
    STATUS_CREATED: "Created",
    STATUS_RECEIVED: "Received",
    STATUS_REPLACEMENT_PROPOSED: "ReplacementProposed",
    STATUS_REPLACEMENT_ACCEPTED: "ReplacementAccepted",
    STATUS_REPLACEMENT_DISPATCHED: "ReplacementDispatched",
    STATUS_PARTIAL_SHORTAGE: "PartialShortage",
    STATUS_CLOSED: "Closed",
}

ZERO_BYTES32 = "0x" + "00" * 32
ZERO_ADDRESS = "0x" + "00" * 20

DEFAULT_DOMAIN = {
    "name": "DeliveryReconciliation",
    "version": "1.0",
    "chainId": 1337,
    "verifyingContract": "0x5FbDB2315678afecb367f032d93F642f64180aa3",
}

DEFAULT_TYPES = {
    "EIP712Domain": [
        {"name": "name", "type": "string"},
        {"name": "version", "type": "string"},
        {"name": "chainId", "type": "uint256"},
        {"name": "verifyingContract", "type": "address"},
    ],
    "DeliveryDispatch": [
        {"name": "deliveryId", "type": "bytes32"},
        {"name": "receiver", "type": "address"},
        {"name": "itemCode", "type": "string"},
        {"name": "shippedQty", "type": "uint256"},
        {"name": "docHash", "type": "bytes32"},
        {"name": "nonce", "type": "uint256"},
        {"name": "deadline", "type": "uint256"},
    ],
    "ReceivingReport": [
        {"name": "deliveryId", "type": "bytes32"},
        {"name": "receivedQty", "type": "uint256"},
        {"name": "round", "type": "uint256"},
        {"name": "docHash", "type": "bytes32"},
        {"name": "nonce", "type": "uint256"},
        {"name": "deadline", "type": "uint256"},
    ],
    "ReplacementDispatch": [
        {"name": "deliveryId", "type": "bytes32"},
        {"name": "dispatchedQty", "type": "uint256"},
        {"name": "round", "type": "uint256"},
        {"name": "docHash", "type": "bytes32"},
        {"name": "nonce", "type": "uint256"},
        {"name": "deadline", "type": "uint256"},
    ],
    "ReplacementReceipt": [
        {"name": "deliveryId", "type": "bytes32"},
        {"name": "actualReceivedQty", "type": "uint256"},
        {"name": "round", "type": "uint256"},
        {"name": "docHash", "type": "bytes32"},
        {"name": "nonce", "type": "uint256"},
        {"name": "deadline", "type": "uint256"},
    ],
}


class ContractRevertError(Exception):
    """Raised when a simulated contract assertion fails (atomically leaving state intact)."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason
        self.code = reason.split(":", 1)[0].strip()


@dataclass
class DeliveryRecord:
    deliveryId: str = ZERO_BYTES32
    supplier: str = ZERO_ADDRESS
    receiver: str = ZERO_ADDRESS
    itemCode: str = ""
    shippedQty: int = 0
    receivedQty: int = 0
    proposedReplacementQty: int = 0
    dispatchedReplacementQty: int = 0
    confirmedReplacementQty: int = 0
    remainingShortage: int = 0
    dispatchDocHash: str = ZERO_BYTES32
    proposalDocHash: str = ZERO_BYTES32
    dispatchReplacementDocHash: str = ZERO_BYTES32
    receiptDocHashes: list[str] = field(default_factory=lambda: [ZERO_BYTES32, ZERO_BYTES32])
    status: int = STATUS_UNSET

    @property
    def status_name(self) -> str:
        return STATUS_NAMES[self.status]


def _require(cond: bool, message: str) -> None:
    if not cond:
        raise ContractRevertError(message)


class MockDeliveryReconciliation:
    """In-memory Python equivalent of `DeliveryReconciliation.vy` (v3.0.1-level2)."""

    def __init__(
        self,
        chain_id: int = 1337,
        verifying_contract: str = "0x5FbDB2315678afecb367f032d93F642f64180aa3",
        block_timestamp: int = 1796000000,
        types: dict[str, list[dict[str, str]]] | None = None,
    ) -> None:
        self.domain = {
            "name": "DeliveryReconciliation",
            "version": "1.0",
            "chainId": chain_id,
            "verifyingContract": verifying_contract,
        }
        self.types = types or DEFAULT_TYPES
        self.block_timestamp = block_timestamp
        self.deliveries: dict[str, DeliveryRecord] = {}
        self.nonces: dict[str, int] = {}
        self.events: list[dict[str, Any]] = []

    def getNonce(self, signer: str) -> int:
        return self.nonces.get(signer.lower(), 0)

    def getDelivery(self, delivery_id: str) -> DeliveryRecord:
        return self.deliveries.get(delivery_id.lower(), DeliveryRecord())

    def _verify_ecdsa(self, primary_type: str, message: dict[str, Any], expected_signer: str, v: int, r: str, s: str) -> None:
        _require(v in (27, 28), "ERR_INVALID_SIGNATURE: Invalid v")
        _, _, digest = compute_eip712_digest(self.domain, self.types, primary_type, message)
        recovered = ecrecover(digest, v, r, s)
        _require(recovered is not None, "ERR_INVALID_SIGNATURE: Invalid or malleable signature")
        assert recovered is not None
        _require(
            recovered.lower() == expected_signer.lower(),
            "ERR_INVALID_SIGNATURE: ecrecover recovered wrong signer",
        )

    def _consume_nonce(self, signer: str) -> None:
        key = signer.lower()
        self.nonces[key] = self.nonces.get(key, 0) + 1

    def createDeliveryWithSig(
        self,
        caller: str,
        deliveryId: str,
        receiver: str,
        itemCode: str,
        shippedQty: int,
        docHash: str,
        nonce: int,
        deadline: int,
        supplier: str,
        v: int,
        r: str,
        s: str,
    ) -> dict[str, Any]:
        _require(deliveryId.lower() != ZERO_BYTES32, "ERR_INVALID_ID: deliveryId cannot be zero")
        _require(supplier.lower() != ZERO_ADDRESS, "ERR_INVALID_PARTICIPANT: Invalid supplier")
        _require(
            receiver.lower() != ZERO_ADDRESS and receiver.lower() != supplier.lower(),
            "ERR_INVALID_PARTICIPANT: Invalid receiver",
        )
        _require(caller.lower() == supplier.lower(), "ERR_UNAUTHORIZED_CALLER: Caller is not designated supplier")
        _require(self.block_timestamp <= deadline, "ERR_DEADLINE_EXPIRED: EIP-712 signature deadline has expired")
        _require(nonce == self.getNonce(supplier), "ERR_SIGNATURE_REPLAY: Nonce mismatch")
        existing = self.getDelivery(deliveryId)
        _require(existing.status == STATUS_UNSET, "ERR_DUPLICATE_ID: Delivery ID already exists")
        _require(shippedQty > 0, "ERR_ZERO_SHIPMENT: shippedQty must be greater than zero")
        _require(0 < len(itemCode.encode("utf-8")) <= 32, "ERR_INVALID_ITEM_CODE: invalid itemCode length")

        msg = {
            "deliveryId": deliveryId,
            "receiver": receiver,
            "itemCode": itemCode,
            "shippedQty": shippedQty,
            "docHash": docHash,
            "nonce": nonce,
            "deadline": deadline,
        }
        self._verify_ecdsa("DeliveryDispatch", msg, supplier, v, r, s)
        self._consume_nonce(supplier)

        self.deliveries[deliveryId.lower()] = DeliveryRecord(
            deliveryId=deliveryId,
            supplier=supplier,
            receiver=receiver,
            itemCode=itemCode,
            shippedQty=shippedQty,
            remainingShortage=shippedQty,
            dispatchDocHash=docHash,
            status=STATUS_CREATED,
        )
        ev = {"event": "DeliveryCreated", "deliveryId": deliveryId, "shippedQty": shippedQty}
        self.events.append(ev)
        return ev

    def confirmReceiptWithSig(
        self,
        caller: str,
        deliveryId: str,
        receivedQty: int,
        round: int,
        docHash: str,
        nonce: int,
        deadline: int,
        receiver: str,
        v: int,
        r: str,
        s: str,
    ) -> dict[str, Any]:
        d = self.getDelivery(deliveryId)
        _require(d.status != STATUS_CLOSED, "ERR_MUTATION_ON_CLOSED: Cannot modify a closed delivery record")
        _require(d.status == STATUS_CREATED, "ERR_INVALID_STATE_ORDER: Invalid state, expected Created")
        _require(
            caller.lower() == d.receiver.lower() and receiver.lower() == d.receiver.lower(),
            "ERR_UNAUTHORIZED_CALLER: Caller is not designated receiver",
        )
        _require(round == 1, "ERR_INVALID_ROUND: Expected round 1")
        _require(receivedQty <= d.shippedQty, "ERR_OVERDELIVERY: receivedQty cannot exceed shippedQty")
        _require(self.block_timestamp <= deadline, "ERR_DEADLINE_EXPIRED: EIP-712 signature deadline has expired")
        _require(nonce == self.getNonce(d.receiver), "ERR_SIGNATURE_REPLAY: Nonce mismatch")

        msg = {
            "deliveryId": deliveryId,
            "receivedQty": receivedQty,
            "round": round,
            "docHash": docHash,
            "nonce": nonce,
            "deadline": deadline,
        }
        self._verify_ecdsa("ReceivingReport", msg, d.receiver, v, r, s)
        self._consume_nonce(d.receiver)

        shortage = d.shippedQty - receivedQty
        d.receivedQty = receivedQty
        d.remainingShortage = shortage
        d.receiptDocHashes[0] = docHash
        if receivedQty == d.shippedQty:
            d.status = STATUS_CLOSED
            ev = {"event": "DeliveryClosed", "deliveryId": deliveryId, "totalReceivedQty": receivedQty, "round": 1}
        else:
            d.status = STATUS_RECEIVED
            ev = {"event": "ReceiptConfirmed", "deliveryId": deliveryId, "receivedQty": receivedQty, "remainingShortage": shortage}
        self.events.append(ev)
        return ev

    def proposeReplacement(self, caller: str, deliveryId: str, proposedQty: int, docHash: str) -> dict[str, Any]:
        d = self.getDelivery(deliveryId)
        _require(d.status != STATUS_CLOSED, "ERR_MUTATION_ON_CLOSED: Cannot modify a closed delivery record")
        _require(
            d.status != STATUS_PARTIAL_SHORTAGE,
            "ERR_SECOND_REPLACEMENT_NOT_ALLOWED: Second replacement round is not permitted under single-replacement policy",
        )
        _require(d.status == STATUS_RECEIVED, "ERR_INVALID_STATE_ORDER: Invalid state, expected Received")
        _require(caller.lower() == d.supplier.lower(), "ERR_UNAUTHORIZED_CALLER: Caller is not designated supplier")
        shortage = d.shippedQty - d.receivedQty
        _require(proposedQty == shortage, "ERR_INVALID_PROPOSAL_QTY: proposedQty must equal initial shortage")

        d.proposedReplacementQty = proposedQty
        d.proposalDocHash = docHash
        d.status = STATUS_REPLACEMENT_PROPOSED
        ev = {"event": "ReplacementProposed", "deliveryId": deliveryId, "proposedQty": proposedQty}
        self.events.append(ev)
        return ev

    def acceptReplacement(self, caller: str, deliveryId: str) -> dict[str, Any]:
        d = self.getDelivery(deliveryId)
        _require(d.status != STATUS_CLOSED, "ERR_MUTATION_ON_CLOSED: Cannot modify a closed delivery record")
        _require(
            d.status == STATUS_REPLACEMENT_PROPOSED,
            "ERR_INVALID_STATE_ORDER: Invalid state, expected ReplacementProposed",
        )
        _require(caller.lower() == d.receiver.lower(), "ERR_UNAUTHORIZED_CALLER: Caller is not designated receiver")

        d.status = STATUS_REPLACEMENT_ACCEPTED
        ev = {"event": "ReplacementAccepted", "deliveryId": deliveryId, "proposedQty": d.proposedReplacementQty}
        self.events.append(ev)
        return ev

    def dispatchReplacementWithSig(
        self,
        caller: str,
        deliveryId: str,
        dispatchedQty: int,
        round: int,
        docHash: str,
        nonce: int,
        deadline: int,
        v: int,
        r: str,
        s: str,
    ) -> dict[str, Any]:
        d = self.getDelivery(deliveryId)
        _require(d.status != STATUS_CLOSED, "ERR_MUTATION_ON_CLOSED: Cannot modify a closed delivery record")
        _require(
            d.status == STATUS_REPLACEMENT_ACCEPTED,
            "ERR_INVALID_STATE_ORDER: Invalid state, expected ReplacementAccepted",
        )
        _require(caller.lower() == d.supplier.lower(), "ERR_UNAUTHORIZED_CALLER: Caller is not designated supplier")
        _require(round == 2, "ERR_INVALID_ROUND: Expected round 2")
        _require(
            dispatchedQty == d.proposedReplacementQty,
            "ERR_DISPATCH_QTY_MISMATCH: dispatchedQty must match accepted proposedReplacementQty",
        )
        _require(self.block_timestamp <= deadline, "ERR_DEADLINE_EXPIRED: EIP-712 signature deadline has expired")
        _require(nonce == self.getNonce(d.supplier), "ERR_SIGNATURE_REPLAY: Nonce mismatch")

        msg = {
            "deliveryId": deliveryId,
            "dispatchedQty": dispatchedQty,
            "round": round,
            "docHash": docHash,
            "nonce": nonce,
            "deadline": deadline,
        }
        self._verify_ecdsa("ReplacementDispatch", msg, d.supplier, v, r, s)
        self._consume_nonce(d.supplier)

        d.dispatchedReplacementQty = dispatchedQty
        d.dispatchReplacementDocHash = docHash
        d.status = STATUS_REPLACEMENT_DISPATCHED
        ev = {"event": "ReplacementDispatched", "deliveryId": deliveryId, "dispatchedQty": dispatchedQty}
        self.events.append(ev)
        return ev

    def confirmReplacementReceiptWithSig(
        self,
        caller: str,
        deliveryId: str,
        actualReceivedQty: int,
        round: int,
        docHash: str,
        nonce: int,
        deadline: int,
        v: int,
        r: str,
        s: str,
    ) -> dict[str, Any]:
        d = self.getDelivery(deliveryId)
        _require(d.status != STATUS_CLOSED, "ERR_MUTATION_ON_CLOSED: Cannot modify a closed delivery record")
        _require(
            d.status == STATUS_REPLACEMENT_DISPATCHED,
            "ERR_INVALID_STATE_ORDER: Invalid state, expected ReplacementDispatched",
        )
        _require(caller.lower() == d.receiver.lower(), "ERR_UNAUTHORIZED_CALLER: Caller is not designated receiver")
        _require(round == 2, "ERR_INVALID_ROUND: Expected round 2")
        _require(
            actualReceivedQty <= d.dispatchedReplacementQty,
            "ERR_OVERDELIVERY: actualReceivedQty exceeds dispatchedReplacementQty",
        )
        _require(self.block_timestamp <= deadline, "ERR_DEADLINE_EXPIRED: EIP-712 signature deadline has expired")
        _require(nonce == self.getNonce(d.receiver), "ERR_SIGNATURE_REPLAY: Nonce mismatch")

        msg = {
            "deliveryId": deliveryId,
            "actualReceivedQty": actualReceivedQty,
            "round": round,
            "docHash": docHash,
            "nonce": nonce,
            "deadline": deadline,
        }
        self._verify_ecdsa("ReplacementReceipt", msg, d.receiver, v, r, s)
        self._consume_nonce(d.receiver)

        total_received = d.receivedQty + actualReceivedQty
        remaining = d.shippedQty - total_received
        d.confirmedReplacementQty = actualReceivedQty
        d.remainingShortage = remaining
        d.receiptDocHashes[1] = docHash

        if total_received == d.shippedQty:
            d.status = STATUS_CLOSED
            ev = {"event": "DeliveryClosed", "deliveryId": deliveryId, "totalReceivedQty": total_received, "round": 2}
        else:
            d.status = STATUS_PARTIAL_SHORTAGE
            ev = {
                "event": "PartialReplacementReceived",
                "deliveryId": deliveryId,
                "actualReceivedQty": actualReceivedQty,
                "remainingShortage": remaining,
            }
        self.events.append(ev)
        return ev
