# SNES Doom Enhanced: build tools

Tools that make an improved version of the 1995 Super Nintendo cartridge *Doom*, on your own PC:

- **Textured floors and ceilings**, with flowing nukage, water, lava and blood
- **Sharp View**: twice the detail from left to right
- **Circle strafing**: turn and strafe at the same time
- **Cheats and a level select** for all 22 levels
- **BFG & plasma rifle proper sfx**, the BFG's own shot, and many fixes

Floors and Sharp View can be switched in the pause menu. Everything else plays as it did in 1995, on the same Super FX 2
chip and the same *Reality Engine* by Randy Linden, who released its source as
[DOOM-FX](https://github.com/RandalLinden/DOOM-FX).

[CHANGES.md](CHANGES.md) lists every change and why it was made. [CREDITS.md](CREDITS.md) names the people this stands on.

> **No game is included, and none will be.** There is no ROM, WAD, or picture or sound from a game in this repository, and please don't ask
> for them in the issues.

## Just want to play? Use the Builder

1. Download **SNES-Doom-Enhanced-Builder.zip** from the
   [Releases](https://github.com/loveatfirsthike/snes-doom-enhanced-tools/releases) and unpack it into a folder of its own.
2. Start **SNES Doom Enhanced Builder** and drop your own `DOOM2.WAD` on its window.
3. Press **Download** for the DOOM-FX engine, then **Build**. It takes one to two minutes.

The ROM appears in the `ROMs` folder. You need Windows 10 or 11 (64-bit), and
[Mesen](https://www.mesen.ca/) or another accurate emulator with Super FX 2 support to play. It has not been tested on a
real SNES yet.

### Why DOOM2.WAD, and not my SNES cartridge?

The cartridge is built from its source code, which the engine download brings along, so a copy of the old ROM would not help.
A few things the 1995 cartridge never had come from `DOOM2.WAD`: the BFG's ball, the nose of the
Cyberdemon's rocket, and three sounds (plasma rifle, BFG, power-up). It has to be the original PC version 1.9.

## Building without the Builder

| What | Where it goes in this folder |
|---|---|
| **Doom II**: the original PC `DOOM2.WAD`, version 1.9 (14,943,400 bytes, MD5 `30e3c2d0350b67bfbf47271970b74b2f`) | `Doom II/DOOM2.WAD` |
| **[SunlitSpace542's DOOM-FX fork](https://github.com/Sunlitspace542/DOOM-FX)**, commit `bc5ff3e` ([zip](https://github.com/Sunlitspace542/DOOM-FX/archive/bc5ff3e33838e7c39fb16ca82fdac4c8a8620f58.zip)) | `DOOM-FX-master/DOOM-FX-master_community_fork/` (so that `HD/`, `HD2/`, `HD3/` and `ACCESS/` are directly inside) |
| **Python 3.11 or newer**, with `py -m pip install numpy scipy pillow` | |
| A C compiler, once: [MSYS2](https://www.msys2.org/) MinGW-w64 | |

```sh
gcc -O2 -static -o tools/amirun/amirun.exe tools/amirun/amirun.c -lm
py tools/doom1/build.py
```

The ROM appears as `build/SNES Doom Enhanced.sfc`. With the files above it is the same every time:
MD5 `642c753664bbc4b9b1fdac141559804b`. `py tools/builder/package.py` makes the Builder's zip.

DOOM-FX only builds with its original Amiga tools. `tools/amirun/amirun.c` runs them directly on Windows: a small 68000
processor and the few AmigaDOS calls they need.

## Playing

| | |
|---|---|
| Controls, difficulty, status bar | as in SNES Doom |
| Circle strafing | hold a strafe button and the opposite direction |
| Floors and ceilings | pause, then **Floors: On/Off** |
| Sharp View | pause, then **Sharp View: On/Off**. The picture is twice as fine and a good deal slower. A good fit for emulators that can overclock the Super FX chip |
| Cheats | pause, then **Cheats**: God Mode, health, weapons, keys, level select |

There are no saves: use the level select to carry on where you left off.

## How it works

`tools/doom1/build.py` copies the engine, changes the copy (`d1_*.py`), and links the cartridge. Each script starts with a
description. The untouched download is never changed. `tools/doom2/` and `tools/heretic/` are parts shared with
[Doom II for the SNES](https://github.com/loveatfirsthike/doom2-snes-tools) and
[Heretic SNES](https://github.com/loveatfirsthike/heretic-snes).

## License

The tools are released under the [GNU GPL v3](LICENSE), the license of DOOM-FX. Game data is not covered and not included; it
belongs to id Software. This is an unofficial, non-commercial fan project. **Please don't share the ROM you build**: it
contains id Software's and other people's work.
