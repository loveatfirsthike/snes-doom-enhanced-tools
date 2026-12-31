"""The plasma rifle's and the BFG's own sounds and the one of the big power-ups, as three more streamed samples.

They get effect numbers, waves and instruments that the game and its songs never use, so every other sound and all the
songs stay as they are. They are read from the ROM while the game runs: no sound RAM needed.
"""
import os
import struct
import sys

import numpy as np

import d1
import heretic_sfx as hs
import rlpack

sm, hm = hs.sm, hs.hm
PLASMA_EFF, PLASMA_WAVE, PLASMA_BSN = 1, 70, 97                     # effects 1 and 2: noway2/3, never played
BFG_EFF, BFG_WAVE, BFG_BSN = 2, 71, 98
POWER_EFF, POWER_WAVE, POWER_BSN = 28, 72, 9                        # effect 28 and its instrument: the Imp's idle sound, never played
SPARE = (9, 10, None)                                               # plpain2/3, never played: room for the first two instruments
INSTRUMENTS = 99                                                    # the table ends here; behind it are the tone curves' addresses
SHOT_WAVE = 32                                                      # as loud as the shotgun
GONE = {11: 'DSBGACT'}                                              # on the cartridge but never played: the Imp's idle sound
GONE_EFFS = (28, 54, 80)
NEW = ((PLASMA_EFF, PLASMA_WAVE, PLASMA_BSN, 'DSPLASMA', 2541), (BFG_EFF, BFG_WAVE, BFG_BSN, 'DSBFG', 3321),
       (POWER_EFF, POWER_WAVE, POWER_BSN, 'DSGETPOW', 3321))
TAIL_DB, NOTE, PRIORITY = -30, 300, 160


def main():
    music = os.path.join(d1.BASE, 'HD2/REALITY2/DATA/MUSIC')
    image, fit, read, pack, dmx = sm.Blob.apu_image, hs.fit_sound, hs.read_wad, sm.pack_rl, hs.dmx
    state = dict(loud=None, size=None)
    sizes = {}

    def read_wad(path):
        w = read(path)
        sizes.update({id(w[n]): s for _, _, _, n, s in NEW})
        sizes.update({id(w[n]): 0 for n in GONE.values()})
        return w

    def dmx2(lump):
        state['size'] = sizes[id(lump)]
        return dmx(lump)

    def apu_image(blob, module):
        ram, mask = image(blob, module)
        if module == 0 and state['loud'] is None:
            state['loud'] = hs.wave_rms(blob.chunk(blob.groups(SHOT_WAVE + 11)[0][1][0])[3:])
            bfx, bsn = (sm.w16(ram, sm.ARRAYBASE + sm.ARRAYS[k]) for k in ('bfx', 'bsn'))
            used = {ram[sm.w16(ram, bfx + 2 * e) + 1] for e in range(106)}
            assert sm.w16(ram, sm.ARRAYBASE + sm.ARRAYS['toneenv']) == bsn + 2 * INSTRUMENTS
            for (e, _, b, _, _), old in zip(NEW, SPARE):
                assert b < INSTRUMENTS
                if old is None:                                     # an instrument of effects that are gone: in its old place
                    assert {i for i in range(106) if ram[sm.w16(ram, bfx + 2 * i) + 1] == b} <= {e, *GONE_EFFS}
                    at = sm.w16(ram, bsn + 2 * b)
                else:
                    assert b not in used
                    at = sm.w16(ram, bfx + 2 * old)
                    struct.pack_into('<H', ram, bfx + 2 * old, sm.w16(ram, bfx + 2 * 8))     # the unplayed variant = plpain
                for m in range(1, len(blob.index)):                 # no song may write over either place
                    for a, data in blob.module_blocks(m):
                        assert not any(a < y and a + len(data) > x for x, y in ((at, at + 6), (bsn + 2 * b, bsn + 2 * b + 2))), m
                struct.pack_into('<H', ram, bsn + 2 * b, at)
                struct.pack_into('<BBBHhBB', ram, sm.w16(ram, bfx + 2 * e), 1, b, 127, 60, NOTE, PRIORITY, 0xFF)
        return ram, mask

    def fit_sound(pcm, hz, blocks, _):
        if not state['size']:
            return b'\1' + bytes(8), hz, 0.01                     # one empty block
        n = hz // 50
        env = np.array([np.abs(pcm[i:i + n]).max() for i in range(0, len(pcm), n)])
        pcm = pcm[:(np.nonzero(env > env.max() * 10 ** (TAIL_DB / 20))[0][-1] + 1) * n].copy()
        f = min(len(pcm), int(hz * 0.05))
        pcm[-f:] *= np.linspace(1, 0, f)
        return fit(pcm, hz, min(blocks, (state['size'] - 3) // 9), state['loud'])

    repack0 = hm.repack

    def repack(base, modules, aliases):                             # songs packed tighter; they unpack to the same bytes
        seen = []
        sm.pack_rl = lambda raw: seen.append(raw) or pack(raw)
        try:
            repack0(base, modules, aliases)
            sm.pack_rl = rlpack.pack_all(seen).__getitem__
            return repack0(base, modules, aliases)
        finally:
            sm.pack_rl = pack

    hs.WAVES, hs.STREAMED = GONE, [((e,), w, n) for e, w, _, n, _ in NEW]
    hs.read_wad, hs.dmx, hs.fit_sound, sm.Blob.apu_image, hm.repack = read_wad, dmx2, fit_sound, apu_image, repack
    out = os.path.join(d1.ROOT, 'build', 'sfx')
    sys.argv = ['d1_sfx', d1.WAD, '--doom-music', music, '--install', d1.FX, '--out', out]
    hs.main()
    # every other sound effect must be as it was
    a, b = image(sm.Blob.load(music), 0)[0], image(sm.Blob.load(out), 0)[0]
    bfx, bsn = (sm.w16(a, sm.ARRAYBASE + sm.ARRAYS[k]) for k in ('bfx', 'bsn'))
    ok = set()                                                      # and not one byte outside the planned places
    for (e, _, i, _, _), old in zip(NEW, SPARE):
        for at, n in ((sm.w16(b, bfx + 2 * e), 9), (sm.w16(b, bsn + 2 * i), 6), (bsn + 2 * i, 2), (bfx + 2 * (old or e), 2)):
            ok |= set(range(at, at + n))
    ok |= {sm.w16(b, bfx + 2 * e) + k for e in GONE_EFFS for k in range(9)}
    bad = [hex(i) for i in range(len(a)) if a[i] != b[i] and i not in ok]
    assert not bad, bad[:20]
    for e in range(106):
        if e not in SPARE + GONE_EFFS + (PLASMA_EFF, BFG_EFF):
            p, q = sm.w16(a, bfx + 2 * e), sm.w16(b, bfx + 2 * e)
            assert p == q and a[p:p + 9] == b[p:p + 9] and a[sm.w16(a, bsn + 2 * a[p + 1]):][:6] == b[sm.w16(b, bsn + 2 * b[p + 1]):][:6], e


if __name__ == '__main__':
    main()
