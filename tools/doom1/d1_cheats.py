"""Pause menu: Sharp View and Cheats added. Cheats: God mode, Health, Give weapons, Give keys, Level select (all levels
of the cartridge, one column for each episode; left and right change the column).

The art is made of the game's own big red letters; the level list uses Doom's small font. The code is our Doom II
cartridges' (heretic_cheats_asm.py), with the level list changed to three columns.
"""
import os
import re

import numpy as np
from PIL import Image

import d1
from d1 import MARK, Src
import doom2_cheats as dc
import heretic_cheats_asm as ca
import heretic_menus as hm
from heretic_hud import read_iff_rgb

ART = os.path.join(d1.BASE, 'HD2/REALITY2/ART')
dc.FART, dc.WAD = ART, d1.WAD
ca.BACKUP, ca.MARK = os.path.join(d1.ROOT, 'build', 'asm_backup'), f'{MARK} cheat'
ROWS = 14                                                       # tile rows of a menu
TOP = 54                                                        # skull cursor: top of the line + 54
MAIN = ['Restart Level', 'New Game', 'Sharp View: O', 'Floors: O', 'Music: O', 'Sounds: O', 'Cheats']
MAIN_X, CHEAT_X = 61, 40
line = lambda k: (2, 17)[k] if k < 2 else 16 * k - 1         # noqa: E731  (switches: one above a tile row)
CHEAT = [(24, 'God mode: O'), (39, 'Health'), (54, 'Give weapons'), (69, 'Give keys'), (84, 'Level select')]
COLUMN, PITCH, LEVEL_Y = (28, 96, 164), 13, 5


def levels():
    rage = open(os.path.join(d1.FX, 'HD/source/rage.i'), encoding='latin-1').read()
    return [[9 * (e - 1) + m - 1 for m in range(1, 10) if re.search(rf'^useE{e}M{m}\t+var\t1', rage, re.M)] for e in (1, 2, 3)]


def switch(f, canvas, x, y, text):
    """'Name: O' with the O's ink ending on a tile, where the game puts the n or ff. The tile column."""
    word, o = text.split(': ')
    end = f.draw(canvas, x, y, word + ':')
    left = end - f.gap + f.space
    right = (left + f.g[o][2] + 8) // 8 * 8                     # the O's last column + 1 (outline included)
    f.draw(canvas, right - 1 - f.g[o][2], y, o)
    return right // 8


def art():
    f = dc.BigFont()
    g, left, wide = f.g['E']                                    # there is no F: an E without its lowest bar
    g = g.copy()
    g[5:, 10:] = 0
    g[7:, 7:] = 0
    g[7:11, :7] = f.g['L'][0][3:7, :7]
    g[11] = 0
    g[11, 4:6] = 42
    f.g['F'] = g, left, wide
    im, idx, _ = read_iff_rgb(os.path.join(ART, 'MainMenu'))
    cmap, old = list(im.cmap), dc.TOGGLE_OLD
    main = np.zeros((ROWS * 8, idx.shape[1]), int)
    main[96:112, 224:256] = idx[old:old + 16, :32]              # the n and ff cells: tile rows 9-10 -> 12-13, at the right edge
    cheat, col = main.copy(), {}
    for i, text in enumerate(MAIN):
        y = line(i)
        if i == 0:
            main[:15] = idx[:15]                                # as it is (there is no other R to cut out)
        elif text.endswith(': O'):
            col[text] = switch(f, main, MAIN_X, y, text)
        else:
            f.draw(main, MAIN_X, y, text)
    f.draw(cheat, (216 - f.width('Cheats')) // 2, 0, 'Cheats')
    for y, text in CHEAT:
        if text.endswith(': O'):
            col[text] = switch(f, cheat, CHEAT_X, y - 1, text)
        else:
            f.draw(cheat, CHEAT_X, y - 1, text)
    sg = dc.small_font(cmap, {int(v) for g, _, _ in f.g.values() for v in np.unique(g) if v})
    level, pos, names = np.zeros_like(main), [], []
    for e, slots in enumerate(levels()):
        for i, s in enumerate(slots):
            names.append(f'E{e + 1}M{s % 9 + 1}')
            pos.append((COLUMN[e], LEVEL_Y + PITCH * i))
            dc.draw_small(level, sg, *pos[-1], names[-1])
    out = os.path.join(d1.FX, 'HD2/REALITY2/ART')
    rgb = []
    for name, px in (('MainMenu', main), ('CheatMenu', cheat), ('LevelMenu', level)):
        hm.write_iff(os.path.join(out, name), im, px, cmap)
        rgb.append(np.array([cmap[v] for v in px.reshape(-1)], np.uint8).reshape(px.shape + (3,))[:, :256])
    Image.fromarray(np.concatenate(rgb)).resize((512, ROWS * 48), 0).save(os.path.join(d1.ROOT, 'build', 'menus.png'))
    return col, pos, names


def settings():
    """Where the settings live: saved ones in RAM1, copies for the Super FX in RAM7."""
    with Src('rlram1.a') as s:
        s.after('_SkillLevel\t\tds.w\t1\t\t; 0=Easy,1=Med,2=Hrd,3=UltVio,4=Ngtmre\n',
                f'_CheatGod\t\tds.w\t1\t\t; {MARK} cheat: God Mode (-1 = on)\n'
                f'_CheatNoClip\t\tds.w\t1\t\t; {MARK} cheat (-1 = on)\n_SharpOn\t\tds.w\t1\t\t; {MARK}: 216 Columns (-1 = on)\n'
                f'_FloorsOn\t\tds.w\t1\t\t; {MARK}: Floors with Pictures (-1 = on)\n')
    with Src('rlram7.a') as s:
        # at the very end: the HD program (recomp) knows the places of the others
        s.before(';\n;\t* * * * * * *       RAM7 SHORT PAGE VARIABLES END',
                f'CheatGod\t\tds.w\t1\t\t; {MARK}: copy of _CheatGod\nCheatNoClip\t\tds.w\t1\t\t; {MARK}: copy of _CheatNoClip\n'
                f'FloorsOn\t\tds.w\t1\t\t; {MARK}: copy of _FloorsOn\n')
        s.before('\n\nRAM7BEnd\n', f'''
RLPassX			ds.w	1				; {MARK}, Sharp View (d1_hires.py): first Column of this Strip
RLThirdX		ds.w	1				; {MARK}: first Column of this Third of the Screen
RLSum			ds.w	1				; {MARK}: Columns of all its Segments
RLSumLimit		ds.w	1				; {MARK}: more of them don't fit
''')
    copy = '\tlda\t>_CheatGod\t\t\t; ' + MARK + ' cheats -> GSU\n\tsta\t>CheatGod\n\tlda\t>_CheatNoClip\n\tsta\t>CheatNoClip\n\tlda\t>_FloorsOn\n\tsta\t>FloorsOn\n'
    with Src('vars.a') as s:
        s.after('\tsta\t_MusicOn\n', f'\tstz\t_CheatGod\t\t\t; {MARK}\n\tstz\t_CheatNoClip\n\tstz\t_SharpOn\n\tlda\t#-1\n\tsta\t_FloorsOn\n')
        s.after('\tlda\t_SkillLevel\t\t\t; Player\'s Skill Level\n\tsta\tSkillLevel\n', copy)
    with Src('rlplayer.a') as s:
        s.after('\tsta\tLightGoggles\n', copy)


def no_clip():
    with Src('rlmove4.a') as s:
        t = open(dc.__file__, encoding='utf-8').read()
        t = t[t.index("s.before(';\\n;\\t* * * * * * *       CHECK MOVEMENT AGAINST LINELIST"):t.index('        s.save()\n\n\ndef patch_asm')]
        before = s.before

        class Two:
            def before(self, anchor, text, _):
                before(anchor, text)
        exec(re.sub(r'^            ', '', t, flags=re.M), {'s': Two()})


def code(col, pos, names):
    p = dict(level_pos=pos, toggle={'MUSIC: O': col['Music: O'], 'SOUNDS: O': col['Sounds: O'], 'GOD MODE: O': col['God mode: O']})
    ca.patch(d1.FX, p, names)
    main_rows = ca.hdmatm('RLMainMenuHDMATM', 12, 'MAIN MENU'), ca.hdmatm('RLMainMenuHDMATM', ROWS, 'MAIN MENU')
    slots = [s for c in levels() for s in c]
    with Src('rlmenus.a') as m:
        m.sub(*main_rows)
        m.sub('(MenuDeCompBuffer+(12*32*2)', '(MenuDeCompBuffer+(12*32*2)+56', 2)
        m.sub('(MenuDeCompBuffer+(13*32*2)', '(MenuDeCompBuffer+(13*32*2)+56', 2)
        # main menu: seven lines, 16 apart
        i, j = m.t.index('\n_RLMainMenuData\n') + 1, m.t.index('\n_RLSkillMenuData\n')
        a, b = m.t.index('\tdc.b\t5\t\t\t\t\t; #Items', i), m.t.index(';\n\tdc.w\t(pjWEAPON)', i)
        assert b < j
        x, lines = 64, []
        row = lambda k: f'({line(k) + TOP}<<8)+{x}'      # noqa: E731
        for k, (what, label, var) in enumerate((('_RLMMCReStartLevel', '', ''), ('_RLMMCNewGame', '', ''),
                                                ('_RLMenuToggle', 'Sharp', 'Sharp View: O'),
                                                ('_RLMenuToggle', 'Floors', 'Floors: O'), ('_RLMenuToggle', 'Music', 'Music: O'),
                                                ('_RLMenuToggle', 'Sounds', 'Sounds: O'), ('_RLMMCCheats', '', ''))):
            lines.append(f'\tdc.w\t<({what}-1)\n')
            lines.append(f'_RLMainMenu{label}Data\n\tdc.w\t\t_{label}On,(({2 * k}*32)+{col[var]}),{row(k)}\n' if label else
                         f'\tdc.w\t\t0,0,{row(k)}\n')
        m.t = m.t[:a] + f'\tdc.b\t{len(MAIN)}\t\t\t\t\t; #Items ({MARK})\n' + ''.join(lines) + m.t[b:]
        m.after('_RLMMCInit\n', '\tldy\t#(_RLMainMenuSharpData-_RLMainMenuData)\t ; Sharp View On/Off\n\tjsr\t_RLMenuToggle2\n'
                '\tldy\t#(_RLMainMenuFloorsData-_RLMainMenuData)\t ; Floors On/Off\n\tjsr\t_RLMenuToggle2\n')
        m.sub('_RLCMCMainMenu\n\tlda\t#4\n', f'_RLCMCMainMenu\n\tlda\t#{len(MAIN) - 1}\n')
        # cheats: five lines and one without text
        m.sub('\tora\t#(wtbFist|wtbPistol|wtbShotGun|wtbChainSaw|wtbChainGun)\n',
              '\tora\t#(wtbFist|wtbPistol|wtbShotGun|wtbChainSaw|wtbChainGun|wtbRocket|wtbPlasma|wtbBFG)\n')
        m.t = m.t.replace('; Staff/Wand/Crossbow/Gauntlets/Claw', '; all eight weapons').replace('; Bag of Holding', '; BackPack')
        i = m.t.index('_RLCheatMenuData\n\tdc.l')
        a, b = m.t.index('\tdc.b\t4\t\t\t\t\t; #Items', i), m.t.index(';\n\tdc.w\t0\t\t\t\t\t; MenuKeys Terminator', i)
        at = [f'({y + TOP}<<8)+{CHEAT_X + 3}' for y in [y for y, _ in CHEAT] + [99]]
        m.t = m.t[:a] + f'\tdc.b\t6\t\t\t\t\t; #Items\n\tdc.w\t<(_RLMenuToggle-1)\n_RLCheatMenuGodData\n\tdc.w\t\t_CheatGod,((3*32)+{col["God mode: O"]}),{at[0]}\n' + \
            ''.join(f'\tdc.w\t<(_RLCMC{n}-1)\n\tdc.w\t\t0,0,{c}\n' for n, c in zip(('Health', 'Arms', 'Keys', 'LevelMenu', 'NoClip'), at[1:])) + m.t[b:]
        m.before(';\n;\t>>>   LEVEL SELECT MENU   <<<\n',
                 ";\n;\t>>>   ALL KEYS   <<<\n;\n\tmode\t'AX'\n_RLCMCKeys\n\tmode\t'a!'\n\tlda\t>PlayerKeys\t\t\t; cards and skulls\n"
                 "\tora\t#%00111111\n\tsta\t>PlayerKeys\n\tmode\t'A!'\n\tsec\t\t\t\t\t; EXIT MENUS\n\trts\n"
                 ";\n\tmode\t'AX'\n_RLCMCNoClip\n\tlda\t>_CheatNoClip\n\teor\t#$ffff\n\tsta\t>_CheatNoClip\n\tclc\n\trts\n")
        # level select: menu line -> level, and the line to the left and to the right
        m.sub('_RLLMCBack\n\tlda\t#3\n', '_RLLMCBack\n\tlda\t#4\n')
        m.sub('\tdc.w\t(joyLEFT),<(_RLLMCColumn-1)\t\t; Other Column\n\tdc.w\t(joyRIGHT),<(_RLLMCColumn-1)\n',
              '\tdc.w\t(joyLEFT),<(_RLLMCLeft-1)\t\t; Other Episode\n\tdc.w\t(joyRIGHT),<(_RLLMCRight-1)\n')
        cols, first = levels(), [0]
        for c in cols:
            first.append(first[-1] + len(c))
        step = lambda d: [first[(e + d) % 3] + min(i, len(cols[(e + d) % 3]) - 1) for e in range(3) for i in range(len(cols[e]))]   # noqa: E731
        table = lambda n, v: f'{n}\n' + ''.join('\tdc.b\t' + ','.join(map(str, v[k:k + 12])) + '\n' for k in range(0, len(v), 12))   # noqa: E731
        a, b = m.t.index('_RLLMCInit\n'), m.t.index(';\n;\t>>>   LEVEL SELECT: BACK TO CHEATS')
        m.t = m.t[:a] + (f"_RLLMCInit\n\tldx\t#{len(slots) - 1}\n_RLLMCI200\n\tlda\t>_RLLevelSlots,x\n\tand\t#$00ff\n\tcmp\tLevel\n"
                         "\tbeq\t_RLLMCI400\n\tdex\n\tbne\t_RLLMCI200\n_RLLMCI400\n\tstx\tMenuItem\n\trts\n") + m.t[b:]
        a, b = m.t.index('_RLLMCColumn\n'), m.t.index(';\n;\t>>>   LEVEL SELECT: START LEVEL')
        m.t = m.t[:a] + ("_RLLMCLeft\n\tldx\tMenuItem\n\tlda\t>_RLLevelLeft,x\n\tbra\t_RLLMCColumn\n\tmode\t'AX'\n_RLLMCRight\n\tldx\tMenuItem\n"
                         "\tlda\t>_RLLevelRight,x\n_RLLMCColumn\n\tand\t#$00ff\n\tsta\tMenuItem\n\tclc\t\t\t\t\t; STAY IN MENU\n\trts\n" +
                         table('_RLLevelSlots', slots) + table('_RLLevelLeft', step(-1)) + table('_RLLevelRight', step(1)) +
                         '\tdcb.b\t(_RLLevelSlots-*)&1,0\n' * 0) + m.t[b:]
        m.sub('_RLLMCLevel\n\tlda\tMenuItem\t\t\t; Level Slot\n', '_RLLMCLevel\n\tldx\tMenuItem\n\tlda\t>_RLLevelSlots,x\t\t; Level Slot\n\tand\t#$00ff\n')


def main():
    settings()
    no_clip()
    code(*art())


if __name__ == '__main__':
    main()
