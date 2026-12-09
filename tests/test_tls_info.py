import pytest

from app.tls_info import describe


@pytest.mark.parametrize("reported, name", [
    ("X25519MLKEM768", "X25519MLKEM768"),
    ("0x11ec", "X25519MLKEM768"),
    ("0x11EB", "SecP256r1MLKEM768"),
    ("SecP384r1MLKEM1024", "SecP384r1MLKEM1024"),
    ("MLKEM1024", "MLKEM1024"),
])
def test_post_quantum_groups(reported, name):
    conn = describe("TLSv1.3", "TLS_AES_256_GCM_SHA384", reported)
    assert (conn.status, conn.group) == ("quantum-resistant", name)
    assert "FIPS 203" in conn.standard


@pytest.mark.parametrize("reported", ["X25519", "prime256v1", "secp384r1", "0x001d"])
def test_classical_groups(reported):
    assert describe("TLSv1.3", "TLS_AES_256_GCM_SHA384", reported).status == "classical"


@pytest.mark.parametrize("reported", ["0x9999", "MLKEM", "X25519MLKEM768x"])
def test_unrecognised_groups_make_no_claim(reported):
    assert describe("TLSv1.3", "TLS_AES_256_GCM_SHA384", reported).status == "unknown"


def test_no_tls_details_is_never_quantum_resistant():
    assert describe(None, None, "X25519MLKEM768").status == "unknown"


@pytest.mark.parametrize("reported", ["", None])
def test_missing_group_says_so(reported):
    conn = describe("TLSv1.2", "ECDHE-ECDSA-AES128-GCM-SHA256", reported)
    assert conn.status == "unknown"
    assert "didn't report" in conn.summary


@pytest.mark.parametrize("reported, flagged", [
    ("X25519", True), ("P-256", True), ("X448", True),
    ("P-384", False), ("P-521", False), ("X25519MLKEM768", False),
])
def test_nsa_note_only_on_flagged_curves(reported, flagged):
    conn = describe("TLSv1.3", "TLS_AES_256_GCM_SHA384", reported)
    assert (conn.note is not None) == flagged
