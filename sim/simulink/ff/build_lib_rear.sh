#!/bin/zsh
# The CURRENT companion sources (30 Nov, three rear fixes), copied and built unpatched with the flags of sim/deploy_sil/build.sh.
set -e
H="${0:A:h}"; RT="$H/../../.."; B="$1"; mkdir -p "$B/fw" "$H/lib"
cp -R "$RT/firmware/include" "$B/fw/"; cp -R "$RT/firmware/src" "$B/fw/"; cp "$RT"/sim/deploy_sil/fcsil* "$B/"
cd "$B"; C=fw/src/companion
/usr/bin/clang++ -std=gnu++17 -O2 -fPIC -shared -mmacosx-version-min=13.3 -DPURSUIT_HOST_BUILD -Wall -Wextra \
  -install_name "$H/lib/libfcsil_rear.dylib" -I. -Ifw/include -Ifw/src fcsil_companion.cpp fcsil_betaflight.cpp \
  $C/companion.cpp $C/estimator.cpp $C/link_policy.cpp $C/source_arbiter.cpp $C/uart_frame.cpp \
  $C/status_light.cpp $C/fc_link.cpp $C/msp.cpp $C/shield.cpp $C/tof.cpp fw/src/alt_hold.cpp -o "$H/lib/libfcsil_rear.dylib"
md5 -q "$H/lib/libfcsil_rear.dylib"
