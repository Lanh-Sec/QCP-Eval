# QCP-Eval

A web app you install to evaluate post-quantum cryptography. Open it in your browser, and it shows the cryptography protecting your own connection and whether the key exchange is quantum-resistant. It's made for cybersecurity professionals.

**Status: phase 1 of 7 in roadmap.** This version covers key exchange in TLS. It has no accounts yet, so anyone who can reach your copy can use it.

## What you can evaluate now

- **Your browser:** whether it negotiates post-quantum key exchange, and which algorithm and standard it uses.
- **Your network:** whether a company proxy that inspects TLS quietly drops you back to classical key exchange. This needs the DigitalOcean setup, so that your traffic crosses that network.
- **Other clients:** what a script, tool or older device negotiates. Point it at `/api/connection` for a JSON answer.

## Install it

| | [Locally on Ubuntu](docs/local-ubuntu.md) | [On DigitalOcean](docs/digitalocean.md) |
|---|---|---|
| Best for | Evaluating on your own computer, or working on the code | Evaluating from other devices and networks, or with a team |
| Who can reach it | Only your computer | Anyone, unless you limit it in the firewall |
| Address | `https://localhost:8443` | `https://your-domain` |
| Ubuntu version | 24.04 or 26.04 | 26.04 |
| nginx runs | In a container | On the droplet |
| Certificate | Self-signed, so browsers show a warning | Let's Encrypt |
| You also need | Docker | A DigitalOcean account and a domain |

Both use the same app container, key exchange settings and TLS check.

## How it works

```
Browser ── TLS 1.3, X25519MLKEM768 ──> nginx (OpenSSL 3.5) ── HTTP on 127.0.0.1 ──> FastAPI app in Docker
```

This shows the droplet. Locally, nginx runs in Docker too and reaches the app over a private Docker network.

nginx ends the TLS connection and passes the negotiated protocol, cipher and key exchange group to the app in `X-TLS-*` headers. It overwrites any copies the client sends. The app recognises a fixed list of groups and reports anything else as "unknown" rather than guessing.

| Path | Purpose |
|---|---|
| `app/tls_info.py` | Decides whether a key exchange group is quantum-resistant |
| `app/main.py` | Web routes: `/`, `/api/connection`, `/healthz` |
| `deploy/nginx/pqc.conf` | Key exchange preference order |
| `deploy/nginx/qcp-eval-proxy.conf` | Passes the TLS details to the app |
| `deploy/nginx/qcp-eval.conf` | nginx config for the droplet, before Certbot adds HTTPS |
| `deploy/local/` | Local nginx container, its config and the certificate script |
| `deploy/check-tls.sh` | Tests a running copy with post-quantum and classical clients |
| `compose.yaml` | Runs the app on the droplet |
| `compose.local.yaml` | Runs the app and nginx on your computer |

## Algorithms

| Algorithm | Job | NIST status (December 2026) | In this app |
|---|---|---|---|
| ML-KEM (FIPS 203) | Key establishment | Final | Live in TLS; encrypted notes planned |
| ML-DSA (FIPS 204) | Signatures | Final | Planned: signed login receipts |
| SLH-DSA (FIPS 205) | Hash-based signatures | Final | Planned: signed audit log checkpoints |
| FN-DSA (planned FIPS 206) | Compact signatures | In development | Planned: reference page only |
| HQC | Backup key establishment | Selected, no standard yet | Planned: reference page only |

## Limits

- The server certificate is still classical. Chrome and Firefox accept post-quantum certificates only from private certificate authorities, and public ones are expected from early 2027 as Merkle Tree Certificates. The DigitalOcean guide issues it with a P-384 key, which Chrome and Let's Encrypt now recommend over P-256.
- Using FIPS-approved algorithms doesn't make this a FIPS 140-3 validated system.

## Roadmap

1. **Foundation:** post-quantum TLS, Docker, install guides (this version)
2. **Crypto layer:** ML-KEM, ML-DSA and SLH-DSA behind one policy file, checked against NIST test vectors
3. **Login:** accounts, MFA, sessions and signed receipts, with PostgreSQL
4. **Session panel:** the full post-login view of what protected the session
5. **Learning areas:** algorithm lab, comparisons, encrypted notes, migration guide
6. **Hardening:** key rotation, rate limits, dependency scanning, threat model
7. **Install guides, final:** tested by someone new on a fresh Ubuntu computer and a fresh droplet

## Development

To run the tests, or the app on its own without Docker or HTTPS:

```bash
sudo apt install -y python3-venv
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

Without nginx in front, the page says it couldn't identify the key exchange. To see your real connection, use the [local setup](docs/local-ubuntu.md). To see any other state, send the headers yourself:

```bash
curl http://127.0.0.1:8000/api/connection \
  -H "X-TLS-Protocol: TLSv1.3" -H "X-TLS-Cipher: TLS_AES_256_GCM_SHA384" -H "X-TLS-Group: X25519MLKEM768"
```
