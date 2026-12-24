#!/bin/bash
# build.sh - the simulator, into build/sim (git ignores it). Needs verilator and g++.   gateware/sim/build.sh
set -euo pipefail
cd "$(dirname "$0")"; ROOT=$(cd ../.. && pwd); OUT=$ROOT/build/sim; mkdir -p "$OUT"
command -v verilator >/dev/null || PATH=$PATH:${OSS_CAD:-$HOME/mudd/133electronics/icepi-zero-dac-adc/tools/oss-cad-suite/bin}
python3 "$ROOT/gen/circuit.py" >"$OUT/circuit.log"
python3 prepare.py "$OUT"
python3 "$ROOT/tools/identity.py" SIM1 261224 >/dev/null && cp "$ROOT/build/identity_SIM1.bin" "$OUT/identity.bin"
cp ../patterns/5/sincos.mem "$OUT/"; cp ../patterns/5/ddc.mem "$OUT/ddc5.mem"; cp ../patterns/2.5/ddc.mem "$OUT/ddc25.mem"
one() { # name, words a chip, IF period in words, code address bits, table
    verilator --cc --build -j 4 -O3 --x-assign fast --x-initial fast --no-timing --threads 1 --prefix "$1" --Mdir "$OUT/$1" -Wno-fatal -Wno-WIDTH -Wno-PROCASSINIT -Wno-MULTIDRIVEN \
        -GWPC=$2 -GIFP=$3 -GCODE_AW=$4 -GTABLE="\"$5\"" -GHOLD=12500 -GFREQ_LOG2=12 -GSTAT_LOG2=12 -CFLAGS "-O3 -march=native" -y ../rtl ../rtl/cdc.v ../rtl/re_core.v --top-module re_core >"$OUT/$1.log" 2>&1 || { tail -30 "$OUT/$1.log"; exit 1; }
}
one Vcore5 8 4 13 ddc5.mem & one Vcore25 4 2 12 ddc25.mem & wait %1 && wait %2
V=$(verilator --getenv VERILATOR_ROOT)
g++ -std=c++17 -O3 -march=native -ffast-math -fno-finite-math-only -DSIMULATED -Wall -Wextra -Wno-unused-parameter -isystem "$V/include" -isystem "$V/include/vltstd" -isystem "$OUT/Vcore5" -isystem "$OUT/Vcore25" rsim.cpp \
    "$OUT/Vcore5/libVcore5.a" "$OUT/Vcore25/libVcore25.a" "$OUT/Vcore5/libverilated.a" -lpthread -o "$OUT/rsim"
echo "built $OUT/rsim"
