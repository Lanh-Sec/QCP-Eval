from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def tls(group):
    return {
        "X-TLS-Protocol": "TLSv1.3",
        "X-TLS-Cipher": "TLS_AES_256_GCM_SHA384",
        "X-TLS-Group": group,
    }


def test_health():
    assert client.get("/healthz").json() == {"status": "ok"}


def test_page_reports_post_quantum_connection():
    page = client.get("/", headers=tls("X25519MLKEM768"))
    assert page.status_code == 200
    assert "uses post-quantum key exchange" in page.text


def test_page_explains_classical_fallback():
    page = client.get("/", headers=tls("X25519")).text
    assert "fell back to classical" in page
    assert "Why this happens" in page


def test_page_without_nginx():
    assert "identified" in client.get("/").text


def test_reported_values_are_escaped():
    page = client.get("/", headers=tls("<script>alert(1)</script>")).text
    assert "<script>" not in page


def test_response_headers():
    headers = client.get("/api/connection").headers
    assert headers["cache-control"] == "no-store"
    assert "default-src 'none'" in headers["content-security-policy"]


def test_head_requests_are_answered():
    for path in ("/", "/api/connection", "/healthz"):
        response = client.head(path)
        assert response.status_code == 200, path
        assert response.content == b"", path


def test_page_shows_note_for_flagged_curve():
    assert "inventory elliptic curves other than" in client.get("/", headers=tls("X25519")).text
    assert "inventory elliptic curves other than" not in client.get("/", headers=tls("P-384")).text
