#!/bin/sh
# One package per call: frozen install, build, pack into packs/. Usage: pack.sh <checkout dir under build/>
B="${WCAT_REAL_R1_DIR:?}/build"
D=$B/$1
export LEFTHOOK=0
cd "$D" || exit 3
pnpm install --frozen-lockfile > "$D.install.log" 2>&1 || { echo "exit-$1 install $?"; exit 1; }
pnpm run build > "$D.build.log" 2>&1 || { echo "exit-$1 build $?"; exit 1; }
pnpm pack --pack-destination "$B/packs" > "$D.pack.log" 2>&1 || { echo "exit-$1 pack $?"; exit 1; }
echo "exit-$1 0"
