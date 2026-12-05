"""Little-endian binary primitives used by the KN5 writer and reader.

Every primitive validates its input: an out-of-range value raises
:class:`BinaryValueError` instead of being silently truncated by ``struct``.
Encoding rules (docs/kn5-format.md §1):

* integers and floats are little-endian;
* ``bool`` is one byte, 0 or 1;
* strings are ``int32 byte_length`` + UTF-8 bytes, no terminator
  (actools ExtendedBinaryWriter.Write(string) overrides .NET 7-bit lengths).
"""

from __future__ import annotations

import io
import math
import struct
from collections.abc import Sequence

_U8 = struct.Struct("<B")
_U16 = struct.Struct("<H")
_I32 = struct.Struct("<i")
_U32 = struct.Struct("<I")
_F32 = struct.Struct("<f")

_F32_MAX = 3.4028234663852886e38

#: Strings longer than this are almost certainly a bug (node names, shader names).
MAX_STRING_BYTES = 65535


class BinaryValueError(ValueError):
    """A value cannot be represented in the requested binary type."""


class BinaryReadError(ValueError):
    """Truncated or malformed input while reading."""


class BinaryWriter:
    def __init__(self) -> None:
        self._buf = io.BytesIO()

    def getvalue(self) -> bytes:
        return self._buf.getvalue()

    @property
    def offset(self) -> int:
        return self._buf.tell()

    def raw(self, data: bytes) -> None:
        self._buf.write(data)

    def u8(self, value: int) -> None:
        if not isinstance(value, int) or not 0 <= value <= 0xFF:
            raise BinaryValueError(f"u8 out of range: {value!r}")
        self._buf.write(_U8.pack(value))

    def bool8(self, value: bool) -> None:
        if not isinstance(value, bool):
            raise BinaryValueError(f"bool expected, got {value!r}")
        self._buf.write(_U8.pack(1 if value else 0))

    def u16(self, value: int) -> None:
        if not isinstance(value, int) or not 0 <= value <= 0xFFFF:
            raise BinaryValueError(f"u16 out of range: {value!r}")
        self._buf.write(_U16.pack(value))

    def u16_array(self, values: Sequence[int]) -> None:
        for v in values:
            if not isinstance(v, int) or not 0 <= v <= 0xFFFF:
                raise BinaryValueError(f"u16 out of range: {v!r}")
        self._buf.write(struct.pack(f"<{len(values)}H", *values))

    def i32(self, value: int) -> None:
        if not isinstance(value, int) or not -(2**31) <= value <= 2**31 - 1:
            raise BinaryValueError(f"i32 out of range: {value!r}")
        self._buf.write(_I32.pack(value))

    def u32(self, value: int) -> None:
        if not isinstance(value, int) or not 0 <= value <= 0xFFFFFFFF:
            raise BinaryValueError(f"u32 out of range: {value!r}")
        self._buf.write(_U32.pack(value))

    def count(self, value: int) -> None:
        """Element count. Stored as int32 by actools, uint32 by readers; we
        restrict to 0..2^31-1 so both interpretations agree."""
        if not isinstance(value, int) or not 0 <= value <= 2**31 - 1:
            raise BinaryValueError(f"count out of range: {value!r}")
        self._buf.write(_I32.pack(value))

    def f32(self, value: float) -> None:
        v = float(value)
        if not math.isfinite(v) or abs(v) > _F32_MAX:
            raise BinaryValueError(f"f32 not finite or out of range: {value!r}")
        self._buf.write(_F32.pack(v))

    def f32_array(self, values: Sequence[float]) -> None:
        for v in values:
            if not math.isfinite(v) or abs(v) > _F32_MAX:
                raise BinaryValueError(f"f32 not finite or out of range: {v!r}")
        self._buf.write(struct.pack(f"<{len(values)}f", *values))

    def string(self, value: str) -> None:
        if not isinstance(value, str):
            raise BinaryValueError(f"str expected, got {value!r}")
        data = value.encode("utf-8")
        if len(data) > MAX_STRING_BYTES:
            raise BinaryValueError(f"string too long ({len(data)} bytes)")
        self.count(len(data))
        self._buf.write(data)

    def blob(self, data: bytes) -> None:
        self.count(len(data))
        self._buf.write(data)


class BinaryReader:
    def __init__(self, data: bytes) -> None:
        self._data = memoryview(data)
        self.offset = 0

    @property
    def remaining(self) -> int:
        return len(self._data) - self.offset

    def _take(self, n: int) -> memoryview:
        if n < 0 or self.offset + n > len(self._data):
            raise BinaryReadError(
                f"unexpected end of data: need {n} bytes at offset {self.offset}, "
                f"{self.remaining} left"
            )
        chunk = self._data[self.offset:self.offset + n]
        self.offset += n
        return chunk

    def raw(self, n: int) -> bytes:
        return bytes(self._take(n))

    def skip(self, n: int) -> None:
        self._take(n)

    def u8(self) -> int:
        return int(_U8.unpack(self._take(1))[0])

    def bool8(self) -> bool:
        v = self.u8()
        if v not in (0, 1):
            raise BinaryReadError(f"bool byte {v} at offset {self.offset - 1}")
        return v == 1

    def u16_array(self, n: int) -> list[int]:
        return list(struct.unpack(f"<{n}H", self._take(2 * n)))

    def i32(self) -> int:
        return int(_I32.unpack(self._take(4))[0])

    def u32(self) -> int:
        return int(_U32.unpack(self._take(4))[0])

    def f32(self) -> float:
        return float(_F32.unpack(self._take(4))[0])

    def f32_array(self, n: int) -> list[float]:
        return list(struct.unpack(f"<{n}f", self._take(4 * n)))

    def string(self) -> str:
        n = self.i32()
        if n < 0 or n > MAX_STRING_BYTES:
            raise BinaryReadError(f"invalid string length {n} at offset {self.offset - 4}")
        try:
            return bytes(self._take(n)).decode("utf-8")
        except UnicodeDecodeError as exc:
            raise BinaryReadError(f"string is not valid UTF-8 at offset {self.offset - n}") from exc
