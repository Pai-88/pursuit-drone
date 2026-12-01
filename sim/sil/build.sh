#!/bin/zsh
# Build the SIL library from the firmware's own sources (same flags as the native test env).
set -e
cd "${0:A:h}"
FW=../../firmware
c++ -std=gnu++17 -O2 -fPIC -shared -DPURSUIT_HOST_BUILD -Wall -Wextra \
  -I$FW/include -I$FW/src \
  sil_api.cpp $FW/src/control_law.cpp $FW/src/pid.cpp $FW/src/alt_hold.cpp $FW/src/mixer.cpp \
  $FW/src/madgwick.cpp $FW/src/flight_state.cpp $FW/src/battery.cpp \
  -o libsil.dylib
echo built libsil.dylib
