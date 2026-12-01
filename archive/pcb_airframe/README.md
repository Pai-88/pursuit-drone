# PCB airframe, revisions A to E.1 (archive)

An earlier PURSUIT-1 in which the circuit board was also the airframe. It is not the aircraft described in the
[main README](../../README.md).

Rev A was built and brought up on the bench. Rev D was refused by the fab. Rev E.1 was designed and not ordered, and
is the revision in these files. **Do not order from this folder.**

| Folder | Content |
|---|---|
| `hardware/` | KiCad project |
| `gerbers/` | Fabrication and assembly files |
| `scripts/` | Generators and gates, run with `make board` from the repository root |
| `docs/` | Assembly drawings and plane plots |
| `sim/` | Power path and motor drive netlists |

Design notes, audit and bring-up records: [docs/pcb](../../docs/pcb). Paths in those notes that start with
`gerbers/`, `scripts/`, `hardware/pursuit`, `docs/assembly_`, `docs/plane_` or `sim/*.cir` are relative to this folder.
The rev A and rev E.1 firmware images still build (`xiao_reva`, `xiao`): they share code and host tests with the
companion.
