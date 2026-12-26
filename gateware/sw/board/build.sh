#!/bin/bash
# build.sh - rabbit_io for both boards, static, into build/out. Uses the Arm compilers that come with Vitis, or the ones named in CC_ZCU102 and CC_BRAIN1.
set -uo pipefail
cd "$(dirname "$0")"; OUT=../../../build/out; mkdir -p $OUT
try() { # name, compilers to try
    local n=$1; shift
    for cc in "$@"; do [ -x "$(command -v "$cc")" ] && "$cc" -O2 -Wall -Wextra -static -o $OUT/rabbit_io_$n rabbit_io.c -lm 2>$OUT/cc.log && { rm -f $OUT/cc.log; echo "$n: $(file -b $OUT/rabbit_io_$n | cut -c1-90)"; echo "   by $cc"; return; }; done
    echo "$n: no compiler worked"; cat $OUT/cc.log; return 1
}
V=$HOME/Downloads/Xilinx/Vitis
try zcu102 ${CC_ZCU102:-} aarch64-linux-gnu-gcc $V/*/gnu/aarch64/lin/aarch64-linux/bin/aarch64-linux-gnu-gcc; A=$?
try brain1 ${CC_BRAIN1:-} arm-linux-gnueabihf-gcc $V/*/gnu/aarch32/lin/gcc-arm-linux-gnueabi/bin/arm-linux-gnueabihf-gcc; exit $((A + $?))
