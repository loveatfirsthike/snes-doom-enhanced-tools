"""SNES Doom, improved: paths, the working tree and small helpers.

DOOM-FX-master/DOOM-FX-master_community_fork/   the untouched DOOM-FX source (or base/); never changed
Doom II/DOOM2.WAD                               your own copy, version 1.9
fx/                                             the working tree: a copy of the source that the scripts in this folder
                                                patch, made anew for every build
"""
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
TOOLS = os.path.dirname(HERE)
FX = os.path.join(ROOT, 'fx')
BASE = next((p for p in (os.path.join(ROOT, 'base'),) if os.path.isdir(p)), os.path.join(ROOT, 'DOOM-FX-master', 'DOOM-FX-master_community_fork'))
WAD = next((p for p in (os.path.join(r, 'Doom II', 'DOOM2.WAD') for r in (ROOT, os.path.dirname(ROOT))) if os.path.exists(p)),
           os.path.join(ROOT, 'Doom II', 'DOOM2.WAD'))          # the BFG ball, rocket, plasma, BFG and power-up sounds
MARK = 'FX+'
sys.path[:0] = [os.path.join(TOOLS, d) for d in ('heretic', 'doom2', 'amirun', 'doom1')]


def tree():
    """A fresh working tree (files that are the same stay as they are)."""
    want = set()
    for d, _, files in os.walk(BASE):
        r = os.path.relpath(d, BASE)
        if r != '.' and r.split(os.sep)[0] not in ('ACCESS', 'HD', 'HD2', 'HD3'):
            continue
        os.makedirs(os.path.join(FX, r), exist_ok=True)
        for f in files:
            a, b = os.path.join(d, f), os.path.join(FX, r, f)
            want.add(os.path.normcase(b))
            data = open(a, 'rb').read()
            if not os.path.exists(b) or os.path.getsize(b) != len(data) or open(b, 'rb').read() != data:
                shutil.copyfile(a, b)
    for d, _, files in os.walk(FX):
        if os.path.relpath(d, FX).split(os.sep)[0] == 'RLOBJ':
            continue
        for f in files:
            if os.path.normcase(os.path.join(d, f)) not in want:
                os.remove(os.path.join(d, f))


class Src:
    """One source file of the working tree; every edit must find its place exactly once."""

    def __init__(self, name):
        self.path = os.path.join(FX, 'HD', 'source', name)
        raw = open(self.path, 'rb').read().decode('latin-1')
        self.crlf, self.t, self.name = '\r\n' in raw, raw.replace('\r\n', '\n'), name

    def __enter__(self):
        return self

    def __exit__(self, kind, *_):
        if kind is None:
            open(self.path, 'wb').write((self.t.replace('\n', '\r\n') if self.crlf else self.t).encode('latin-1'))

    def sub(self, old, new, n=1):
        assert self.t.count(old) == n, (self.name, self.t.count(old), old)
        self.t = self.t.replace(old, new)

    def after(self, anchor, text):
        self.sub(anchor, anchor + text)

    def before(self, anchor, text):
        self.sub(anchor, text + anchor)

    def rx(self, pattern, new, n=1):
        self.t, k = re.subn(pattern, new, self.t, flags=re.M)
        assert k == n, (self.name, k, pattern)
