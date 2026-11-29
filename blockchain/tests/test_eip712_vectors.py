from eth_account.messages import encode_typed_data
from eth_utils import keccak


def test_canonical_document_hashes(eip712_schemas):
    for name, doc_info in eip712_schemas["sampleCommercialDocuments"].items():
        raw_bytes = bytes.fromhex(doc_info["canonicalJsonBytesHex"][2:])
        assert raw_bytes == doc_info["canonicalJsonString"].encode("utf-8"), f"{name}: UTF-8 mismatch"
        computed_hash = "0x" + keccak(raw_bytes).hex()
        assert computed_hash == doc_info["docHash"], f"{name}: docHash mismatch"


def test_domain_separator_matches_schema(contract, eip712_schemas):
    domain = eip712_schemas["domain"]
    expected = bytes.fromhex(eip712_schemas["hashRules"]["domainSeparator"][2:])
    actual = contract.computeDomainSeparator(domain["chainId"], domain["verifyingContract"])
    assert bytes(actual) == expected


def test_signed_test_vectors_ecrecover_in_vyper(contract, eip712_schemas):
    domain = eip712_schemas["domain"]
    all_types = eip712_schemas["types"]

    for vec_name, vec in eip712_schemas["signedTestVectors"].items():
        primary_type = vec["primaryType"]
        typed_data = {
            "types": {
                "EIP712Domain": all_types["EIP712Domain"],
                primary_type: all_types[primary_type],
            },
            "primaryType": primary_type,
            "domain": domain,
            "message": vec["message"],
        }
        signable = encode_typed_data(full_message=typed_data)
        expected_digest = bytes.fromhex(vec["eip712Digest"][2:])
        actual_digest = keccak(b"\x19\x01" + signable.header + signable.body)
        assert actual_digest == expected_digest, f"{vec_name}: digest mismatch"

        struct_hash = signable.body
        assert struct_hash == bytes.fromhex(vec["structHash"][2:]), f"{vec_name}: structHash mismatch"

        sig = vec["signature"]
        recovered = contract.recoverSignerForDomain(
            struct_hash,
            domain["chainId"],
            domain["verifyingContract"],
            sig["v"],
            bytes.fromhex(sig["r"][2:]),
            bytes.fromhex(sig["s"][2:]),
        )
        assert recovered.lower() == vec["signer"].lower(), f"{vec_name}: ecrecover mismatch"
