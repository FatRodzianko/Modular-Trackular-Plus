#!/bin/bash
# Build the planted-bug images (tools/emu/plants/README.md), in WSL:
#   bash tools/emu/plants/build_plants.sh [plant ...] [--jobs N]
# Plants: sdram_ctor sdram_data sdram_bss junk_count junk_flag stack (default: all).
# A fresh tree in ~/mt-plants from this worktree (stale objects from an old tree hid fixes before), with
# mtPlant.cpp in core/mods and a call to mtPlantMain() after mods::update() in TrackerImpl::update. Each
# plant is the same tree with a new mtPlantConfig.h, so only mtPlant.cpp builds again. The images go to
# build/emu/plant_<name>.axf.
set -e
# MT_WT: the worktree, when this runs from a CR-stripped copy (a checkout on Windows has CRLF .sh files)
WT="${MT_WT:-$(cd "$(dirname "$0")/../../.." && pwd)}"
HERE="$WT/tools/emu/plants"
JOBS=2
PLANTS=()
while [ $# -gt 0 ]; do
  case "$1" in
    --jobs) JOBS="$2"; shift 2 ;;
    *) PLANTS+=("$1"); shift ;;
  esac
done
[ ${#PLANTS[@]} -eq 0 ] && PLANTS=(sdram_ctor sdram_data sdram_bss junk_count junk_flag stack)
export PATH="$HOME/agt/10.3/bin:$PATH"
T="$HOME/agt/10.3/bin/arm-none-eabi-"
D="$HOME/mt-plants"
rm -rf "$D"
mkdir -p "$D"
rsync -rlpD --delete --exclude .git --exclude '/build' --exclude 'build-PLUS' --exclude 'build-MINI' \
      --exclude 'build-ORIGINAL' --exclude '/core/mods/synths/psyn/build' --exclude '/synth-plugin-sdk/build' \
      --exclude '/core/mods/tests/build' --exclude '/.claude' --exclude '/platforms/imx/build-*' "$WT/" "$D/"
find "$D" -name '*.sh' -exec sed -i 's/\r$//' {} +
cp "$HERE/mtPlant.cpp" "$D/core/mods/mtPlant.cpp"
# the call, in the main loop after the mods' own work
grep -q 'mods::update();' "$D/core/source/Tracker.cpp"
sed -i 's/^\(\s*\)mods::update();/\1mods::update();\n\1mtPlantMain(); \/\/ planted bug/' "$D/core/source/Tracker.cpp"
sed -i '0,/^#include "mods.h"/s//void mtPlantMain();\n#include "mods.h"/' "$D/core/source/Tracker.cpp"
grep -c 'mtPlantMain' "$D/core/source/Tracker.cpp"
mkdir -p "$WT/build/emu"
cd "$D"
for p in "${PLANTS[@]}"; do
  P=$(echo "$p" | tr a-z A-Z)
  printf '#pragma once\n#define MT_PLANT_%s 1\n' "$P" > core/mods/mtPlantConfig.h
  touch core/mods/mtPlant.cpp
  echo "== $p"
  nice -n 10 make plus NPROC="$JOBS" TOOLCHAIN="$T" EDITION_NAME=MT > "$D/build_$p.log" 2>&1 || {
    grep -n "error" "$D/build_$p.log" | head -20; tail -20 "$D/build_$p.log"; exit 1; }
  cp platforms/imx/build-PLUS/TrackerPlus.axf "$WT/build/emu/plant_$p.axf"
  echo "built plant_$p.axf"
done
