"""Sprites: the marine (seen only by a second player) and the pickups' further pictures out; the BFG's ball, its flash
and the rocket's nose in."""
import d1
import d1_pack
import heretic_art as H
import mkwall as mk
from iff import ILBM
import os

NEW = ('BFS1A0', 'BFE1D0', 'BFE1C0', 'MISLA1')          # one ball; flat flash, big flash; rocket
GONE = ('BOSSI0',)                                      # the Baron's death is J0 to M0

PICKUPS = {'BON1': 4, 'BON2': 4, 'SOUL': 4, 'PINV': 4, 'PINS': 4, 'PMAP': 4, 'PVIS': 2}         # how many each had


def one_each(images):
    """Keep the first of a pickup's pictures (they stand next to each other in the list)."""
    for name, n in PICKUPS.items():
        at = [i for i, p in enumerate(images) if p[0].startswith(name)]
        assert len(at) == n and at[-1] - at[0] == n - 1, (name, at)
        del images[at[0] + 1:at[-1] + 1]


def sprite(lump, remap):
    """Doom picture -> (height, columns bottom up), cropped like MKWALL does (right and bottom)."""
    w, h, _, _, px = H.patch_pixels(lump)
    w = max(x for (x, y), _ in px.items() if 0 <= y < h) + 1
    h = max(y for (x, y), _ in px.items() if 0 <= y < h) + 1
    return h, [bytes(remap[px[x, y]] if (x, y) in px else 0 for y in range(h - 1, -1, -1)) for x in range(w)]


def main():
    w = H.Wad(d1.WAD)
    rl = ILBM.read(open(os.path.join(d1.FX, 'HD2/REALITY2/ART/BaseRGBReMap'), 'rb').read()).cmap
    pal = [tuple(w.by['PLAYPAL'][i * 3:i * 3 + 3]) for i in range(256)]
    remap = [H.nearest_slot(pal[c], rl) for c in range(256)]
    walls, images = d1_pack.read(d1.BASE, 'WALLS'), d1_pack.read(d1.BASE, 'IMAGES')
    n = len(images)
    images = [p for p in images if not p[0].startswith('PLAY') and p[0] not in GONE]
    one_each(images)
    print(f'sprites: {n - len(images)} out, {len(NEW)} in')
    for name in NEW:
        h, cols = sprite(w.by[name], remap)
        images.append((name, h, cols, [mk.image_strip(c) for c in cols]))
    d1_pack.write(d1.FX, walls, images)


if __name__ == '__main__':
    main()
