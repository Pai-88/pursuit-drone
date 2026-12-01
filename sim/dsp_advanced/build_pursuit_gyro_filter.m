function info = build_pursuit_gyro_filter(doSim)
%BUILD_PURSUIT_GYRO_FILTER  Builds and runs pursuit_gyro_filter.slx: one noise source, the default and the comparison
%   filter stacks in parallel, each inside its own closed attitude loop, with a Spectrum Analyzer and a Scope.
%   Roll axis, ICM-42688-P at 8 kHz, nominal plant from sim/simulink/pursuit_params.m, steady hover rpm.
if nargin < 1, doSim = true; end
here = fileparts(mfilename('fullpath')); addpath(here);
maxNumCompThreads(2);
model = 'pursuit_gyro_filter';
file = fullfile(here, [model '.slx']);
D = da_sim_data();
if bdIsLoaded(model), close_system(model, 0); end
if isfile(file), delete(file); end
new_system(model, 'Model');
set_param(model, 'SolverType', 'Fixed-step', 'Solver', 'FixedStepDiscrete', 'FixedStep', num2str(D.Ts, 17), 'StopTime', num2str(D.T), ...
    'SaveOutput', 'off', 'SaveState', 'off', 'SaveTime', 'off', 'ReturnWorkspaceOutputs', 'on', ...
    'SignalLogging', 'off');
hws = get_param(model, 'ModelWorkspace');
fn = setdiff(fieldnames(D), {'compare_name'});
for k = 1:numel(fn), assignin(hws, fn{k}, D.(fn{k})); end

% noise source
ns = [model '/Gyro noise'];
add_block('built-in/Subsystem', ns, 'Position', [60 200 170 260]);
add_block('dspsrcs4/Random Source', [ns '/Sensor noise'], 'Position', [40 40 110 90], 'SrcType', 'Gaussian', 'MeanVal', '0', ...
    'VarVal', 'white_var', 'RepMode', 'Specify seed', 'rawSeed', '42', 'IsInherit', 'off', 'SampTime', 'Ts', 'SampFrame', '1');
add_block('dspsrcs4/Signal From Workspace', [ns '/Rotor and frame vibration'], 'Position', [40 130 110 180], 'X', 'vib', 'Ts', 'Ts', 'nsamps', '1');
add_block('simulink/Math Operations/Add', [ns '/Sum'], 'Position', [200 85 230 135], 'Inputs', '++');
add_block('simulink/Ports & Subsystems/Out1', [ns '/Noise'], 'Position', [290 100 320 120]);
add_line(ns, 'Sensor noise/1', 'Sum/1'); add_line(ns, 'Rotor and frame vibration/1', 'Sum/2'); add_line(ns, 'Sum/1', 'Noise/1');

add_block('simulink/Sources/Step', [model '/Attitude command'], 'Position', [60 80 100 120], 'Time', 'step_t', ...
    'After', 'step_deg', 'SampleTime', 'Ts');
make_loop(model, 'Attitude loop, default filters', [300 40 470 150], 'sosD_g', 'sosD_d');
make_loop(model, 'Attitude loop, comparison filters', [300 240 470 350], 'sosB_g', 'sosB_d');
A = 'Attitude loop, default filters'; B = 'Attitude loop, comparison filters';
add_line(model, 'Attitude command/1', [A '/1'], 'autorouting', 'smart');
add_line(model, 'Attitude command/1', [B '/1'], 'autorouting', 'smart');
add_line(model, 'Gyro noise/1', [A '/2'], 'autorouting', 'smart');
add_line(model, 'Gyro noise/1', [B '/2'], 'autorouting', 'smart');

add_block('dspsnks4/Spectrum Analyzer', [model '/Gyro spectrum'], 'Position', [720 150 800 230], 'NumInputPorts', '3');
add_block('simulink/Sinks/Scope', [model '/Attitude'], 'Position', [720 30 780 90], 'NumInputPorts', '3');
add_line(model, 'Attitude command/1', 'Attitude/1', 'autorouting', 'smart');
h2 = add_line(model, [A '/1'], 'Attitude/2', 'autorouting', 'smart');
h3 = add_line(model, [B '/1'], 'Attitude/3', 'autorouting', 'smart');
set_param(h2, 'Name', 'Default stack'); set_param(h3, 'Name', D.compare_name);
add_line(model, 'Gyro noise/1', 'Gyro spectrum/1', 'autorouting', 'smart');
add_line(model, [A '/2'], 'Gyro spectrum/2', 'autorouting', 'smart');
add_line(model, [B '/2'], 'Gyro spectrum/3', 'autorouting', 'smart');
logs = {[A '/1'], 'att_d'; [B '/1'], 'att_b'; [A '/2'], 'yP_d'; [B '/2'], 'yP_b'; [A '/3'], 'u_d'; [B '/3'], 'u_b'};
for k = 1:size(logs, 1)
    nm = ['log ' logs{k, 2}];
    add_block('simulink/Sinks/To Workspace', [model '/' nm], 'Position', [560 360 + 40 * k 640 385 + 40 * k], ...
        'VariableName', logs{k, 2}, 'SaveFormat', 'Array', 'SampleTime', 'Ts');
    add_line(model, logs{k, 1}, [nm '/1'], 'autorouting', 'smart');
end
try
    cfg = get_param([model '/Gyro spectrum'], 'ScopeConfiguration');
    cfg.Title = ['Gyro spectrum: raw, default, ' lower(D.compare_name)];
    cfg.ChannelNames = {'Raw gyro noise', 'Default stack', D.compare_name};
    cfg.FrequencyScale = 'Log'; cfg.ShowLegend = true;
    cfg.PlotAsTwoSidedSpectrum = false;
catch ME
    fprintf('Spectrum Analyzer labels not set: %s\n', ME.message);
end
try
    sc = get_param([model '/Attitude'], 'ScopeConfiguration');
    sc.Title = 'Roll attitude, deg'; sc.ShowLegend = true;
catch ME
    fprintf('Scope labels not set: %s\n', ME.message);
end
save_system(model, file);
info.file = file;
if doSim
    o = sim(model);
    i0 = round(0.5 / D.Ts) + 1; i1 = round((D.step_t - 0.05) / D.Ts);
    w = @(v) rms(v(i0:i1) - mean(v(i0:i1)));
    info.rmsP = [w(o.yP_d(:)), w(o.yP_b(:))];
    info.rmsU = [w(o.u_d(:)), w(o.u_b(:))];
    info.dB_P = 20 * log10(info.rmsP(2) / info.rmsP(1));
    info.dB_U = 20 * log10(info.rmsU(2) / info.rmsU(1));
    info.att_end = [o.att_d(end), o.att_b(end)];
    info.att_max = [max(abs(o.att_d(:))), max(abs(o.att_b(:)))];
    save(fullfile(here, 'out', 'simulink_result.mat'), 'info');
    fprintf('Simulink closed loop: P input rms default %.3f, comparison %.3f deg/s (%+.2f dB); motor command rms %.3f, %.3f %% (%+.2f dB)\n', ...
        info.rmsP, info.dB_P, info.rmsU, info.dB_U);
    save_system(model, file);
end
end

function make_loop(model, name, pos, sosG, sosD)
s = [model '/' name];
add_block('built-in/Subsystem', s, 'Position', pos);
b = @(lib, nm, p, varargin) add_block(lib, [s '/' nm], 'Position', p, varargin{:});
b('simulink/Ports & Subsystems/In1', 'Attitude command', [20 60 50 75]);
b('simulink/Ports & Subsystems/In1', 'Gyro noise', [1000 405 1030 420], 'Orientation', 'left');
b('simulink/Math Operations/Sum', 'Attitude error', [90 55 110 80], 'Inputs', '+-', 'IconShape', 'round');
b('simulink/Math Operations/Gain', 'Level gain', [140 50 190 85], 'Gain', 'level_gain');
b('simulink/Discrete/Discrete Filter', 'Attitude PT3', [220 45 300 90], 'Numerator', 'pt3n', 'Denominator', 'pt3d', 'SampleTime', 'Ts');
b('simulink/Math Operations/Sum', 'Rate error', [330 55 350 80], 'Inputs', '+-', 'IconShape', 'round');
b('simulink/Math Operations/Gain', 'P', [390 20 440 55], 'Gain', 'Kp');
b('simulink/Discrete/Discrete-Time Integrator', 'I', [390 75 440 115], 'gainval', 'Ki', 'SampleTime', 'Ts', 'IntegratorMethod', 'Integration: Forward Euler');
b('simulink/Math Operations/Sum', 'PID sum', [640 50 665 110], 'Inputs', '++-', 'IconShape', 'rectangular');
b('simulink/Discrete/Delay', 'Output delay', [700 60 750 100], 'DelayLength', 'td_steps', 'SampleTime', 'Ts');
b('simulink/Discrete/Discrete State-Space', 'Airframe', [790 55 890 105], 'A', 'Ad', 'B', 'Bd', 'C', 'Cd', 'D', 'Dd', 'SampleTime', 'Ts');
b('simulink/Math Operations/Sum', 'Gyro reads', [930 320 955 345], 'Inputs', '++', 'IconShape', 'round', 'Orientation', 'left');
b('dsparch4/Biquad Filter', 'Gyro filters', [760 308 860 358], 'Orientation', 'left', 'FilterSource', 'Dialog parameters', 'IIRFiltStruct', 'Direct form II transposed', ...
    'BiQuadCoeffs', sosG, 'ScaleValues', '1');
b('dsparch4/Biquad Filter', 'D filters', [385 200 465 250], 'FilterSource', 'Dialog parameters', 'IIRFiltStruct', 'Direct form II transposed', ...
    'BiQuadCoeffs', sosD, 'ScaleValues', '1');
b('simulink/Discrete/Discrete Filter', 'Derivative', [490 200 560 250], 'Numerator', 'dnum', 'Denominator', '[1 0]', 'SampleTime', 'Ts');
b('simulink/Math Operations/Gain', 'D', [585 205 625 245], 'Gain', 'Kd');
b('simulink/Discrete/Discrete-Time Integrator', 'Attitude estimate', [150 313 210 353], 'gainval', '1', 'SampleTime', 'Ts', 'IntegratorMethod', 'Integration: Forward Euler', 'Orientation', 'left');
b('simulink/Math Operations/Gain', 'To motor percent', [700 135 780 170], 'Gain', 'to_motor');
b('simulink/Ports & Subsystems/Out1', 'Attitude', [30 400 60 415], 'Orientation', 'left');
b('simulink/Ports & Subsystems/Out1', 'Filtered gyro', [30 450 60 465], 'Orientation', 'left');
b('simulink/Ports & Subsystems/Out1', 'Motor command', [1000 145 1030 160]);
L = {'Attitude command/1','Attitude error/1'; 'Attitude error/1','Level gain/1'; 'Level gain/1','Attitude PT3/1'; ...
    'Attitude PT3/1','Rate error/1'; 'Rate error/1','P/1'; 'Rate error/1','I/1'; 'P/1','PID sum/1'; 'I/1','PID sum/2'; ...
    'PID sum/1','Output delay/1'; 'Output delay/1','Airframe/1'; 'Airframe/1','Gyro reads/1'; 'Gyro noise/1','Gyro reads/2'; ...
    'Gyro reads/1','Gyro filters/1'; 'Gyro filters/1','D filters/1'; 'D filters/1','Derivative/1'; 'Derivative/1','D/1'; 'D/1','PID sum/3'; ...
    'Gyro filters/1','Rate error/2'; 'Gyro filters/1','Attitude estimate/1'; 'Attitude estimate/1','Attitude error/2'; ...
    'Attitude estimate/1','Attitude/1'; 'Gyro filters/1','Filtered gyro/1'; 'PID sum/1','To motor percent/1'; 'To motor percent/1','Motor command/1'};
for k = 1:size(L, 1), add_line(s, L{k, 1}, L{k, 2}, 'autorouting', 'smart'); end
end
