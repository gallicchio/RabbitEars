#!/bin/bash
# The README's two pictures of the board, drawn by KiCad: tools/board_pictures.sh  (after gen/board.py). Parts without a 3D model show their bare pads.
# The SMA jack, soldered on by hand, is drawn in a copy of the board (build/pictures): the board file that was ordered stays as it is.
cd "$(dirname "$0")/.." || exit 1
K=${KICAD:-$HOME/.local/kicad10/AppDir/AppRun}
C=build/pictures/RabbitEars.kicad_pcb
mkdir -p build/pictures && cp hardware/RabbitEars.kicad_pro build/pictures/ || exit 1
python3 - hardware/RabbitEars.kicad_pcb $C <<'P' || exit 1
import re
import sys
# KiCad's own model of the Amphenol 132289, without its washer and nut. Its origin lies 2.54 mm behind the board's front edge, ours on it
JACK = '''\t\t(model "${KICAD10_3DMODEL_DIR}/Connector_Coaxial.3dshapes/SMA_Amphenol_132289_EdgeMount.step"
\t\t\t(offset (xyz -2.54 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))
'''
s, n = re.subn(r'(\n\t\(footprint "RabbitEars:SMA_Amphenol_132289"\n.*?\n)(\t\)\n)', lambda m: m[1] + JACK + m[2], open(sys.argv[1], encoding="utf-8").read(), flags=re.S)
assert n == 1, "the jack was found %d times" % n
open(sys.argv[2], "w", encoding="utf-8").write(s)
P
O=${O:-docs/images}
for s in top bottom; do
    nice "$K" kicad-cli pcb render --side $s --width 2560 --height 480 --zoom 3.64 --background transparent --quality basic -o build/pictures/$s.png $C > /dev/null || exit 1
done
python3 - $O <<'P'                                                      # the empty margins off: KiCad centres the board, not the board with its jack
import sys
from PIL import Image
for s in ("top", "bottom"):
    p = Image.open("build/pictures/%s.png" % s)
    b = p.getchannel("A").getbbox()
    assert b[0] > 0 and b[1] > 0 and b[2] < p.width and b[3] < p.height, "the %s is cut off: a smaller --zoom" % s
    p.crop(b).save("%s/board_%s.png" % (sys.argv[1], s), optimize=True)
P
