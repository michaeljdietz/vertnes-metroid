#!/bin/sh
# build.sh FCEUMM_DIR OUT.so : fceumm at the commit in fceumm-commit.txt, with fceumm.patch applied. Old test core, see README.
set -e
D=$(cd "$(dirname "$0")" && pwd); case "$2" in /*) OUT=$2;; *) OUT=$PWD/$2;; esac; NVO=${TMPDIR:-/tmp}/nv_standin.o; export OUT NVO
cd "$1"; make -k -j2 >/dev/null 2>&1 || true
cc -O2 -fPIC -w -Isrc -Isrc/drivers/libretro/libretro-common/include -Isrc/drivers/libretro -D__LIBRETRO__ -DPATH_MAX=1024 -DFRONTEND_SUPPORTS_RGB888 -DHAVE_HDPACK -c "$D/nv_standin.c" -o "$NVO"
sh "$D/link.sh"
