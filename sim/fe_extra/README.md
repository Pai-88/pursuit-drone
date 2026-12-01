# PURSUIT-1 frame: drop to failure and fatigue of the arms

Prediction only. Finite-element study of the printed PLA frame (`cad/frame_b/out/frame_only.step`, 23.57 g in the mesh)
carrying the whole aircraft (110.2 g): drop impacts in four attitudes and the fatigue of the motor arms. Design-record
note: `docs/record/notes/drop_fatigue.md`. Figures: `docs/record/fig/drop_*` and `fat_*` (MATLAB, vector PDF and 300 dpi
PNG). The static and modal study this builds on is `sim/fe` (read, never written: its mesh, deck and result-reading
code are imported from there).

## Run

Tools: gmsh and CalculiX 2.23 from the FreeCAD bundle, Python 3 with numpy and scipy, MATLAB R2026a.

    cd sim/fe_extra
    ./run_all.sh          # about 1 h 30 on two threads
    ./run_all.sh post     # re-read the solver output, rebuild the JSON and the figures

CalculiX runs on two threads (`OMP_NUM_THREADS=2`) and MATLAB on two (`maxNumCompThreads(2)`). The mesh is the reference
setting of sim/fe, 0.3 to 1.2 mm quadratic tetrahedra (366 395 nodes here): the bundled SPOOLES stops on finer meshes of
this frame (sim/fe/README.md section 1). Large files go to `work/` (ignored by git; the frd files of the modal cases
are 2.4 to 8.9 GB).

| File | Role |
|---|---|
| `xcommon.py` | set-up: imports sim/fe, two threads, contact patches on the guards, the mass list of the aircraft, rigid-body properties, stress measures split by the print layers |
| `hotspot.py` | hot-spot value of a field: the level exceeded in 0.1 mm3 of material; in-plane principal, across-layer normal and interface shear |
| `mesh.py` | the mesh, with sim/fe's own script and setting, checked against sim/fe's mesh |
| `static_cases.py` | saddle-held unit cases (the restraint of sim/fe): drop contacts, thrust, torque, hover |
| `ir_cases.py` | inertia-relief unit cases: each floor contact balanced by the inertia of every mass; compliance from the strain energy |
| `modal_cases.py` | modes of the whole aircraft held at each contact, and free-free to 4.7 kHz |
| `modal_store.py` | modes kept compactly (`work/<case>_modes.npz`), rigid-body nodes rebuilt |
| `drop_energy.py` | energy method per attitude, planar rigid-body model for the tilted touchdowns |
| `drop_dynamic.py` | dynamic drop: contact on the held modes, then free flight on the free-free modes |
| `dynamic_flat.py` | CalculiX direct time integration of the flat drop: the check of the dynamic model (hot spots, and the floor's impulse from the centre-of-mass motion) |
| `fatigue.py` | steady, height-loop, climb, rotor 1/rev and 2/rev, idle: harmonic response, Goodman, temperature, Miner |
| `prep_ladder.py`, `prep_drop_field.py` | data for the ladder chart (all models, the direct run included for the flat drop) and the field picture (nodal values; the crushed contact zone, left out of the hot-spot measure, drawn grey) |
| `run_figs.m` and `drop_speed.m`, `drop_field.m`, `drop_ladder.m`, `fat_sn.m`, `fat_goodman.m`, `fat_life_temp.m` | the six figures (house style of tools/figures) |

## Main numbers

In `work/drop_energy.json`, `work/drop_dyn_<case>.json`, `work/drop_T_flat.json`, `work/fatigue.json` and
`work/ladder.json`; summarised with every input and its source in the note.
