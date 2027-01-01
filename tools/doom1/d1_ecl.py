"""The engine's second packer ("Eclipse", comp.a UnPackEclipse), packed as small as the format allows.

Data is written from its end to its start. Stagger 2 does the odd bytes first, then the even ones."""
import glob
import hashlib
import os
import struct
from multiprocessing import Pool

import d1
from ecl import pack, unpack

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
