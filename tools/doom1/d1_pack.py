"""Walls and sprites of the cartridge: unpacked from the base's packed data, changed, packed again (tighter).

A picture is a list of columns ("strips"), each packed on its own and shared wherever the same bytes turn up.
"""
import os
import struct

import d1
import mkwall as mk

NAMES = {'WALLS': 'WallList', 'IMAGES': 'ImageList'}


def data(fx, *p):
    return open(os.path.join(fx, 'HD2/REALITY2/DATA', *p), 'rb').read()


def wall_pixels(b, o, h):
    """(pixels bottom up, packed size)"""
    out, i = bytearray(), o
    while len(out) < h:
        n = b[i]
        if n < 128:
            out += b[i + 1:i + 1 + n]
            i += 1 + n
        else:
            out += bytes([b[i + 1]]) * (256 - n)
            i += 2
    assert len(out) == h, (len(out), h)
    return bytes(out), i - o


def image_pixels(b, o, h):
    out, i = bytearray(), o
    while len(out) < h:
        c = b[i]
        if c:
            out.append(c)
            i += 1
        elif b[i + 1] == 0:
            out += bytes(h - len(out))
            i += 2
        elif b[i + 1] < 128:
            out += bytes(b[i + 1])
            i += 2
        else:
            out += bytes([b[i + 2]]) * (256 - b[i + 1])
            i += 3
    assert len(out) == h, (len(out), h)
    return bytes(out), i - o


def read(fx, kind):
    """[(name, height, [pixels of each column, bottom up], [packed column])]"""
    names = [n.strip() for n, _ in mk.parse_list(open(os.path.join(fx, 'HD/source', NAMES[kind]), 'rb').read()
                                                 .decode('latin-1').replace('\r', ''))]
    if kind == 'IMAGES' and 'BEXPC0' not in names:                  # the source's list lacks the barrel's explosion
        i = names.index('BAR1B0') + 1
        names[i:i] = ['BEXPC0', 'BEXPD0', 'BEXPE0']
    tbl, dat, banks, out = data(fx, kind, kind + '.TBL'), data(fx, kind, kind + '.DAT'), {}, []
    assert len(names) == len(tbl) // 2, (len(names), len(tbl) // 2)
    for i, name in enumerate(names):
        p = struct.unpack_from('<H', tbl, 2 * i)[0]
        h, w = dat[p] or 256, dat[p + 1] + (kind == 'WALLS') or 256
        cols, packed = [], []
        for x in range(w):
            o, b = struct.unpack_from('<HB', dat, p + 2 + 3 * x)
            if b not in banks:
                banks[b] = data(fx, 'WALLIMG', f'BANK{b:02X}.DEF')
            d, o = banks[b], o & 0x7FFF
            px, n = (d[o:o + h], h) if kind == 'WALLS' and i < 2 else (wall_pixels if kind == 'WALLS' else image_pixels)(d, o, h)
            cols.append(px)
            packed.append(d[o:o + n])
        out.append((name, h, cols, packed))
    return out


def iff_columns(path):
    rows, w, h = mk.load_picture(path)
    return h, [bytes(rows[y][x] for y in range(h - 1, -1, -1)) for x in range(w)]


def write(fx, walls, images, say=print):
    banks = mk.Banks()
    for _, _, _, packed in walls[:2]:                               # the skies stay in one piece
        for s in packed:
            banks.find(s)
    banks.store({s for p in walls + images for s in p[3]})
    for kind, pics in (('WALLS', walls), ('IMAGES', images)):
        tbl, dat = bytearray(), bytearray()
        for _, h, _, packed in pics:
            tbl += struct.pack('<H', len(dat))
            dat += bytes((h & 255, len(packed) - (kind == 'WALLS') & 255))
            for s in packed:
                b, o = banks.find(s)
                dat += struct.pack('<HB', o | 0x8000, b)
        for ext, d in (('.TBL', tbl), ('.DAT', dat)):
            open(os.path.join(fx, 'HD2/REALITY2/DATA', kind, kind + ext), 'wb').write(d)
    folder = os.path.join(fx, 'HD2/REALITY2/DATA/WALLIMG')
    for f in os.listdir(folder):
        os.remove(os.path.join(folder, f))
    srcs = [''] * 4
    for b, d in enumerate(banks.data):
        if d:
            srcs[b // 16] += (f'\tSECTION\tWALLIMGDEF{b:02X},LOAD=${0x80000000 | b << 15:08X},ORG=${b << 16 | 0x8000:08X}\n'
                              f'\tIMAGE\tRLDATA:WALLIMG/BANK{b:02X}.DEF\n')
            open(os.path.join(folder, f'BANK{b:02X}.DEF'), 'wb').write(d)
    for k, t in enumerate(srcs):
        open(os.path.join(fx, 'HD/source', f'rlwallimgdef{k}.a'), 'wb').write(t.encode('latin-1'))
    total = sum(map(len, banks.data))
    say(f'{len(walls)} walls, {len(images)} sprites: {total} bytes')
    return total


if __name__ == '__main__':                                          # what each group takes
    walls, images = read(d1.BASE, 'WALLS'), read(d1.BASE, 'IMAGES')
    bad = sum(mk.image_strip(c) != s for _, _, cs, ps in images for c, s in zip(cs, ps))
    bad += sum(mk.wall_strip(c) != s for _, _, cs, ps in walls[2:] for c, s in zip(cs, ps))
    print('columns that pack differently:', bad)
    size = lambda w, i: (lambda b: (b.store({s for p in w + i for s in p[3]}), sum(map(len, b.data)))[1])(mk.Banks())  # noqa: E731
    print('now', sum(len(data(d1.BASE, 'WALLIMG', f)) for f in os.listdir(os.path.join(d1.BASE, 'HD2/REALITY2/DATA/WALLIMG'))))
    full = size(walls, images)
    print('all', full, 'walls only', size(walls, []))
    for g in sorted({p[0][:4] for p in images}):
        print(g, sum(p[0][:4] == g for p in images), full - size(walls, [p for p in images if p[0][:4] != g]), end='; ')
    print()
