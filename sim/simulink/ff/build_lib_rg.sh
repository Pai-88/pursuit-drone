#!/bin/zsh
# Trial companion library: a COPY of firmware/src/companion with two run-time switches (cfg[17] follow clamp in deg,
# cfg[19] guaranteed front range m, cfg[20] shield a, cfg[21] shield T (0: as compiled). cfg[18] = 1 takes the shield's FRONT speed cap away). firmware/ and sim/deploy_sil/ are read only. At cfg 12, 0 it is the stock code.
set -e
H="${0:A:h}"; RT="$H/../../.."; B="$1"          # $1: build folder (scratch)
rm -rf "$B"; mkdir -p "$B/fw" "$H/lib"; cp -R "$RT/firmware/include" "$B/fw/include"; cp -R "$RT/firmware/src" "$B/fw/src"
cp "$RT/sim/deploy_sil/fcsil.h" "$RT/sim/deploy_sil/fcsil_companion.cpp" "$RT/sim/deploy_sil/fcsil_betaflight.cpp" "$B/"
python3 - "$B" <<'P'
import sys, pathlib
b = pathlib.Path(sys.argv[1])
def sub(f, a, c):
    p = b / f; s = p.read_text(); assert s.count(a) == 1, (f, a, s.count(a)); p.write_text(s.replace(a, c))
sub('fw/src/companion/shield.h', 'float max_angle_deg    = 12.0f;', 'float front_cap_off = 0.0f;\n    float max_angle_deg    = 12.0f;')
sub('fw/src/companion/shield.cpp', 'const float v_f = sector_limit(c, f, false);', 'const float v_f = c.front_cap_off > 0.5f ? 99.0f : sector_limit(c, f, false);')
sub('fw/src/companion/tof.h', 'uint16_t tof_guard_mm(const TofConfig &c, bool corner, float ambient_kcps);', 'extern float ff_guard_mm;\nuint16_t tof_guard_mm(const TofConfig &c, bool corner, float ambient_kcps);')
sub('fw/src/companion/tof.cpp', 'uint16_t tof_guard_mm(const TofConfig &c, bool corner, float amb)\n{', 'float ff_guard_mm = 0.0f;\nuint16_t tof_guard_mm(const TofConfig &c, bool corner, float amb)\n{\n    if (ff_guard_mm > 0.0f) return (uint16_t)ff_guard_mm;')
sub('fcsil_companion.cpp', '    return c;\n}\n\nHarness *make_harness', '    if (cfg[17] > 0.0) { c.max_cmd_angle_deg = (float)cfg[17]; c.shield.max_angle_deg = (float)cfg[17]; }\n    c.shield.front_cap_off = (float)cfg[18];\n    ff_guard_mm = (float)cfg[19] * 1000.0f;\n    if (cfg[20] > 0.0) c.shield.a_ms2 = (float)cfg[20];\n    if (cfg[21] > 0.0) c.shield.T_s = (float)cfg[21];\n    return c;\n}\n\nHarness *make_harness')
P
cd "$B"; C=fw/src/companion
/usr/bin/clang++ -std=gnu++17 -O2 -fPIC -shared -mmacosx-version-min=13.3 -DPURSUIT_HOST_BUILD -Wall -Wextra \
  -install_name "$H/lib/libfcsil_rg.dylib" -I. -Ifw/include -Ifw/src fcsil_companion.cpp fcsil_betaflight.cpp \
  $C/companion.cpp $C/estimator.cpp $C/link_policy.cpp $C/source_arbiter.cpp $C/uart_frame.cpp \
  $C/status_light.cpp $C/fc_link.cpp $C/msp.cpp $C/shield.cpp $C/tof.cpp fw/src/alt_hold.cpp -o "$H/lib/libfcsil_rg.dylib"
md5 -q "$H/lib/libfcsil_rg.dylib"
