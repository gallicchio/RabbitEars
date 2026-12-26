#!/bin/bash
# run.sh brain1|zcu102 [picoseconds of delay ...] - the board's top with Vivado's model of its transceivers (tb_board.v). The board's build must have made the cores first:
# gateware/brain1/build.tcl, or gateware/zcu102/build.tcl with or without "standin". Several delays run side by side.
# DEFS="EARLY NOHOLD" TAG=_x: other conditions of tb_board.v, in a folder of their own.
# DEFS="HALF=1" TAG=_low: the ZCU102's lower two cages. FROM=build/other: the transceiver core of a build in another folder (whole path).
set -euo pipefail
B=$1; shift; HERE=$(cd "$(dirname "$0")" && pwd); GW=$HERE/../..; ROOT=$(cd "$GW/.." && pwd); X=${VIVADO:-$HOME/Downloads/Xilinx/Vivado/2024.1}
if [ "$B" = brain1 ]; then IP=${FROM:-$ROOT/build/brain1}/rabbit_brain1.gen/sources_1/ip/gtp_core; P=2.5; DEF=(); SRC=$(find "$IP" -name '*.v' ! -name '*stub*' ! -name '*netlist*')
else P=5; DEF=(-d ZCU102); IP=$ROOT/build/zcu102; [ -d "$IP" ] || IP=$ROOT/build/zcu102_standin; IP=${FROM:-$IP}/rabbit_zcu102.gen/sources_1/ip/gth_core; SRC=$(find "$IP/sim" "$IP/hdl" -name '*.v'); fi
for D in "${@:-3170}"; do (
    W=$ROOT/build/xsim_${B}_$D${TAG:-}; mkdir -p "$W"; cd "$W"; cp "$GW"/patterns/$P/{code,ddc,sincos}.mem .
    # copies of the core with the long waits of its reset logic cut short
    rm -rf src; python3 "$HERE/shorten.py" src $SRC
    { "$X/bin/xvlog" -sv "${DEF[@]}" $(printf -- '-d %s ' ${DEFS:-_NONE}) -d DELAY="$D" -i "$IP/hdl" src/*.v "$GW"/rtl/*.v "$GW/$B/${B}_top.v" "$HERE/ps_wrapper.v" "$HERE/tb_board.v" "$X/data/verilog/src/glbl.v" &&
      "$X/bin/xelab" -mt 2 -L unisims_ver -L secureip -timescale 1ps/1ps tb_board glbl -s tb && "$X/bin/xsim" tb -R; } > log.txt 2>&1 || true
    echo "== $B, $D ps between the lanes"; grep -E '^(ok|FAIL|ID|[0-9]+ errors|ERROR)' log.txt || tail -n 5 log.txt ) & done; wait
