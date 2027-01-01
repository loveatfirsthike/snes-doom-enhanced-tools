"""Room without losing anything: block maps and screens packed tighter (they unpack to the same bytes). Before the link.

BLOCKMAP: each square of the map has a list of the walls that cross it, in any order. A list that is part of another one
can be its end, if the walls that both have in common come last there."""
import glob
import hashlib
import os
import struct
from multiprocessing import Pool

import numpy as np
from scipy.optimize import linear_sum_assignment

import d1
import d1_ecl
import doom2_splash

END, HEAD = 0xFFFF, 6


def lists(b):
    """The engine's blockmap (origin x, y, columns, rows, then for each square the way from there to its list, plus 1)"""
    out = []
    for i in range(b[4] * b[5]):
        at, s = HEAD + 2 * i, []
        k = at + 1 + struct.unpack_from('<H', b, at)[0]
        while struct.unpack_from('<H', b, k)[0] != END:
            s.append(struct.unpack_from('<H', b, k)[0])
            k += 2
        out.append(frozenset(s))
    return out


def blockmap(b):
    want = lists(b)
    sets = sorted(set(want), key=lambda s: (len(s), sorted(s)))
    gain = np.array([[len(a) + 1 if a < c else 0 for c in sets] for a in sets])
    inside = {i: j for i, j in zip(*linear_sum_assignment(-gain)) if gain[i, j]}       # list i is the end of list j
    ends = {j: i for i, j in inside.items()}
    at, data, base = {}, [], HEAD + 2 * len(want)
    for top in (i for i in range(len(sets)) if i not in inside):
        chain = [top]
        while chain[-1] in ends:
            chain.append(ends[chain[-1]])
        for i, smaller in zip(chain, chain[1:] + [None]):
            at[sets[i]] = base + 2 * len(data)
            data += sorted(sets[i] - (sets[smaller] if smaller is not None else frozenset()))
        data.append(END)
    out = b[:HEAD] + b''.join(struct.pack('<H', at[s] - HEAD - 2 * i - 1) for i, s in enumerate(want)) + struct.pack(f'<{len(data)}H', *data)
    assert lists(out) == want
    return out


def one(p):
    b = open(p, 'rb').read()
    cache = os.path.join(d1.ROOT, 'build', 'blockmap', hashlib.md5(b).hexdigest())
    if not os.path.exists(cache):
        os.makedirs(os.path.dirname(cache), exist_ok=True)
        t = blockmap(b)
        open(cache, 'wb').write(t if len(t) < len(b) else b)
    return p, len(b), open(cache, 'rb').read()


def main():
    ps = sorted(glob.glob(os.path.join(d1.FX, 'HD2/REALITY2/LEVELS/E?M?/BLOCKMAP')))
    with Pool(8) as pool:
        res = pool.map(one, ps, 1)
    for p, _, t in res:
        open(p, 'wb').write(t)
    print(f'blockmaps: {sum(n - len(t) for _, n, t in res)} bytes saved')
    d1_ecl.main()
    doom2_splash.install(d1.FX, 'splash_doom.png')              # in place of the Williams logo


if __name__ == '__main__':
    main()
