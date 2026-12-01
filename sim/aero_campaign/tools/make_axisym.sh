#!/bin/zsh
# Generate the axisymmetric ground- and ceiling-effect cases (lip duct and open rotor), two meshes each.
# Lip duct: exit-to-floor 0.25, 0.5, 1, 2 D (exit 11.6 mm below the blade plane) and lip-top-to-ceiling 0.25, 0.5, 1 D
# (lip top 3.5 mm above it). Open rotor: blade plane 0.25, 0.5, 1, 2 D above the floor (the Cheeseman-Bennett height).
cd "${0:A:h}/.."
D=50.8; T=0.2828
for res in 1 1.5; do
  tag=r${res/./}
  r=$([ "$res" = "1" ] && echo 1 || echo 2)
  python3 tools/gen_wedge.py ax_d_free_$tag --duct --res $res --thrust $T --ranks $r
  python3 tools/gen_wedge.py ax_o_free_$tag --res $res --thrust $T --ranks $r --iters 3000
  for h in 025 050 100 200; do
    f=$(python3 -c "print(round(11.6 + $D*int('$h')/100, 3))")
    python3 tools/gen_wedge.py ax_d_floor_h${h}_$tag --duct --floor $f --res $res --thrust $T --ranks $r
    z=$(python3 -c "print(round($D*int('$h')/100, 3))")
    python3 tools/gen_wedge.py ax_o_floor_z${h}_$tag --floor $z --res $res --thrust $T --ranks $r --iters 3000
  done
  for c in 025 050 100; do
    cc=$(python3 -c "print(round(3.5 + $D*int('$c')/100, 3))")
    python3 tools/gen_wedge.py ax_d_ceil_c${c}_$tag --duct --ceiling $cc --res $res --thrust $T --ranks $r
  done
done
