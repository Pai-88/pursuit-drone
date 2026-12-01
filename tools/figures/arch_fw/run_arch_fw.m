% RUN_ARCH_FW  Draw the four firmware architecture figures of the PURSUIT-1 design record.
%
%   /Applications/MATLAB_R2026a.app/bin/matlab -batch "run('tools/figures/arch_fw/run_arch_fw.m')"
%
% Writes docs/record/fig/arch_fw_{signals,timing,states,layers}.{pdf,png} (vector PDF, 300 dpi PNG, 483 pt wide
% at most, 170 mm) and saves the Simulink drawing as tools/figures/arch_fw/pursuit_companion_signals.slx.
%   arch_fw_signals   Simulink block diagram of one companion pass (base Simulink blocks, printed with
%                     sim/simulink/lib/export_diagram.m like the slx_* diagrams)
%   arch_fw_timing    one 20 ms pass to scale, and the 500 ms multi-rate schedule
%   arch_fw_states    the Companion::step state machine with every transition and guard
%   arch_fw_layers    source layers and which host suite exercises which file, with test counts
% Every number is read from the source files at draw time by arch_fw_consts.m (and arch_fw_derived.m for the
% arithmetic); the test counts and coverage are read from firmware/test. MATLAB runs on 2 threads.
maxNumCompThreads(2);
here = fileparts(mfilename('fullpath'));
addpath(here); addpath(fileparts(here));
arch_fw_signals(true);
arch_fw_timing();
arch_fw_states();
arch_fw_layers();
fprintf('run_arch_fw done\n');
