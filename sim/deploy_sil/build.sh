#!/bin/zsh
# Build libfcsil.dylib: the companion's own sources (firmware/src/companion, the same flags as the native test env in
# firmware/platformio.ini) plus the two C Caller entry points. Everything in firmware/src/companion except the files a
# host cannot compile (main_companion.cpp, led_strip_rmt.cpp, tof_hw.cpp). Apple's clang, so the library uses the
# system C++ runtime that MATLAB uses.
set -e
cd "${0:A:h}"
FW=../../firmware
C=$FW/src/companion
/usr/bin/clang++ -std=gnu++17 -O2 -fPIC -shared -mmacosx-version-min=13.3 -DPURSUIT_HOST_BUILD -Wall -Wextra \
  -install_name "${0:A:h}/libfcsil.dylib" \
  -I. -I$FW/include -I$FW/src \
  fcsil_companion.cpp fcsil_betaflight.cpp \
  $C/companion.cpp $C/estimator.cpp $C/link_policy.cpp $C/source_arbiter.cpp $C/uart_frame.cpp \
  $C/status_light.cpp $C/fc_link.cpp $C/msp.cpp $C/shield.cpp $C/tof.cpp $FW/src/alt_hold.cpp \
  -o libfcsil.dylib
echo built libfcsil.dylib
