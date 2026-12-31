# Install QCP-Eval on DigitalOcean

This guide installs your own copy of the app on a new droplet, so you can evaluate post-quantum key exchange from any device or network. To use it only on your own computer, see [Install QCP-Eval locally on Ubuntu](local-ubuntu.md).

**Use Ubuntu 26.04 LTS.** Its packages include OpenSSL 3.5, which added ML-KEM. Ubuntu 24.04 ships OpenSSL 3.0, which can't do this.

You need:

- a DigitalOcean account with your SSH public key added
- a domain or subdomain whose DNS you control

## 1. Create the droplet

1. Create a droplet with **Ubuntu 26.04 (LTS) x64**, a Basic plan with 2 GB of RAM and 2 vCPUs, and SSH key login.
2. Create a Cloud Firewall, attach it to the droplet, and allow these inbound:

   | Port | Source |
   |---|---|
   | 22 (SSH) | Your IP address only |
   | 80 (HTTP) | Anywhere |
   | 443 (HTTPS) | The IP addresses you will evaluate from, or Anywhere |

   Port 80 has to stay open, because Let's Encrypt uses it to issue and renew the certificate. The app has no accounts yet, so if you open port 443 to Anywhere, anyone who finds the address can use your copy.
3. Add a DNS **A record** for your domain that points to the droplet's IPv4 address. Add an AAAA record only if you enabled IPv6 on the droplet.

Don't put a CDN, a proxying DNS service or an HTTPS load balancer in front of the droplet. It would end your browser's TLS connection itself, and the app would describe the proxy's connection instead of yours.

## 2. Secure the server

Log in as root:

```bash
ssh root@YOUR_DROPLET_IP
```

Update the system, create a `deploy` user and turn on the firewall:

```bash
apt update && apt upgrade -y
adduser deploy
usermod -aG sudo deploy
rsync --archive --chown=deploy:deploy ~/.ssh /home/deploy
```

Turn on the firewall, allowing SSH first so you don't lock yourself out. `ufw allow OpenSSH` opens port 22 only, so check which port SSH uses:

```bash
sshd -T | grep -i '^port'     # usually: port 22
ufw allow OpenSSH
# ufw allow PORT/tcp          # only if the port above isn't 22
ufw allow 80/tcp
ufw allow 443/tcp
ufw show added                # the SSH rule must be listed
ufw enable
ufw status verbose
```

If you lose access, DigitalOcean's web console (in the droplet's control panel) gets you in without SSH. From there, `ufw disable` turns the firewall off again.

**Keep this session open.** In a second terminal, check that the new user works:

```bash
ssh deploy@YOUR_DROPLET_IP
sudo whoami    # should print: root
```

Only once that works, turn off root and password logins, as `deploy`:

```bash
printf "PermitRootLogin no\nPasswordAuthentication no\n" | sudo tee /etc/ssh/sshd_config.d/00-hardening.conf
sudo sshd -t && sudo systemctl restart ssh
sudo sshd -T | grep -E "permitrootlogin|passwordauthentication"    # both should say "no"
```

If `/var/run/reboot-required` exists, run `sudo reboot` and log in again. Do the rest of this guide as `deploy`.

## 3. Install nginx and Certbot

```bash
sudo apt install -y nginx certbot python3-certbot-nginx git curl
openssl version
openssl list -kem-algorithms | grep X25519MLKEM768
```

The version should be 3.5 or later, and the last command should print a line. If it prints nothing, stop and check that the droplet runs Ubuntu 26.04.

## 4. Install Docker

These commands follow [Docker's instructions for Ubuntu](https://docs.docker.com/engine/install/ubuntu/):

```bash
sudo apt install -y ca-certificates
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

## 5. Get the code

```bash
sudo install -d -o deploy -g deploy /opt/qcp-eval
git clone https://github.com/Lanh-Sec/QCP-Eval.git /opt/qcp-eval
cd /opt/qcp-eval
```

**Only if the repository is private,** the clone needs a read-only deploy key, and adding one takes admin access to the repository. Make the key before you clone:

```bash
ssh-keygen -t ed25519 -f ~/.ssh/id_ed25519 -N "" -C "qcp-eval droplet"
cat ~/.ssh/id_ed25519.pub
```

On GitHub, open the repository's **Settings → Deploy keys → Add deploy key**, paste the line that was printed, and leave **Allow write access** off. Then use this clone command instead of the one above:

```bash
git clone git@github.com:Lanh-Sec/QCP-Eval.git /opt/qcp-eval
```

Git asks you to confirm GitHub's host key the first time. Compare it with [GitHub's published fingerprints](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/githubs-ssh-key-fingerprints).

## 6. Start the app

```bash
sudo docker compose up -d --build
curl http://127.0.0.1:8000/healthz    # {"status":"ok"}
```

The app listens on `127.0.0.1` only. Leave it that way: ports that Docker publishes bypass ufw, and the app trusts the TLS details it receives because only nginx can reach it.

## 7. Configure nginx and HTTPS

Set your domain, then install the three config files:

```bash
DOMAIN=pqc.example.com    # change this

cd /opt/qcp-eval
sudo cp deploy/nginx/pqc.conf /etc/nginx/conf.d/pqc.conf
sudo cp deploy/nginx/qcp-eval-proxy.conf /etc/nginx/snippets/qcp-eval-proxy.conf
sed "s/pqc\.example\.com/$DOMAIN/" deploy/nginx/qcp-eval.conf | sudo tee /etc/nginx/sites-available/qcp-eval
sudo ln -sf /etc/nginx/sites-available/qcp-eval /etc/nginx/sites-enabled/
sudo rm -f /etc/nginx/sites-enabled/default
sudo sed -i 's/^\(\s*\)server_tokens build;.*/\1server_tokens off;/' /etc/nginx/nginx.conf
grep server_tokens /etc/nginx/nginx.conf    # should show: server_tokens off;
sudo nginx -t && sudo systemctl reload nginx
```

The `sed` line takes up the advice in Ubuntu's own `nginx.conf` and stops nginx from showing its version number. If a later nginx update asks whether to keep your modified `nginx.conf`, keep it.

These commands are safe to run again. If you do so after Certbot has added HTTPS, run the `certbot` command below again too, because the `sed ... | sudo tee` line replaces the site config that Certbot edited. HTTPS stops working until you do. When Certbot asks, choose to reinstall the existing certificate.

Request the certificate. The first time, Certbot asks for an email address and for your agreement to the Let's Encrypt terms of service. It adds HTTPS to the site config, redirects HTTP to it, and adds an HSTS header so browsers keep using HTTPS for a year:

```bash
sudo certbot --nginx --redirect --hsts --key-type ecdsa --elliptic-curve secp384r1 -d "$DOMAIN"
sudo certbot renew --dry-run
```

The two key options give the certificate a P-384 key. Certbot still uses P-256 unless told otherwise, and in December 2026 Chrome urged site operators to move their keys off P-256. Let's Encrypt now recommends P-384. Renewals keep the P-384 setting.

## 8. Verify

If you've logged out since step 7, set `DOMAIN` again first.

```bash
cd /opt/qcp-eval
deploy/check-tls.sh "$DOMAIN"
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

Then open `https://your-domain` in a current version of Chrome, Edge, Firefox or Safari. The page should say that your connection uses post-quantum key exchange.

From another machine, check that the app can't be reached directly. This should fail to connect:

```bash
curl --max-time 5 http://YOUR_DROPLET_IP:8000/healthz
```

## Maintenance

**Update the app**

```bash
cd /opt/qcp-eval
git rev-parse --short HEAD    # note this in case you need to go back
git pull
sudo docker compose up -d --build
```

If `deploy/nginx/pqc.conf` or `deploy/nginx/qcp-eval-proxy.conf` changed, copy it into place again as in step 7, then run `sudo nginx -t && sudo systemctl reload nginx`. Don't copy `qcp-eval.conf` over the installed version, because that would remove Certbot's HTTPS settings. Make those changes by hand.

**Roll back:** `git checkout COMMIT`, then `sudo docker compose up -d --build`. Run `git checkout main` before the next update.

**Security updates:** Ubuntu installs security updates automatically each day. Check that this is on:

```bash
systemctl is-enabled unattended-upgrades    # should print: enabled
cat /etc/apt/apt.conf.d/20auto-upgrades     # both values should be "1"
```

Some updates, such as a new kernel or OpenSSL, only take effect after a reboot. If `/var/run/reboot-required` exists, run `sudo reboot`. nginx and the app start again by themselves. Run `sudo apt update && sudo apt upgrade` now and then for non-security updates.

The container has its own packages, so rebuild it about once a month:

```bash
sudo docker compose build --pull --no-cache && sudo docker compose up -d
```

**Backups:** this version stores no data, so there is nothing to back up yet. Backup and key-handling steps will be added along with accounts and stored keys.

## Troubleshooting

| Symptom | Check |
|---|---|
| The page times out from one device but loads from another | If you limited port 443 to certain IP addresses, add that device's address in the Cloud Firewall. |
| 502 Bad Gateway | The app isn't running. See `sudo docker compose ps` and `sudo docker compose logs app`. |
| Certbot can't validate the domain | The A record must point to the droplet, and port 80 must be open in both ufw and the Cloud Firewall. Remove any AAAA record if the droplet has no IPv6. |
| `nginx -t` fails on `ssl_ecdh_curve` | nginx is using an OpenSSL older than 3.5. Check with `nginx -V`. |
| Your browser shows a classical fallback, but `check-tls.sh` passes | The server is fine. The browser is out of date, or a company proxy is inspecting TLS. |
| `nginx -t` can't open `qcp-eval-proxy.conf` | The file is missing from `/etc/nginx/snippets/`. Copy it as in step 7. |
| "Client that opens with X25519" fails | `/etc/nginx/conf.d/pqc.conf` is missing, or it has `:` where it should have `/`. |
| The page says the key exchange couldn't be identified | The request didn't arrive over HTTPS through nginx, or nginx reported a group the app doesn't know. Look at `https://your-domain/api/connection`. |
