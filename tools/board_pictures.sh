#!/bin/bash
# The README's two pictures of the board, drawn by KiCad: tools/board_pictures.sh  (after gen/board.py). Parts without a 3D model show their bare pads.
cd "$(dirname "$0")/.." || exit 1
K=${KICAD:-$HOME/.local/kicad10/AppDir/AppRun}
for s in top bottom; do
    nice "$K" kicad-cli pcb render --side $s --width 1800 --height 380 --zoom 4.6 --background transparent --quality basic -o docs/images/board_$s.png hardware/RabbitEars.kicad_pcb > /dev/null || exit 1
done
