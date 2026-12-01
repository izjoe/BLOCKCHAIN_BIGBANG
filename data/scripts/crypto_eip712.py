#!/usr/bin/env python3
"""Pure-Python Keccak-256, EIP-712, and secp256k1 ECDSA utilities.

Zero external dependencies (Python 3.9+ stdlib only) so reproducible tests and
generators work immediately from a clean checkout.
"""

from __future__ import annotations

import hashlib
import hmac
import json
from pathlib import Path
from typing import Any

# ---------------------------------------------------------------------------
# Keccak-256 (Ethereum / EVM standard, padding 0x01..0x80)
# ---------------------------------------------------------------------------
_KECCAK_RC = (
    0x0000000000000001, 0x0000000000008082, 0x800000000000808A, 0x8000000080008000,
    0x000000000000808B, 0x0000000080000001, 0x8000000080008081, 0x8000000000008009,
    0x000000000000008A, 0x0000000000000088, 0x0000000080008009, 0x000000008000000A,
    0x000000008000808B, 0x800000000000008B, 0x8000000000008089, 0x8000000000008003,
    0x8000000000008002, 0x8000000000000080, 0x000000000000800A, 0x800000008000000A,
    0x8000000080008081, 0x8000000000008080, 0x0000000080000001, 0x8000000080008008,
)
_KECCAK_ROT = (
    (0, 36, 3, 41, 18),
    (1, 44, 10, 45, 2),
    (62, 6, 43, 15, 61),
    (28, 55, 25, 21, 56),
    (27, 20, 39, 8, 14),
)
_MASK64 = (1 << 64) - 1


def _rotl64(x: int, n: int) -> int:
    return ((x << n) | (x >> (64 - n))) & _MASK64 if n else x


def keccak256(data: bytes) -> bytes:
    """Compute Ethereum Keccak-256 digest of raw bytes."""
    rate = 136  # 1088 bits
    padded = bytearray(data)
    padded.append(0x01)
    while len(padded) % rate != 0:
        padded.append(0x00)
    padded[-1] |= 0x80

    state = [[0] * 5 for _ in range(5)]
    for offset in range(0, len(padded), rate):
        for i in range(rate // 8):
            word = int.from_bytes(padded[offset + i * 8 : offset + (i + 1) * 8], "little")
            state[i % 5][i // 5] ^= word
        for rnd in range(24):
            c = [state[x][0] ^ state[x][1] ^ state[x][2] ^ state[x][3] ^ state[x][4] for x in range(5)]
            d = [c[(x - 1) % 5] ^ _rotl64(c[(x + 1) % 5], 1) for x in range(5)]
            for x in range(5):
                for y in range(5):
                    state[x][y] ^= d[x]
            b = [[0] * 5 for _ in range(5)]
            for x in range(5):
                for y in range(5):
                    b[y][(2 * x + 3 * y) % 5] = _rotl64(state[x][y], _KECCAK_ROT[x][y])
            for x in range(5):
                for y in range(5):
                    state[x][y] = b[x][y] ^ ((~b[(x + 1) % 5][y]) & b[(x + 2) % 5][y])
            state[0][0] ^= _KECCAK_RC[rnd]

    return b"".join(state[i % 5][i // 5].to_bytes(8, "little") for i in range(4))


def keccak256_hex(data: bytes) -> str:
    return "0x" + keccak256(data).hex()


def canonical_json_bytes(document: dict[str, Any]) -> bytes:
    """Serialize document using sorted keys, compact separators, and UTF-8."""
    return json.dumps(document, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def hash_canonical_document(document: dict[str, Any]) -> str:
    return keccak256_hex(canonical_json_bytes(document))


def compute_delivery_id(scenario_id: str, item_code: str, batch_num: int) -> str:
    raw = f"BIGBANG-IS355-DELIVERY-{scenario_id}-{item_code}-{batch_num:04d}".encode("utf-8")
    return keccak256_hex(raw)


# ---------------------------------------------------------------------------
# secp256k1 Elliptic Curve Arithmetic & ECDSA (RFC 6979 + Low-S)
# ---------------------------------------------------------------------------
SECP256K1_P = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
SECP256K1_N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
SECP256K1_N_HALF = SECP256K1_N // 2
SECP256K1_GX = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
SECP256K1_GY = 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8
SECP256K1_G = (SECP256K1_GX, SECP256K1_GY)

# Hardhat / Anvil default test accounts (mnemonic: "test ... junk")
TEST_ACCOUNT_KEYS = {
    "0xf39fd6e51aad88f6f4ce6ab8827279cfffb92266": "0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80",  # #0 deployer
    "0x70997970c51812dc3a010c7d01b50e0d17dc79c8": "0x59c6995e998f97a5a0044966f0945389dc9e86dae88c7a8412f4603b6b78690d",  # #1 supplier
    "0x3c44cdddb6a900fa2b585dd299e03d12fa4293bc": "0x5de4111afa1a4b94908f83103eb1f1706367c2e68ca870fc3fb9a804cdab365a",  # #2 receiver
    "0x90f79bf6eb2c4f870365e785982e1f101e93b906": "0x7c852118294e51e653712a81e05800f419141751be58f605c371e15141b007a6",  # #3/#4 unrelated
    "0x15d34aaf54267db7d7c367839aaf71a00a2c6a65": "0x47e179ec197488593b187f80a00eb0da91f1b9d0b13f8733639f19c30a34926a",  # #4 ape accounts[4]
}


def _point_add(p1: tuple[int, int] | None, p2: tuple[int, int] | None) -> tuple[int, int] | None:
    if p1 is None:
        return p2
    if p2 is None:
        return p1
    x1, y1 = p1
    x2, y2 = p2
    if x1 == x2:
        if (y1 + y2) % SECP256K1_P == 0:
            return None
        lam = (3 * x1 * x1) * pow(2 * y1, -1, SECP256K1_P) % SECP256K1_P
    else:
        lam = (y2 - y1) * pow(x2 - x1, -1, SECP256K1_P) % SECP256K1_P
    x3 = (lam * lam - x1 - x2) % SECP256K1_P
    y3 = (lam * (x1 - x3) - y1) % SECP256K1_P
    return (x3, y3)


def _scalar_mul(k: int, point: tuple[int, int] = SECP256K1_G) -> tuple[int, int] | None:
    k %= SECP256K1_N
    if k == 0:
        return None
    result = None
    addend: tuple[int, int] | None = point
    while k:
        if k & 1:
            result = _point_add(result, addend)
        addend = _point_add(addend, addend)
        k >>= 1
    return result


def to_checksum_address(address_hex: str) -> str:
    clean = address_hex.lower().removeprefix("0x")
    digest = keccak256(clean.encode("ascii")).hex()
    chars = ["0x"]
    for idx, ch in enumerate(clean):
        if ch in "0123456789":
            chars.append(ch)
        else:
            chars.append(ch.upper() if int(digest[idx], 16) >= 8 else ch)
    return "".join(chars)


def privkey_to_address(privkey_hex: str) -> str:
    priv = int(privkey_hex, 16)
    pt = _scalar_mul(priv)
    assert pt is not None
    raw_pub = pt[0].to_bytes(32, "big") + pt[1].to_bytes(32, "big")
    addr = keccak256(raw_pub)[-20:].hex()
    return to_checksum_address("0x" + addr)


def _rfc6979_k(digest32: bytes, privkey_int: int) -> int:
    """Deterministic ECDSA nonce per RFC 6979 (HMAC-SHA256)."""
    x = privkey_int.to_bytes(32, "big")
    h1 = digest32
    v = b"\x01" * 32
    k = b"\x00" * 32
    k = hmac.new(k, v + b"\x00" + x + h1, hashlib.sha256).digest()
    v = hmac.new(k, v, hashlib.sha256).digest()
    k = hmac.new(k, v + b"\x01" + x + h1, hashlib.sha256).digest()
    v = hmac.new(k, v, hashlib.sha256).digest()
    while True:
        v = hmac.new(k, v, hashlib.sha256).digest()
        candidate = int.from_bytes(v, "big")
        if 1 <= candidate < SECP256K1_N:
            return candidate
        k = hmac.new(k, v + b"\x00", hashlib.sha256).digest()
        v = hmac.new(k, v, hashlib.sha256).digest()


def sign_digest(digest32: bytes, privkey_hex: str) -> dict[str, Any]:
    """Sign a 32-byte digest with RFC 6979 deterministic k and EIP-2 low-S."""
    if len(digest32) != 32:
        raise ValueError("digest32 must be exactly 32 bytes")
    priv = int(privkey_hex, 16)
    z = int.from_bytes(digest32, "big")
    k = _rfc6979_k(digest32, priv)
    pt = _scalar_mul(k)
    assert pt is not None
    r = pt[0] % SECP256K1_N
    if r == 0:
        raise ValueError("Invalid r == 0")
    s = (pow(k, -1, SECP256K1_N) * (z + r * priv)) % SECP256K1_N
    rec_id = pt[1] & 1
    if s > SECP256K1_N_HALF:
        s = SECP256K1_N - s
        rec_id ^= 1
    v = 27 + rec_id
    r_hex = "0x" + r.to_bytes(32, "big").hex()
    s_hex = "0x" + s.to_bytes(32, "big").hex()
    sig_hex = "0x" + r.to_bytes(32, "big").hex() + s.to_bytes(32, "big").hex() + bytes([v]).hex()
    return {"v": v, "r": r_hex, "s": s_hex, "signature": sig_hex}


def ecrecover(digest32: bytes, v: int, r: bytes | str | int, s: bytes | str | int) -> str | None:
    """Recover signer checksum address from (digest, v, r, s) enforcing low-S."""
    if len(digest32) != 32 or v not in (27, 28):
        return None
    r_int = int(r, 16) if isinstance(r, str) else (int.from_bytes(r, "big") if isinstance(r, (bytes, bytearray)) else int(r))
    s_int = int(s, 16) if isinstance(s, str) else (int.from_bytes(s, "big") if isinstance(s, (bytes, bytearray)) else int(s))
    if not (1 <= r_int < SECP256K1_N and 1 <= s_int <= SECP256K1_N_HALF):
        return None

    y_sq = (pow(r_int, 3, SECP256K1_P) + 7) % SECP256K1_P
    y = pow(y_sq, (SECP256K1_P + 1) // 4, SECP256K1_P)
    if (y * y) % SECP256K1_P != y_sq:
        return None
    if (y & 1) != ((v - 27) & 1):
        y = SECP256K1_P - y
    r_point = (r_int, y)

    z = int.from_bytes(digest32, "big")
    r_inv = pow(r_int, -1, SECP256K1_N)
    u1 = (-z * r_inv) % SECP256K1_N
    u2 = (s_int * r_inv) % SECP256K1_N
    pub = _point_add(_scalar_mul(u1, SECP256K1_G), _scalar_mul(u2, r_point))
    if pub is None:
        return None
    raw_pub = pub[0].to_bytes(32, "big") + pub[1].to_bytes(32, "big")
    return to_checksum_address("0x" + keccak256(raw_pub)[-20:].hex())


# ---------------------------------------------------------------------------
# EIP-712 Structured Data Encoding & Hashing
# ---------------------------------------------------------------------------
def _encode_type(primary_type: str, types: dict[str, list[dict[str, str]]]) -> str:
    fields = ",".join(f"{f['type']} {f['name']}" for f in types[primary_type])
    return f"{primary_type}({fields})"


def _encode_value(field_type: str, value: Any) -> bytes:
    if field_type == "string":
        return keccak256(str(value).encode("utf-8"))
    if field_type == "bytes":
        raw = bytes.fromhex(value[2:]) if isinstance(value, str) else bytes(value)
        return keccak256(raw)
    if field_type == "bytes32":
        if isinstance(value, str):
            return bytes.fromhex(value.removeprefix("0x").rjust(64, "0"))
        return bytes(value).rjust(32, b"\x00")
    if field_type == "address":
        clean = str(value).lower().removeprefix("0x").rjust(40, "0")
        return b"\x00" * 12 + bytes.fromhex(clean)
    if field_type.startswith("uint"):
        return int(value).to_bytes(32, "big", signed=False)
    if field_type.startswith("int"):
        return int(value).to_bytes(32, "big", signed=True)
    if field_type == "bool":
        return (1 if value else 0).to_bytes(32, "big")
    raise ValueError(f"Unsupported EIP-712 field type: {field_type}")


def hash_struct(primary_type: str, data: dict[str, Any], types: dict[str, list[dict[str, str]]]) -> bytes:
    type_hash = keccak256(_encode_type(primary_type, types).encode("utf-8"))
    encoded_fields = [type_hash]
    for field in types[primary_type]:
        encoded_fields.append(_encode_value(field["type"], data[field["name"]]))
    return keccak256(b"".join(encoded_fields))


def compute_domain_separator(domain: dict[str, Any], types: dict[str, list[dict[str, str]]]) -> bytes:
    return hash_struct("EIP712Domain", domain, types)


def compute_eip712_digest(
    domain: dict[str, Any],
    types: dict[str, list[dict[str, str]]],
    primary_type: str,
    message: dict[str, Any],
) -> tuple[bytes, bytes, bytes]:
    """Return (domain_separator, struct_hash, eip712_digest)."""
    dom_sep = compute_domain_separator(domain, types)
    s_hash = hash_struct(primary_type, message, types)
    digest = keccak256(b"\x19\x01" + dom_sep + s_hash)
    return dom_sep, s_hash, digest


def self_test() -> None:
    """Verify Keccak-256, canonical JSON hashes, EIP-712 digests, and ECDSA vectors."""
    assert keccak256(b"").hex() == "c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470"

    snapshot_dir = Path(__file__).resolve().parents[1] / "snapshots" / "v3.0.1-level2"
    schemas = json.loads((snapshot_dir / "eip712_schemas.json").read_text(encoding="utf-8"))

    # 1. Verify sample commercial documents
    for name, info in schemas["sampleCommercialDocuments"].items():
        computed_bytes = canonical_json_bytes(info["document"])
        assert computed_bytes == info["canonicalJsonString"].encode("utf-8"), f"{name}: canonical UTF-8 mismatch"
        assert "0x" + computed_bytes.hex() == info["canonicalJsonBytesHex"], f"{name}: bytes hex mismatch"
        assert keccak256_hex(computed_bytes) == info["docHash"], f"{name}: docHash mismatch"

    # 2. Verify domain separator
    dom_sep = compute_domain_separator(schemas["domain"], schemas["types"])
    assert "0x" + dom_sep.hex() == schemas["hashRules"]["domainSeparator"], "Domain separator mismatch"

    # 3. Verify all 4 signedTestVectors (digest, ecrecover, and deterministic sign)
    for vec_name, vec in schemas["signedTestVectors"].items():
        _, s_hash, digest = compute_eip712_digest(
            schemas["domain"],
            schemas["types"],
            vec["primaryType"],
            vec["message"],
        )
        assert "0x" + s_hash.hex() == vec["structHash"], f"{vec_name}: structHash mismatch"
        assert "0x" + digest.hex() == vec["eip712Digest"], f"{vec_name}: eip712Digest mismatch"

        sig = vec["signature"]
        recovered = ecrecover(digest, sig["v"], sig["r"], sig["s"])
        assert recovered is not None and recovered.lower() == vec["signer"].lower(), f"{vec_name}: ecrecover mismatch"

        privkey = TEST_ACCOUNT_KEYS[vec["signer"].lower()]
        assert privkey_to_address(privkey).lower() == vec["signer"].lower()
        resigned = sign_digest(digest, privkey)
        assert resigned == sig, f"{vec_name}: deterministic RFC 6979 signature mismatch"

    print(
        "crypto_eip712.py self-test PASSED: Keccak-256, 4/4 canonical docHashes, "
        "EIP712Domain, and 4/4 signedTestVectors (ecrecover + RFC6979) verified."
    )


if __name__ == "__main__":
    self_test()
