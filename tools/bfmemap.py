"""Reader/writer for the object list of BFME1 .map files (CkMp container).

A map is: b'CkMp', a string table (uint32 count, then [uint8 len, name, uint32 id]), then chunks.
Every chunk is uint32 name id, uint16 version, uint32 data size, data. The 'ObjectsList' chunk holds
'Object' sub-chunks: float x, y, z, angle; uint32 flags; uint16 len + type name; property dictionary.
Dictionary: uint16 count, then per property a uint32 (low byte = type, upper 24 bits = key name id) and a value:
type 0 bool (1 byte), 1 int32, 2 float, 3 ASCII string (uint16 len), 4 UTF-16 string (uint16 char count).

Only objects are parsed; every other chunk is carried over byte for byte.
"""
import struct


class Map:
    def __init__(self, raw):
        assert raw[:4] == b'CkMp', raw[:4]
        p = 4
        n = struct.unpack_from('<I', raw, p)[0]
        p += 4
        self.names = {}
        for _ in range(n):
            ln = raw[p]
            p += 1
            s = raw[p:p + ln].decode('latin-1')
            p += ln
            self.names[struct.unpack_from('<I', raw, p)[0]] = s
            p += 4
        self.ids = {v: k for k, v in self.names.items()}
        self.head = raw[:p]
        self.chunks = []                      # [name, version, data bytes]
        while p < len(raw):
            cid, ver, size = struct.unpack_from('<IHI', raw, p)
            self.chunks.append([self.names[cid], ver, raw[p + 10:p + 10 + size]])
            p += 10 + size
        assert p == len(raw)
        self.objects = self._read_objects(self.chunk('ObjectsList')[2])

    def chunk(self, name):
        return next(c for c in self.chunks if c[0] == name)

    def _read_objects(self, data):
        objs, p = [], 0
        while p < len(data):
            cid, ver, size = struct.unpack_from('<IHI', data, p)
            assert self.names[cid] == 'Object', self.names[cid]
            body = data[p + 10:p + 10 + size]
            x, y, z, angle, flags, ln = struct.unpack_from('<ffffIH', body, 0)
            q = 22
            name = body[q:q + ln].decode('latin-1')
            q += ln
            count = struct.unpack_from('<H', body, q)[0]
            q += 2
            props = []
            for _ in range(count):
                tk = struct.unpack_from('<I', body, q)[0]
                q += 4
                typ, key = tk & 0xFF, self.names[tk >> 8]
                if typ == 0:
                    val = bool(body[q])
                    q += 1
                elif typ == 1:
                    val = struct.unpack_from('<i', body, q)[0]
                    q += 4
                elif typ == 2:
                    val = struct.unpack_from('<f', body, q)[0]
                    q += 4
                elif typ == 3:
                    n = struct.unpack_from('<H', body, q)[0]
                    q += 2
                    val = body[q:q + n].decode('latin-1')
                    q += n
                elif typ == 4:
                    n = struct.unpack_from('<H', body, q)[0]
                    q += 2
                    val = body[q:q + 2 * n].decode('utf-16-le')
                    q += 2 * n
                else:
                    raise ValueError('property type %d' % typ)
                props.append([key, typ, val])
            assert q == len(body), (name, q, len(body))
            objs.append({'ver': ver, 'x': x, 'y': y, 'z': z, 'angle': angle, 'flags': flags, 'name': name, 'props': props})
            p += 10 + size
        return objs

    def _write_object(self, o):
        nm = o['name'].encode('latin-1')
        body = struct.pack('<ffffIH', o['x'], o['y'], o['z'], o['angle'], o['flags'], len(nm)) + nm
        body += struct.pack('<H', len(o['props']))
        for key, typ, val in o['props']:
            body += struct.pack('<I', (self.ids[key] << 8) | typ)
            if typ == 0:
                body += bytes([1 if val else 0])
            elif typ == 1:
                body += struct.pack('<i', val)
            elif typ == 2:
                body += struct.pack('<f', val)
            elif typ == 3:
                b = val.encode('latin-1')
                body += struct.pack('<H', len(b)) + b
            else:
                body += struct.pack('<H', len(val)) + val.encode('utf-16-le')
        return struct.pack('<IHI', self.ids['Object'], o['ver'], len(body)) + body

    def to_bytes(self):
        self.chunk('ObjectsList')[2] = b''.join(self._write_object(o) for o in self.objects)
        out = bytearray(self.head)
        for name, ver, data in self.chunks:
            out += struct.pack('<IHI', self.ids[name], ver, len(data)) + data
        return bytes(out)
