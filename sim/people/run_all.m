% RUN_ALL  People safety of PURSUIT-1: impact on a person and propeller noise.
%
%   /Applications/MATLAB_R2026a.app/bin/matlab -batch "run('sim/people/run_all.m')"
%
% Impact: contact speeds of each case (point-mass models at the firmware limits, and the flight simulation's
% traces), kinetic energy and momentum, peak force, duration and pressure from a two-spring contact model (the
% PLA guard ring or one foot from the frame FE, in series with the body region of the ISO/TS 15066 body model),
% the guard's strength, blade tip speed and rotor energy, and the test-finger check on the guard section from the
% CAD parameters. Noise: Gutin steady-loading tones at the blade-element hover point, broadband self-noise scaled
% from a NASA measurement of a small UAS rotor at the same tip Mach number, four rotors incoherent, A-weighting,
% directivity, sound power, free-field and room levels, and the ISO 9921 speech interference level.
% Writes sim/people/out/ (inputs.csv, cases.csv, noise_*.csv, results.json) and docs/record/fig/safe_* and noise_*
% (vector PDF and 300 dpi PNG). Notes: docs/record/notes/safety_noise.md. Nothing here is measured. About 30 s.

maxNumCompThreads(2);
here = fileparts(mfilename('fullpath'));
addpath(here);
addpath(fullfile(fileparts(fileparts(here)), 'tools', 'figures'));     % house style: pf_style, pf_figure, ...

P = pp_params();
S = pp_speeds(P);
K = pp_cases(P, S);
G = pp_guard_section(P);
F = pp_finger(P, G);
N = pp_noise(P);
Bl = pp_blade(P, N);
pp_write(P, S, K, G, F, N, Bl);

if ~exist('PP_NO_FIGURES', 'var') || ~PP_NO_FIGURES
    fig_safe_impact_cases(P, K);
    fig_safe_force_time(P, K);
    fig_safe_finger_probe(P, G, F, Bl);
    fig_noise_spectrum(P, N);
    fig_noise_distance(P, N);
    fig_noise_directivity(P, N);
end
