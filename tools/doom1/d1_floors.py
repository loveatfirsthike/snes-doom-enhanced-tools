"""Floors and ceilings with pictures (Floors: On/Off in the menu).

The engine lists every floor as short horizontal strips and fills each with two mixed colours. For the floors known here
it now draws a picture in perspective instead. For each strip: distance = height * 128 / rows below the middle, then the
strip's first place on the map and the step from one pixel to the next, all from the view's own sine and cosine.
Ceilings: the same with the height over the eyes and the rows above the middle.

Pictures are 32 x 32 (2 map units a dot) with 8 shades, two in one block of 1 KB (low and high half of each byte). What
colour a shade is comes from a table of 128 bytes for each kind of floor (8 shades x 16 steps of light), so one picture
serves several floors. The tables, the pictures and the colour maps share a bank: the inner loop never changes banks.

A sector knows its floor only by its plain colour; those are different for nearly every kind of floor (FLOORLIST).
"""
import glob
import os
import re
import struct

import numpy as np

import d1
from d1 import MARK, Src

SIZE, SHADES, LIGHTS = 32, 8, 16
FAR = 1024                                                      # map units; plain colour behind that
# picture: [(floor whose colours it gets, colour codes of the sectors)]; the first one also gives the picture
PICTURES = (
    ('FLOOR5_1', [('FLOOR5_1', (0xBC,)), ('FLOOR4_8', (0x9C,)), ('FLOOR5_2', (0x97, 0x88))]),
    ('FLAT5_4', [('FLAT5_4', (0xAA, 0x9A, 0xCD)), ('FLAT20', (0xA9,)), ('FLOOR7_1', (0x9E,)), ('FLOOR3_3', (0x4F,)),
                 ('FLAT5_5', (0x9F,))]),
    ('FLOOR7_2', [('FLOOR7_2', (0xC3,)), ('DEM1_5', (0x0D, 0x4B))]),
    ('FLAT10', [('FLAT10', (0x89, 0xB7)), ('FLOOR6_2', (0xA1,)), ('FLAT14', (0x72, 0xC0)), ('FLOOR6_1', (0x2E,)), ('MFLR8_3', (0x06,))]),
    ('FLAT5_2', [('FLAT5_2', (0xB4,)), ('FLOOR0_1', (0xBB, 0x3A, 0xF8)), ('FLAT8', (0x96,)), ('FLAT5_3', (0x26,)),
                 ('FLOOR0_2', (0x48,))]),
    ('SFLR6_1', [('SFLR6_1', (0x85,)), ('SFLR6_4', (0x20,))]),
    ('NUKAGE1', [('NUKAGE1', (0x7E,)), ('LAVA2', ('LAVA',))]),
    ('FWATER1', [('FWATER1', (0x37,)), ('BLOOD1', (0xEC,))]),
    ('GATE3', [('GATE3', ('PAD',)), ('GATE2', (0xEA,))]),
    ('CEIL3_5', [('CEIL3_5', (0x9B, 0xAC, 0x8C)), ('CEIL3_1', ('PANEL',))]),
)
FLOWS = ('NUKAGE1', 'FWATER1')
SOFTER = {'MFLR8_3': 0.5, 'BLOOD1': -1.2, 'GATE3': -0.3, 'GATE2': -0.3}      # pebbles are only noise with their full
#                                                                 contrast; blood and gates lose theirs in our palette
LAVA_WAS, LAVA_TYPES = 0x2E, (4, 5, 7, 11, 16)                  # red rock and lava share a colour; lava hurts
PAD_WAS = 0xCB                                                  # teleporters and plain red floors share one, too


# ceilings that share a colour with floors that look different: CEIL5_1 and 2 are smooth, CEIL3_1 has panels
CEILINGS = {0xA1: None, 0xB7: None, 0x88: 'PANEL'}


def floorlist():
    """[(name, colour)] in the order of FLOORS.DEF"""
    t = [x.strip() for x in open(os.path.join(d1.BASE, 'HD3/REALITY/binaries/FLOORLIST'), encoding='latin-1').read().split('\n')]
    out, i = [], 0
    while i + 2 < len(t):
        if t[i] and 'FLOORS/' in t[i + 1]:
            out.append((t[i], int(t[i + 2])))
            i += 3
        else:
            i += 1
    return out


def small(px):
    """64 x 64 colours -> 32 x 32"""
    return px.reshape(SIZE, 2, SIZE, 2, 3).mean((1, 3))


def shades(rgb):
    """8 colours, dark to light, and each dot's number"""
    p = rgb.reshape(-1, 3)
    lum = p @ (0.3, 0.59, 0.11)
    c = np.array([p[np.argsort(lum)[int((k + 0.5) * len(p) / SHADES)]] for k in range(SHADES)])
    for _ in range(40):
        n = ((p[:, None] - c[None]) ** 2).sum(2).argmin(1)
        c = np.array([p[n == k].mean(0) if (n == k).any() else c[k] for k in range(SHADES)])
    order = np.argsort(c @ (0.3, 0.59, 0.11))
    back = np.argsort(order)
    return c[order], back[n].reshape(SIZE, SIZE)


def sectors():
    """Give lava a colour code of its own. Returns the code and all codes in use."""
    rage = open(os.path.join(d1.FX, 'HD/source/rage.i'), encoding='latin-1').read()
    files = [f for f in glob.glob(os.path.join(d1.FX, 'HD2/REALITY2/LEVELS/E?M?/SECTORS'))
             if re.search(rf'^use{os.path.basename(os.path.dirname(f))}\t+var\t1', rage, re.M)]       # levels on the cartridge
    data, used = {f: bytearray(open(f, 'rb').read()) for f in files}, set()
    rows = lambda b: [k for k in range(0, len(b) - 9, 10)]      # noqa: E731
    for b in data.values():
        for k in rows(b):
            if b[k:k + 2] == b'RL':
                break
            used |= {b[k + 7], b[k + 8]}
    return files, data, used


def pads(folder, b):
    """Numbers of the sectors with colour PAD_WAS that are one square of the map's 64 unit grid: teleporters"""
    read = lambda n: open(os.path.join(folder, n), 'rb').read()      # noqa: E731
    v = read('VERTEXES')
    v = struct.unpack(f'<{len(v) // 2}h', v)
    segs, areas = read('SEGS'), read('AREAS')
    ends = [struct.unpack('<HH', segs[k:k + 4]) for k in range(0, len(segs) - 10, 11)]
    base, box = min(map(min, ends)), {}
    for k in range(0, len(areas) - 3, 4):
        first = (areas[k + 1] | areas[k + 2] << 8) // 11
        for e in ends[first:first + areas[k]]:
            for p in e:
                i = (p - base) // 4
                box.setdefault(areas[k + 3], []).append(v[2 * i:2 * i + 2])
    out = []
    for s, p in box.items():
        x, y = [q[0] for q in p], [q[1] for q in p]
        if b[10 * s + 7] == PAD_WAS and max(x) - min(x) == 64 and min(x) % 64 == 0 \
                and 48 <= max(y) - min(y) <= 64 and min(y) // 64 == (max(y) - 1) // 64:
            out.append(s)
    return out


def make():
    names = floorlist()
    index = {n: i for i, (n, _) in enumerate(names)}
    raw = open(os.path.join(d1.BASE, 'HD2/REALITY2/DATA/FLOORS/FLOORS.DEF'), 'rb').read()
    pal5 = struct.unpack('<256H', open(os.path.join(d1.BASE, 'HD2/REALITY2/DATA/COLOUR/BASERGB.RGB'), 'rb').read()[:512])
    pal = np.array([[v >> s & 31 for s in (0, 5, 10)] for v in pal5], float) * 255 / 31
    maps = np.frombuffer(open(os.path.join(d1.BASE, 'HD2/REALITY2/DATA/COLOUR/COLOURMAPS'), 'rb').read(), np.uint8).reshape(-1, 256)

    def flat(n):
        p = small(pal[np.frombuffer(raw[index[n] * 4096:][:4096], np.uint8)].reshape(64, 64, 3))
        return (p + (p.mean((0, 1)) - p) * SOFTER.get(n, 0)).clip(0, 255)

    near = lambda c: int(((pal[1:] - c) ** 2 @ (0.3, 0.59, 0.11)).argmin()) + 1      # noqa: E731

    # lava's own code: the unused colour closest to its old one
    files, data, used = sectors()
    known = {c for _, kinds in PICTURES for _, cs in kinds for c in cs if isinstance(c, int)}
    free = [c for c in range(1, 255) if c not in used and c not in known]
    lava = min(free, key=lambda c: ((pal[c] - pal[LAVA_WAS]) ** 2).sum())
    free.remove(lava)
    pad = min(free, key=lambda c: ((pal[c] - pal[PAD_WAS]) ** 2).sum())
    free.remove(pad)
    smooth = {}
    for c in CEILINGS:
        smooth[c] = min(free, key=lambda x: ((pal[x] - pal[c]) ** 2).sum())
        free.remove(smooth[c])
    n = 0
    for f in files:
        b = data[f]
        for s in pads(os.path.dirname(f), b):
            b[10 * s + 7] = pad
        for k in range(0, len(b) - 9, 10):
            if b[k:k + 2] == b'RL':
                break
            b[k + 8] = smooth.get(b[k + 8], b[k + 8])
            if b[k + 7] == LAVA_WAS and b[k] // 4 in LAVA_TYPES:
                b[k + 7], n = lava, n + 1
        open(f, 'wb').write(b)
    used |= {lava, pad, *smooth.values()}
    own = {'LAVA': lava, 'PAD': pad, **{n: smooth[c] for c, n in CEILINGS.items() if n}}

    # pictures: two in a block; the kinds of floor evenly on both halves
    order = sorted(range(len(PICTURES)), key=lambda i: -len(PICTURES[i][1]))
    half = {0: [], 1: []}
    for i in order:
        h = min((0, 1), key=lambda h: (len(half[h]) >= len(PICTURES) // 2, sum(len(PICTURES[j][1]) for j in half[h])))
        half[h].append(i)
    blocks = [np.zeros((SIZE, SIZE), np.uint8) for _ in range(len(PICTURES) // 2)]
    page = {0: [], 1: []}                                       # tables: pages of two
    kinds = []                                                  # (codes, block, half, page, second, flows)
    for h in (0, 1):
        for at, i in enumerate(half[h]):
            source, list_ = PICTURES[i]
            colours, px = shades(flat(source))
            if os.environ.get('FLOORGRID'):                             # only for a test: lines every 64 units
                px = np.where((np.arange(SIZE) == 0) | (np.arange(SIZE)[:, None] == SIZE - 1), SHADES - 1, 0)
            blocks[at] |= (px[::-1].astype(np.uint8) << 4 * h)      # row 0 is the south edge
            share = [(px == k).mean() for k in range(SHADES)]
            for name, codes in list_:
                if name != source:                              # the same share of its dots, from dark to light
                    p = flat(name).reshape(-1, 3)
                    p = p[np.argsort(p @ (0.3, 0.59, 0.11), kind='stable')]
                    e = np.round(np.cumsum([0] + share) * len(p)).astype(int)
                    colours = np.array([p[a:max(b, a + 1)].mean(0) if a < len(p) else p[-1] for a, b in zip(e, e[1:])])
                if not page[h] or page[h][-1][1] == 2:
                    page[h].append([np.zeros((16, 16), np.uint8), 0])
                t, second = page[h][-1]
                for s in range(SHADES):
                    for l in range(LIGHTS):
                        v = maps[2 * l][near(colours[s])]
                        if h:
                            t[s + 8 * second, l] = v
                        else:
                            t[l, s + 8 * second] = v
                kinds.append(([own.get(c, c) for c in codes], at, h, len(page[h]) - 1, second, source in FLOWS))
                page[h][-1][1] += 1

    # first page: colour -> description (0 = plain); the descriptions sit between the colours in use
    first, texts = [0] * 256, {}
    codes = {c for k in kinds for c in k[0]} | used
    places = []
    c = 1
    while c < 253:
        if not codes & set(range(c, c + 4)):
            places.append(c)
            c += 4
        else:
            c += 1
    assert len(places) >= len(kinds), (len(places), len(kinds))
    for k, at in zip(kinds, places):
        for c in k[0]:
            first[c] = at
        block, h, p, second, flows = k[1:]
        p += 0 if h == 0 else len(page[0])
        texts[at] = (f'>(RLFloorPictures+{block * 1024})', f'${0xF0 if h else 0x0F:02x}',
                     f'${(0x80 if h else 8) * second + flows:02x}', f'>(RLFloorShades+{p * 256})')
    k, table = 0, []
    while k < 256:
        if k in texts:
            table += [f'\tdc.b\t<({x})\n' for x in texts[k]]
            k += 4
        else:
            table.append(f'\tdc.b\t{first[k]}\n')
            k += 1
    out = os.path.join(d1.FX, 'HD2/REALITY2/DATA/COLOUR')
    open(f'{out}/FLOORPICS', 'wb').write(b''.join(b.tobytes() for b in blocks))
    open(f'{out}/FLOORSHADES', 'wb').write(b''.join(t.tobytes() for h in (0, 1) for t, _ in page[h]))
    with Src('rlcolour.a') as s:
        s.sub(f'\tdcb.b\t256,0\t\t\t\t; {MARK}: never page 0 (= SKY)\n',
              f'RLFloorKinds\t\t\t\t\t; {MARK}: a floor\'s plain colour -> its picture (d1_floors.py)\n' + ''.join(table))
        s.after('\tpublic\tRLColourMaps\n', '\tpublic\tRLFloorKinds\n')
        s.after('\timage\tRLDATA:COLOUR/COLOURMAPS,(32*256),256\n',
                'RLFloorShades\n\timage\tRLDATA:COLOUR/FLOORSHADES\nRLFloorPictures\n\timage\tRLDATA:COLOUR/FLOORPICS\n')
    total = len(blocks) * 1024 + 256 * (len(page[0]) + len(page[1]))
    return len(PICTURES), len(kinds), total, n, lava


CHOOSE = """	to	rSectorData			; Get Floor or Ceiling ({MARK}: Floors with Pictures)
	ldw	(rPlotDataPtr)
	inc	rPlotDataPtr			; Move to Next Pointer
	inc	rPlotDataPtr
	ldb	(rSectorData)			; Get PixelColour
	move	r5,r0
	move	r0,(<FloorsOn)			; Switched on?
	add	r0
	beq	_DFL5050
	nop
	iwt	r0,#<RLFloorKinds		; Is there a Picture for this Colour?
	to	r14
	add	r5
	iwt	r3,#<RLColourMaps		; R3 = Light, 0 to 31
	from	rColourMap
	to	r3
	sub	r3
	with	r3
	hib
	ibt	r0,#32				; (32: Invulnerable, plain)
	from	r3
	cmp	r0
	bcs	_DFL5050
	getb
	moves	r4,r0
	beq	_DFL5050
	nop
	iwt	r0,#<RLFloorKinds		; Its Description
	to	r14
	add	r4
	move	r6,(<ViewZ)
	from	rSectorData			; Ceiling?  (odd Address)
	lsr
	bcs	_DFL5020
	with	rSectorData			; Height of the Eyes over this Floor
	sub	#(rlsdFloorTexture-rlsdFloorHeight)
	ldw	(rSectorData)
	with	r6
	bra	_DFL5030
	sub	r0
_DFL5020
	sub	#(rlsdCeilingTexture-rlsdCeilingHeight)
	ldw	(rSectorData)			; Height of this Ceiling over the Eyes
	to	r6
	sub	r6
_DFL5030
	from	r2				; * 1/Row
	add	r2
	iwt	r4,#<_RLSlopeYInvTable
	add	r4
	ldw	(r0)
	lmult					; R0:R4 = Distance << 9
	to	r6
	sub	#{FAR}				; Too far away?
	bcs	_DFL5040
	nop
	iwt	r15,#<_DFL6100
	nop
_DFL5040
_DFL5050
	from	r5				; Plain
"""

PICTURE = """;
;	>>>   FLOOR WITH A PICTURE ({MARK})   <<<
;
_DFL6100
	lsr					; R4 = Distance * 32
	with	r4
	ror
	lsr
	with	r4
	ror
	lsr
	with	r4
	ror
	lsr
	with	r4
	ror
	to	rSectorData			; R10 = Picture
	getb
	inc	r14
	with	rSectorData
	swap
	to	r13				; R13 = Half of the Byte
	getb
	inc	r14
	getb					; R9 = Colours of the Shades
	inc	r14
	to	rColourMap
	getbh
	from	rColourMap			; R14 = does it flow?
	to	r14
	and	#1
	with	rColourMap
	sub	r14
	from	r3				; 16 Steps of Light
	lsr
	from	r13
	to	r5
	lsr
	bcc	_DFL6200			; High Half: 1 Byte a Step
	nop
	add	r0				; Low Half: 16 Bytes
	add	r0
	add	r0
	add	r0
_DFL6200
	with	rColourMap
	add	r0
	moves	r14,r14
	beq	_DFL6300
	nop
	move	r14,(<RLFrame)
_DFL6300
	move	r6,(<RLCos)			; R7 = Distance * Cos * 16
	from	r4
	to	r7
	fmult
	move	r6,(<RLSin)			; R8 = Distance * Sin * 16
	from	r4
	to	r8
	fmult
	from	r7				; R3 = Step in X (1024 = 1 Map Unit)
	to	r3
	asr
	with	r3
	asr
	with	r3
	add	r7
	from	r8				; R5 = Step in Y (128 = 1 Map Unit)
	to	r5
	asr
	with	r5
	asr
	with	r5
	add	r8
	with	r5
	asr
	with	r5
	asr
	with	r5
	asr
	with	r5
	not
	inc	r5
	move	r0,#128				; The Screen is 4 Units ahead of the Eye
	fmult
	with	r8
	add	r0
	move	r6,(<RLCos)
	move	r0,#128
	fmult
	with	r7
	add	r0
	move	r0,(<ViewX)			; R8 = X at the Middle of the Picture
	add	r14
	add	r0
	add	r0
	add	r0
	add	r0
	add	r8
	add	r0
	add	r0
	add	r0
	add	r0
	add	r0
	to	r8
	add	r0
	move	r0,(<ViewY)			; R7 = Y
	add	r0
	add	r0
	add	r0
	add	r0
	add	r7
	add	r0
	add	r0
	to	r7
	add	r0
	from	r1				; R6 = Pixels from the Middle
	to	r6
	lsr
	move	r0,(<RLMinPixX)
	with	r6
	add	r0
	ibt	r0,#(RLViewPixX/2/2)
	with	r6
	sub	r0
	from	r3
	lmult
	with	r8
	add	r4
	from	r5
	lmult
	with	r7
	add	r4
	move	r4,r13
	iwt	r6,#((32*32)-1)
	iwt	r13,#<_DFL6600
	merge					; First Dot
	lsr
	lsr
	lsr
	and	r6
	to	r14
	add	rSectorData
_DFL6600
	with	r8				; Next Place
	add	r3
	with	r7
	add	r5
	getb					; Shade -> Colour
	and	r4
	to	r14
	add	rColourMap
	merge					; Next Dot
	lsr
	lsr
	lsr
	and	r6
	getc
	to	r14
	add	rSectorData
	plot					; Draw the FloorPixels
	loop
	plot
	ibt	r8,#^RLColourMaps		; = rColourMapB for the Sky
	iwt	r13,#<_DFL5400
	iwt	r15,#<_DFL8000+1
;	to	r0				; Get #Pixels To Draw/ColourMap
	ldw	(rPlotDataPtr)

"""


def draw():
    """The strip drawer. R7 = map Y, R8 = map X of the next pixel (as parts of a picture); d1_hires.py knows it too."""
    with Src('rldrawf.a') as s:
        i = s.t.index('_DFL5000\n') + len('_DFL5000\n')
        j = s.t.index(';\tfrom\tr0\n\tto\tr14\n\tadd\trColourMap\n', i)
        s.t = s.t[:i] + CHOOSE.replace('{MARK}', MARK).replace('{FAR}', str(FAR >> 7)) + s.t[j:]
        s.before('\tCACHEE\t_RLDrawFloorsLow\n', PICTURE.replace('{MARK}', MARK))
        # these are too far away for the short jumps now
        s.sub('\tbra\t_DFL8000+1\t\t\t; Start Drawing Floors\n', '\tiwt\tr15,#<_DFL8000+1\t\t; Start Drawing Floors\n')
        s.sub('\tbeq\t_DFL1000\t\t\t; End of FloorPlotData!\n',
              '\tbne\t_DFL8100\t\t\t; End of FloorPlotData!\n\tnop\n\tiwt\tr15,#<_DFL1000\n\tnop\n_DFL8100\n')
        s.sub('\tbne\t_DFL5000\t\t\t; No, Normal Floor/Ceiling!\n\tinc\trPlotDataPtr\n',
              '\tbeq\t_DFL7000\n\tinc\trPlotDataPtr\n\tiwt\tr15,#<_DFL5000\t\t; No, Normal Floor/Ceiling!\n\tnop\n')


def main():
    n, k, total, moved, lava = make()
    draw()
    print(f'floors: {n} pictures for {k} kinds, {total} bytes; {moved} sectors of lava (code ${lava:02x})')


if __name__ == '__main__':
    main()
