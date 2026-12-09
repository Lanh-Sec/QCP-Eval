#!/usr/bin/env bash
# Check that a QCP-Eval server negotiates post-quantum key exchange, still accepts
# classical clients, and reports both honestly. Needs curl built on OpenSSL 3.5+,
# which Ubuntu 26.04 has.
#
# Usage: deploy/check-tls.sh pqc.example.com
set -u

domain=${1:?Usage: $0 DOMAIN}
url="https://$domain/api/connection"
failed=0

if ! openssl list -kem-algorithms 2>/dev/null | grep -q X25519MLKEM768; then
    echo "This machine's OpenSSL has no X25519MLKEM768 support. Run the check from Ubuntu 26.04." >&2
    exit 2
fi

# check LABEL EXPECTED_GROUP EXPECTED_STATUS [curl options...]
check() {
    local label=$1 group=$2 status=$3 body
    shift 3
    if ! body=$(curl --silent --show-error --fail --max-time 10 "$@" "$url" 2>&1); then
        echo "FAIL  $label: $body"
        failed=1
    elif [[ $body == *"\"group\":\"$group\""* && $body == *"\"status\":\"$status\""* ]]; then
        echo "ok    $label: $group ($status)"
    else
        echo "FAIL  $label: expected $group ($status), got $body"
        failed=1
    fi
}

check "Default client"                     X25519MLKEM768     quantum-resistant
check "Client that opens with X25519"      X25519MLKEM768     quantum-resistant --curves '*X25519:X25519MLKEM768'
check "Client offering only P-384 hybrid"  SecP384r1MLKEM1024 quantum-resistant --curves SecP384r1MLKEM1024
check "Classical client with P-384"        P-384              classical         --curves '*X25519:P-384'
check "Classical client, X25519 only"      X25519             classical         --curves X25519
check "Classical client, P-256 only"       P-256              classical         --curves P-256
# TLS 1.2 clients must also offer the certificate's curve, P-384. In TLS 1.2 the client's
# order decides, so this one gets X25519. The preference tiers apply to TLS 1.3 only.
check "TLS 1.2 client"                     X25519             classical         --tls-max 1.2 --curves X25519:P-384
check "Classical client forging a header"  X25519             classical         --curves X25519 -H 'X-TLS-Group: X25519MLKEM768'

exit "$failed"
