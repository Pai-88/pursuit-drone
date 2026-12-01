function open_photo_windows()
%OPEN_PHOTO_WINDOWS  Windows for the record photographs of the PID tuning study. Saves nothing.
%   In a fresh interactive MATLAB it opens:
%     Linear System Analyzer: open-loop Bode and Nyquist of the rate loop, default against proposed
%     Linear System Analyzer: closed-loop attitude step, default against proposed
%     pursuit_pid_tune.slx with its Attitude and Motor command scopes, simulated on the 10 deg step
%   Under matlab -batch it builds the same systems, runs the model once and reports what it checked.
here = fileparts(mfilename('fullpath'));
addpath(here);
S = pt_setup();
I = load(fullfile(S.out, 'inputs.mat'));
T = load(fullfile(S.out, 'tunes.mat'));
B = pt_bank(S, I.A);
isBatch = batchStartupOptionUsed || ~usejava('desktop');
tau = 0.030;                       % the physics estimate of the motor lag (est)
def = pt_default_tune(S);
[Ld, Td] = pt_lti(S, B, def, tau);
[Lp, Tp] = pt_lti(S, B, T.first, tau);
Ld.Name = 'Default'; Lp.Name = 'Proposed'; Td.Name = 'Default'; Tp.Name = 'Proposed';
assert(isstable(Td) && isstable(Tp), 'closed loop not stable at the nominal corner');
model = 'pursuit_pid_tune';
cache = tempname;                  % nothing is written beside the model
mkdir(cache);
Simulink.fileGenControl('set', 'CacheFolder', cache, 'CodeGenFolder', cache);
cleanup = onCleanup(@() drop_cache(cache));
load_system(fullfile(here, [model '.slx']));
D = pt_sim_data(S, B, def, T.first, tau, 2, 'a', 'roll');
D.cmd_t = [0; 1; 1 + D.Ts; 6]; D.cmd_v = [0; 0; 10; 10];
in = Simulink.SimulationInput(model);
fn = fieldnames(D);
for k = 1:numel(fn), in = in.setVariable(fn{k}, D.(fn{k}), 'Workspace', model); end
if isBatch
    o = sim(in);
    assert(numel(o.att_A) > 1000 && all(isfinite(o.att_B(:))), 'model output not valid');
    assert(abs(o.att_B(end) - 10) < 1, 'proposed loop did not settle on the command');
    fprintf('open_photo_windows check: both loops, the model run and the scopes are valid. Default PM %.1f deg, proposed PM %.1f deg at the 30 ms corner.\n', pm(Ld), pm(Lp));
    fprintf('Linear System Analyzer and the scopes open only in an interactive MATLAB.\n');
    close_system(model, 0);
    return
end
hws = get_param(model, 'ModelWorkspace');
for k = 1:numel(fn), assignin(hws, fn{k}, D.(fn{k})); end
linearSystemAnalyzer({'bode'; 'nyquist'}, Ld, Lp);
linearSystemAnalyzer('step', Td, Tp);
open_system(model);
set_param(model, 'ZoomFactor', 'FitSystem');
open_system([model '/Attitude']);
open_system([model '/Motor command']);
sim(model);
set_param(model, 'Dirty', 'off');
fprintf('Windows are ready. Close the model without saving.\n');
end

function drop_cache(cache)
Simulink.fileGenControl('reset');
if isfolder(cache), rmdir(cache, 's'); end
end

function p = pm(L)
[~, p] = margin(L);
end
