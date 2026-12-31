"""Full horizontal resolution (216 instead of 108 columns), as a separate test build.

  py tools/doom1/d1_hires.py <copy of the finished tree>

The engine works out where walls and objects start and end in full pixels, then halves that and draws every column two
pixels wide. This patch takes the halving out, stage by stage, and draws one pixel per column. It changes the given copy
only; run tools/amirun/amiga.py link --fx <copy> afterwards.
"""
import math
import os
import re
import sys

FX = sys.argv[1]
SOURCE = os.path.join(FX, 'HD/source')


def load(name):
    return open(os.path.join(SOURCE, name), 'rb').read().decode('latin-1').replace('\r\n', '\n')


def save(name, t):
    open(os.path.join(SOURCE, name), 'wb').write(t.encode('latin-1'))


def swap(name, *pairs):
    t = load(name)
    for old, new, *n in pairs:
        n = n[0] if n else 1
        assert t.count(old) == n, (name, t.count(old), old)
        t = t.replace(old, new)
    save(name, t)


def blocks(name, *pairs):
    """Replace inside the `ife useHIGHDETAIL` blocks only."""
    t, seen = load(name), [0] * len(pairs)

    def one(m):
        b = m.group(0)
        for i, (old, new) in enumerate(pairs):
            seen[i] += b.count(old)
            b = b.replace(old, new)
        return b
    t = re.sub(r'^[ \t]*ife\tuseHIGHDETAIL\n.*?^[ \t]*endif', one, t, flags=re.M | re.S)
    assert all(seen), (name, seen)
    save(name, t)


# ---- how much there is of everything
blocks('rle.i', ('(RLViewPixX/2/(2+1))', '(RLViewPixX/(2+1))'), ('((RLViewPixX/3/2)+1)', '((RLViewPixX/3)+1)'))
blocks('rlram7.a', ('(RLViewPixX/3/2)', '(RLViewPixX/3)'))
blocks('rlbuild.a', (')/2\t', ')\t'))
blocks('rltracef.a', ('((RLViewPixX/3/2)+1)', '((RLViewPixX/3)+1)'))
for name in ('rltracew2.a', 'rltracew3.a'):
    blocks(name, ('(RLViewPixX/3/2)', '(RLViewPixX/3)'))
blocks('rlautomap.a', ('\tadd\tr0\n', ''))
blocks('rltraceo3.a', ('\tadd\tr0\n', ''))
blocks('rlsegs4.a', ('(RLViewPixX/2)', '(RLViewPixX)'))

# ---- segments: start and end stay in full pixels
swap('rlsegs3.a', ('\tinc\tr4\n\twith\tr4\n\tasr\n', ''), ('\twith\trXs2\t\t\t\t; Ensure Xs2 ENDS on EVEN Pixel\n\tlsr\n', ''))
t = load('rlsegs4.a')
i = t.index('\tmove\tr0,rXs0\t\t\t\t; Get Xs1\n')
j = t.index('\tmove\t(<SLXsRatioI),r0', i)
save('rlsegs4.a', t[:i] + """	move	rXs1,rXs0			; Xs1 = Xs0
	move	r0,rXs0				; The Ratio still counts pairs of Pixels
	inc	r0
	to	r1
	asr
	from	rXs2
	lsr
	sub	r1
	inc	r0
	bne	_BSL2900			; At least one Pair
	nop
	inc	r0
_BSL2900
	to	r1				; R1 = Address of Segment's Line
	getb
	inc	r14
	add	r0				; Word Offset
""" + t[j:])

# distance along a wall: one step for every pixel now
t = load('rlvsegs.a')
i = t.index("\tfrom\tr1\t\t\t\t; Remove LOWDETAIL STARTPIXEL ODD Bit!\n")
j = t.index('\twith\trVSeg\n', i)
t = t[:i] + t[j:]
for old, new in (('\twith\trdXs\n\tadd\trdXs\n', ''),
                 ('_BV1L6900\n', '_BV1L6900\n\twith\trYInvStep\t\t\t; Half a Step for every Pixel\n\tasr\n\twith\trYInvStepF\n\tror\n')):
    assert t.count(old) == 1, old
    t = t.replace(old, new)
i = t.index('*       CALCULATE STARTING_Y       *')
m = re.compile(r';\twith\tr0\n\tasr\n\twith\trYInvFTemp\n\tror\n').search(t, i)
assert m and m.start() < t.index('\tifn\t0\n', i)
save('rlvsegs.a', t[:m.start()] + t[m.end():])

# texture column: an angle for every pixel
t = load('sightray.a')
i = t.index('ScreenXAngleTable\n')
rows = re.match(r'ScreenXAngleTable\n(?:\tdc\.w\t[^\n]*\n)+', t[i:])
old = [int(v, 16) for v in re.findall(r'dc\.w\t\$(\w+)', rows.group(0))]
new = [round(math.degrees(math.atan((108 - x) / 108)) / 360 * 65536) & 0xFFFF for x in range(216)]
assert len(old) >= 108 and all(abs(a - b) <= 2 or abs(a - b) >= 65534 for a, b in zip(old, new[::2])), list(zip(old, new[::2]))[:5]
save('sightray.a', t[:i] + 'ScreenXAngleTable\n' + ''.join(f'\tdc.w\t${v:04x}\n' for v in new) + t[i + rows.end():])

# ---- objects
swap('rlvobjs.a', ('\tmove\tr1,r4\t\t\t\t; Ensure Xs1 STARTS on EVEN Pixel\n\tinc\tr1\n\twith\tr1\n\tasr\n', '\tmove\tr1,r4\n'),
     ('\twith\trX\t\t\t\t; Ensure Xs2 ENDS on EVEN Pixel\n\tasr\n', ''),
     # the branch eats what follows it as a number: 216 takes two bytes where 108 took one
     ('\tblt\t_BOL5800-1\t\t\t; Yes!  Can\'t Draw It!\n', '\tblt\t_BOL5800-2\n'),
     ('\tmove\tr0,#(RLViewPixX/2)\n', '\tmove\tr0,#(RLViewPixX)\n'))
t = load('rltraceo.a')
i = t.index('GET VISIBLE OBJECT X1/X2')
old = '\tinc\tr0\n;\twith\tr0\n\tasr\n'
assert old in t[i:i + 120]
save('rltraceo.a', t[:i] + t[i:].replace(old, '', 1))
swap('rlweapons3.a', ('#(((RLViewPixX/2)-16)>>1)', '#((RLViewPixX/2)-16)', 2))

# ---- drawing: walls
t = load('rldraww.a')
for old, new, n in (
        ('\tmove\tr1,#((RLViewPixX/3)*0)-2\t\t; X Coordinate\n\tmove\trStripCount,#(RLViewPixX/3/2)+1\t\t; #Wall Strips to Draw\n',
         '\tiwt\tr0,#<RLPassX\t\t\t; X Coordinate\n\tto\tr1\n\tldw\t(r0)\n\tdec\tr1\n'
         '\tmove\trStripCount,(<RLMaxPixX)\t\t; #Wall Strips to Draw\n\tmove\tr0,(<RLMinPixX)\n'
         '\twith\trStripCount\n\tsub\tr0\n\tinc\trStripCount\n', 1),
        ("\tinc\tr1\t\t\t\t; Move to next PixelStrip's X Coordinate\n\tdec\trStripCount", '\tdec\trStripCount', 1),
        ('\tplot\t\t\t\t\t; Draw the PixelBlock\n\tplot\n\tdec\tr1\t\t\t\t; Move back to correct X Coordinate\n',
         '\tplot\t\t\t\t\t; Draw the Pixel\n', 2)):
    assert t.count(old) == n, (old, t.count(old))
    t = t.replace(old, new)
save('rldraww.a', t)

# ---- drawing: floors and ceilings (still dithered; now of any width)
STEP = '\tfrom\tr14\t\t\t\t; Move to next Pixel\n;\tto\tr0\n\tadd\tr3\n;\twith\tr0\t\t\t\t; Wrap around SKY WallData\n\tand\tr4\n;\tfrom\tr0\n\tto\tr14\n\tor\tr5\n;\n'
SKY_OLD = '_DFL7200\n\tgetc\t\t\t\t\t; Get Next Pixel\n;\n' + STEP + '\tplot\t\t\t\t\t; Draw the PixelPair\n\tloop\n\tplot\n'
LAST = '\tdec\tr12\n\tbeq\t_DFL7400\n\tnop\n'
SKY_NEW = ('\tfrom\tr6\t\t\t\t; Start with the second Pixel of a Pair?\n\tlsr\n\tbcc\t_DFL7200\n\tgetc\n\tplot\n' + LAST + STEP +
           '_DFL7200\n\tgetc\t\t\t\t\t; Get Next Pixel\n;\n' + STEP + '\tplot\t\t\t\t\t; Draw the PixelPair\n' + LAST +
           '\tloop\n\tplot\n_DFL7400\n')
t = load('rldrawf.a')
for old, new in (
        ('\tto\tr1\n\tadd\tr0\n', '\tiwt\tr1,#<RLPassX\t\t\t; (from the first Column of this Pass)\n\tto\tr1\n\tldw\t(r1)\n\twith\tr1\n\tadd\tr0\n'),
        # the sky is 128 columns wide, one for every two pixels
        ('\tmove\tr4,(<RLMinPixX)\t\t\t; Add Base X Coordinate\n\twith\tr4\n\tadd\tr4\n',
         '\tiwt\tr4,#<RLThirdX\t\t\t; Add Base X Coordinate\n\tto\tr4\n\tldw\t(r4)\n'),
        ('\tlob\n;\twith\tr0\t\t\t\t; Get $00-$7F\n\tlsr\n', '\tlob\n\tmove\tr6,r0\n\tlsr\n'),
        (SKY_OLD, SKY_NEW),
        ('\tplot\t\t\t\t\t; Draw the PixelPair\n\tfrom\tr4\n\tcolor\n\tloop\n\tplot\n',
         '\tplot\t\t\t\t\t; Draw the first Pixel\n\tdec\tr12\n\tbeq\t_DFL8000\n\tnop\n\tfrom\tr4\n\tcolor\n\tloop\n\tplot\n'),
        ):
    assert t.count(old) == 1, (old, t.count(old))
    t = t.replace(old, new)
if '_DFL6600' in t:                                             # floors with pictures (d1_floors.py): one step for every pixel
    for old, new in (
            ('\tplot\t\t\t\t\t; Draw the FloorPixels\n\tloop\n\tplot\n', '\tloop\n\tplot\n'),
            ('\tmove\tr0,(<RLMinPixX)\n', '\tiwt\tr0,#<RLThirdX\n\tldw\t(r0)\n'),
            ('\tmove\tr0,(<ViewX)\t\t\t; R8 = X at', '\twith\tr3\n\tasr\n\twith\tr5\n\tasr\n\tmove\tr0,(<ViewX)\t\t\t; R8 = X at'),
            ('\tfrom\tr1\t\t\t\t; R6 = Pixels from the Middle\n\tto\tr6\n\tlsr\n', '\tmove\tr6,r1\t\t\t\t; R6 = Pixels from the Middle\n'),
            ('#(RLViewPixX/2/2)', '#(RLViewPixX/2)')):
        assert t.count(old) == 1, (old, t.count(old))
        t = t.replace(old, new)
save('rldrawf.a', t)

# ---- drawing: objects
t = load('rldrawo.a')
for old, new, n in (
        ('\tlob\n\twith\tr1\n\tadd\tr1\n', '\tlob\n', 1),
        ('\tbeq\t_DOL4800\n\tplot\n\tdec\tr1\t\t\t\t; Move back to correct X Coordinate\n\tdec\tr1\n',
         '\tbeq\t_DOL4800\n\tdec\tr1\t\t\t\t; Move back to correct X Coordinate\n', 2)):
    assert t.count(old) == n, (old, t.count(old))
    t = t.replace(old, new)
old = '\tto\tr1\n\tlob\n;\tfrom\tr0\n\tto\tr2\n\thib\n'
assert t.count(old) == 1
t = t.replace(old, old + '\tiwt\tr0,#<RLPassX\t\t\t; (from the first Column of this Pass)\n\tldw\t(r0)\n\twith\tr1\n\tadd\tr0\n')

# ---- passes: a third of the screen is built and drawn in narrower strips when its lists don't fit into the 64 KB
# Twice the columns are twice the data: on stairs the walls' list ran into the lists behind it and the chip never came
# back. RLPassX: first column of this strip within its third; RLThirdX: first column of the third. RLSumLimit: a third
# with more columns of segments than this starts in strips at once; learnt from the last one that didn't fit.
old = '_DOL1000\n'
assert t.count(old) == 1
t = t.replace(old, old + """	iwt	r0,#<RLThirdX			; Third complete?
	to	r1
	ldw	(r0)
	move	r0,(<RLMaxPixX)
	sub	r1
	iwt	r2,#(RLViewPixX/3)
	to	r3
	sub	r2
	beq	_DOL1400			; Yes
	nop
	iwt	r3,#<RLPassX			; No, the next Strip
	from	r0
	stw	(r3)
	add	r1
	move	(<RLMinPixX),r0
	from	r1
	add	r2
	move	(<RLMaxPixX),r0
	iwt	r0,#<_RLDrawPass
	move	(<PTRLBuildDone),r0
	iwt	r15,#<_RLBuildTrace
	nop
_RLDrawPass					; Its Lists are built
	iwt	r0,#<_RLBuildDone
	move	(<PTRLBuildDone),r0
	iwt	r0,#<RLThirdX
	ldw	(r0)
	iwt	r1,#(RLViewPixX/3)
	sub	r1
	bcc	_DOL1200
	nop
	beq	_DOL1300
	nop
	iwt	r15,#<_RLDrawC
	nop
_DOL1200
	iwt	r15,#<_RLDrawA
	nop
_DOL1300
	iwt	r15,#<_RLDrawB
	nop
_DOL1400
""")
save('rldrawo.a', t)

# (_RLBuildDone, further down there, has to stay where it is)
swap('rlbuild.a', ('\tmove\tr0,#<_RLBuildTrace\t', '\tmove\tr0,#<_RLBuildThird\t'))
swap('rltrace.a', ('\tpublic\t_RLBuildTrace\n', '\tpublic\t_RLBuildTrace\n\tpublic\t_RLBuildHalf\n\tpublic\t_RLBuildThird\n'),
     ('_RLBuildTrace\n\tmove\trVSeg', '_RLBuildTrace\n\tibt\tr2,#0\t\t\t\t; Sum of all Segments\' Columns\n\tmove\trVSeg'),
     ('\tsub\tr1\n\tinc\trXs\n', '\tsub\tr1\n\tinc\trXs\n\twith\tr2\n\tadd\trXs\n'),
     ('_TRS5000\n', """_TRS5000
	iwt	r0,#<RLSum
	from	r2
	stw	(r0)
	iwt	r0,#<RLSumLimit			; Too many for one Strip?
	ldw	(r0)
	sub	r2
	bcs	_TRS5400			; No
	nop
	move	r0,(<RLMaxPixX)
	move	r1,(<RLMinPixX)
	sub	r1
	sub	#9
	bcc	_TRS5400			; It can't be narrower
	nop
	iwt	r15,#<_TRS9600
	nop
_TRS5400
"""),
     ('\tCACHEE\t_RLBuildTrace\n', """	CACHEE	_RLBuildTrace

;
;	>>>   NO ROOM FOR THIS STRIP'S LISTS: AGAIN WITH HALF OF IT   <<<
;
_RLBuildThird					; A new Third of the Screen
	move	r3,(<RLMinPixX)
	iwt	r0,#<RLThirdX
	from	r3
	stw	(r0)
	iwt	r0,#<RLPassX
	ibt	r1,#0
	from	r1
	stw	(r0)
	iwt	r2,#<RLSumLimit			; 200 to 750, up by 1 for every Third
	ldw	(r2)
	inc	r0
	move	r5,r0
	iwt	r6,#200
	sub	r6
	iwt	r6,#(750-200)
	sub	r6
	bcc	_RLBuild100
	nop
	iwt	r5,#750
_RLBuild100
	from	r5
	stw	(r2)
	iwt	r15,#<_RLBuildTrace
	nop
_RLBuildHalf
	iwt	r0,#<RLSum			; That many are too many
	ldw	(r0)
	ibt	r1,#32
	sub	r1
	iwt	r1,#<RLSumLimit
	stw	(r1)
;
;	Tracing the Walls moved every Segment's 1/Distance on: move it back
;
	move	rVSeg,#<(_RLVSegList-rlvSize+rlvXsT)
	move	rVSegEnd,(<VSegListEnd)
	move	r10,rVSegEnd
	iwt	r13,#<_TRS9400
	cache
_TRS9200
	move	r0,#rlvSize
	with	rVSeg
	add	r0
	from	rVSeg
	sub	r10
	beq	_TRS9600
	nop
	ldw	(rVSeg)
	moves	r1,r0
	bmi	_TRS9200			; Not in this Strip
	nop
	from	r1
	to	r12				; #Pixels traced
	hib
	move	r0,#rlvYInvStepF
	add	rVSeg
	to	r5
	ldw	(r0)
	inc	r0
	inc	r0
	to	r6
	ldw	(r0)
	move	r0,#rlvYInvF
	to	r2
	add	rVSeg
	to	r7
	ldw	(r2)
	inc	r2
	inc	r2
	to	r8
	ldw	(r2)
_TRS9400
	with	r7
	sub	r5
	with	r8
	sbc	r6
	loop
	nop
	from	r8
	stw	(r2)
	dec	r2
	dec	r2
	from	r7
	stw	(r2)
	bra	_TRS9200
	nop
_TRS9600
	move	r0,(<RLMaxPixX)			; Half as wide, in whole Characters
	move	r1,(<RLMinPixX)
	sub	r1
	add	#8
	lsr
	lsr
	lsr
	lsr
	add	r0
	add	r0
	add	r0
	add	r1
	move	(<RLMaxPixX),r0
	iwt	r15,#<_RLBuildTrace
	nop
"""))
# (a list with nothing in it starts at $10000 = 0, so only the distance counts; no step is longer than the distance asked for)
# the lists that grow: walls (up to the part of the list before them that is not used up yet), objects, floors
swap('rltracew3.a', ('_TRW3S3000\n', """_TRW3S3000
	move	r0,(<TRPreWallPlotPtr)
	sub	rWallPlotPtr
	hib
	sub	#2
	bcs	_TRW3S3200
	nop
	iwt	r15,#<_RLBuildHalf
	nop
_TRW3S3200
"""))
swap('rltraceo.a', ('\n_TROS2200\n', """
_TROS2200
	move	r0,(<TRClipZonePtr0)
	sub	rObjPlotPtr
	hib
	sub	#3
	bcs	_TROS2220
	nop
	iwt	r15,#<_RLBuildHalf
	nop
_TROS2220
"""))
swap('rltracef2.a', ('\n_TRF2S2200\n', """
_TRF2S2200
	move	r0,(<TRClipZonePtr0)
	sub	rFloorPlotPtr
	hib
	sub	#5
	bcs	_TRF2S2220
	nop
	iwt	r15,#<_RLBuildHalf
	nop
_TRF2S2220
"""))
print('full horizontal resolution patched into', FX)
