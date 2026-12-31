"""The engine's second packer ("Eclipse", comp.a UnPackEclipse), packed as small as the format allows.

Data is written from its end to its start. Stagger 2 does the odd bytes first, then the even ones."""
import glob
import hashlib
import os
import struct
from multiprocessing import Pool

import d1

END = 0


def order(n, stagger):
    return list(range(n - 1, -1, -1)) if stagger == 1 else [i for i in range(n - 1, -1, -1) if i & 1] + [i for i in range(n - 1, -1, -1) if not i & 1]


def unpack(b):
    n, stagger = struct.unpack_from('<HB', b)
    p, s = 3, bytearray()
    half = n // 2 if stagger == 2 else None
    while True:
        c = b[p]
        if c & 0x80:                                            # copy
            k, d = (c >> 3 & 15) + 3, ((c & 7) << 8 | b[p + 1]) + 1
            assert d <= len(s) and (stagger == 2 or d > 1)
            if stagger == 2 and len(s) >= half:
                a = len(s) - d
                assert a >= half or a + k <= half, 'copy over the middle'
            for _ in range(k):
                s.append(s[-d])
            p += 2
        elif c & 0x40:                                          # new bytes
            k = (c & 63) + 1
            s += b[p + 1:p + 1 + k][::-1]
            p += 1 + k
        elif c & 0x20:
            if stagger == 1:                                    # one byte again
                s.append(s[-(c & 31) - 1])
                p += 1
            else:                                               # counting down
                s += bytes((b[p + 1] - i) & 255 for i in range((c & 31) + 3))
                p += 2
        elif c & 31:                                            # a run
            s += bytes([b[p + 1]]) * ((c & 31) + 2)
            p += 2
        else:
            break
    assert len(s) == n, (len(s), n)
    out = bytearray(n)
    for i, v in zip(order(n, stagger), s):
        out[i] = v
    return bytes(out)


def pack(raw, stagger):
    n = len(raw)
    s = bytes(raw[i] for i in order(n, stagger))
    half = n // 2 if stagger == 2 else 0
    seen, best = {}, [(0, 0)] * (n + 1)                         # longest copy at each place: (length, distance)
    for i in range(n - 2):
        key = s[i:i + 3]
        top = min(18, (half if i < half else n) - i)
        lst = seen.setdefault(key, [])
        got = (0, 0)
        for a in reversed(lst):
            if i - a > 2048:
                break
            if stagger == 1 and i - a < 2:
                continue
            lim = min(top, half - a) if a < half <= i else top
            k = 0
            while k < lim and s[a + k] == s[i + k]:
                k += 1
            if k > got[0]:
                got = (k, i - a)
                if k == top:
                    break
        best[i] = got
        lst.append(i)
    cost, step = [0] * (n + 1), [None] * (n + 1)
    for i in range(n - 1, -1, -1):
        lim = (half if i < half else n) - i
        c, st = 1 << 30, None
        for k in range(1, min(64, lim) + 1):
            if 1 + k + cost[i + k] < c:
                c, st = 1 + k + cost[i + k], ('new', k, 0)
        if stagger == 1:
            for d in range(1, min(32, i) + 1):
                if s[i - d] == s[i]:
                    if 1 + cost[i + 1] < c:
                        c, st = 1 + cost[i + 1], ('one', 1, d)
                    break
        r = 1
        while r < min(33, lim) and s[i + r] == s[i]:
            r += 1
        for k in range(3, r + 1):
            if 2 + cost[i + k] < c:
                c, st = 2 + cost[i + k], ('run', k, 0)
        if stagger == 2:
            r = 1
            while r < min(34, lim) and s[i + r] == (s[i] - r) & 255:
                r += 1
            for k in range(3, r + 1):
                if 2 + cost[i + k] < c:
                    c, st = 2 + cost[i + k], ('down', k, 0)
        for k in range(3, best[i][0] + 1):
            if 2 + cost[i + k] < c:
                c, st = 2 + cost[i + k], ('copy', k, best[i][1])
        cost[i], step[i] = c, st
    out, i = bytearray(struct.pack('<HB', n, stagger)), 0
    while i < n:
        what, k, d = step[i]
        if what == 'new':
            out += bytes([0x40 | k - 1]) + s[i:i + k][::-1]
        elif what == 'one':
            out.append(0x20 | d - 1)
        elif what == 'run':
            out += bytes([k - 2, s[i]])
        elif what == 'down':
            out += bytes([0x20 | k - 3, s[i]])
        else:
            out += bytes([0x80 | k - 3 << 3 | d - 1 >> 8, d - 1 & 255])
        i += k
    out += b'\0\0'
    assert unpack(out) == bytes(raw)
    return bytes(out)


def one(p):
    """The file's bytes packed again (the better of the two ways), and what was there."""
    b = open(p, 'rb').read()
    cache = os.path.join(d1.ROOT, 'build', 'ecl', hashlib.md5(b).hexdigest())
    if not os.path.exists(cache):
        raw = unpack(b[2:])
        t = min((struct.pack('<H', k) + pack(raw, s) for k, s in ((8, 1), (12, 2))), key=len)
        os.makedirs(os.path.dirname(cache), exist_ok=True)
        open(cache, 'wb').write(t if len(t) < len(b) else b)
    return p, open(cache, 'rb').read(), len(b)


def files(fx):
    out = []
    for d in ('COMP', 'SCR'):
        for p in sorted(glob.glob(os.path.join(fx, 'HD2/REALITY2/DATA', d, '*'))):
            b = open(p, 'rb').read(5)
            if len(b) == 5 and b[1] == 0 and (b[0], b[4]) in ((8, 1), (12, 2)):
                out.append(p)
    return out


def main(fx=d1.FX, write=True):
    ps = files(fx)
    with Pool(8) as pool:
        res = pool.map(one, ps, 1)
    for p, t, _ in res:
        if write:
            open(p, 'wb').write(t)
    print(f'screens: {len(ps)} files, {sum(o for _, _, o in res)} -> {sum(len(t) for _, t, _ in res)} bytes')
    return res


if __name__ == '__main__':
    import sys
    r = main(write='look' not in sys.argv)
    if 'look' in sys.argv:
        for p, t, o in sorted(r, key=lambda x: len(x[1]) - x[2])[:12]:
            print(os.path.basename(p), o, len(t))
