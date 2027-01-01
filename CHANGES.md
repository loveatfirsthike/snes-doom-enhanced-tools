# What is different from the 1995 cartridge

The levels, monsters, weapons, damage and music are those of the original. This is everything that was changed, and why.

## What you see

| Change | Why | What it does |
|---|---|---|
| **Textured floors and ceilings** | The engine fills them with plain colours | 29 kinds of floor share 10 pictures, each in its own colours. *Floors* in the pause menu switches them off. They cost between 1 and 13 % of the speed, depending on the place |
| **Nukage, water, lava and blood flow** | The same pictures, moved a little with every frame | You can tell a pool from a floor at a glance |
| **Sharp View** | The engine works out walls in full pixels, then halves that and draws every column two pixels wide | *Sharp View* in the pause menu draws all 216 columns. It is a good deal slower, so it starts switched off |
| **The BFG has its own shot** | It fired the plasma rifle's ball | One large green ball, with a flash of its own when it hits |
| **The Cyberdemon's rocket shows its nose** when it flies towards you | It was drawn from behind | You can see it coming |
| **Barons of Hell fall down for good** | The engine's death table starts one picture too early, so the corpse was never shown | The corpse is shown, as the source's own comments intend |
| **Pickups are one steady picture** | The blinking ones took up two or more | Room for the rest of this list. Health and armor bonuses pulse gently |
| **Our own splash screen** ("Enhanced by Channel 3 Labs") in place of the Williams logo | To tell this version from the original | Sculptured Software, Williams, Randy Linden and id Software are credited on it |
| **Cleaner menu letters**, touched up by hand | The new words are put together from the menu's own letters, and some brought a bit of their neighbour along | No stray dots in *Cheats*, *Floors* and *Sharp View* |

## What you hear

| Change | Why | What it does |
|---|---|---|
| **The plasma rifle, the BFG and the big power-ups have their own sounds** | They borrowed other sounds | The sounds you know from the PC |
| **Lost Souls explode when they die** | The sound named after a Lost Soul's death is the player's own "oof" | The fireball explosion, as in PC Doom |
| **The Demon has its own death cry** | The recording was in the source but never played | It plays |

## How it plays

| Change | Why | What it does |
|---|---|---|
| **Circle strafing**: turn and strafe at the same time | The engine kept the turning and the strafing speed in the same place, so strafing stopped you from turning | Hold a strafe button and the opposite direction to circle around a monster. Walking, turning and strafing on their own feel the same as before |
| **Quick taps count** | A button pressed and let go between two frames was lost | Fire, use, weapon change and START react to every tap |
| **Cheats** in the pause menu: God Mode, health, all weapons, all keys, level select | The cartridge has no saves or passwords | All 22 levels are within reach at any time |

## Taken out

| What | Why |
|---|---|
| The player's own figure | Only a second player could see it |
| Things placed only for multiplayer games | They were in the level data, but never appeared |
| One Baron picture and one idle sound | The game never showed or played them |

## Under the hood

| Change | Why |
|---|---|
| **The table of sight lines is worked out while playing** | It took 8 KB, and it is only sines and cosines put together |
| **Block maps, screens and pictures packed tighter** | They unpack to the same bytes. The cartridge stays at 2 MB with about 2.7 KB to spare |
| **The Super FX program is on the cartridge twice**, once for each view | It nearly fills a bank of its own, so both versions keep every routine at the same address |
| **Strips that don't fit the engine's work lists are drawn in two halves** | With twice the columns, the lists ran into each other on stairs and the game froze |
