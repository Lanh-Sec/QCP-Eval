"""Describe a visitor's TLS connection from the values nginx reports.

Only recognised key exchange groups are ever called quantum-resistant or
classical. Anything else is reported as unknown, so a new or misspelled value
can never produce a false "quantum-resistant" result.
"""

from dataclasses import asdict, dataclass

QUANTUM_RESISTANT = "quantum-resistant"
CLASSICAL = "classical"
UNKNOWN = "unknown"


@dataclass(frozen=True)
class Group:
    name: str
    status: str
    summary: str
    standard: str
    note: str | None = None


# Shown for classical curves outside CNSA 1.0, which allows only P-384 (and P-521 is
# commonly accepted alongside it). Keep this in step with the published advisories.
NSA_2026_NOTE = (
    "In December 2026 the NSA told system owners to inventory elliptic curves other than "
    "P-384 and P-521, after AI companies reported findings that affect some cryptography in "
    "use. The findings haven't been published."
)


def _hybrid(name: str, classical: str, kem: str) -> Group:
    return Group(
        name,
        QUANTUM_RESISTANT,
        f"Hybrid of {classical} and {kem}. An attacker has to break both to recover the session keys.",
        f"{kem} is specified in FIPS 203",
    )


def _pure(kem: str, name: str) -> Group:
    return Group(
        name,
        QUANTUM_RESISTANT,
        f"{kem} on its own, with no classical algorithm alongside it.",
        f"{kem} is specified in FIPS 203",
    )


def _classical(name: str, flagged: bool = True) -> Group:
    return Group(
        name,
        CLASSICAL,
        "Elliptic-curve key exchange. A large enough quantum computer could recover the "
        "session keys from recorded traffic.",
        "Being phased out under NIST IR 8547",
        NSA_2026_NOTE if flagged else None,
    )


# Each group is listed with every name OpenSSL or nginx may use for it, plus its
# TLS code point: nginx prints the code point in hex when it has no name for a group.
_GROUPS: dict[str, Group] = {}


def _register(group: Group, *aliases: str) -> None:
    for alias in (group.name, *aliases):
        _GROUPS[alias.lower()] = group


_register(_hybrid("X25519MLKEM768", "X25519", "ML-KEM-768"), "0x11ec")
_register(_hybrid("SecP256r1MLKEM768", "P-256", "ML-KEM-768"), "0x11eb")
_register(_hybrid("SecP384r1MLKEM1024", "P-384", "ML-KEM-1024"), "0x11ed")
_register(_pure("ML-KEM-512", "MLKEM512"), "0x0200")
_register(_pure("ML-KEM-768", "MLKEM768"), "0x0201")
_register(_pure("ML-KEM-1024", "MLKEM1024"), "0x0202")
_register(_classical("X25519"), "0x001d")
_register(_classical("X448"), "0x001e")
_register(_classical("P-256"), "prime256v1", "secp256r1", "0x0017")
_register(_classical("P-384", flagged=False), "secp384r1", "0x0018")
_register(_classical("P-521", flagged=False), "secp521r1", "0x0019")


@dataclass(frozen=True)
class Connection:
    protocol: str | None
    cipher: str | None
    group: str | None
    status: str
    summary: str
    standard: str | None
    note: str | None = None

    def as_dict(self) -> dict[str, str | None]:
        return asdict(self)


def describe(protocol: str | None, cipher: str | None, group: str | None) -> Connection:
    """Build the connection description from nginx's $ssl_* values."""
    protocol, cipher, group = protocol or None, cipher or None, group or None

    if protocol is None:
        return Connection(
            None, cipher, group, UNKNOWN,
            "The app received no TLS details. Either the page was loaded over plain HTTP or the request didn't come through nginx.",
            None,
        )

    if group is None:
        return Connection(
            protocol, cipher, None, UNKNOWN,
            "nginx didn't report a key exchange group for this connection, so the app makes no claim about it.",
            None,
        )

    known = _GROUPS.get(group.lower())
    if known is None:
        return Connection(
            protocol, cipher, group, UNKNOWN,
            "This key exchange group isn't one the app recognises, so it makes no claim about it.",
            None,
        )

    return Connection(
        protocol, cipher, known.name, known.status, known.summary, known.standard, known.note
    )
