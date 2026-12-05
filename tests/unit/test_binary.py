import math
import struct

import pytest

from ac_track_exporter.kn5.binary import (
    BinaryReader,
    BinaryReadError,
    BinaryValueError,
    BinaryWriter,
)


def test_integers_little_endian():
    w = BinaryWriter()
    w.u8(0xAB)
    w.u16(0x1234)
    w.i32(-2)
    w.u32(0xDEADBEEF)
    assert w.getvalue() == b"\xab" + b"\x34\x12" + b"\xfe\xff\xff\xff" + b"\xef\xbe\xad\xde"


def test_float_little_endian_ieee754():
    w = BinaryWriter()
    w.f32(1.0)
    w.f32(-2.5)
    assert w.getvalue() == struct.pack("<ff", 1.0, -2.5) == b"\x00\x00\x80\x3f\x00\x00\x20\xc0"


def test_bool_is_single_byte():
    w = BinaryWriter()
    w.bool8(True)
    w.bool8(False)
    assert w.getvalue() == b"\x01\x00"


def test_bool_rejects_int():
    with pytest.raises(BinaryValueError):
        BinaryWriter().bool8(1)  # type: ignore[arg-type]


def test_string_utf8_with_int32_length():
    w = BinaryWriter()
    w.string("Curva Ò")
    data = "Curva Ò".encode()
    assert w.getvalue() == struct.pack("<i", len(data)) + data
    assert len(data) == 8  # Ò is 2 bytes: length counts bytes, not characters


def test_empty_string():
    w = BinaryWriter()
    w.string("")
    assert w.getvalue() == b"\x00\x00\x00\x00"


@pytest.mark.parametrize(
    "method,value",
    [("u8", 256), ("u8", -1), ("u16", 65536), ("i32", 2**31), ("u32", -1), ("count", -1), ("count", 2**31)],
)
def test_out_of_range_integers_raise(method, value):
    with pytest.raises(BinaryValueError):
        getattr(BinaryWriter(), method)(value)


@pytest.mark.parametrize("value", [math.nan, math.inf, -math.inf, 1e39])
def test_non_finite_or_overflowing_floats_raise(value):
    with pytest.raises(BinaryValueError):
        BinaryWriter().f32(value)


def test_u16_array_validates_every_value():
    with pytest.raises(BinaryValueError):
        BinaryWriter().u16_array([0, 1, 70000])


def test_reader_roundtrip_primitives():
    w = BinaryWriter()
    w.i32(-7)
    w.u32(7)
    w.f32(0.5)
    w.string("àbc")
    w.bool8(True)
    w.u16_array([1, 2, 65535])
    r = BinaryReader(w.getvalue())
    assert (r.i32(), r.u32(), r.f32(), r.string(), r.bool8(), r.u16_array(3)) == (
        -7, 7, 0.5, "àbc", True, [1, 2, 65535],
    )
    assert r.remaining == 0


def test_reader_truncated_raises():
    with pytest.raises(BinaryReadError):
        BinaryReader(b"\x01\x00").u32()


def test_reader_rejects_invalid_bool_byte():
    with pytest.raises(BinaryReadError):
        BinaryReader(b"\x02").bool8()


def test_reader_rejects_negative_string_length():
    with pytest.raises(BinaryReadError):
        BinaryReader(struct.pack("<i", -1)).string()
