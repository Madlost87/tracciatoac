"""KN5 constants. Each value cites its evidence; see docs/kn5-format.md."""

from __future__ import annotations

from enum import IntEnum

#: 6 ASCII bytes, no length prefix, no terminator.
#: Evidence: moppius KN5_HEADER_BYTES, actools Kn5Writer, semiloker reader. Certainty: confirmed.
MAGIC = b"sc6969"

#: Version written by Content Manager (actools CommonAcConsts.Kn5ActualVersion = 5)
#: and by moppius. Certainty: confirmed as accepted by tools; in-game test pending.
VERSION_5 = 5

#: v6 adds one int32 after the version (actools Kn5Header.Extra, semiloker,
#: KinG-InFeT writes 0). Meaning unknown. Certainty: layout confirmed, semantics unknown.
VERSION_6 = 6

SUPPORTED_WRITE_VERSIONS = frozenset({VERSION_5})
SUPPORTED_READ_VERSIONS = frozenset({VERSION_5, VERSION_6})

#: Upper bound accepted by the diagnostic reader for any element count, to fail
#: fast on corrupt data instead of allocating gigabytes.
SANITY_MAX_COUNT = 50_000_000

#: Marker appended by CSP to encrypted KN5 files (semiloker). We only detect
#: it to refuse such files; we never attempt to decrypt them.
CSP_ENCRYPTION_MARKER = b"__AC_SHADERS_PATCH_KN5ENC_v1__"


class NodeClass(IntEnum):
    """int32 node class tag (actools Kn5NodeClass). Certainty: confirmed."""

    DUMMY = 1
    MESH = 2
    SKINNED_MESH = 3
