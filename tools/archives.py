"""Archive codecs for Happy Salvage and the Otakara Disc.

Keep names as bytes, including any bytes after a NUL. Entries stay in disc
order. Recompute sizes and offsets when packing, even for an identity build.
"""
from dataclasses import dataclass
from struct import pack, pack_into, unpack_from

SECTOR = 2048
MAP_INDEX = 0x800B23F8 - 0x8000F800
MAP_SLOTS = 202
EMPTY_MAP = b"000000000\r\n\x1a"
NFP_MAGIC = b"NFP5.0 (c)NOBODY1997-2000".ljust(32, b"\0")


@dataclass
class Entry:
    name: bytes
    data: bytes
    padding: bytes = b""  # .P alignment bytes can be nonzero
    compressed: bool = False  # .PAK only

    @property
    def filename(self):
        return self.name.split(b"\0", 1)[0]


def is_pack(entry):
    """Some map packs use the name JYOU1.TP0 for a raw 16 KiB payload."""
    if entry.filename == b"JYOU1.TP0" and len(entry.data) == 16384 and entry.data.startswith(b'"Rt\0'):
        return False
    return entry.filename.upper().endswith((b".P", b".TP0", b".TP1", b".TP2", b".TP3"))


def unpack_p(data):
    count, = unpack_from("<I", data)
    base = 4 + 24 * count
    if base > len(data):
        raise ValueError("truncated .P directory")
    entries = []
    pos = base
    for i in range(count):
        name, = unpack_from("16s", data, 4 + 16 * i)
        size, = unpack_from("<I", data, 4 + 16 * count + 4 * i)
        offset, = unpack_from("<I", data, 4 + 20 * count + 4 * i)
        end = pos + size
        if base + offset != pos or end > len(data):
            raise ValueError(f"invalid .P offset or size for {name!r}")
        aligned = (end + 3) & ~3
        entries.append(Entry(name, data[pos:end], data[end:aligned]))
        pos = aligned
    if pos != len(data):
        raise ValueError("wrong .P length")
    return entries


def pack_p(entries):
    count = len(entries)
    header = bytearray(4 + 24 * count)
    pack_into("<I", header, 0, count)
    body = bytearray()
    for i, entry in enumerate(entries):
        pack_into("16s", header, 4 + 16 * i, entry.name)
        pack_into("<I", header, 4 + 16 * count + 4 * i, len(entry.data))
        pack_into("<I", header, 4 + 20 * count + 4 * i, len(body))
        body.extend(entry.data)
        pad = -len(body) % 4
        body.extend(entry.padding[:pad].ljust(pad, b"\0"))
    return bytes(header + body)


def unpack_maps(data, exe):
    offsets = unpack_from(f"<{MAP_SLOTS}I", exe, MAP_INDEX) + (len(data),)
    if offsets[0] != 0 or any(a >= b for a, b in zip(offsets, offsets[1:])):
        raise ValueError("invalid MAP.P index")
    return [data[a:b] for a, b in zip(offsets, offsets[1:])]


def pack_maps(slots):
    """Return MAP.P and the replacement offset table for SLPS_028.21."""
    if len(slots) != MAP_SLOTS:
        raise ValueError("wrong MAP.P slot count")
    offsets = []
    pos = 0
    for slot in slots:
        offsets.append(pos)
        pos += len(slot)
    return b"".join(slots), pack(f"<{MAP_SLOTS}I", *offsets)


def unpack_nfp(data):
    if not data.startswith(NFP_MAGIC):
        raise ValueError("expected NFP5.0")
    count, first = unpack_from("<II", data, 32)
    entries = []
    pos = first
    for i in range(count):
        name, start, size = unpack_from(">12sII", data, SECTOR + 20 * i)
        if start != pos or (start + size) * SECTOR > len(data):
            raise ValueError(f"invalid NFP sectors for {name!r}")
        pos += size
        entries.append(Entry(name, data[start * SECTOR:pos * SECTOR]))
    if pos * SECTOR != len(data):
        raise ValueError("wrong NFP length")
    return entries


def pack_nfp(entries):
    first = 1 + (20 * len(entries) + SECTOR - 1) // SECTOR
    out = bytearray(first * SECTOR)
    pack_into("<32sII", out, 0, NFP_MAGIC, len(entries), first)
    for i, entry in enumerate(entries):
        size = (len(entry.data) + SECTOR - 1) // SECTOR
        pack_into(">12sII", out, SECTOR + 20 * i, entry.name, len(out) // SECTOR, size)
        out.extend(entry.data)
        out.extend(bytes(-len(out) % SECTOR))
    return bytes(out)


def decode_rle(data, size):
    """Otakara 0x80021850. Negative controls copy literals, others repeat a byte."""
    out = bytearray()
    pos = 0
    while pos < len(data):
        ctrl = data[pos]
        pos += 1
        if ctrl >= 128:
            end = pos + 256 - ctrl
            out.extend(data[pos:end])
            pos = end
        elif pos < len(data):
            out.extend(data[pos:pos + 1] * ctrl)
            pos += 1
        else:
            raise ValueError("missing RLE repeat byte")
    if pos != len(data) or len(out) != size:
        raise ValueError("invalid RLE length")
    return bytes(out)


def encode_rle(data):
    """The disc encoder groups equal or unequal adjacent pairs, up to 126 bytes.

    A literal includes the first byte of a following run. For example ABB
    starts with literal AB, leaving the final B for the next packet.
    """
    out = bytearray()
    start = 0
    while start < len(data):
        end = start + 1
        repeat = end < len(data) and data[start] == data[end]
        limit = min(len(data), start + 126)
        while end < limit and (data[end - 1] == data[end]) == repeat:
            end += 1
        if repeat:
            out.extend((end - start, data[start]))
        else:
            out.append(256 - (end - start))
            out.extend(data[start:end])
        start = end
    return bytes(out)


def unpack_pak(data):
    count, base = unpack_from("<II", data)
    if base != 16 + count * 16 or base > len(data):
        raise ValueError("invalid PAK directory")
    entries = []
    pos = base
    for i in range(count):
        name, offset = unpack_from("<12sI", data, 16 + i * 16)
        size, packed, kind, reserved = unpack_from("<4I", data, pos)
        if base + offset != pos or reserved or kind not in (0, 2) or bool(packed) != bool(kind):
            raise ValueError(f"invalid PAK entry for {name!r}")
        end = pos + 16 + (packed or size)
        if end > len(data):
            raise ValueError(f"truncated PAK entry for {name!r}")
        payload = data[pos + 16:end]
        if kind == 2:
            payload = decode_rle(payload, size)
        entries.append(Entry(name, payload, compressed=kind == 2))
        pos = (end + 3) & ~3
    return entries


def pack_pak(entries):
    """Emit 4-byte-aligned members. The enclosing NFP supplies sector padding."""
    base = 16 + len(entries) * 16
    out = bytearray(base)
    pack_into("<II", out, 0, len(entries), base)
    for i, entry in enumerate(entries):
        pack_into("<12sI", out, 16 + i * 16, entry.name, len(out) - base)
        payload = encode_rle(entry.data) if entry.compressed else entry.data
        packed = len(payload) if entry.compressed else 0
        out.extend(pack("<4I", len(entry.data), packed, 2 if entry.compressed else 0, 0))
        out.extend(payload)
        out.extend(bytes(-len(out) % 4))
    return bytes(out)
