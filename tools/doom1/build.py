#!/usr/bin/env python3
"""Build the enhanced SNES Doom, without an Amiga. Run from the folder that holds tools/:

  py tools/doom1/build.py                 -> build/SNES Doom Enhanced.sfc
  py tools/doom1/build.py -o my.sfc

Needs the DOOM-FX source and DOOM2.WAD (see d1.py for the places).
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import d1  # noqa: E402
import amiga  # noqa: E402
import d1_both  # noqa: E402


class StepError(Exception):
    pass


def build(rom, say=print):
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith('PYTHON')}
    env.update(PYTHONHASHSEED='0', PYTHONDONTWRITEBYTECODE='1', PYTHONIOENCODING='utf-8')            # same ROM every time
    os.makedirs(os.path.join(d1.ROOT, 'build'), exist_ok=True)
    log = open(os.path.join(d1.ROOT, 'build', 'build.log'), 'w', encoding='utf-8')

    def py(*jobs):
        """Scripts that don't depend on each other run side by side."""
        ps = [(s, subprocess.Popen([sys.executable, '-s', os.path.join(d1.HERE, s + '.py')], env=env, cwd=d1.ROOT, stdout=subprocess.PIPE,
                                   stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                   creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))) for s in jobs]
        bad = None
        for s, p in ps:
            out = p.communicate()[0].decode('utf-8', 'replace').replace('\r', '').strip()
            log.write(f'> {s}\n{out}\n')
            log.flush()
            if p.returncode:
                bad = bad or StepError(f'{s} stopped:\n{out[-2000:]}')
        if bad:
            raise bad

    for p, what in ((d1.WAD, 'DOOM2.WAD'), (os.path.join(d1.BASE, 'HD', 'source'), 'the DOOM-FX source')):
        if not os.path.exists(p):
            raise StepError(f'{what} is missing: {p}')
    say('Setting up the engine')
    d1.tree()
    py('d1_engine')
    say('Floors, pictures, sounds and menus')
    py('d1_cheats', 'd1_art', 'd1_sfx', 'd1_both', 'd1_floors')
    m = amiga.Amiga(d1.FX)
    m.sounds()
    m.each(('MainMenu', 'CheatMenu', 'LevelMenu'), m.picture)
    say('Packing the data')
    py('d1_tight')
    say('Putting the cartridge together')
    log.write(str(d1_both.link(m)) + '\n')
    shutil.copyfile(f'{m.fx}/HD/compbi/RL5934.sfc', rom)
    sec = open(f'{m.fx}/HD/compbi/RL.SEC', encoding='latin-1').read()
    used = sum(int(s, 16) for a, s in re.findall(r'^ *\S+ \$(80[01][0-9A-F]{5}) \$[0-9A-F]{8} \$([0-9A-F]{8})', sec, re.M))
    log.write(f'free on the cartridge: {0x200000 - used} bytes\n')
    return rom


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('-o', '--rom', default=os.path.join('build', 'SNES Doom Enhanced.sfc'))
    ap.add_argument('--fresh', action='store_true', help='(it always starts from an untouched copy of the source)')
    a, t = ap.parse_args(), time.time()

    def say(s):
        print(f'[{time.time() - t:5.0f} s] {s}', flush=True)
    try:
        say('Done: ' + build(os.path.abspath(a.rom), say))
    except (StepError, amiga.ToolError) as e:
        sys.exit(f'== {e}')


if __name__ == '__main__':
    main()
