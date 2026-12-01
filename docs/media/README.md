# Figures

Every figure here is drawn by MATLAB from a CSV that a Python script in this repository writes next to it. The
numbers come from the Python side (simulation, training runs, evaluation); MATLAB only draws them. The block diagram
has no data and is drawn directly.

## Regenerate

1. Run the Python scripts that write the CSVs (table below).
2. Draw every PNG:

```bash
/Applications/MATLAB_R2026a.app/bin/matlab -batch "run('tools/figures/run_all.m')"
```

`tools/figures/<name>.m` reads `docs/media/<name>.csv` and writes `docs/media/<name>.png`. Shared plotting helpers are
the `tools/figures/pf_*.m` files.

| Figure | CSV written by | Shows |
|---|---|---|
| `system_block.png` (and `.svg`) | none: drawn by `tools/figures/system_block.m` | The current system: laptop or Pi 5, Wi-Fi link, XIAO companion, Betaflight flight board, pilot's radio |
| `lag_stability.png` | `python sim/flight/lag_sweep.py` | Transport-delay stability of the pitch cascade, with and without attitude compensation (flight model of the PCB airframe) |
| `verification_roc.png` | `vision/.venv/bin/python vision/tools/verify_eval.py` | Score separation and error rates at the shipped threshold, on the enrolled gallery. The gallery is biometric data and gitignored, so this one cannot be regenerated from a clean clone |
| `ml_training.png` | `ml/.venv/bin/python ml/plot_all.py` | Loss, identity accuracy, learning-rate schedule, generalisation gap |
| `ml_evaluation.png` | `ml/.venv/bin/python ml/plot_all.py` | Score separation, ROC, DET, threshold sweep |
| `ml_decisions.png` | `ml/.venv/bin/python ml/plot_all.py` | Data scaling, embedding width, size against accuracy, calibration. Each ablation point is a training run from scratch |
| `training_curves.png` | `ml/.venv/bin/python ml/plot_training.py` | The standalone loss and accuracy pair |
| `verification_bench.png` | `ml/.venv/bin/python ml/plot_training.py` | ROC against pretrained ArcFace, and size against accuracy |

The ML scripts read `ml/runs/` (`history.json`, `ablations.json`, `eval.npz`, `arcface.json`) and need the `ml/.venv`
(Python 3.11 and torch), not the vision environment.

## Facts the block diagram shows

The block diagram is drawn, not generated from the source, so these values are copied into it. If one changes, redraw
`system_block`.

| Fact | Value | Source of truth |
|---|---|---|
| Command port, rate | UDP 14550, 30 Hz | `firmware/include/pursuit_link.h`, `vision/pursuit/config.py` |
| Telemetry port | UDP 14551 | `firmware/include/pursuit_link.h` |
| Companion to Betaflight | MSP over UART, 115200 baud, 50 Hz | `docs/deploy/betaflight_matrix1s.txt`, `firmware/src/companion` |
| Betaflight version | 2026.6.2 | `docs/deploy/betaflight_matrix1s.txt` |
| Motor protocol | bidirectional DShot300 | `docs/deploy/betaflight_matrix1s.txt` |
| VTX power | 25 mW | `docs/deploy/betaflight_matrix1s.txt` |
| Status light | 10 x WS2812B | `N_LEDS`, `firmware/src/companion/main_companion.cpp` |
