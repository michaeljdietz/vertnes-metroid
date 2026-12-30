#!/bin/sh
# compare.sh OLD_CORE.so NEW_CORE.so GAME.nes : same random buttons in both cores, compares every picture and all sound (4 seeds, 6,000 frames)
# RUN="qemu-arm-static -L /usr/arm-linux-gnueabihf" HOST=arm-build-of-corehost for the Pi builds on a PC
H=${HOST:-$(dirname "$0")/../../build/corehost}; bad=0
for s in 1 2 3 4; do
  a=$(SEED=$s $RUN $H "$1" "$3" 6000 0 2>/dev/null); b=$(SEED=$s $RUN $H "$2" "$3" 6000 0 2>/dev/null)
  if [ -n "$a" ] && [ "$a" = "$b" ]; then echo "seed $s: same"; else echo "seed $s: DIFFERENT"; bad=1; fi
done; exit $bad
