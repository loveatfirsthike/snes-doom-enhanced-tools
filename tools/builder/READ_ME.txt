SNES DOOM ENHANCED BUILDER
==========================

Makes an improved version of the 1995 Super Nintendo game "Doom" on your own PC, with all of its
22 levels: pictures on floors and ceilings, Sharp View, circle strafing, cheats and level select,
the BFG's and the plasma rifle's own sounds, and many fixes. The full list is in
files\CHANGES.md.

No game is included. You need Windows 10 or 11 (64-bit), and:

  1. DOOM2.WAD, version 1.9 (14,943,400 bytes), from the original PC game Doom II. The BFG's
     shot, the nose of the Cyberdemon's rocket and three sounds come from it.
  2. The DOOM-FX engine: press Download in the builder. The game is built from this source code,
     so your old SNES ROM is not needed.


HOW TO USE IT
-------------

  1. Unpack the whole zip into a folder of its own, for example C:\DoomSNES.
  2. Start "SNES Doom Enhanced Builder".
  3. Drop DOOM2.WAD on the window, and press Download.
  4. Press Build. It takes one to two minutes.

The ROM appears in the ROMs folder. Play it in an accurate emulator such as Mesen. It has not been
tested on a real SNES yet.

In the game, the pause menu has three new lines: Floors, Sharp View and Cheats. Sharp View is a
good deal slower, so it starts switched off. To circle around a monster, hold a strafe button and
the opposite direction.

Windows may warn that the program is from an unknown publisher: it isn't signed, because a
signature costs money. The source code of everything is in the "files" folder and on
https://github.com/loveatfirsthike/snes-doom-enhanced-tools


IF SOMETHING GOES WRONG
-----------------------

  - "Not the 1.9 version": you have another edition, such as the 2024 re-release. Look for the
    original DOOM2.WAD with 14,943,400 bytes.
  - A build stops: the message names the log file. Please add it to an issue on GitHub, but never
    add a WAD or a ROM.
  - To start over, delete the "Doom II", "build", "fx" and "DOOM-FX-master" folders in "files".


Please don't share the ROM you build: it contains id Software's and other people's work.
Free, unofficial and not for sale. License: GNU GPL v3 (see the Licenses folder).
