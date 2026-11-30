"""BIG (BIGF/BIG4) archive tool for BFME mods: list / extract / rebuild with replaced files.

Usage:
  python3 -I big.py list    <archive.big>
  python3 -I big.py extract <archive.big> <out_dir> [.ini,.str]

From another script:
  import big
  big.rebuild(src, dst, {'data\\ini\\playertemplate.ini': new_bytes})   # keys are lower-case archive names
"""
import os
import struct
import sys


def read_index(path):
    with open(path, 'rb') as f:
        magic = f.read(4)
        assert magic in (b'BIGF', b'BIG4'), magic
        f.read(4)                                   # archive size, little-endian
        n, first = struct.unpack('>II', f.read(8))  # entry count and offset of the first file, big-endian
        idx = f.read(first - 16)
    ents, p = [], 0
    for _ in range(n):
        off, size = struct.unpack('>II', idx[p:p + 8])
        p += 8
        e = idx.index(b'\0', p)
        ents.append((idx[p:e].decode('latin-1'), off, size))
        p = e + 1
    return magic, ents


def extract(path, outdir, exts=()):
    _, ents = read_index(path)
    k = 0
    with open(path, 'rb') as f:
        for name, off, size in ents:
            if exts and not name.lower().endswith(exts):
                continue
            dst = os.path.join(outdir, name.replace('\\', '/'))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            f.seek(off)
            with open(dst, 'wb') as o:
                o.write(f.read(size))
            k += 1
    return k, len(ents)


def read_file(path, name):
    """Return the bytes of one archive entry (name compared case-insensitively)."""
    _, ents = read_index(path)
    n, off, size = next(x for x in ents if x[0].lower() == name.lower())
    with open(path, 'rb') as f:
        f.seek(off)
        return f.read(size)


def rebuild(src, dst, repl, extra=None):
    """Write dst as a copy of src where entries named in repl (lower-case names) get new bytes.

    extra maps new archive names (exact spelling, backslashes) to bytes; they are appended at the end.
    """
    magic, ents = read_index(src)
    known = {n.lower() for n, _, _ in ents}
    for k in repl:
        assert k in known, 'not in archive: ' + k
    items = [(n, ('mem', repl[n.lower()]) if n.lower() in repl else ('src', off, size)) for n, off, size in ents]
    for name, data in (extra or {}).items():
        assert name.lower() not in known, 'already in archive: ' + name
        items.append((name, ('mem', data)))
    hdr = 16 + sum(8 + len(n.encode('latin-1')) + 1 for n, _ in items)
    pos, table = hdr, b''
    for n, s in items:
        size = s[2] if s[0] == 'src' else len(s[1])
        table += struct.pack('>II', pos, size) + n.encode('latin-1') + b'\0'
        pos += size
    with open(src, 'rb') as f, open(dst, 'wb') as o:
        o.write(magic + struct.pack('<I', pos & 0xFFFFFFFF) + struct.pack('>II', len(items), hdr) + table)
        for n, s in items:
            if s[0] == 'src':
                f.seek(s[1])
                left = s[2]
                while left:
                    b = f.read(min(left, 1 << 22))
                    o.write(b)
                    left -= len(b)
            else:
                o.write(s[1])
    return len(items)


def check(path, expected_entries=None):
    """Sanity-check an archive: header size, last entry ends at EOF, entry count."""
    _, ents = read_index(path)
    size = os.path.getsize(path)
    assert struct.unpack('<I', open(path, 'rb').read(8)[4:])[0] == size, 'size field mismatch'
    assert ents[-1][1] + ents[-1][2] == size, 'last entry does not end at EOF'
    if expected_entries is not None:
        assert len(ents) == expected_entries, len(ents)
    return len(ents), size


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'list':
        for n, o, s in read_index(sys.argv[2])[1]:
            print(s, n)
    elif cmd == 'extract':
        exts = tuple(sys.argv[4].split(',')) if len(sys.argv) > 4 else ()
        print(extract(sys.argv[2], sys.argv[3], exts))
    elif cmd == 'check':
        print(check(sys.argv[2]))
