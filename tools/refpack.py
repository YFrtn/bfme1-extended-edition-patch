"""RefPack (EA 'EAR' map compression) decoder, plus a store-only encoder.

BFME map and base files start with b'EAR\\0', a little-endian uint32 with the unpacked size,
then a RefPack stream (0x10FB header, big-endian 3-byte size, then literal/copy commands).
"""
import struct


def decompress(data):
    assert data[:4] == b'EAR\0', data[:4]
    size = struct.unpack('<I', data[4:8])[0]
    out = _refpack(data[8:])
    assert len(out) == size, (len(out), size)
    return out


def _refpack(src):
    p = 0
    flags = src[0]
    assert src[1] == 0xFB, hex(src[1])
    p = 2
    big = flags & 0x80
    if flags & 0x01:                     # compressed size present
        p += 4 if big else 3
    n = 4 if big else 3
    total = int.from_bytes(src[p:p + n], 'big')
    p += n
    out = bytearray()
    while True:
        b0 = src[p]
        if b0 < 0x80:                    # 2-byte command
            b1 = src[p + 1]
            p += 2
            lit = b0 & 3
            cnt = ((b0 & 0x1C) >> 2) + 3
            off = ((b0 & 0x60) << 3) + b1 + 1
        elif b0 < 0xC0:                  # 3-byte command
            b1, b2 = src[p + 1], src[p + 2]
            p += 3
            lit = b1 >> 6
            cnt = (b0 & 0x3F) + 4
            off = ((b1 & 0x3F) << 8) + b2 + 1
        elif b0 < 0xE0:                  # 4-byte command
            b1, b2, b3 = src[p + 1], src[p + 2], src[p + 3]
            p += 4
            lit = b0 & 3
            cnt = ((b0 & 0x0C) << 6) + b3 + 5
            off = ((b0 & 0x10) << 12) + (b1 << 8) + b2 + 1
        elif b0 < 0xFC:                  # literal run
            p += 1
            lit = ((b0 & 0x1F) << 2) + 4
            out += src[p:p + lit]
            p += lit
            continue
        else:                            # stop command with 0-3 trailing literals
            p += 1
            lit = b0 & 3
            out += src[p:p + lit]
            break
        out += src[p:p + lit]
        p += lit
        start = len(out) - off
        for i in range(cnt):
            out.append(out[start + i])
    assert len(out) == total, (len(out), total)
    return bytes(out)


def compress_stored(raw):
    """Valid RefPack stream that only uses literal runs (no compression). The game reads it like any other."""
    out = bytearray(b'EAR\0' + struct.pack('<I', len(raw)))
    out += b'\x10\xFB' + len(raw).to_bytes(3, 'big')
    p = 0
    while len(raw) - p >= 4:
        n = min(112, (len(raw) - p) & ~3)
        out.append(0xE0 + (n >> 2) - 1)
        out += raw[p:p + n]
        p += n
    rest = len(raw) - p
    out.append(0xFC + rest)
    out += raw[p:]
    return bytes(out)
