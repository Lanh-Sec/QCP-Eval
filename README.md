# QCP-Eval

A web app that helps cybersecurity professionals understand post-quantum cryptography by showing them the cryptography protecting their own session.

**Status: phase 1 of 7.** The site negotiates hybrid post-quantum TLS and tells each visitor what their connection used. There are no accounts yet, so the page is public to anyone who can reach the server.

To deploy it, follow [INSTALL.md](INSTALL.md).

## How it works

```
Browser ── TLS 1.3, X25519MLKEM768 ──> nginx (OpenSSL 3.5) ── HTTP on 127.0.0.1 ──> FastAPI app in Docker
```

nginx ends the TLS connection and passes the negotiated protocol, cipher and key exchange group to the app in `X-TLS-*` headers. It overwrites any copies the client sends. The app recognises a fixed list of groups and reports anything else as "unknown" rather than guessing.

| Path | Purpose |
|---|---|
| `app/tls_info.py` | Decides whether a key exchange group is quantum-resistant |
| `app/main.py` | Web routes: `/`, `/api/connection`, `/healthz` |
| `deploy/nginx/pqc.conf` | Key exchange preference order |
| `deploy/nginx/qcp-eval.conf` | Site config, before Certbot adds HTTPS |
| `deploy/check-tls.sh` | Tests a running server with post-quantum and classical clients |

## Algorithms

| Algorithm | Job | NIST status (December 2026) | In this app |
|---|---|---|---|
| ML-KEM (FIPS 203) | Key establishment | Final | Live in TLS; encrypted notes planned |
| ML-DSA (FIPS 204) | Signatures | Final | Planned: signed login receipts |
| SLH-DSA (FIPS 205) | Hash-based signatures | Final | Planned: signed audit log checkpoints |
| FN-DSA (planned FIPS 206) | Compact signatures | In development | Planned: reference page only |
| HQC | Backup key establishment | Selected, no standard yet | Planned: reference page only |

## Limits

- The server certificate is still classical. Chrome and Firefox accept post-quantum certificates only from private certificate authorities, and public ones are expected from early 2027 as Merkle Tree Certificates. The guide issues it with a P-384 key, which Chrome and Let's Encrypt now recommend over P-256.
- Using FIPS-approved algorithms doesn't make this a FIPS 140-3 validated system.

## Roadmap

1. **Foundation:** post-quantum TLS, Docker, install guide (this version)
2. **Crypto layer:** ML-KEM, ML-DSA and SLH-DSA behind one policy file, checked against NIST test vectors
3. **Login:** accounts, MFA, sessions and signed receipts, with PostgreSQL
4. **Session panel:** the full post-login view of what protected the session
5. **Learning areas:** algorithm lab, comparisons, encrypted notes, migration guide
6. **Hardening:** key rotation, rate limits, dependency scanning, threat model
7. **Install guide, final:** tested by someone new on a fresh droplet

## Development

```bash
python3 -m venv .venv
.venv/bin/pip install --require-hashes -r requirements-dev.txt
.venv/bin/python -m pytest
.venv/bin/uvicorn app.main:app --reload
```

To change dependencies, edit `requirements.in` or `requirements-dev.in`, then regenerate both lock files with hashes:

```bash
.venv/bin/pip install pip-tools
.venv/bin/pip-compile --generate-hashes --strip-extras -o requirements.txt requirements.in
.venv/bin/pip-compile --generate-hashes --strip-extras -o requirements-dev.txt requirements-dev.in
```

Without nginx in front, the page says it couldn't identify the key exchange. To see the other states, send the headers yourself:

```bash
curl http://127.0.0.1:8000/api/connection \
  -H "X-TLS-Protocol: TLSv1.3" -H "X-TLS-Cipher: TLS_AES_256_GCM_SHA384" -H "X-TLS-Group: X25519MLKEM768"
```
