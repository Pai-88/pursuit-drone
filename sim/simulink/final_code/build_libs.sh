#!/bin/zsh
# build_libs.sh SCRATCH PRE_FW: two companion libraries, flags of sim/deploy_sil/build.sh.
#  lib/libfcsil_pre.dylib  29 Nov code: firmware/ as on disk with shield.*, tof.*, pursuit_link.h from PRE_FW (src_pre/)
#  lib/libfcsil_now.dylib  firmware/ as on disk (copied first)
# firmware/ and sim/deploy_sil are read only.
set -e
H="${0:A:h}"; RT="$H/../../.."; B="$1"
for v in pre now; do
  D=$B/$v; rm -rf $D; mkdir -p $D/fw; cp -R $RT/firmware/include $D/fw/; mkdir -p $D/fw/src; cp -R $RT/firmware/src/companion $D/fw/src/
  cp $RT/firmware/src/alt_hold.* $D/fw/src/; cp $RT/sim/deploy_sil/fcsil* $D/
  if [ $v = pre ]; then cp $H/src_pre/{shield,tof}.* $D/fw/src/companion/; cp $H/src_pre/pursuit_link.h $D/fw/include/; fi
  cd $D; C=fw/src/companion
  /usr/bin/clang++ -std=gnu++17 -O2 -fPIC -shared -mmacosx-version-min=13.3 -DPURSUIT_HOST_BUILD -Wall -Wextra \
    -install_name "$H/lib/libfcsil_$v.dylib" -I. -Ifw/include -Ifw/src fcsil_companion.cpp fcsil_betaflight.cpp \
    $C/companion.cpp $C/estimator.cpp $C/link_policy.cpp $C/source_arbiter.cpp $C/uart_frame.cpp \
    $C/status_light.cpp $C/fc_link.cpp $C/msp.cpp $C/shield.cpp $C/tof.cpp fw/src/alt_hold.cpp -o "$H/lib/libfcsil_$v.dylib"
  echo $v $(md5 -q "$H/lib/libfcsil_$v.dylib")
done
