function file = build_pursuit_pid_tune(D)
%BUILD_PURSUIT_PID_TUNE  Builds pursuit_pid_tune.slx: default and proposed Betaflight gains in parallel closed attitude
%   loops on one axis, with the same command, gust and gyro noise. Each loop holds the Betaflight PID path (level gain,
%   attitude PT3, I-term relax, D on the filtered gyro), the mixer limits, the thrust curve, the motor lag and the airframe.
here = fileparts(mfilename('fullpath'));
model = 'pursuit_pid_tune';
file = fullfile(here, [model '.slx']);
if bdIsLoaded(model), close_system(model, 0); end
if isfile(file), delete(file); end
new_system(model, 'Model');
set_param(model, 'SolverType', 'Fixed-step', 'Solver', 'FixedStepDiscrete', 'FixedStep', 'Ts', 'StopTime', 'T', ...
    'SaveOutput', 'off', 'SaveState', 'off', 'SaveTime', 'off', 'ReturnWorkspaceOutputs', 'on', 'SignalLogging', 'off');
hws = get_param(model, 'ModelWorkspace');
fn = fieldnames(D);
for k = 1:numel(fn), assignin(hws, fn{k}, D.(fn{k})); end

add_block('simulink/Sources/From Workspace', [model '/Attitude command'], 'Position', [40 60 150 90], ...
    'VariableName', '[cmd_t cmd_v]', 'SampleTime', 'Ts', 'Interpolate', 'off', 'OutputAfterFinalValue', 'Holding final value');
add_block('simulink/Sources/From Workspace', [model '/Gust moment'], 'Position', [40 150 150 180], ...
    'VariableName', '[gust_t gust_v]', 'SampleTime', 'Ts', 'Interpolate', 'off', 'OutputAfterFinalValue', 'Holding final value');
add_block('dspsrcs4/Signal From Workspace', [model '/Gyro noise'], 'Position', [40 240 150 270], 'X', 'noise_gain * vib', 'Ts', 'Ts', 'nsamps', '1');
make_loop(model, 'Default gains', [320 40 500 170], 'A');
make_loop(model, 'Proposed gains', [320 230 500 360], 'B');
for nm = {'Default gains', 'Proposed gains'}
    add_line(model, 'Attitude command/1', [nm{1} '/1'], 'autorouting', 'smart');
    add_line(model, 'Gust moment/1', [nm{1} '/2'], 'autorouting', 'smart');
    add_line(model, 'Gyro noise/1', [nm{1} '/3'], 'autorouting', 'smart');
end
add_block('simulink/Sinks/Scope', [model '/Attitude'], 'Position', [720 40 780 110], 'NumInputPorts', '3');
add_line(model, 'Attitude command/1', 'Attitude/1', 'autorouting', 'smart');
h = add_line(model, 'Default gains/1', 'Attitude/2', 'autorouting', 'smart'); set_param(h, 'Name', 'Default');
h = add_line(model, 'Proposed gains/1', 'Attitude/3', 'autorouting', 'smart'); set_param(h, 'Name', 'Proposed');
add_block('simulink/Sinks/Scope', [model '/Motor command'], 'Position', [720 200 780 260], 'NumInputPorts', '2');
add_line(model, 'Default gains/3', 'Motor command/1', 'autorouting', 'smart');
add_line(model, 'Proposed gains/3', 'Motor command/2', 'autorouting', 'smart');
logs = {'Default gains/1', 'att_A'; 'Proposed gains/1', 'att_B'; 'Default gains/2', 'rate_A'; 'Proposed gains/2', 'rate_B'; ...
    'Default gains/3', 'mix_A'; 'Proposed gains/3', 'mix_B'; 'Default gains/4', 'umax_A'; 'Proposed gains/4', 'umax_B'};
for k = 1:size(logs, 1)
    nm = ['log ' logs{k, 2}];
    add_block('simulink/Sinks/To Workspace', [model '/' nm], 'Position', [860 20 + 45 * k 950 45 + 45 * k], ...
        'VariableName', logs{k, 2}, 'SaveFormat', 'Array', 'SampleTime', 'Ts');
    add_line(model, logs{k, 1}, [nm '/1'], 'autorouting', 'smart');
end
try
    sc = get_param([model '/Attitude'], 'ScopeConfiguration');
    sc.Title = 'Attitude, deg: command, default, proposed'; sc.ShowLegend = true;
    sm = get_param([model '/Motor command'], 'ScopeConfiguration');
    sm.Title = 'Mixer output: default, proposed'; sm.ShowLegend = true;
catch ME
    fprintf('Scope labels not set: %s\n', ME.message);
end
save_system(model, file);
end

function make_loop(model, name, pos, x)
s = [model '/' name];
add_block('built-in/Subsystem', s, 'Position', pos);
b = @(lib, nm, p, varargin) add_block(lib, [s '/' nm], 'Position', p, varargin{:});
sum_ = 'simulink/Math Operations/Sum'; gain = 'simulink/Math Operations/Gain';
b('simulink/Ports & Subsystems/In1', 'Attitude command', [20 60 50 75]);
b('simulink/Ports & Subsystems/In1', 'Gust moment', [1040 420 1070 435]);
b('simulink/Ports & Subsystems/In1', 'Gyro noise', [1340 330 1370 345], 'Orientation', 'left');
b(sum_, 'Attitude error', [90 55 110 80], 'Inputs', '+-', 'IconShape', 'round');
b(gain, 'Level gain', [140 50 190 85], 'Gain', ['Kl_' x]);
b('simulink/Discrete/Discrete Filter', 'Attitude PT3', [220 45 300 90], 'Numerator', 'pt3n', 'Denominator', 'pt3d', 'SampleTime', 'Ts');
b(sum_, 'Rate error', [330 55 350 80], 'Inputs', '+-', 'IconShape', 'round');
b(gain, 'P', [420 20 470 55], 'Gain', ['Kp_' x]);
b('simulink/Discrete/Discrete Filter', 'Relax PT1', [330 130 400 165], 'Numerator', 'relax_n', 'Denominator', 'relax_d', 'SampleTime', 'Ts');
b(sum_, 'Setpoint HPF', [420 135 440 160], 'Inputs', '+-', 'IconShape', 'round');
b('simulink/Math Operations/Abs', 'Abs', [460 135 490 160]);
b('simulink/Math Operations/Gain', 'Per threshold', [505 130 555 165], 'Gain', '1 / relax_thr');
b('simulink/Sources/Constant', 'One', [505 185 535 205], 'Value', '1', 'SampleTime', 'Ts');
b(sum_, 'Relax factor', [570 145 590 170], 'Inputs', '+-', 'IconShape', 'round');
b('simulink/Discontinuities/Saturation', 'Relax limit', [605 140 640 175], 'UpperLimit', '1', 'LowerLimit', '0');
b('simulink/Math Operations/Product', 'Relaxed error', [660 90 690 125]);
b('simulink/Discrete/Discrete-Time Integrator', 'I', [720 85 770 125], 'gainval', ['Ki_' x], 'SampleTime', 'Ts', ...
    'IntegratorMethod', 'Integration: Forward Euler', 'LimitOutput', 'on', 'UpperSaturationLimit', '400', 'LowerSaturationLimit', '-400');
b(sum_, 'PID sum', [810 40 835 110], 'Inputs', '++-', 'IconShape', 'rectangular');
b('simulink/Discontinuities/Saturation', 'PID limit', [855 55 890 95], 'UpperLimit', 'pidsum', 'LowerLimit', '-pidsum');
b(gain, 'Mixer scale', [905 55 945 95], 'Gain', '1 / 1000');
b('simulink/Discrete/Delay', 'Output delay', [960 55 1000 95], 'DelayLength', 'td_steps', 'SampleTime', 'Ts');
b(gain, 'Output range', [1015 55 1055 95], 'Gain', 'du');
b('simulink/Sources/Constant', 'Hover output', [1015 125 1055 145], 'Value', 'u_h', 'SampleTime', 'Ts');
b(sum_, 'Motors up', [1085 50 1105 85], 'Inputs', '++', 'IconShape', 'rectangular');
b(sum_, 'Motors down', [1085 125 1105 160], 'Inputs', '+-', 'IconShape', 'rectangular');
b('simulink/Discontinuities/Saturation', 'Limit up', [1120 50 1155 85], 'UpperLimit', 'u_hi', 'LowerLimit', 'u_lo');
b('simulink/Discontinuities/Saturation', 'Limit down', [1120 125 1155 160], 'UpperLimit', 'u_hi', 'LowerLimit', 'u_lo');
b('simulink/Lookup Tables/1-D Lookup Table', 'Thrust up', [1175 45 1225 90], 'BreakpointsForDimension1', 'u_bp', 'Table', 'T_tab');
b('simulink/Lookup Tables/1-D Lookup Table', 'Thrust down', [1175 120 1225 165], 'BreakpointsForDimension1', 'u_bp', 'Table', 'T_tab');
b('simulink/Sources/Constant', 'Hover thrust', [1175 195 1225 215], 'Value', 'T_h', 'SampleTime', 'Ts');
b(sum_, 'Up from hover', [1245 50 1265 85], 'Inputs', '+-', 'IconShape', 'rectangular');
b(sum_, 'Down from hover', [1245 125 1265 160], 'Inputs', '+-', 'IconShape', 'rectangular');
b('simulink/Discrete/Discrete Filter', 'Motor lag up', [1285 45 1355 90], 'Numerator', 'km', 'Denominator', '[1 km - 1]', 'SampleTime', 'Ts');
b('simulink/Discrete/Discrete Filter', 'Motor lag down', [1285 120 1355 165], 'Numerator', 'km', 'Denominator', '[1 km - 1]', 'SampleTime', 'Ts');
b(sum_, 'Thrust difference', [1375 80 1395 130], 'Inputs', '+-', 'IconShape', 'rectangular');
b(gain, 'Per motor', [1410 85 1450 125], 'Gain', '0.5');
b(gain, 'Gust to thrust', [1100 415 1160 445], 'Gain', '1 / (4 * arm)');
b(sum_, 'Add gust', [1470 90 1490 130], 'Inputs', '++', 'IconShape', 'rectangular');
b('simulink/Discrete/Discrete State-Space', 'Airframe', [1510 85 1600 135], 'A', 'Ad', 'B', 'Bd', 'C', 'Cd', 'D', 'Dd', 'SampleTime', 'Ts');
b(sum_, 'Gyro reads', [1300 325 1325 350], 'Inputs', '++', 'IconShape', 'round', 'Orientation', 'left');
b('dsparch4/Biquad Filter', 'Gyro filters', [1120 312 1220 362], 'Orientation', 'left', 'FilterSource', 'Dialog parameters', ...
    'IIRFiltStruct', 'Direct form II transposed', 'BiQuadCoeffs', 'sos_g', 'ScaleValues', '1');
b('dsparch4/Biquad Filter', 'D filters', [560 240 640 290], 'FilterSource', 'Dialog parameters', 'IIRFiltStruct', 'Direct form II transposed', ...
    'BiQuadCoeffs', 'sos_d', 'ScaleValues', '1');
b('simulink/Discrete/Discrete Filter', 'Derivative', [665 240 735 290], 'Numerator', 'dnum', 'Denominator', '[1 0]', 'SampleTime', 'Ts');
b(gain, 'D', [760 245 800 285], 'Gain', ['Kd_' x]);
b('simulink/Discrete/Discrete-Time Integrator', 'Attitude estimate', [150 340 210 380], 'gainval', '1', 'SampleTime', 'Ts', ...
    'IntegratorMethod', 'Integration: Forward Euler', 'Orientation', 'left');
b('simulink/Math Operations/MinMax', 'Highest motor', [1200 240 1230 280], 'Function', 'max', 'Inputs', '2');
b('simulink/Ports & Subsystems/Out1', 'Attitude', [30 400 60 415], 'Orientation', 'left');
b('simulink/Ports & Subsystems/Out1', 'Filtered gyro', [30 450 60 465], 'Orientation', 'left');
b('simulink/Ports & Subsystems/Out1', 'Mixer output', [1000 10 1030 25]);
b('simulink/Ports & Subsystems/Out1', 'Highest motor output', [1300 250 1330 265]);
L = {'Attitude command/1','Attitude error/1'; 'Attitude error/1','Level gain/1'; 'Level gain/1','Attitude PT3/1'; ...
    'Attitude PT3/1','Rate error/1'; 'Rate error/1','P/1'; 'P/1','PID sum/1'; ...
    'Attitude PT3/1','Relax PT1/1'; 'Attitude PT3/1','Setpoint HPF/1'; 'Relax PT1/1','Setpoint HPF/2'; 'Setpoint HPF/1','Abs/1'; ...
    'Abs/1','Per threshold/1'; 'One/1','Relax factor/1'; 'Per threshold/1','Relax factor/2'; 'Relax factor/1','Relax limit/1'; ...
    'Rate error/1','Relaxed error/1'; 'Relax limit/1','Relaxed error/2'; 'Relaxed error/1','I/1'; 'I/1','PID sum/2'; ...
    'PID sum/1','PID limit/1'; 'PID limit/1','Mixer scale/1'; 'Mixer scale/1','Output delay/1'; 'Output delay/1','Output range/1'; ...
    'Hover output/1','Motors up/1'; 'Output range/1','Motors up/2'; 'Hover output/1','Motors down/1'; 'Output range/1','Motors down/2'; ...
    'Motors up/1','Limit up/1'; 'Motors down/1','Limit down/1'; 'Limit up/1','Thrust up/1'; 'Limit down/1','Thrust down/1'; ...
    'Thrust up/1','Up from hover/1'; 'Hover thrust/1','Up from hover/2'; 'Thrust down/1','Down from hover/1'; 'Hover thrust/1','Down from hover/2'; ...
    'Up from hover/1','Motor lag up/1'; 'Down from hover/1','Motor lag down/1'; 'Motor lag up/1','Thrust difference/1'; 'Motor lag down/1','Thrust difference/2'; ...
    'Thrust difference/1','Per motor/1'; 'Per motor/1','Add gust/1'; 'Gust moment/1','Gust to thrust/1'; 'Gust to thrust/1','Add gust/2'; ...
    'Add gust/1','Airframe/1'; 'Airframe/1','Gyro reads/1'; 'Gyro noise/1','Gyro reads/2'; 'Gyro reads/1','Gyro filters/1'; ...
    'Gyro filters/1','D filters/1'; 'D filters/1','Derivative/1'; 'Derivative/1','D/1'; 'D/1','PID sum/3'; 'Gyro filters/1','Rate error/2'; ...
    'Gyro filters/1','Attitude estimate/1'; 'Attitude estimate/1','Attitude error/2'; 'Attitude estimate/1','Attitude/1'; ...
    'Gyro filters/1','Filtered gyro/1'; 'PID limit/1','Mixer output/1'; 'Limit up/1','Highest motor/1'; 'Limit down/1','Highest motor/2'; ...
    'Highest motor/1','Highest motor output/1'};
for k = 1:size(L, 1), add_line(s, L{k, 1}, L{k, 2}, 'autorouting', 'smart'); end
end
