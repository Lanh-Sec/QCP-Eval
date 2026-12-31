#!/usr/bin/env bash
# Make a self-signed certificate for https://localhost:8443. Works with the OpenSSL in
# Ubuntu 24.04 and later. Safe to run again: it keeps a certificate that is still good
# for 30 days or more.
#
# Usage: deploy/local/make-cert.sh
set -euo pipefail

dir="$(cd "$(dirname "$0")" && pwd)/certs"
cert="$dir/localhost.crt"
key="$dir/localhost.key"

if [[ -s $cert && -s $key ]] && openssl x509 -in "$cert" -noout -checkend $((30 * 86400)) >/dev/null; then
    echo "Keeping the existing certificate: $cert"
    exit 0
fi

umask 077 # the private key must be readable only by you
mkdir -p "$dir"

# P-384, the same key type the droplet's certificate uses.
if ! output=$(openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:secp384r1 -sha384 -noenc -days 365 \
    -subj "/CN=localhost" \
    -addext "subjectAltName=DNS:localhost,IP:127.0.0.1" \
    -addext "basicConstraints=critical,CA:FALSE" \
    -addext "keyUsage=critical,digitalSignature" \
    -addext "extendedKeyUsage=serverAuth" \
    -keyout "$key" -out "$cert" 2>&1); then
    echo "$output" >&2
    echo "Couldn't create the certificate in $dir. Check that you own that folder." >&2
    exit 1
fi

echo "Created $cert (valid for 365 days)"
