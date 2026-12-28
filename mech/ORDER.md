# Ordering RabbitEars' shell

Two milled aluminium parts and a handful of small ones for each module. **Nothing of this has been built or tried in a cage yet.** Jason
orders it himself, one or two pairs (Prompt 5, 2026-12-24). Two let both ends of a first link run at power; if the latch does not fit, both are wrong.

![the shell](shell.png)

## Which way to make it

**Milled aluminium, after a trial in printed resin.** The shell has 0.15 mm of room on each side in the tightest cage, and the latch, the pad's seat and the screws hang on +-0.05 mm.

| Way | Holds | For this shell |
|---|---|---|
| **CNC milling, 6061** | +-0.05 mm where the drawing asks; walls 0.8 mm recommended, about 0.5 in good conditions [JLCCNC] | **the real one,** for 1 to some tens of pairs |
| Resin print (SLA) | +-0.2 mm, walls 0.5 to 0.8 mm for small parts [JLC3DP] | **a trial of the fit and the latch in an empty cage,** before the metal is paid for. Resin carries no heat and shields nothing: never run a module in it |
| Metal print (SLM) | +-0.3 mm, walls 1.5 mm at this size, a rough skin [JLC3DP] | no: too thick, too coarse, and every fit would have to be milled afterwards |
| Zinc die casting, as in bought modules | what the trade uses | only for thousands: it needs a mould. No shop was found that sells empty shells singly, and none would have our jack's front |

The trial: both STEP files to a resin printer, one pair, no threads (cut M2 by hand or hold it with tape). Into an empty cage, host's power off: does it go in, click, hold a gentle pull and come out with the strip (step 7 below)? If the latch is wrong, the post is one number in
`mech/shell.py`. Then order the metal.

The makers' pages were read on 2026-12-28: [JLCCNC's milling](https://jlccnc.com/capabilities/cnc-machining-service), [thin walls](https://jlccnc.com/blog/thin-wall-cnc-machining), [JLC3DP's limits](https://jlc3dp.com/help/article/212-3D-Printing-Design-Guideline).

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
| Tolerance | **"tightest tolerance" +-0.05 mm**, with the drawing attached | it applies only to the sizes that the drawing marks in red, 7 on the cover and 8 on the tray (three of them need only +-0.1); everything else is made to the ordinary ISO 2768 class m, at which the parts fit (`shell.py` checks it) |
| Remark, cover | "Thin walls are wanted: 0.75 mm, 0.6 at the two rear skirts and over the front pocket, their lower edges 0.2 between chamfer and inside" | below the shop's recommended 0.8, above its least, 0.5 |
| Remark, tray | "Do not break the edge of the small latch post under the floor" | the shop breaks every outer edge by about 0.2 mm unless told, and the post is 0.45 high |

What the shop's own pages say, read on 2026-12-24: walls of 0.8 mm recommended and 0.5 the least; inner corners of depth / 10 + 0.5 mm
(ours: 1.5 mm at 7.7 deep); 3D files as STEP; one part in a file; threads need the box ticked and a drawing; ISO 2768 class m where nothing is asked; a tighter
tolerance only where the drawing shows it.
**They do not say in words that M2 is offered.** If the shop refuses it, have the two holes left at 1.6 mm and cut the threads with a hand tap: aluminium,
4.5 mm deep, a minute each.

## The small parts, for each module

What of these, and of the measuring gear, is still to be bought, with numbers for all four modules: `~/pcbs/BUY_FOR_LAB.md`, one list for all projects.

| What | Number | Note |
|---|---|---|
| Screw M2 x 5, pan head, steel | 2 | cover to tray; M2 x 4 also holds |
| Shim, brass or copper strip, 0.5 to 0.6 x 1.0 x 4.7 mm | 2 | under the jack's two lower legs: the jack is made for a 1.57 mm board, ours is 1.0 |
| Washer and nut of the jack | 1 each | come with the Amphenol 132289 |
| Thermal pad **1.0 mm** thick, 2.7 x 3 mm, 3 W/mK or better, soft (Shore 00 50 or less) | 1 | on the tray's raised block, under the power amplifier |

## Putting it together

1. **Try the first shell empty, before a board goes near it.** Cover on tray, front edges flush, two screws. Into a spare cage and out ten times: it must click, hold a firm pull
   by the nose, and come free as in step 7. The latch is a post cut from the tray, 0.45 mm high, and it is the least certain part of the shell. Only then order more.
2. Break the board out of its panel and sand both long sides flush: the shell leaves 0.2 mm beside it. Solder the jack to the board by hand, a shim between each lower leg and the
   board, its flange square against the board's end.
3. Lay the pad on the tray's raised block. Drop the board in from above, the jack into the open slot of the front wall.
4. Washer and nut on the jack, finger tight and an eighth of a turn. **Two tools:** hold the jack's flange from above with pliers while the nut turns, and later hold the nut while an antenna or a cable is screwed on. Otherwise the board takes the twist. The nut holds the jack to the wall, so that the antenna pulls on metal and not on solder.
5. Set the cover on about 2.2 mm to the rear of its place, so that the tray's two tabs come up through its notches, and push it forward **until its front edge meets the washer**.
   That is its place: the latch depends on it. Hold it there.
6. Two screws.
7. **To take the module out of its cage:** push a strip 0.5 to 0.6 mm thick and at most 6 mm wide (a feeler gauge's leaf) 2 mm in under the module's front, and
   pull. That frees the latch by the SFP agreement's dimensions; it has not been tried.

The shell joins the module's signal ground to the host's cage, and so to its chassis. That is usual in an SFP with a metal shell, and it means that an antenna mast wired to the
jack is wired to the host's chassis too.

## Making the files again

```
python3 gen/board.py                                      # writes build/floorplan.json, where each part lies
freecadcmd mech/shell.py                                  # the STEP files, and every check of fit
~/.local/micromamba/envs/em/bin/python mech/drawing.py    # the two PDF drawings
~/.local/micromamba/envs/em/bin/python mech/picture.py    # the picture above
```
