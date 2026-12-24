# Ordering RabbitEars' shell

Two milled aluminium parts and a handful of small ones for each module. **Nothing is ordered until Jason
says so, and nothing of this has been built or tried in a cage yet:** order one pair first.

![the shell](shell.png)

## The two milled parts

At [jlccnc.com](https://jlccnc.com) (or any milling service: the files are ordinary). One line for each part;
upload the 3D file and the drawing of the same name.

| Part | 3D file | Drawing | Threads |
|---|---|---|---|
| Cover | `RabbitEars-cover.step` | `RabbitEars-cover.pdf` | **no** |
| Tray | `RabbitEars-tray.step` | `RabbitEars-tray.pdf` | **yes**: 2 x M2, 4.5 mm deep |

| Setting | Choose | Why |
|---|---|---|
| Process, material | CNC milling, aluminium 6061 | 6 g for both together (computed) |
| Surface | **as machined**; no anodising, no bead blasting | an anodised face insulates: the shell must touch the cage, for heat and as a shield |
| Tolerance | the ordinary one, ISO 2768 class m | the sizes are chosen so that the parts fit at that class (`shell.py` checks it) |
| Remark | "Thin walls are wanted: 0.8 mm, 0.65 at the two rear skirts" | below the shop's recommended 0.8, above its least, 0.5 |

What the shop's own pages say, read on 2026-12-24: walls of 0.8 mm recommended and 0.5 the least; inner corners of depth / 10 + 0.5 mm
(ours: 1.5 mm at 7.7 deep); 3D files as STEP; one part in a file; threads need the box ticked and a drawing; ISO 2768 class m where nothing is asked.
**They do not say in words that M2 is offered.** If the shop refuses it, have the two holes left at 1.6 mm and cut the threads with a hand tap: aluminium,
4.5 mm deep, a minute each.

## The small parts, for each module

| What | Number | Note |
|---|---|---|
| Screw M2 x 5, pan head, steel | 2 | cover to tray; M2 x 4 also holds |
| Washer and nut of the jack | 1 each | come with the Amphenol 132289 |
| Thermal pad 0.5 mm, 3 x 3 mm, 3 W/mK or better | 1 | on the tray's raised block, under the power amplifier |

## Putting it together

1. Break the board out of its panel and sand both long sides flush: the shell leaves 0.15 mm beside it. Solder the jack to the board (the 0.57 mm shims under its lower legs: the jack is made for a thicker board).
2. Lay the pad on the tray's raised block. Drop the board in from above, the jack into the open slot of the front wall.
3. Washer and nut on the jack, finger tight and an eighth of a turn. The nut holds the jack to the wall, so that the antenna pulls on metal and not on solder.
4. Set the cover on 2.2 mm to the rear of its place, so that the tray's two tabs come up through its notches; push it forward; two screws.
5. **To take the module out of its cage:** push a strip 0.5 to 0.6 mm thick and at most 6 mm wide (a feeler gauge's leaf) 2 mm in under the module's front, and
   pull. That frees the latch by the SFP agreement's dimensions; it has not been tried.

## Making the files again

```
python3 gen/board.py                                      # writes build/floorplan.json, where each part lies
freecadcmd mech/shell.py                                  # the STEP files, and every check of fit
~/.local/micromamba/envs/em/bin/python mech/drawing.py    # the two PDF drawings
~/.local/micromamba/envs/em/bin/python mech/picture.py    # the picture above
```
