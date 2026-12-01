function mdl = build_sil_model(R, save_it)
%BUILD_SIL_MODEL  Build pursuit_sil.slx: the aircraft with the companion's own C code, Betaflight's interface and the
%   real onboard vision app in the loop. Every block parameter refers to the run structure R in the base workspace
%   (pursuit_params), so a run changes numbers with Simulink.SimulationInput and never rebuilds the diagram.
%
%   Airframe: Aerospace Blockset 6DoF (Euler Angles). Companion and Betaflight interface: C Caller blocks on
%   sim/deploy_sil/libfcsil.dylib. Vision: Interpreted MATLAB Function block on maixcam_step.m (vision/maixcam/main.py).
%   Sensor geometry only in MATLAB Function blocks (blocks/*.m). Fixed step 1 ms, ode4.
if nargin < 2, save_it = true; end
here = fileparts(mfilename('fullpath'));
addpath(fullfile(here, 'lib'));
assignin('base', 'R', R);
S = sil_idx();
mdl = 'pursuit_sil';
if bdIsLoaded(mdl), close_system(mdl, 0); end
ws = warning('off', 'all');
new_system(mdl);
warning(ws);
root = R.root;
dlib = fullfile(root, 'sim', 'deploy_sil');
set_param(mdl, 'SolverType', 'Fixed-step', 'Solver', 'ode4', 'FixedStep', '0.001', 'StopTime', '10', ...
    'EnableMultiTasking', 'off', 'SaveTime', 'off', 'SaveOutput', 'off', 'SaveState', 'off', 'SignalLogging', 'off', ...
    'ReturnWorkspaceOutputs', 'on', 'SimCustomHeaderCode', '#include "fcsil.h"', 'SimUserIncludeDirs', dlib, ...
    'SimUserLibraries', fullfile(dlib, 'libfcsil.dylib'), 'SimCustomInitializer', 'fcsil_new_run();', ...
    'AlgebraicLoopMsg', 'error', 'SingleTaskRateTransMsg', 'none', 'ArtificialAlgebraicLoopMsg', 'none', ...
    'UnconnectedInputMsg', 'none', 'UnconnectedOutputMsg', 'none');

% ------------------------------------------------------------------ top level
blk(mdl, 'simulink/Sources/From Workspace', 'Scenario', 'VariableName', 'scn', 'SampleTime', '0.001', ...
    'Interpolate', 'off', 'OutputAfterFinalValue', 'Holding final value');
blk(mdl, 'simulink/Sources/Constant', 'Run config', 'Value', 'R.cfg', 'SampleTime', '0.001');
comp = cblock(mdl, 'Companion XIAO', 'fcsil_companion', [24 82 260 68 64 260 513]);
bf = cblock(mdl, 'Betaflight MSP', 'fcsil_betaflight', [24 26 260 10 260]);
blk(mdl, 'simulink/Discrete/Unit Delay', 'MSP reply 1 ms', 'InitialCondition', 'zeros(260,1)', 'SampleTime', '0.001');
blk(mdl, 'simulink/Discrete/Unit Delay', 'UART ring 1 ms', 'InitialCondition', 'zeros(513,1)', 'SampleTime', '0.001');

airframe(sub(mdl, 'Airframe', {'T', 'rate cmd', 'wind', 'surface'}, {'state'}), S);
attitude(sub(mdl, 'Betaflight attitude and mixer', {'ch', 'armed', 'state', 'V rep', 'probe'}, {'rate cmd', 'u'}), S);
motors(sub(mdl, 'Motors', {'u', 'V'}, {'T', 'P motors'}));
cell_block(sub(mdl, 'Cell', {'P'}, {'V', 'I', 'Q', 'V rep'}));
sensors(sub(mdl, 'Sensors', {'state', 'scn', 'V rep', 'I', 'Q', 'T'}, {'sens', 'bf in'}), S);
vision(sub(mdl, 'MaixCAM', {'state', 'scn', 'ring'}, {'ai cmd'}), S);

blk(mdl, 'simulink/Math Operations/Add', 'Board power', 'Inputs', '++');
blk(mdl, 'simulink/Sources/Constant', 'Avionics W', 'Value', 'R.P_av');
sel(mdl, 'Wind', S.n_scn, S.wind);
sel(mdl, 'Surface', S.n_scn, S.surf);
sel(mdl, 'Probes', S.n_scn, S.probe);
sel(mdl, 'Sticks used', 10, 1:4);
sel(mdl, 'Armed', 10, 5);

% signal flow
ln(mdl, 'Run config/1', 'Companion XIAO/1');
ln(mdl, 'Sensors/1', 'Companion XIAO/2');
ln(mdl, 'MSP reply 1 ms/1', 'Companion XIAO/3');
ln(mdl, 'MaixCAM/1', 'Companion XIAO/4');
ln(mdl, 'Run config/1', 'Betaflight MSP/1');
ln(mdl, 'Sensors/2', 'Betaflight MSP/2');
ln(mdl, 'Companion XIAO/2', 'Betaflight MSP/3');
ln(mdl, 'Betaflight MSP/2', 'MSP reply 1 ms/1');
ln(mdl, 'Companion XIAO/3', 'UART ring 1 ms/1');
ln(mdl, 'UART ring 1 ms/1', 'MaixCAM/3');
ln(mdl, 'Betaflight MSP/1', 'Sticks used/1');
ln(mdl, 'Betaflight MSP/1', 'Armed/1');
ln(mdl, 'Sticks used/1', 'Betaflight attitude and mixer/1');
ln(mdl, 'Armed/1', 'Betaflight attitude and mixer/2');
ln(mdl, 'Airframe/1', 'Betaflight attitude and mixer/3');
ln(mdl, 'Cell/4', 'Betaflight attitude and mixer/4');
ln(mdl, 'Scenario/1', 'Probes/1');
ln(mdl, 'Probes/1', 'Betaflight attitude and mixer/5');
ln(mdl, 'Betaflight attitude and mixer/1', 'Airframe/2');
ln(mdl, 'Betaflight attitude and mixer/2', 'Motors/1');
ln(mdl, 'Cell/1', 'Motors/2');
ln(mdl, 'Motors/1', 'Airframe/1');
ln(mdl, 'Motors/2', 'Board power/1');
ln(mdl, 'Avionics W/1', 'Board power/2');
ln(mdl, 'Board power/1', 'Cell/1');
ln(mdl, 'Scenario/1', 'Wind/1');
ln(mdl, 'Wind/1', 'Airframe/3');
ln(mdl, 'Scenario/1', 'Surface/1');
ln(mdl, 'Surface/1', 'Airframe/4');
ln(mdl, 'Airframe/1', 'Sensors/1');
ln(mdl, 'Scenario/1', 'Sensors/2');
ln(mdl, 'Cell/4', 'Sensors/3');
ln(mdl, 'Cell/2', 'Sensors/4');
ln(mdl, 'Cell/3', 'Sensors/5');
ln(mdl, 'Motors/1', 'Sensors/6');
ln(mdl, 'Airframe/1', 'MaixCAM/1');
ln(mdl, 'Scenario/1', 'MaixCAM/2');

% ---------------------------------------------------------------- logging
L = S.L; A = S.A;
blk(mdl, 'simulink/Sources/Digital Clock', 'Log clock', 'SampleTime', '0.02');
nA = [A.x A.y A.h A.vn A.ve A.vup A.roll A.pitch A.yaw A.p A.q A.r A.fz A.contact A.vbx A.vby A.Nf];
sel(mdl, 'State log', 20, nA);
blk(mdl, 'simulink/Signal Routing/Mux', 'Cell log', 'Inputs', '4');
sel(mdl, 'Person log', S.n_scn, [S.px S.py S.hidden S.ph S.pspeed S.probe(1)]);
sel(mdl, 'Sticks log', 10, 1:4);
blk(mdl, 'simulink/Signal Routing/Mux', 'Plant log', 'Inputs', '8');
blk(mdl, 'simulink/Discrete/Zero-Order Hold', 'Log 50 Hz', 'SampleTime', '0.02');
blk(mdl, 'simulink/Sinks/To Workspace', 'logp', 'VariableName', 'logp', 'SaveFormat', 'Array', 'SampleTime', '-1', ...
    'MaxDataPoints', 'inf');
blk(mdl, 'simulink/Discrete/Zero-Order Hold', 'Log companion 50 Hz', 'SampleTime', '0.02');
blk(mdl, 'simulink/Sinks/To Workspace', 'logc', 'VariableName', 'logc', 'SaveFormat', 'Array', 'SampleTime', '-1', ...
    'MaxDataPoints', 'inf');
blk(mdl, 'simulink/Discrete/Zero-Order Hold', 'Log Betaflight 50 Hz', 'SampleTime', '0.02');
blk(mdl, 'simulink/Sinks/To Workspace', 'logb', 'VariableName', 'logb', 'SaveFormat', 'Array', 'SampleTime', '-1', ...
    'MaxDataPoints', 'inf');
ln(mdl, 'Airframe/1', 'State log/1');
ln(mdl, 'Cell/1', 'Cell log/1');
ln(mdl, 'Cell/2', 'Cell log/2');
ln(mdl, 'Cell/3', 'Cell log/3');
ln(mdl, 'Cell/4', 'Cell log/4');
ln(mdl, 'Scenario/1', 'Person log/1');
ln(mdl, 'Betaflight MSP/1', 'Sticks log/1');
ln(mdl, 'Log clock/1', 'Plant log/1');
ln(mdl, 'State log/1', 'Plant log/2');
ln(mdl, 'Motors/1', 'Plant log/3');
ln(mdl, 'Betaflight attitude and mixer/2', 'Plant log/4');
ln(mdl, 'Cell log/1', 'Plant log/5');
sel(mdl, 'Person xy', 6, 1:5);
sel(mdl, 'Probe log', 6, 6);
ln(mdl, 'Person log/1', 'Person xy/1');
ln(mdl, 'Person log/1', 'Probe log/1');
ln(mdl, 'Person xy/1', 'Plant log/6');
ln(mdl, 'Probe log/1', 'Plant log/7');
ln(mdl, 'Sticks log/1', 'Plant log/8');
ln(mdl, 'Plant log/1', 'Log 50 Hz/1');
ln(mdl, 'Log 50 Hz/1', 'logp/1');
ln(mdl, 'Companion XIAO/1', 'Log companion 50 Hz/1');
ln(mdl, 'Log companion 50 Hz/1', 'logc/1');
ln(mdl, 'Betaflight MSP/1', 'Log Betaflight 50 Hz/1');
ln(mdl, 'Log Betaflight 50 Hz/1', 'logb/1');

tidy(mdl);
if save_it
    save_system(mdl, fullfile(here, 'pursuit_sil.slx'));
end
end

% ==================================================================== helpers
function b = blk(sys, lib, name, varargin)
b = add_block(lib, [sys '/' name], 'MakeNameUnique', 'off');
if ~isempty(varargin), set_param(b, varargin{:}); end
end

function ln(sys, a, b)
add_line(sys, a, b, 'autorouting', 'smart');
end

function s = sel(sys, name, width, idx)
s = add_block('simulink/Signal Routing/Selector', [sys '/' name], 'NumberOfDimensions', '1', 'IndexMode', 'One-based', ...
    'IndexOptionArray', {'Index vector (dialog)'}, 'IndexParamArray', {mat2str(idx(:)')}, 'InputPortWidth', num2str(width));
end

function s = sub(sys, name, ins, outs)
s = [sys '/' name];
add_block('built-in/Subsystem', s);
for k = 1:numel(ins)
    add_block('simulink/Sources/In1', [s '/' ins{k}], 'Port', num2str(k));
end
for k = 1:numel(outs)
    add_block('simulink/Sinks/Out1', [s '/' outs{k}], 'Port', num2str(k));
end
end

function b = cblock(sys, name, fn, sizes)
b = add_block('simulink/User-Defined Functions/C Caller', [sys '/' name]);
set_param(b, 'FunctionName', fn, 'SampleTime', '0.001');
fps = get_param(b, 'FunctionPortSpecification');
n = numel(fps.InputArguments);
for i = 1:n
    a = fps.InputArguments(i);
    a.Size = mat2str(sizes(i));
    if strcmp(a.Scope, 'InputOutput')
        a.Scope = 'Output';
    end
end
end

function tidy(sys)
try
    Simulink.BlockDiagram.arrangeSystem(sys);
catch
end
kids = find_system(sys, 'SearchDepth', 1, 'BlockType', 'SubSystem');
for k = 1:numel(kids)
    if ~strcmp(kids{k}, sys) && strcmp(get_param(kids{k}, 'Mask'), 'off')
        tidy(kids{k});
    end
end
end

function mfun(sys, name, file)
% A MATLAB Function block whose code is the given file in blocks/ (sensor geometry only).
here = fileparts(mfilename('fullpath'));
b = [sys '/' name];
add_block('simulink/User-Defined Functions/MATLAB Function', b);
rt = sfroot;
ch = rt.find('-isa', 'Stateflow.EMChart', 'Path', b);
ch.Script = fileread(fullfile(here, 'blocks', file));
end

% ================================================================== airframe
function airframe(s, S)
A = S.A;
b6 = blk(s, 'aerolib6dof/6DoF (Euler Angles)', '6DoF', 'Mass', 'R.m', 'Inertia', 'R.J', ...
    'xme_0', '[0 0 R.m*R.g/R.contact_k]', 'Vm_0', '[0 0 0]', 'eul_0', '[0 0 0]', 'pm_0', '[0 0 0]'); %#ok<NASGU>
blk(s, 'simulink/Signal Routing/Demux', 'Xe', 'Outputs', '3');
blk(s, 'simulink/Signal Routing/Demux', 'Ve', 'Outputs', '3');
blk(s, 'simulink/Signal Routing/Demux', 'Euler', 'Outputs', '3');
blk(s, 'simulink/Signal Routing/Demux', 'pqr', 'Outputs', '3');
blk(s, 'simulink/Math Operations/Gain', 'h up', 'Gain', '-1');
blk(s, 'simulink/Math Operations/Gain', 'v up', 'Gain', '-1');
blk(s, 'simulink/Math Operations/Gain', 'pitch nose down', 'Gain', '-1');
blk(s, 'simulink/Math Operations/Gain', 'q nose down', 'Gain', '-1');
ln(s, '6DoF/2', 'Xe/1'); ln(s, '6DoF/1', 'Ve/1'); ln(s, '6DoF/3', 'Euler/1'); ln(s, '6DoF/6', 'pqr/1');
ln(s, 'Xe/3', 'h up/1'); ln(s, 'Ve/3', 'v up/1'); ln(s, 'Euler/2', 'pitch nose down/1'); ln(s, 'pqr/2', 'q nose down/1');

% thrust along body -z
blk(s, 'simulink/Sources/Constant', 'zero', 'Value', '0');
blk(s, 'simulink/Math Operations/Gain', 'up the body', 'Gain', '-1');
blk(s, 'simulink/Signal Routing/Mux', 'Thrust body', 'Inputs', '3');
ln(s, 'T/1', 'up the body/1');
ln(s, 'zero/1', 'Thrust body/1'); ln(s, 'zero/1', 'Thrust body/2'); ln(s, 'up the body/1', 'Thrust body/3');

% weight
blk(s, 'simulink/Sources/Constant', 'Weight NED', 'Value', '[0;0;R.m*R.g]');
blk(s, 'simulink/Math Operations/Product', 'Weight body', 'Multiplication', 'Matrix(*)');
ln(s, '6DoF/4', 'Weight body/1'); ln(s, 'Weight NED/1', 'Weight body/2');

% drag on the air-relative velocity
blk(s, 'simulink/Sources/Constant', 'still', 'Value', '0');
sel(s, 'wind n', 2, 1); sel(s, 'wind e', 2, 2);
ln(s, 'wind/1', 'wind n/1'); ln(s, 'wind/1', 'wind e/1');
blk(s, 'simulink/Signal Routing/Mux', 'Wind NED', 'Inputs', '3');
ln(s, 'wind n/1', 'Wind NED/1'); ln(s, 'wind e/1', 'Wind NED/2'); ln(s, 'still/1', 'Wind NED/3');
blk(s, 'simulink/Math Operations/Add', 'Air velocity', 'Inputs', '+-');
blk(s, 'simulink/Math Operations/Gain', 'Drag', 'Gain', '-R.drag');
blk(s, 'simulink/Math Operations/Product', 'Drag body', 'Multiplication', 'Matrix(*)');
ln(s, '6DoF/1', 'Air velocity/1'); ln(s, 'Wind NED/1', 'Air velocity/2'); ln(s, 'Air velocity/1', 'Drag/1');
ln(s, '6DoF/4', 'Drag body/1'); ln(s, 'Drag/1', 'Drag body/2');

% floor contact: spring and damper on the foot plane, friction, levelled while in contact
blk(s, 'simulink/Math Operations/Add', 'Penetration', 'Inputs', '+-');
ln(s, 'surface/1', 'Penetration/1'); ln(s, 'h up/1', 'Penetration/2');
blk(s, 'simulink/Math Operations/Gain', 'k', 'Gain', 'R.contact_k');
blk(s, 'simulink/Math Operations/Gain', 'c', 'Gain', '-R.contact_c');
blk(s, 'simulink/Math Operations/Add', 'Spring damper', 'Inputs', '++');
blk(s, 'simulink/Discontinuities/Saturation', 'Pushes only', 'UpperLimit', 'inf', 'LowerLimit', '0');
blk(s, 'simulink/Logic and Bit Operations/Compare To Zero', 'In contact', 'relop', '>');
blk(s, 'simulink/Signal Attributes/Data Type Conversion', 'contact double', 'OutDataTypeStr', 'double');
blk(s, 'simulink/Math Operations/Product', 'Normal force', 'Inputs', '2');
ln(s, 'Penetration/1', 'k/1'); ln(s, 'v up/1', 'c/1'); ln(s, 'k/1', 'Spring damper/1'); ln(s, 'c/1', 'Spring damper/2');
ln(s, 'Spring damper/1', 'Pushes only/1'); ln(s, 'Penetration/1', 'In contact/1');
ln(s, 'In contact/1', 'contact double/1'); ln(s, 'Pushes only/1', 'Normal force/1'); ln(s, 'contact double/1', 'Normal force/2');
blk(s, 'simulink/Math Operations/Gain', 'v n', 'Gain', '-R.contact_mu/0.02');
blk(s, 'simulink/Math Operations/Gain', 'v e', 'Gain', '-R.contact_mu/0.02');
blk(s, 'simulink/Discontinuities/Saturation', 'mu n', 'UpperLimit', 'R.contact_mu', 'LowerLimit', '-R.contact_mu');
blk(s, 'simulink/Discontinuities/Saturation', 'mu e', 'UpperLimit', 'R.contact_mu', 'LowerLimit', '-R.contact_mu');
blk(s, 'simulink/Math Operations/Product', 'Friction n', 'Inputs', '2');
blk(s, 'simulink/Math Operations/Product', 'Friction e', 'Inputs', '2');
blk(s, 'simulink/Math Operations/Gain', 'up', 'Gain', '-1');
blk(s, 'simulink/Signal Routing/Mux', 'Contact NED', 'Inputs', '3');
blk(s, 'simulink/Math Operations/Product', 'Contact body', 'Multiplication', 'Matrix(*)');
ln(s, 'Ve/1', 'v n/1'); ln(s, 'Ve/2', 'v e/1'); ln(s, 'v n/1', 'mu n/1'); ln(s, 'v e/1', 'mu e/1');
ln(s, 'mu n/1', 'Friction n/1'); ln(s, 'Normal force/1', 'Friction n/2');
ln(s, 'mu e/1', 'Friction e/1'); ln(s, 'Normal force/1', 'Friction e/2');
ln(s, 'Normal force/1', 'up/1');
ln(s, 'Friction n/1', 'Contact NED/1'); ln(s, 'Friction e/1', 'Contact NED/2'); ln(s, 'up/1', 'Contact NED/3');
ln(s, '6DoF/4', 'Contact body/1'); ln(s, 'Contact NED/1', 'Contact body/2');

blk(s, 'simulink/Math Operations/Add', 'Forces no gravity', 'Inputs', '+++');
blk(s, 'simulink/Math Operations/Add', 'Forces', 'Inputs', '++');
ln(s, 'Thrust body/1', 'Forces no gravity/1'); ln(s, 'Drag body/1', 'Forces no gravity/2');
ln(s, 'Contact body/1', 'Forces no gravity/3');
ln(s, 'Forces no gravity/1', 'Forces/1'); ln(s, 'Weight body/1', 'Forces/2'); ln(s, 'Forces/1', '6DoF/1');

% rate loop closed as a first-order lag: M = J (w_cmd - w) / tau, J the full tensor about the CG. On the floor the feet
% hold it level. The CG offset from the rotor centre is not a moment here: Betaflight's I term trims it (the hover
% CFD puts the trim at 1.6 % and 1.0 % of disk thrust).
blk(s, 'simulink/Signal Routing/Mux', 'Level on floor', 'Inputs', '3');
blk(s, 'simulink/Math Operations/Gain', 'roll to 0', 'Gain', '-30');
blk(s, 'simulink/Math Operations/Gain', 'pitch to 0', 'Gain', '-30');
ln(s, 'Euler/1', 'roll to 0/1'); ln(s, 'Euler/2', 'pitch to 0/1');
ln(s, 'roll to 0/1', 'Level on floor/1'); ln(s, 'pitch to 0/1', 'Level on floor/2'); ln(s, 'still/1', 'Level on floor/3');
blk(s, 'simulink/Signal Routing/Switch', 'On the floor', 'Criteria', 'u2 > Threshold', 'Threshold', '0.5');
ln(s, 'Level on floor/1', 'On the floor/1'); ln(s, 'contact double/1', 'On the floor/2'); ln(s, 'rate cmd/1', 'On the floor/3');
blk(s, 'simulink/Math Operations/Add', 'Rate error', 'Inputs', '+-');
blk(s, 'simulink/Math Operations/Gain', 'J over tau', 'Gain', 'R.J*diag([1/R.tauR 1/R.tauR 1/R.tauY])', ...
    'Multiplication', 'Matrix(K*u)');
ln(s, 'On the floor/1', 'Rate error/1'); ln(s, '6DoF/6', 'Rate error/2');
ln(s, 'Rate error/1', 'J over tau/1'); ln(s, 'J over tau/1', '6DoF/2');

% specific force and the state vector
blk(s, 'simulink/Math Operations/Gain', 'per mass', 'Gain', '1/R.m');
blk(s, 'simulink/Signal Routing/Demux', 'f body', 'Outputs', '3');
blk(s, 'simulink/Math Operations/Gain', 'fz up', 'Gain', '-1');
blk(s, 'simulink/Signal Routing/Demux', 'Vb', 'Outputs', '3');
ln(s, 'Forces no gravity/1', 'per mass/1'); ln(s, 'per mass/1', 'f body/1'); ln(s, 'f body/3', 'fz up/1');
ln(s, '6DoF/5', 'Vb/1');
blk(s, 'simulink/Signal Routing/Mux', 'State', 'Inputs', '20');
list = {'Xe/1', 'Xe/2', 'h up/1', 'Ve/1', 'Ve/2', 'v up/1', 'Euler/1', 'pitch nose down/1', 'Euler/3', 'pqr/1', ...
    'q nose down/1', 'pqr/3', 'f body/1', 'f body/2', 'fz up/1', 'contact double/1', 'Vb/1', 'Vb/2', 'Vb/3', 'Normal force/1'};
if numel(list) ~= 20 || A.Nf ~= 20, error('state list'); end
for k = 1:numel(list)
    ln(s, list{k}, sprintf('State/%d', k));
end
ln(s, 'State/1', 'state/1');
end

% ===================================================== Betaflight attitude, mixer
function attitude(s, S)
A = S.A;
blk(s, 'simulink/Math Operations/Add', 'Sticks with probe', 'Inputs', '++');
ln(s, 'ch/1', 'Sticks with probe/1'); ln(s, 'probe/1', 'Sticks with probe/2');
blk(s, 'simulink/Signal Routing/Demux', 'AETR', 'Outputs', '4');
ln(s, 'Sticks with probe/1', 'AETR/1');
sel(s, 'attitude rad', 20, [A.roll A.pitch]);
ln(s, 'state/1', 'attitude rad/1');
blk(s, 'simulink/Math Operations/Gain', 'to deg', 'Gain', '180/pi');
blk(s, 'simulink/Sources/Constant', 'Level error', 'Value', '[R.trim_roll; R.trim_pitch]');
blk(s, 'simulink/Math Operations/Add', 'Estimate', 'Inputs', '+-');
blk(s, 'simulink/Signal Routing/Demux', 'est', 'Outputs', '2');
ln(s, 'attitude rad/1', 'to deg/1'); ln(s, 'to deg/1', 'Estimate/1'); ln(s, 'Level error/1', 'Estimate/2');
ln(s, 'Estimate/1', 'est/1');

% stick to angle target and rate
for k = 1:2
    nm = {'Roll', 'Pitch'};
    blk(s, 'simulink/Math Operations/Add', ['Centre ' nm{k}], 'Inputs', '+-');
    blk(s, 'simulink/Sources/Constant', ['1500 ' nm{k}], 'Value', '1500');
    blk(s, 'simulink/Math Operations/Gain', ['To angle ' nm{k}], 'Gain', 'R.ang_lim/500');
    blk(s, 'simulink/Discontinuities/Saturation', ['Limit ' nm{k}], 'UpperLimit', 'R.ang_lim', 'LowerLimit', '-R.ang_lim');
    ln(s, sprintf('AETR/%d', k), ['Centre ' nm{k} '/1']); ln(s, ['1500 ' nm{k} '/1'], ['Centre ' nm{k} '/2']);
    ln(s, ['Centre ' nm{k} '/1'], ['To angle ' nm{k} '/1']);
    ln(s, ['To angle ' nm{k} '/1'], ['Limit ' nm{k} '/1']);
    level_axis(sub(s, ['Level ' nm{k}], {'target', 'est'}, {'rate'}));
    ln(s, ['Limit ' nm{k} '/1'], ['Level ' nm{k} '/1']);
    ln(s, sprintf('est/%d', k), ['Level ' nm{k} '/2']);
end
blk(s, 'simulink/Math Operations/Add', 'Centre yaw', 'Inputs', '+-');
blk(s, 'simulink/Sources/Constant', '1500 yaw', 'Value', '1500');
blk(s, 'simulink/Math Operations/Gain', 'Yaw rate', 'Gain', 'R.yaw_full/500');
ln(s, 'AETR/4', 'Centre yaw/1'); ln(s, '1500 yaw/1', 'Centre yaw/2'); ln(s, 'Centre yaw/1', 'Yaw rate/1');
blk(s, 'simulink/Math Operations/Gain', 'q aero', 'Gain', '-1');
ln(s, 'Level Pitch/1', 'q aero/1');
blk(s, 'simulink/Signal Routing/Mux', 'Rates', 'Inputs', '3');
ln(s, 'Level Roll/1', 'Rates/1'); ln(s, 'q aero/1', 'Rates/2'); ln(s, 'Yaw rate/1', 'Rates/3');
blk(s, 'simulink/Math Operations/Gain', 'deg to rad', 'Gain', 'pi/180');
blk(s, 'simulink/Math Operations/Product', 'Only when armed', 'Inputs', '2');
ln(s, 'Rates/1', 'deg to rad/1'); ln(s, 'deg to rad/1', 'Only when armed/1'); ln(s, 'armed/1', 'Only when armed/2');
ln(s, 'Only when armed/1', 'rate cmd/1');

% throttle channel to motor output: min_check, output limit, sag compensation
blk(s, 'simulink/Math Operations/Add', 'From min_check', 'Inputs', '+-');
blk(s, 'simulink/Sources/Constant', '1050', 'Value', '1050');
blk(s, 'simulink/Math Operations/Gain', 'per 950', 'Gain', '1/950');
blk(s, 'simulink/Discontinuities/Saturation', 'thr 0 to 1', 'UpperLimit', '1', 'LowerLimit', '0');
ln(s, 'AETR/3', 'From min_check/1'); ln(s, '1050/1', 'From min_check/2');
ln(s, 'From min_check/1', 'per 950/1'); ln(s, 'per 950/1', 'thr 0 to 1/1');
blk(s, 'simulink/Sources/Constant', 'vbat_warning', 'Value', 'R.sag_warn');
blk(s, 'simulink/Math Operations/Add', 'Above warning', 'Inputs', '+-');
blk(s, 'simulink/Math Operations/Gain', 'Per range', 'Gain', '1/(R.sag_full-R.sag_warn)');
blk(s, 'simulink/Discontinuities/Saturation', 'Goodness', 'UpperLimit', '1', 'LowerLimit', '0');
blk(s, 'simulink/Math Operations/Gain', 'Attenuation', 'Gain', 'R.sag_on*(R.sag_full-R.sag_warn)/R.sag_full');
blk(s, 'simulink/Sources/Constant', 'one', 'Value', '1');
blk(s, 'simulink/Math Operations/Add', 'Sag compensation', 'Inputs', '+-');
ln(s, 'V rep/1', 'Above warning/1'); ln(s, 'vbat_warning/1', 'Above warning/2');
ln(s, 'Above warning/1', 'Per range/1'); ln(s, 'Per range/1', 'Goodness/1'); ln(s, 'Goodness/1', 'Attenuation/1');
ln(s, 'one/1', 'Sag compensation/1'); ln(s, 'Attenuation/1', 'Sag compensation/2');
blk(s, 'simulink/Math Operations/Gain', 'Output limit', 'Gain', 'R.out_lim');
blk(s, 'simulink/Math Operations/Product', 'Motor output', 'Inputs', '3');
ln(s, 'thr 0 to 1/1', 'Output limit/1'); ln(s, 'Output limit/1', 'Motor output/1');
ln(s, 'Sag compensation/1', 'Motor output/2'); ln(s, 'armed/1', 'Motor output/3');
ln(s, 'Motor output/1', 'u/1');
end

function level_axis(s)
% pid.c pidLevel in 2026.6.2: rate = angle error x angle_p_gain / 10 + PT3(2 Hz) of the target's rate x angle_feedforward,
% through the 50 Hz attitude PT3. PID loop at the model's 1 kHz.
blk(s, 'simulink/Math Operations/Add', 'Error', 'Inputs', '+-');
blk(s, 'simulink/Math Operations/Gain', 'angle_p', 'Gain', 'R.level_gain');
blk(s, 'simulink/Discrete/Discrete Derivative', 'Target rate', 'gainval', '1', 'ICPrevScaledInput', '0');
blk(s, 'simulink/Math Operations/Gain', 'angle_ff', 'Gain', 'R.level_ff');
pt3(s, 'FF PT3', 'R.level_ff_hz');
blk(s, 'simulink/Math Operations/Add', 'Rate demand', 'Inputs', '++');
pt3(s, 'Attitude PT3', 'R.level_pt3_hz');
ln(s, 'target/1', 'Error/1'); ln(s, 'est/1', 'Error/2'); ln(s, 'Error/1', 'angle_p/1');
ln(s, 'target/1', 'Target rate/1'); ln(s, 'Target rate/1', 'angle_ff/1'); ln(s, 'angle_ff/1', 'FF PT3 1/1');
ln(s, 'angle_p/1', 'Rate demand/1'); ln(s, 'FF PT3 3/1', 'Rate demand/2');
ln(s, 'Rate demand/1', 'Attitude PT3 1/1'); ln(s, 'Attitude PT3 3/1', 'rate/1');
end

function pt3(s, name, fexpr)
% three first-order stages at Betaflight's PT3 gain: corner = f / sqrt(2^(1/3) - 1)^-1 ... (pt3FilterGain)
a = sprintf('(0.001/(1/(2*pi*%s/sqrt(2^(1/3)-1))+0.001))', fexpr);
for k = 1:3
    n = sprintf('%s %d', name, k);
    blk(s, 'simulink/Discrete/Discrete Filter', n, 'Numerator', sprintf('[%s]', a), ...
        'Denominator', sprintf('[1 %s-1]', a), 'SampleTime', '0.001');
    if k > 1
        ln(s, sprintf('%s %d/1', name, k - 1), [n '/1']);
    end
end
end

% ===================================================================== motors
function motors(s)
blk(s, 'simulink/Lookup Tables/1-D Lookup Table', 'Thrust curve g at 3.7 V', ...
    'BreakpointsForDimension1', 'R.thr_u', 'Table', 'R.thr_g', 'ExtrapMethod', 'Clip', 'SampleTime', '-1');
blk(s, 'simulink/Math Operations/Gain', 'V over Vref', 'Gain', '1/R.v_ref');
blk(s, 'simulink/Math Operations/Math Function', 'Voltage squared', 'Operator', 'square');
blk(s, 'simulink/Math Operations/Product', 'g at this V', 'Inputs', '2');
blk(s, 'simulink/Math Operations/Gain', 'N, four motors', 'Gain', 'R.n_mot*R.g/1000');
blk(s, 'simulink/Continuous/Transfer Fcn', 'Thrust lag', 'Numerator', '1', 'Denominator', '[R.tauT 1]');
blk(s, 'simulink/Math Operations/Gain', 'g per motor', 'Gain', '1000/(R.g*R.n_mot)');
blk(s, 'simulink/Discontinuities/Saturation', 'Thrust range', 'UpperLimit', '109', 'LowerLimit', '0');
blk(s, 'simulink/Lookup Tables/1-D Lookup Table', 'Power per motor W', ...
    'BreakpointsForDimension1', 'R.pw_g', 'Table', 'R.pw_w', 'ExtrapMethod', 'Clip', 'SampleTime', '-1');
blk(s, 'simulink/Math Operations/Gain', 'four', 'Gain', 'R.n_mot');
ln(s, 'u/1', 'Thrust curve g at 3.7 V/1'); ln(s, 'V/1', 'V over Vref/1'); ln(s, 'V over Vref/1', 'Voltage squared/1');
ln(s, 'Thrust curve g at 3.7 V/1', 'g at this V/1'); ln(s, 'Voltage squared/1', 'g at this V/2');
ln(s, 'g at this V/1', 'N, four motors/1'); ln(s, 'N, four motors/1', 'Thrust lag/1');
blk(s, 'simulink/Math Operations/Gain', 'Airframe lift', 'Gain', 'R.k_lift');
ln(s, 'Thrust lag/1', 'Airframe lift/1'); ln(s, 'Airframe lift/1', 'T/1'); ln(s, 'Thrust lag/1', 'g per motor/1'); ln(s, 'g per motor/1', 'Thrust range/1');
ln(s, 'Thrust range/1', 'Power per motor W/1'); ln(s, 'Power per motor W/1', 'four/1'); ln(s, 'four/1', 'P motors/1');
end

% ======================================================================= cell
function cell_block(s)
blk(s, 'simulink/Continuous/Integrator', 'Charge drawn mAh', 'InitialCondition', 'R.q0_mAh');
blk(s, 'simulink/Lookup Tables/1-D Lookup Table', 'Open circuit V', 'BreakpointsForDimension1', 'R.q_bp', ...
    'Table', 'R.ocv_tab', 'ExtrapMethod', 'Clip', 'SampleTime', '-1');
blk(s, 'simulink/Lookup Tables/1-D Lookup Table', 'Cell ohm', 'BreakpointsForDimension1', 'R.q_bp', ...
    'Table', 'R.res_tab', 'ExtrapMethod', 'Clip', 'SampleTime', '-1');
blk(s, 'simulink/Math Operations/Add', 'Path', 'Inputs', '++');
blk(s, 'simulink/Sources/Constant', 'Path ohm', 'Value', 'R.r_path');
blk(s, 'simulink/Signal Routing/Mux', 'E R P', 'Inputs', '3');
blk(s, 'simulink/User-Defined Functions/Fcn', 'Discriminant', 'Expr', 'u(1)*u(1)-4*u(2)*u(3)');
blk(s, 'simulink/Discontinuities/Saturation', 'Stays real', 'UpperLimit', 'inf', 'LowerLimit', '0.01');
blk(s, 'simulink/Math Operations/Sqrt', 'Root');
blk(s, 'simulink/Math Operations/Add', 'E plus root', 'Inputs', '++');
blk(s, 'simulink/Math Operations/Gain', 'Board V', 'Gain', '0.5');
blk(s, 'simulink/Math Operations/Product', 'Current', 'Inputs', '*/');
blk(s, 'simulink/Math Operations/Gain', 'to mAh', 'Gain', '1/3.6');
blk(s, 'simulink/Math Operations/Add', 'Filter error', 'Inputs', '+-');
blk(s, 'simulink/Math Operations/Gain', 'Betaflight vbat filter', 'Gain', '1/R.tau_vbat');
blk(s, 'simulink/Continuous/Integrator', 'V reported', 'InitialCondition', 'R.v0');
ln(s, 'Charge drawn mAh/1', 'Open circuit V/1'); ln(s, 'Charge drawn mAh/1', 'Cell ohm/1');
ln(s, 'Cell ohm/1', 'Path/1'); ln(s, 'Path ohm/1', 'Path/2');
ln(s, 'Open circuit V/1', 'E R P/1'); ln(s, 'Path/1', 'E R P/2'); ln(s, 'P/1', 'E R P/3');
ln(s, 'E R P/1', 'Discriminant/1'); ln(s, 'Discriminant/1', 'Stays real/1'); ln(s, 'Stays real/1', 'Root/1');
ln(s, 'Open circuit V/1', 'E plus root/1'); ln(s, 'Root/1', 'E plus root/2'); ln(s, 'E plus root/1', 'Board V/1');
ln(s, 'P/1', 'Current/1'); ln(s, 'Board V/1', 'Current/2');
ln(s, 'Current/1', 'to mAh/1'); ln(s, 'to mAh/1', 'Charge drawn mAh/1');
ln(s, 'Board V/1', 'V/1'); ln(s, 'Current/1', 'I/1'); ln(s, 'Charge drawn mAh/1', 'Q/1');
ln(s, 'Board V/1', 'Filter error/1'); ln(s, 'V reported/1', 'Filter error/2');
ln(s, 'Filter error/1', 'Betaflight vbat filter/1'); ln(s, 'Betaflight vbat filter/1', 'V reported/1');
ln(s, 'V reported/1', 'V rep/1');
end

% ==================================================================== sensors
function sensors(s, S)
A = S.A;
% ---------- clock
blk(s, 'simulink/Sources/Digital Clock', 'clock', 'SampleTime', '0.001');
blk(s, 'simulink/Math Operations/Gain', 'ms', 'Gain', '1000');
blk(s, 'simulink/Math Operations/Rounding Function', 't ms', 'Operator', 'round');
ln(s, 'clock/1', 'ms/1'); ln(s, 'ms/1', 't ms/1');

% ---------- pose vector for the geometry blocks
sel(s, 'pose', 20, [A.x A.y A.h A.roll A.pitch A.yaw]);
ln(s, 'state/1', 'pose/1');
sel(s, 'person', S.n_scn, [S.px S.py S.ph S.hidden]);
ln(s, 'scn/1', 'person/1');

% ---------- 3901-L0X range, one frame per 33 ms
sel(s, 'tilt', 20, [A.roll A.pitch]);
ln(s, 'state/1', 'tilt/1');
sel(s, 'range in scn', S.n_scn, [S.surf S.r_fail S.r_stuck S.r_obj]);
ln(s, 'scn/1', 'range in scn/1');
sel(s, 'h for range', 20, A.h);
ln(s, 'state/1', 'h for range/1');
blk(s, 'simulink/Math Operations/Add', 'Lens height', 'Inputs', '++');
blk(s, 'simulink/Sources/Constant', 'lens', 'Value', 'R.lens_h');
ln(s, 'h for range/1', 'Lens height/1'); ln(s, 'lens/1', 'Lens height/2');
blk(s, 'simulink/Signal Routing/Mux', 'range mux', 'Inputs', '3');
ln(s, 'Lens height/1', 'range mux/1'); ln(s, 'tilt/1', 'range mux/2'); ln(s, 'range in scn/1', 'range mux/3');
blk(s, 'simulink/Discrete/Zero-Order Hold', 'Range frame 33 ms', 'SampleTime', '[0.033 0.007]');
ln(s, 'range mux/1', 'Range frame 33 ms/1');
blk(s, 'simulink/Signal Routing/Demux', 'range in', 'Outputs', '7');
ln(s, 'Range frame 33 ms/1', 'range in/1');
blk(s, 'simulink/Sources/Random Number', 'range noise', 'Mean', '0', 'Variance', 'R.range_sigma^2', ...
    'Seed', '100+R.seed', 'SampleTime', '[0.033 0.007]');
blk(s, 'simulink/Sources/Constant', 'rmin', 'Value', 'R.range_min');
blk(s, 'simulink/Sources/Constant', 'rmax', 'Value', 'R.range_max');
mfun(s, 'Range sensor', 'range_sensor.m');
for k = 1:7
    ln(s, sprintf('range in/%d', k), sprintf('Range sensor/%d', k));
end
ln(s, 'range noise/1', 'Range sensor/8'); ln(s, 'rmin/1', 'Range sensor/9'); ln(s, 'rmax/1', 'Range sensor/10');
frame_counter(s, 'Range frame n', '[0.033 0.007]');

% ---------- 3901-L0X flow, one frame per 15 ms
sel(s, 'vb', 20, [A.vbx A.vby A.vbz]);
sel(s, 'p', 20, A.p);
sel(s, 'q', 20, A.q);
sel(s, 'surface for flow', S.n_scn, S.surf);
sel(s, 'roll for flow', 20, A.roll);
sel(s, 'pitch for flow', 20, A.pitch);
ln(s, 'state/1', 'vb/1'); ln(s, 'state/1', 'p/1'); ln(s, 'state/1', 'q/1'); ln(s, 'scn/1', 'surface for flow/1');
ln(s, 'state/1', 'roll for flow/1'); ln(s, 'state/1', 'pitch for flow/1');
mfun(s, 'Flow geometry', 'flow_geom.m');
ln(s, 'vb/1', 'Flow geometry/1'); ln(s, 'p/1', 'Flow geometry/2'); ln(s, 'q/1', 'Flow geometry/3');
ln(s, 'Lens height/1', 'Flow geometry/4'); ln(s, 'surface for flow/1', 'Flow geometry/5');
ln(s, 'roll for flow/1', 'Flow geometry/6'); ln(s, 'pitch for flow/1', 'Flow geometry/7');
blk(s, 'simulink/Sources/Constant', 'rmin flow', 'Value', 'R.range_min');
blk(s, 'simulink/Sources/Constant', 'rmax flow', 'Value', 'R.range_max');
ln(s, 'rmin flow/1', 'Flow geometry/8'); ln(s, 'rmax flow/1', 'Flow geometry/9');
sel(s, 'r for flow', 20, A.r);
ln(s, 'state/1', 'r for flow/1');
blk(s, 'simulink/Sources/Constant', 'flow lever arm', 'Value', 'R.flow_arm_used');
ln(s, 'r for flow/1', 'Flow geometry/10'); ln(s, 'flow lever arm/1', 'Flow geometry/11');
blk(s, 'simulink/Math Operations/Gain', 'counts x', 'Gain', '1/R.flow_scale');
blk(s, 'simulink/Math Operations/Gain', 'counts y', 'Gain', '1/R.flow_scale');
blk(s, 'simulink/Discrete/Discrete-Time Integrator', 'count x', 'gainval', '1', 'SampleTime', '0.001');
blk(s, 'simulink/Discrete/Discrete-Time Integrator', 'count y', 'gainval', '1', 'SampleTime', '0.001');
ln(s, 'Flow geometry/1', 'counts x/1'); ln(s, 'Flow geometry/2', 'counts y/1');
ln(s, 'counts x/1', 'count x/1'); ln(s, 'counts y/1', 'count y/1');
sel(s, 'flow fail', S.n_scn, S.flow_fail);
ln(s, 'scn/1', 'flow fail/1');
blk(s, 'simulink/Signal Routing/Mux', 'flow mux', 'Inputs', '4');
ln(s, 'count x/1', 'flow mux/1'); ln(s, 'count y/1', 'flow mux/2'); ln(s, 'Flow geometry/3', 'flow mux/3');
ln(s, 'flow fail/1', 'flow mux/4');
blk(s, 'simulink/Discrete/Zero-Order Hold', 'Flow frame 15 ms', 'SampleTime', '[0.015 0.003]');
ln(s, 'flow mux/1', 'Flow frame 15 ms/1');
blk(s, 'simulink/Sources/Random Number', 'flow noise', 'Mean', '[0 0]', 'Variance', '[R.flow_noise^2 R.flow_noise^2]', ...
    'Seed', '[200 201]+R.seed', 'SampleTime', '[0.015 0.003]');
blk(s, 'simulink/Sources/Random Number', 'quality noise', 'Mean', 'R.flow_q', 'Variance', '36', ...
    'Seed', '300+R.seed', 'SampleTime', '[0.015 0.003]');
add_block('simulink/User-Defined Functions/MATLAB Function', [s '/Flow counts']);
rt = sfroot;
ch = rt.find('-isa', 'Stateflow.EMChart', 'Path', [s '/Flow counts']);
ch.Script = sprintf(['function [dx, dy, q] = flow_counts(u, n, qn)\n' ...
    '%%FLOW_COUNTS  One PMW3901 frame: whole counts since the last frame, the remainder carried (sensor model).\n' ...
    'persistent lx ly rx ry\n' ...
    'if isempty(lx), lx = u(1); ly = u(2); rx = 0; ry = 0; end\n' ...
    'cx = u(1) - lx + rx; cy = u(2) - ly + ry;\n' ...
    'lx = u(1); ly = u(2);\n' ...
    'dx = round(cx + n(1)); dy = round(cy + n(2));\n' ...
    'rx = cx - round(cx); ry = cy - round(cy);\n' ...
    'q = max(0, min(255, round(qn)));\n' ...
    'if u(3) < 0.5 || u(4) > 0.5, q = 0; end\n' ...
    'end\n']);
ln(s, 'Flow frame 15 ms/1', 'Flow counts/1'); ln(s, 'flow noise/1', 'Flow counts/2'); ln(s, 'quality noise/1', 'Flow counts/3');
frame_counter(s, 'Flow frame n', '[0.015 0.003]');

% ---------- front VL53L5CX, 4 x 4 at 30 Hz
sel(s, 'front in scn', S.n_scn, [S.ambient S.front_dead]);
ln(s, 'scn/1', 'front in scn/1');
blk(s, 'simulink/Signal Routing/Mux', 'front mux', 'Inputs', '3');
ln(s, 'pose/1', 'front mux/1'); ln(s, 'person/1', 'front mux/2'); ln(s, 'front in scn/1', 'front mux/3');
blk(s, 'simulink/Discrete/Zero-Order Hold', 'Front frame 33 ms', 'SampleTime', '[0.033 0.011]');
ln(s, 'front mux/1', 'Front frame 33 ms/1');
sel(s, 'pose f', 12, 1:6); sel(s, 'person f', 12, 7:10); sel(s, 'ambient f', 12, 11); sel(s, 'front dead', 12, 12);
ln(s, 'Front frame 33 ms/1', 'pose f/1'); ln(s, 'Front frame 33 ms/1', 'person f/1');
ln(s, 'Front frame 33 ms/1', 'ambient f/1'); ln(s, 'Front frame 33 ms/1', 'front dead/1');
blk(s, 'simulink/Sources/Constant', 'walls', 'Value', 'R.walls(:)');
blk(s, 'simulink/Sources/Random Number', 'front noise', 'Mean', 'zeros(16,1)', 'Variance', 'ones(16,1)', ...
    'Seed', '(400:415)+R.seed', 'SampleTime', '[0.033 0.011]');
blk(s, 'simulink/Sources/Constant', 'front cfg', 'Value', ...
    '[R.front_x; R.front_z; R.tof_sigma_rel; R.tof_sigma_abs; R.person_r; R.refl_person; R.refl_wall; R.refl_floor; R.range_17_dark; 1.9; 0.9; 2; 40; R.front_y]');
mfun(s, 'VL53L5CX zones', 'tof_front.m');
ln(s, 'pose f/1', 'VL53L5CX zones/1'); ln(s, 'person f/1', 'VL53L5CX zones/2'); ln(s, 'walls/1', 'VL53L5CX zones/3');
ln(s, 'ambient f/1', 'VL53L5CX zones/4'); ln(s, 'front noise/1', 'VL53L5CX zones/5'); ln(s, 'front cfg/1', 'VL53L5CX zones/6');
frame_counter(s, 'Front frame n', '[0.033 0.011]');
blk(s, 'simulink/Sources/Constant', 'front found', 'Value', 'R.front_fitted');
blk(s, 'simulink/Logic and Bit Operations/Compare To Zero', 'front alive', 'relop', '==');
blk(s, 'simulink/Signal Attributes/Data Type Conversion', 'front ok d', 'OutDataTypeStr', 'double');
blk(s, 'simulink/Math Operations/Product', 'front ok', 'Inputs', '2');
sel(s, 'front dead now', S.n_scn, S.front_dead);
ln(s, 'scn/1', 'front dead now/1'); ln(s, 'front dead now/1', 'front alive/1'); ln(s, 'front alive/1', 'front ok d/1');
ln(s, 'front ok d/1', 'front ok/1'); ln(s, 'front found/1', 'front ok/2');
blk(s, 'simulink/Sinks/Terminator', 'unused dead');
ln(s, 'front dead/1', 'unused dead/1');

% ---------- rear VL53L1X (optional), one zone at 15 Hz
blk(s, 'simulink/Signal Routing/Mux', 'rear mux', 'Inputs', '2');
ln(s, 'pose/1', 'rear mux/1'); ln(s, 'person/1', 'rear mux/2');
blk(s, 'simulink/Discrete/Zero-Order Hold', 'Rear frame 66 ms', 'SampleTime', '[0.066 0.031]');
ln(s, 'rear mux/1', 'Rear frame 66 ms/1');
sel(s, 'pose r', 10, 1:6); sel(s, 'person r', 10, 7:10);
ln(s, 'Rear frame 66 ms/1', 'pose r/1'); ln(s, 'Rear frame 66 ms/1', 'person r/1');
blk(s, 'simulink/Sources/Random Number', 'rear noise', 'Mean', '0', 'Variance', '1', 'Seed', '500+R.seed', ...
    'SampleTime', '[0.066 0.031]');
blk(s, 'simulink/Sources/Constant', 'rear cfg', 'Value', ...
    '[R.rear_x; R.rear_z; R.tof_sigma_rel; R.tof_sigma_abs; R.person_r; R.refl_person; R.refl_wall; R.refl_floor; 1.25]');
mfun(s, 'VL53L1X zone', 'tof_rear.m');
ln(s, 'pose r/1', 'VL53L1X zone/1'); ln(s, 'person r/1', 'VL53L1X zone/2'); ln(s, 'walls/1', 'VL53L1X zone/3');
ln(s, 'rear noise/1', 'VL53L1X zone/4'); ln(s, 'rear cfg/1', 'VL53L1X zone/5');
frame_counter(s, 'Rear frame n', '[0.066 0.031]');
blk(s, 'simulink/Sources/Constant', 'rear fitted', 'Value', 'R.rear_fitted');
blk(s, 'simulink/Logic and Bit Operations/Compare To Zero', 'rear alive', 'relop', '==');
blk(s, 'simulink/Signal Attributes/Data Type Conversion', 'rear ok d', 'OutDataTypeStr', 'double');
blk(s, 'simulink/Math Operations/Product', 'rear ok', 'Inputs', '2');
sel(s, 'rear dead now', S.n_scn, S.rear_dead);
ln(s, 'scn/1', 'rear dead now/1'); ln(s, 'rear dead now/1', 'rear alive/1'); ln(s, 'rear alive/1', 'rear ok d/1');
ln(s, 'rear ok d/1', 'rear ok/1'); ln(s, 'rear fitted/1', 'rear ok/2');

% ---------- the companion's input vector (fcsil.h FCSIL_S_*)
blk(s, 'simulink/Sources/Constant', 'i2c errors', 'Value', '0');
sel(s, 'ai dead', S.n_scn, S.ai_dead);
ln(s, 'scn/1', 'ai dead/1');
blk(s, 'simulink/Signal Routing/Mux', 'sens mux', 'Inputs', '22');
items = {'t ms/1', 'Range frame n/1', 'Range sensor/1', 'Range sensor/2', 'Flow frame n/1', 'Flow counts/1', ...
    'Flow counts/2', 'Flow counts/3', 'front found/1', 'front ok/1', 'Front frame n/1', 'VL53L5CX zones/1', ...
    'VL53L5CX zones/2', 'VL53L5CX zones/3', 'VL53L5CX zones/4', 'rear fitted/1', 'rear ok/1', 'Rear frame n/1', ...
    'VL53L1X zone/1', 'VL53L1X zone/2', 'i2c errors/1', 'ai dead/1'};
for k = 1:numel(items)
    ln(s, items{k}, sprintf('sens mux/%d', k));
end
ln(s, 'sens mux/1', 'sens/1');

% ---------- what Betaflight reads (fcsil.h FCSIL_B_*)
sel(s, 'pilot', S.n_scn, [S.arm S.ovr S.stick]);
ln(s, 'scn/1', 'pilot/1');
sel(s, 'att', 20, [A.roll A.pitch A.yaw]);
ln(s, 'state/1', 'att/1');
blk(s, 'simulink/Math Operations/Gain', 'att deg', 'Gain', '180/pi');
ln(s, 'att/1', 'att deg/1');
blk(s, 'simulink/Sources/Constant', 'level err', 'Value', '[R.trim_roll; R.trim_pitch; 0]');
blk(s, 'simulink/Math Operations/Add', 'estimate', 'Inputs', '+-');
ln(s, 'att deg/1', 'estimate/1'); ln(s, 'level err/1', 'estimate/2');
sel(s, 'rates', 20, [A.p A.q A.r]);
ln(s, 'state/1', 'rates/1');
blk(s, 'simulink/Math Operations/Gain', 'rates deg', 'Gain', '180/pi');
ln(s, 'rates/1', 'rates deg/1');
sel(s, 'accel', 20, [A.fx A.fy A.fz]);
ln(s, 'state/1', 'accel/1');
blk(s, 'simulink/Sources/Random Number', 'vibration', 'Mean', 'zeros(3,1)', 'Variance', 'ones(3,1)', ...
    'Seed', '[600 601 602]+R.seed', 'SampleTime', '0.001');
blk(s, 'simulink/Logic and Bit Operations/Compare To Constant', 'motors running', 'relop', '>', 'const', '0.02');
blk(s, 'simulink/Signal Attributes/Data Type Conversion', 'running d', 'OutDataTypeStr', 'double');
ln(s, 'T/1', 'motors running/1'); ln(s, 'motors running/1', 'running d/1');
blk(s, 'simulink/Math Operations/Gain', 'vib span', 'Gain', 'R.acc_vib-R.acc_rest');
blk(s, 'simulink/Sources/Constant', 'rest', 'Value', 'R.acc_rest');
blk(s, 'simulink/Math Operations/Add', 'noise level', 'Inputs', '++');
ln(s, 'running d/1', 'vib span/1'); ln(s, 'vib span/1', 'noise level/1'); ln(s, 'rest/1', 'noise level/2');
blk(s, 'simulink/Math Operations/Product', 'accel noise', 'Inputs', '2');
ln(s, 'vibration/1', 'accel noise/1'); ln(s, 'noise level/1', 'accel noise/2');
blk(s, 'simulink/Math Operations/Add', 'accel measured', 'Inputs', '++');
ln(s, 'accel/1', 'accel measured/1'); ln(s, 'accel noise/1', 'accel measured/2');
blk(s, 'simulink/Sources/Constant', 'LQ', 'Value', '100');
sel(s, 'bf faults', S.n_scn, [S.reply_dead S.port_dead S.acc_uncal]);
ln(s, 'scn/1', 'bf faults/1');
blk(s, 'simulink/User-Defined Functions/Fcn', 'tilt deg', 'Expr', 'acos(cos(u(1))*cos(u(2))*0.9999999)*57.29578');
ln(s, 'tilt/1', 'tilt deg/1');
blk(s, 'simulink/Sources/Constant', 'min_check', 'Value', '1050');
blk(s, 'simulink/Sources/Constant', 'spare', 'Value', '0');
blk(s, 'simulink/Signal Routing/Mux', 'bf mux', 'Inputs', '13');
items = {'t ms/1', 'pilot/1', 'estimate/1', 'rates deg/1', 'accel measured/1', 'V rep/1', 'I/1', 'Q/1', 'LQ/1', ...
    'bf faults/1', 'tilt deg/1', 'min_check/1', 'spare/1'};
for k = 1:numel(items)
    ln(s, items{k}, sprintf('bf mux/%d', k));
end
ln(s, 'bf mux/1', 'bf in/1');
end

function frame_counter(s, name, ts)
% A counter that steps once per sensor frame (the companion sees a new frame when it changes).
blk(s, 'simulink/Sources/Constant', [name ' one'], 'Value', '1', 'SampleTime', ts);
blk(s, 'simulink/Math Operations/Add', name, 'Inputs', '++');
blk(s, 'simulink/Discrete/Unit Delay', [name ' z'], 'InitialCondition', '0', 'SampleTime', ts);
ln(s, [name ' one/1'], [name '/1']); ln(s, [name ' z/1'], [name '/2']); ln(s, [name '/1'], [name ' z/1']);
end

% ===================================================================== vision
function vision(s, S)
A = S.A;
sel(s, 'pose', 20, [A.x A.y A.h A.roll A.pitch A.yaw]);
ln(s, 'state/1', 'pose/1');
blk(s, 'simulink/Math Operations/Gain', 'deg', 'Gain', 'diag([1 1 1 180/pi 180/pi 180/pi])', 'Multiplication', 'Matrix(K*u)');
ln(s, 'pose/1', 'deg/1');
sel(s, 'person', S.n_scn, [S.px S.py S.ph S.hidden S.pspeed]);
ln(s, 'scn/1', 'person/1');
blk(s, 'simulink/Signal Routing/Mux', 'scene', 'Inputs', '2');
ln(s, 'deg/1', 'scene/1'); ln(s, 'person/1', 'scene/2');
blk(s, 'simulink/Discrete/Delay', 'Exposure to read', 'DelayLengthSource', 'Input port', 'DelayLengthUpperLimit', '120', ...
    'InitialCondition', '0', 'SampleTime', '0.001');
blk(s, 'simulink/Sources/Constant', 'T cam steps', 'Value', 'max(R.T_cam_steps,1)', 'SampleTime', '0.001');
ln(s, 'scene/1', 'Exposure to read/1'); ln(s, 'T cam steps/1', 'Exposure to read/2');
sel(s, 'script faults', S.n_scn, [S.script S.ai_dead S.ai_frozen S.ai_cam]);
ln(s, 'scn/1', 'script faults/1');
blk(s, 'simulink/Sources/Digital Clock', 'clock', 'SampleTime', '0.001');
blk(s, 'simulink/Sources/Constant', 'timing', 'Value', '[R.T_cam; R.T_py]');
blk(s, 'simulink/Signal Routing/Mux', 'to app', 'Inputs', '5');
ln(s, 'clock/1', 'to app/1'); ln(s, 'timing/1', 'to app/2'); ln(s, 'Exposure to read/1', 'to app/3');
ln(s, 'script faults/1', 'to app/4'); ln(s, 'ring/1', 'to app/5');
blk(s, 'simulink/Discrete/Zero-Order Hold', 'Camera frame hit', 'SampleTime', '[0.033 0]');
ln(s, 'to app/1', 'Camera frame hit/1');
blk(s, 'simulink/User-Defined Functions/Interpreted MATLAB Function', 'Onboard app', 'MATLABFcn', 'maixcam_step', ...
    'OutputDimensions', '68', 'SampleTime', '[0.033 0]');
ln(s, 'Camera frame hit/1', 'Onboard app/1');
ln(s, 'Onboard app/1', 'ai cmd/1');
end
