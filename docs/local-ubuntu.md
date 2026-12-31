# Install QCP-Eval locally on Ubuntu

This guide installs the whole app on your own computer at `https://localhost:8443`, with the same nginx, OpenSSL and key exchange settings as the droplet. Only your computer can reach it. To evaluate from other devices or networks, see [Install QCP-Eval on DigitalOcean](digitalocean.md).

You need:

- Ubuntu 24.04 or 26.04. Ubuntu 24.04's own OpenSSL is too old for post-quantum key exchange, but that doesn't matter here because nginx runs in an Ubuntu 26.04 container.
- port 8443 free

You don't need a domain, and nothing has to be opened in your firewall.

## 1. Install Docker

Skip this step if `sudo docker compose version` already shows 2.24.4 or later.

If you installed Docker from Ubuntu's own packages (`docker.io`), [remove those first](https://docs.docker.com/engine/install/ubuntu/#uninstall-old-versions), because they conflict with the ones below. These commands follow [Docker's instructions for Ubuntu](https://docs.docker.com/engine/install/ubuntu/):

```bash
sudo apt update
sudo apt install -y ca-certificates curl
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
sudo tee /etc/apt/sources.list.d/docker.sources <<EOF
Types: deb
URIs: https://download.docker.com/linux/ubuntu
Suites: $(. /etc/os-release && echo "$VERSION_CODENAME")
Components: stable
Architectures: $(dpkg --print-architecture)
Signed-By: /etc/apt/keyrings/docker.asc
EOF
sudo apt update
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
sudo docker compose version
```

## 2. Get the code

```bash
sudo apt install -y git openssl
git clone https://github.com/Lanh-Sec/QCP-Eval.git
cd QCP-Eval
```

Run the rest of this guide from the `QCP-Eval` folder.

## 3. Make a certificate

```bash
deploy/local/make-cert.sh
```

This creates a self-signed certificate for `localhost` and its private key in `deploy/local/certs/`. Git ignores that folder. Don't share the key.

## 4. Start the app

```bash
sudo docker compose -f compose.local.yaml up -d --build --wait
```

The first run takes a few minutes, because it downloads Ubuntu and builds two containers. It's ready when both containers show as `Healthy`.

Always include `-f compose.local.yaml`. Without it, Docker starts the droplet's version, which has no HTTPS of its own.

## 5. Open it

Go to **https://localhost:8443** in a current version of Chrome, Edge or Firefox.

Your browser warns that the connection isn't private. That's expected, because you made the certificate yourself. Choose **Advanced** and continue to localhost. The warning is about who issued the certificate. It doesn't affect the key exchange, which is what this app reports.

The page should say that your connection uses post-quantum key exchange.

## 6. Verify

Run the same check the droplet uses, inside the nginx container:

```bash
sudo docker compose -f compose.local.yaml exec nginx check-tls localhost /etc/nginx/certs/localhost.crt
```

Expected output:

```
ok    Default client: X25519MLKEM768 (quantum-resistant)
ok    Client that opens with X25519: X25519MLKEM768 (quantum-resistant)
ok    Client offering only P-384 hybrid: SecP384r1MLKEM1024 (quantum-resistant)
ok    Classical client with P-384: P-384 (classical)
ok    Classical client, X25519 only: X25519 (classical)
ok    Classical client, P-256 only: P-256 (classical)
ok    TLS 1.2 client: X25519 (classical)
ok    Classical client forging a header: X25519 (classical)
```

## Everyday use

| To do this | Run |
|---|---|
| Stop the app | `sudo docker compose -f compose.local.yaml down` |
| Start it again, or apply changes to the app | `sudo docker compose -f compose.local.yaml up -d --build --wait` |
| See the logs | `sudo docker compose -f compose.local.yaml logs -f` |
| Get the latest version | `git pull`, then stop it and start it again |
| Apply changes to the nginx config | Stop it and start it again. Starting alone isn't enough, because nginx reads its config only when it starts. |
| Get Ubuntu security updates | `sudo docker compose -f compose.local.yaml build --pull --no-cache`, then start it again |
| Renew the certificate (valid for one year) | `deploy/local/make-cert.sh`, then `sudo docker compose -f compose.local.yaml restart nginx` |

The app doesn't start by itself when your computer restarts.

To run the tests or work on the Python code without Docker, see [Development](../README.md#development) in the README.

## Remove it

```bash
sudo docker compose -f compose.local.yaml down --rmi all
```

Then delete the `QCP-Eval` folder.

## Troubleshooting

| Symptom | Check |
|---|---|
| `bind source path does not exist: .../deploy/local/certs` | Run `deploy/local/make-cert.sh`, then start the app again. |
| `address already in use` or `port is already allocated` | Something else is using port 8443. In `compose.local.yaml`, change `127.0.0.1:8443:443` to another port, such as `127.0.0.1:9443:443`, and use that port in the address. |
| `unknown flag` or an error about `!reset` | Docker Compose is too old. Install it from Docker's repository as in step 1. |
| "The plain HTTP request was sent to HTTPS port" | Use `https://`, not `http://`. |
| `make-cert.sh` says it couldn't create the certificate | An earlier run with `sudo` probably left files owned by root. Run `sudo rm -r deploy/local/certs`, then run the script again without `sudo`. |
| 502 Bad Gateway | The app container isn't running. See `sudo docker compose -f compose.local.yaml logs app`. |
| The page reports a classical fallback, but the check in step 6 passes | The browser is out of date, or post-quantum key exchange is turned off in its settings. |
| `check-tls.sh` says OpenSSL has no X25519MLKEM768 support | You ran it directly on Ubuntu 24.04. Use the command in step 6. |
