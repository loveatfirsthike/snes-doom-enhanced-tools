"""Engine fixes: BFG ball, Cyberdemon rockets, Baron and Lost Soul deaths, weapon sounds, circle strafing, player pictures.

The same changes as in our Doom II cartridges where both games have the fault.
"""
import glob
import os
import re

import d1
from d1 import MARK, Src
from d1_sfx import BFG_EFF, BFG_WAVE, PLASMA_EFF, POWER_EFF


LOWER = 35                                                      # big flash: (114 - 45) / 2 map units


def pictures():
    """Image numbers to match ImageList (d1_art.py)."""
    with Src('rlimages.i') as s:
        s.sub('\tinMAC\tinPlayerWalk,(4*3)\n\tinMAC\tinPlayerShoot,(2*3)\n\tinMAC\tinPlayerHit,(1*3)\n'
              '\tinMAC\tinPlayerDie,(5*1)\n', f';\t({MARK}: the marine was only for two players: see below)\n')
        s.after('\tinMAC\tinSoldierDie,5\n', ''.join(
            f'inPlayer{g}\tequ\tinSoldier{g}\t\t; {MARK}\n' for g in ('Walk', 'Shoot', 'Hit', 'Die')))
        s.sub('\tinMAC\tinBaronOfHellDie,5\n', f'\tinMAC\tinBaronOfHellDie,4\t\t; {MARK}: J0 to M0\n')
        for name, n in (('HealthBonus', 4), ('ArmorBonus', 4), ('SoulSphere', 4), ('Invulnerable', 4), ('Invisible', 4),
                        ('ComputerMap', 4), ('LightGoggles', 2)):
            s.sub(f'\tinMAC\tin{name},{n}\n', f'\tinMAC\tin{name},1\t\t; {MARK}: was {n}\n')
        s.after('\tinMAC\tinPlasma,5\n', f'\tinMAC\tinBFGBall,1\t\t\t; {MARK}\n\tinMAC\tinBFGFlash,2\t\t\t; {MARK}\n\tinMAC\tinMissileFront,1\t\t; {MARK}\n')


def pickups():
    """Pickups stand still (one picture each, d1_art.py); those that glow still do."""
    with Src('objdata.a') as s:
        s.rx(r'^(\tdc\.w\t\(rlodfItem[^\n]*?)\|rlodfAnim[24]', r'\1', 7)
        for n in ('HealthBonus', 'ArmorBonus'):                 # these two only had the second picture: now they glow too
            s.rx(r'^(\tdc\.w\t\(rlodfItem\|rlodfItemCount)(\)[^\n]*' + n + ')', r'\1|rlodfGlow\2', 1)
    with Src('rltraceo2.a') as s:                               # an address only set for two players: the player's own object
        s.sub('\tmove\tr15,(<PTTRO2SPlayer)\t\t; Yes, Determine FlipWidth\n\tnop\n', '\tnop\n' * 4)      # (same length)


def shots():
    """The BFG's own ball and flash; rockets that come at the player show their nose."""
    with Src('objdata3.a') as s:
        i = s.t.index('\nmosBFG_MOVE\n')
        j = s.t.index('MISSILE STATE TABLE', i)
        part = s.t[i:j]
        for old, new in (('\tdc.b\t8\t\t\t\t; A1A5\n\tdc.b\t(inFireBall7+0)\n\tdc.b\t8\t\t\t\t; B1B5\n\tdc.b\t(inFireBall7+1)\n',
                          f'\tdc.b\t127\t\t\t\t; the ball ({MARK})\n\tdc.b\tinBFGBall\n'),
                         # the flash: flat, big, flat (each for longer than one drawn picture), then it is gone
                         ('\tdc.b\t6\t\t\t\t; C1\n\tdc.b\t(inFireBall7+2)\n\tdc.b\t6\t\t\t\t; D1\n\tdc.b\t(inFireBall7+3)\n',
                          f'\tdc.b\t7\t\t\t\t; {MARK}\n\tdc.b\t(inBFGFlash+0)\n'
                          '\tdc.b\t$81\n\tdc.w\t<_RLMABFGLow\n\tdc.b\t14\n\tdc.b\t(inBFGFlash+1)\n'
                          '\tdc.b\t$81\n\tdc.w\t<_RLMABFGHigh\n\tdc.b\t7\n\tdc.b\t(inBFGFlash+0)\n'),
                         ('(inFireBall7+4)', '(inBFGFlash+0)')):
            assert part.count(old) == 1, old
            part = part.replace(old, new)
        s.t = s.t[:i] + part + s.t[j:]
        i = s.t.index('\nmosMISSILE_MOVE\n') + 1
        j = s.t.index('\nmosMISSILE_DIE\n') + 1
        s.t = s.t[:j] + (s.t[i:j].replace('MISSILE_MOVE', 'MISSILEF_MOVE').replace('(inMissile+0)', 'inMissileFront')
                         .replace('; A5', f'; A1 ({MARK})')) + s.t[j:]
        s.sub('<_RLEAFight,<_RLEALaunchMissile', '<_RLEAFight,<_RLEALaunchMissile', 2)     # only the Cyberdemon fires them
    with Src('objdata2.a') as s:
        i = s.t.index(';\n;\t>>>   MISSILE   <<<\n')
        j = s.t.index(';\n;\t>>>   BFG   <<<\n')
        front = (s.t[i:j].replace('MISSILE   <<<', f'MISSILE, SEEN FROM THE FRONT ({MARK})   <<<')
                 .replace('modMissile', 'modMissileF').replace('MISSILE_MOVE', 'MISSILEF_MOVE'))
        assert front.count('MISSILEF_MOVE') == 2
        s.t = s.t[:j] + front + s.t[j:]
    with Src('rlmobjects2.a') as s:                                 # pictures stand on their bottom line
        s.before(';\n;\t>>>   BFG HAS EXPLODED -- REMOVE THE MOVEABLE RLOBJECT   <<<\n',
                 f';\n;\t>>>   BFG FLASH: THE BIG PICTURE\'S MIDDLE WHERE THE BALL\'S WAS ({MARK})   <<<\n;\n'
                 + ''.join(f'_RLMABFG{n}\n\tmove\tr0,#rloZ\n\tadd\trObj\n\tldw\t(r0)\n\tmove\tr1,#{LOWER}\n\t{op}\tr1\n\tsbk\n\tjmp\tr11\n\tnop\n'
                           for n, op in (('Low', 'sub'), ('High', 'add'))))
    with Src('rlenemies5.a') as s:
        s.sub('\tmove\tr0,#<modMissile\t\t\t; Birth a MISSILE\n', f'\tmove\tr0,#<modMissileF\t\t; Birth a MISSILE ({MARK}: from the front)\n')
        # a monster that lost its target in the same frame: the engine skipped only half of its entry in the attack
        # list, took a routine's address for a monster and the game could freeze
        s.sub('\tbeq\t_RLEA2000\t\t\t; NO!  CAN\'T ATTACK!\n', f'\tbeq\t_RLEA8200\t\t\t; NO!  CAN\'T ATTACK!  ({MARK}: skip its routine too)\n')


def sounds():
    with Src('rlmove7.a') as s:                                     # soul sphere to light goggles: the last eight items
        s.sub('\tmove\tr3,#itemup_eff\t\t\t; Make Item SoundEffect\n',
              f'\tmove\tr0,(<MVType)\t\t\t; Power-Up? ({MARK})\n\tiwt\tr1,#((_RLItemSoulSphere-_RLItemCode)/2)\n\tsub\tr1\n'
              f'\tmove\tr3,#{POWER_EFF}\n\tbcs\t_RM7XY8380\n\tnop\n\tmove\tr3,#itemup_eff\t\t\t; Make Item SoundEffect\n_RM7XY8380\n')
        s.before('\tdc.w\t<(_ISoulSphere)\t\t\t; SoulSphere\n', '_RLItemSoulSphere\n')
    with Src('rlweapons3.a') as s:
        shot = '\tmove\trSoundEffect,#%s\t\t; Sound Effect\n\tmove\trAmmoCount,#1\t\t\t\t; #Ammo to subtract\n\tmove\tr0,#24'
        s.sub(shot % 'firsht_eff', shot % PLASMA_EFF)
        s.sub('\tmove\trSoundEffect,#firsht_eff\t\t; Sound Effect\n\tmove\trAmmoCount,#40',
              f'\tmove\trSoundEffect,#0\t\t\t; No Sound Effect ({MARK}: wsBFG1 made it)\n\tmove\trAmmoCount,#40')
        s.sub('_RLFP1400\n\tlink\t#4\t\t\t\t; Make Sound Effect\n\tiwt\tr15,#<_RLPlayerSoundEffect\n'
              ';\tfrom\tr0\t\t\t\t; Update Ammo Amount\n\tsbk\n',
              '_RLFP1400\n;\tfrom\tr0\t\t\t\t; Update Ammo Amount\n\tsbk\n'
              f'\tmoves\trSoundEffect,rSoundEffect\t; Any Sound Effect? ({MARK})\n\tbeq\t_RLFP1600\n\tnop\n'
              '\tlink\t#4\t\t\t\t; Make Sound Effect\n\tiwt\tr15,#<_RLPlayerSoundEffect\n\tnop\n')
    with Src('rlweapons2.a') as s:                                  # the BFG's sound starts on the trigger
        s.before(';\n;\t* * * * * * *       READY CHAINSAW       * * * * * * *\n',
                 f';\n;\t* * * * * * *       BFG SOUND ({MARK})       * * * * * * *\n;\n_RLBFGSound\n'
                 f'\tmove\tr3,#{BFG_EFF}\t\t\t\t; Sound Effect\n\tiwt\tr15,#<_RLPlayerSoundEffect\n\tnop\n')
        s.rx(r'(\nwsBFG1\n\tdc\.w\t<)_RLWeaponNull\b', r'\1_RLBFGSound')
    with Src('rlsound3.a') as s:
        i = s.t.index('\nsxLostSoulDie\n')                          # skldth is the player's grunt; PC Doom: an explosion
        j = s.t.index('skldth_eff\n', i) + 11
        s.t = s.t[:i] + s.t[i:j].replace('skldth', 'firxpl') + s.t[j:]
    with Src('rlsound.a') as s:                                     # four sounds stream at a time, a fifth is dropped
        s.before(';\n;\t>>>   NO FREE TURBOSOUNDS!   <<<\n;\n',
                 f'\tcmp\t#{BFG_WAVE}\t\t\t\t; BFG or Power-Up (last waves)? Take the oldest sound\'s place ({MARK})\n'
                 '\tbcc\t_RIUSQ3500\n\tldx\tTSoundsI\n\tbra\t_RIUSQ5000\n_RIUSQ3500\n')
    with Src('rlsound3.a') as s:                                # the Demon dies with its own cry, as on the PC
        s.sub('sxTrooperDie\nsxDemonDie\n\tdc.b\t$80\t\t\t\t; Demon Die\n',
              f'sxDemonDie\t\t\t\t\t; {MARK}: was the Imp\'s\n\tdc.b\t$80\n\tdc.b\tsgtdth3_eff\n\tdc.b\t$d0\n\tdc.b\tsgtdth2_eff\n'
              '\tdc.b\t$ff\n\tdc.b\tsgtdth_eff\nsxTrooperDie\n\tdc.b\t$80\t\t\t\t; Trooper Die\n')


def strafing():
    """One variable carried either the turning or the strafing speed. Now it is always the turning speed; the Super FX
    side knows the strafing speed itself, so both work at once."""
    with Src('rlplayer.a') as s:
        s.sub("\tand\t#(pjSTRAFELEFT|pjSTRAFERIGHT)\t; STRAFE?\n\tbeq\tCJY2200\t\t\t\t; No\n"
              "\tldy\t#($03c0<<1)\t\t\t; Yes, Set Strafing Velocity\n\tsty\tITemp\n\tlda\tJOY1+1\n\tlsr\ta\n\tlsr\ta\n"
              "\tmode\t'A!'\n\tstz\tPlayerMouseX\n\tbra\tCJY2400\n\tmode\t'a'\nCJY2200\n"
              "\tlda\tPlayerJoy0\t\t\t; Previously STRAFING?\n\tand\t#(pjSTRAFELEFT|pjSTRAFERIGHT)\n"
              "\tbeq\tCJY2220\t\t\t\t; No\n\tmode\t'A!'\t\t\t\t; Yes, Clear Strafing Velocity\n"
              "\tstz\tPlayerMouseX\nCJY2220\n", f"\t\t\t\t\t; {MARK}, circle strafing: turn as if not strafing\n")
        s.sub("\tlda\tPlayerJoy\t\t\t; GSU JoyStick Bits\n\tand\t#(pjSTRAFELEFT|pjSTRAFERIGHT)\t; STRAFING While RUNNING?\n"
              "\tbeq\tCJY2650\t\t\t\t; No\n;\n;\t>>>   RUN AND STRAFE   <<<\n;\n"
              "\tpla\t\t\t\t\t; VELOCITY X *= 1.50\n\tsta\tPlayerMouseX\n\tcmp\t#$8000\n\tror\n\tclc\n"
              "\tadc\tPlayerMouseX\n\tbra\tCJY2950\n", f"\t\t\t\t\t; {MARK}, circle strafing: run and turn as if not strafing\n")
    with Src('rlplayer2.a') as s:
        s.sub('_RLP2500\n\tmove\tr6,(<(PlayerMouseX+RLGSUSNESXVarsO))\n',
              f'_RLP2500\n\tiwt\tr6,#($03c0<<1)\t\t\t; {MARK}, circle strafing: own speed (as before)\n'
              '\tmove\tr0,r9\n\tmove\tr1,#pjRUN\t\t\t; running: 1.5 times\n\tand\tr1\n\tbeq\t_RLP2600\n\tnop\n'
              '\tiwt\tr6,#(($03c0<<1)*3/2)\t\t; running\n_RLP2600\n')
        s.sub("\tadd\tr1\n\tbra\t_RLP4000\t\t\t; Don't Rotate while STRAFING!\n;\tfrom\tr0\n\tsbk\n",
              f'\tadd\tr1\n;\tfrom\tr0\n\tsbk\t\t\t\t\t; {MARK}: and rotate as well\n')


def light():
    """A surface's light is the low byte of its table's page and 0 means sky: keep the tables off page 0."""
    with Src('rlcolour.a') as s:
        s.after('ALIGN=$100\n', f'\tdcb.b\t256,0\t\t\t\t; {MARK}: never page 0 (= SKY)\n')


def sight_lines():
    """8 KB of room: the table of the view's two edges for 1024 angles is only sines and cosines put together."""
    with Src('sightray.a') as s:
        i, j = s.t.index('SightRayTable\n', s.t.index('SECTION\tSIGHTRAY')), s.t.index('SlopeYInvTable\n', s.t.index('SECTION\tSIGHTRAY'))
        s.t = s.t[:i] + s.t[j:]
        s.sub('\tpublic\tSightRayTable\n', '')
    with Src('rlbsp.a') as s:
        i, j = s.t.index('\tibt\tr0,#^SightRayTable'), s.t.index(';\n\tmove\tr0,#<(EMBSP+2)\t\t\t; Bank of EM Data')
        s.t = s.t[:i] + f"""	ibt	r0,#^SinTable			; {MARK}: worked out (d1_engine.py)
	romb
	move	r0,(<ViewAngle)			; Get ViewAngle
	lsr
	lsr
	lsr
	lsr
	lsr					; >>5
	lsr					; Remove lowest bit
	add	r0
	iwt	r1,#<SinTable
	to	r14
	add	r1
	iwt	r6,#$4380			; 8640*2
	getb					; R4 = Sine
	inc	r14
	to	r4
	getbh
	iwt	r1,#((256*2)-1)
	with	r14
	add	r1
	getb					; R1 = Cosine
	inc	r14
	to	r1
	getbh
	from	r4
	fmult					; R0 = Sine * 8640
	from	r1
	to	rSightLeftX			; Cosine * 8192
	asr
	with	rSightLeftX
	asr
	from	rSightLeftX
	to	rSightRightX
	add	r0
	with	rSightRightX
	add	r0
	with	rSightLeftX
	sub	r0
	from	r1
	fmult					; R0 = Cosine * 8640
	from	r4
	to	rSightLeftY			; Sine * 8192
	asr
	with	rSightLeftY
	asr
	from	rSightLeftY
	to	rSightRightY
	sub	r0
	with	rSightRightY
	sub	r0
	with	rSightLeftY
	add	r0
""" + s.t[j:]


def one_player():
    """The levels still list the starts and things of games with more players; the engine reads and skips them all."""
    before = after = 0
    rage = open(os.path.join(d1.FX, 'HD/source/rage.i'), encoding='latin-1').read()
    for f in glob.glob(os.path.join(d1.FX, 'HD2/REALITY2/LEVELS/E?M?/OBJECTS')):
        if not re.search(rf'^use{os.path.basename(os.path.dirname(f))}\t+var\t1', rage, re.M):
            continue                                            # not on the cartridge
        b, out, k = open(f, 'rb').read(), b'', 0
        while k < len(b):                                       # flags, type, x, y (angle: starts and teleport spots only)
            assert k + 6 <= len(b), f
            n = 8 if b[k + 1] <= 5 else 6
            if not b[k] & 0x10:                                 # rlpfMultiPlayer
                out += b[k:k + n]
            k += n
        open(f, 'wb').write(out)
        before, after = before + len(b), after + len(out)
    print(f'things for more players: {before - after} bytes out of the levels')


def quick_taps():
    """The pad is read at every refresh of the screen, but the game gets one of these readings for each picture drawn:
    with few pictures a second a short tap got lost. Keep taps of the buttons (not of the directions, L and R)."""
    with Src('rlram1.a') as s:
        s.before(';\n;\t* * * * * * *       END OF RAM1 VARIABLES',
                 f'JOYTapped\t\tds.w\t1\t\t; {MARK}: Buttons tapped since the last Picture\nJOYBefore\t\tds.w\t1\t\t; {MARK}\n')
    with Src('rlplayer.a') as s:
        s.sub('\tbcc\tRJY2340\t\t\t\t; Nothing Connected!\n\tbra\tRJY2900\n', f"""	bcc	RJY2340				; Nothing Connected!
	sta	JOY1Stat			; {MARK}: note Taps
	stx	JOY1
	mode	'A!'
	txa
	eor	JOYBefore
	stx	JOYBefore
	and	JOYBefore
	and	#$f0c0				; B, Y, Select, Start, A, X
	tsb	JOYTapped
	rts
	mode	'a'
""")
        s.sub('\tlda\tJOY1\t\t\t\t; JOY1 ORIGINAL\n\tand\t#~(pjFORWARD',
              f'\tlda\tJOY1\t\t\t\t; JOY1 ORIGINAL\n\tora\tJOYTapped\t\t\t; {MARK}\n\tstz\tJOYTapped\n\tand\t#~(pjFORWARD')


def main():
    for step in (pictures, pickups, shots, sounds, strafing, light, sight_lines, one_player,
                 quick_taps):
        step()


if __name__ == '__main__':
    main()
