function arch_fw_signals(save_model)
%ARCH_FW_SIGNALS  docs/record/fig/arch_fw_signals.{pdf,png}: the companion's signal flow as a Simulink block diagram.
%   Built programmatically from base Simulink blocks (subsystems with named ports, Inport, Outport and Bus Creator
%   blocks), then printed with sim/simulink/lib/export_diagram.m (print -s, pdfcrop, pdftoppm) as the slx_* diagrams
%   are. The diagram follows one 20 ms pass of main_companion.cpp loop():
%     top, left to right     the readers fill CompanionInput (FcLink, AccScaleLearner, the 3901-L0X parser, the
%                            command checks and CommandArbiter);
%     middle, a snake        Companion::step runs its stages in program order, each adding its result to the pass
%                            (HeightKF, FlowVelocity, the state machine with link_loss_policy, AltitudeHold, sticks);
%     bottom, right to left  CompanionOutput feeds the three writers (status light, telemetry, MSP out).
%   Every number on a label comes from arch_fw_consts (firmware, Betaflight CLI file, laptop config) or
%   arch_fw_derived. The model draws the program's data flow; it is not simulated.
%   arch_fw_signals(true) also saves tools/figures/arch_fw/pursuit_companion_signals.slx.
if nargin < 1, save_model = false; end
here = fileparts(mfilename('fullpath'));
addpath(fileparts(here));                                    % pf_root
root = pf_root();
addpath(fullfile(root, 'sim', 'simulink', 'lib'));           % sl_route, export_diagram
C = arch_fw_consts();
D = arch_fw_derived(C);

mdl = 'pursuit_companion_signals';
if bdIsLoaded(mdl), close_system(mdl, 0); end
w0 = warning('off', 'all');
new_system(mdl);
warning(w0);
set_param(mdl, 'DefaultBlockFontName', 'Avenir', 'DefaultBlockFontSize', 8, ...
    'DefaultLineFontName', 'Avenir', 'DefaultLineFontSize', 8, ...
    'DefaultAnnotationFontName', 'Avenir', 'DefaultAnnotationFontSize', 8, ...
    'ShowPortDataTypes', 'off', 'ShowLineDimensions', 'off', 'SampleTimeColors', 'off');
s = mdl;
hz = @(v) sprintf('%g Hz', v);
r = @(a, b, varargin) sl_route(s, a, b, varargin{:});
us = char(181);                                              % micro sign

% ======================================================================================= readers (top, rightward)
FC = sub(s, 'MSP parser, FcLink', [120 5 85 80], {'replies'}, {'poll', 'IMU, armed', 'FcState'});
AC = sub(s, 'AccScaleLearner', [240 30 95 20], {'acc (counts), gyro'}, {'acc z (g)'});
V2 = sub(s, '3901-L0X parser', [120 100 85 30], {'frames'}, {'range, flow'});
CK = sub(s, sprintf('UartDeframer,\npursuit_cmd_valid'), [120 150 85 40], {'UDP', 'UART'}, {'Wi-Fi cmd', 'UART cmd'});
AR = sub(s, 'CommandArbiter', [240 150 95 60], {'Wi-Fi', 'UART', 'mode'}, {'command'});
tag(s, 'f_mode', [195 190 40 14], 'mode', 'from');
add_block('simulink/Signal Routing/Bus Creator', [s '/' sprintf('CompanionInput\n%s', hz(D.loop_hz))], ...
    'Position', [415 30 419 195], 'Inputs', '4');
BCI = sprintf('CompanionInput\n%s', hz(D.loop_hz));
BF  = inp(s, sprintf('Betaflight MSP\nUART1, %d', C.fc_baud), [30 40 24 14], 'alternate');
L0X = inp(s, sprintf('3901-L0X\nUART0, %d', C.flow_baud), [30 110 24 14], 'alternate');
GS  = inp(s, sprintf('ground station\nUDP %d', C.cmd_port), [30 155 24 14], 'alternate');
VB  = inp(s, sprintf('vision board\nUART2, %d', C.uart_baud), [30 175 24 14], 'normal');
align(s, BF, 'Outport', 1, py(s, FC, 'Inport', 1));
align(s, AC, 'Inport', 1, py(s, FC, 'Outport', 2));
align(s, L0X, 'Outport', 1, py(s, V2, 'Inport', 1));
align(s, GS, 'Outport', 1, py(s, CK, 'Inport', 1));
align(s, VB, 'Outport', 1, py(s, CK, 'Inport', 2));
align(s, AR, 'Inport', 1, py(s, CK, 'Outport', 1));
align(s, 'f_mode', 'Outport', 1, py(s, AR, 'Inport', 3));

r(BF, [FC '/1'], {}, sprintf('replies, %s', hz(D.loop_hz)));
r(L0X, [V2 '/1'], {}, 'MSP frames');
r(GS, [CK '/1'], {}, sprintf('%d B, %s', C.cmd_bytes, hz(C.cmd_send_hz)));
r(VB, [CK '/2'], {}, sprintf('%d B, %s', D.uart_cmd_bytes, hz(C.cmd_send_hz)));
r([FC '/2'], [AC '/1'], {}, hz(D.loop_hz));
r([AC '/1'], [BCI '/1'], {'h', 405}, sprintf('acc z (g), %s', hz(D.loop_hz)));
r([FC '/3'], [BCI '/2'], {'h', 405}, ...
    sprintf('attitude (deg), IMU %s\nstatus %s, vbat (V) %s', hz(D.loop_hz), hz(D.status_hz), hz(D.analog_hz)));
r([V2 '/1'], [BCI '/3'], {'h', 405}, sprintf('range (m), %s\nflow counts per pass', hz(C.range_rate_hz)));
r([CK '/1'], [AR '/1'], {}, '');
r([CK '/2'], [AR '/2'], {}, '');
r('f_mode/1', [AR '/3'], {}, '');
r([AR '/1'], [BCI '/4'], {'h', 405}, sprintf('command, %s', hz(C.cmd_send_hz)));

% ====================================================================== Companion::step (middle, a snake)
KF = sub(s, 'HeightKF', [330 230 80 20], {'range, tilt, acc z'}, {'h, vz'}, 'left');
FV = sub(s, 'FlowVelocity', [180 230 80 20], {'flow, gyro, h'}, {'vx, vy'}, 'left');
SM = sub(s, 'state machine', [60 270 90 90], {'pass data', 'action'}, {'targets', 'mode', 'time lost'});
AH = sub(s, 'AltitudeHold', [230 270 65 30], {'target'}, {'throttle'});
ST = sub(s, 'sticks', [345 270 85 30], {'angles, throttle'}, {sprintf('4 ch (%ss)', us)});
tag(s, 'g_mode', [170 310 40 14], 'mode', 'goto');
LP = sub(s, 'link_loss_policy', [205 340 110 20], {'time lost (s), h (m)'}, {'action'});
align(s, AH, 'Inport', 1, py(s, SM, 'Outport', 1));
align(s, ST, 'Inport', 1, py(s, AH, 'Outport', 1));
align(s, 'g_mode', 'Inport', 1, py(s, SM, 'Outport', 2));
align(s, LP, 'Inport', 1, py(s, SM, 'Outport', 3));
y_ret = py(s, LP, 'Outport', 1) + 32;                     % the action line returns below the row and the names

r([BCI '/1'], [KF '/1'], {'h', 450}, '');
r([KF '/1'], [FV '/1'], {}, '+ h (m), vz (m/s)');
r([FV '/1'], [SM '/1'], {'h', 20}, '+ vx, vy (m/s)');
r([SM '/1'], [AH '/1'], {}, '+ mode, target (m)');
r([SM '/2'], 'g_mode/1', {}, '');
r([SM '/3'], [LP '/1'], {}, '');
r([LP '/1'], [SM '/2'], {'h', 440, 'v', y_ret, 'h', 45}, sprintf('HOLD, DESCEND\nor HANDBACK'));
r([AH '/1'], [ST '/1'], {}, '+ throttle');

% ===================================================================================== writers (bottom, leftward)
LI = sub(s, 'status light', [300 y_ret + 10 80 20], {'mode, claim, FC'}, {'GRB'}, 'left');
TE = sub(s, 'telemetry', [285 y_ret + 45 95 20], {'mode, h, FC, light'}, {'telem'}, 'left');
MO = sub(s, 'MSP out', [300 y_ret + 95 85 40], {'CompanionOutput', 'poll'}, {'UART1'}, 'left');
LED = outp(s, 'LED strip', [30 400 24 14], 'normal');
UDP = outp(s, sprintf('UDP %d', C.telem_port), [30 440 24 14], 'normal');
UAR = outp(s, sprintf('UART2, %d B frames', D.uart_tel_bytes), [30 470 24 14], 'normal');
BFO = outp(s, 'Betaflight', [30 500 24 14], 'normal');
align(s, LED, 'Inport', 1, py(s, LI, 'Outport', 1));
align(s, UDP, 'Inport', 1, py(s, TE, 'Outport', 1));
align(s, UAR, 'Inport', 1, py(s, TE, 'Outport', 1) + 30);
align(s, BFO, 'Inport', 1, py(s, MO, 'Outport', 1));

r([ST '/1'], [MO '/1'], {'h', 450}, hz(D.loop_hz));
r([450 py(s, LI, 'Inport', 1)], [LI '/1'], {}, '');
r([450 py(s, TE, 'Inport', 1)], [TE '/1'], {}, '');
r([LI '/1'], LED, {}, sprintf('GRB, %d LEDs, %s', C.n_leds, hz(D.loop_hz)));
r([TE '/1'], UDP, {}, sprintf('pursuit_telem_t %d B, %s', C.telem_bytes, hz(D.loop_hz)));
r([90 py(s, TE, 'Outport', 1)], UAR, {'v', py(s, UAR, 'Inport', 1)}, '');
r([MO '/1'], BFO, {}, sprintf('SET_RAW_RC 4 ch (%ss) + poll, %s', us, hz(D.loop_hz)));
r([FC '/1'], [MO '/2'], {'h', 465}, sprintf('MULTIPLE_MSP request, %s', hz(D.loop_hz)));

% ======================================================================================================== export
if save_model
    save_system(mdl, fullfile(here, [mdl '.slx']));
end
export_diagram(mdl, fullfile(root, 'docs', 'record', 'fig', 'arch_fw_signals'));
close_system(mdl, 0);
end

% ================================================================================================== helpers ==
function p = sub(sys, name, pos, ins, outs, orient, names)
% A module: named inputs on its input side, named outputs on the other. Inside, each input ends on a Terminator
% and each output starts from a Ground, so the model is complete; only its outside is printed. orient 'left'
% mirrors it (inputs on the right) for the leftward rows; names 'alternate' puts the block name above it.
if nargin < 6, orient = 'right'; end
if nargin < 7, names = 'normal'; end
p = [sys '/' strrep(name, '/', '//')];
add_block('built-in/Subsystem', p, 'Position', box(pos));
for k = 1:numel(ins)
    add_block('built-in/Inport', [p '/' strrep(ins{k}, '/', '//')], 'Position', [20 40 * k 40 40 * k + 14]);
    add_block('built-in/Terminator', [p '/t' num2str(k)], 'Position', [80 40 * k 94 40 * k + 14]);
    add_line(p, [strrep(ins{k}, '/', '//') '/1'], ['t' num2str(k) '/1']);
end
for k = 1:numel(outs)
    add_block('built-in/Ground', [p '/g' num2str(k)], 'Position', [160 40 * k 174 40 * k + 14]);
    add_block('built-in/Outport', [p '/' strrep(outs{k}, '/', '//')], 'Position', [220 40 * k 240 40 * k + 14]);
    add_line(p, ['g' num2str(k) '/1'], [strrep(outs{k}, '/', '//') '/1']);
end
set_param(p, 'ContentPreviewEnabled', 'off', 'Orientation', orient, 'NamePlacement', names);
p = name;                                                    % relative name, as sl_route takes it
end

function bp = inp(sys, name, pos, placement)
% External input: an Inport. Returns 'name/1' for sl_route.
add_block('built-in/Inport', [sys '/' strrep(name, '/', '//')], 'Position', box(pos), 'NamePlacement', placement);
bp = [name '/1'];
end

function bp = outp(sys, name, pos, placement)
% External output: an Outport facing left (the bottom rows run right to left).
add_block('built-in/Outport', [sys '/' strrep(name, '/', '//')], 'Position', box(pos), 'Orientation', 'left', ...
    'NamePlacement', placement);
bp = [name '/1'];
end

function y = py(sys, blk, kind, k)
% y of port k ('Inport' or 'Outport') of block blk ('name' or 'name/1').
blk = regexprep(blk, '/1$', '');
ph = get_param([sys '/' strrep(blk, '/', '//')], 'PortHandles');
p = get_param(ph.(kind)(k), 'Position');
y = p(2);
end

function align(sys, blk, kind, k, y)
% Move block blk vertically so that its port k sits at y: straight lines, no jogs.
blk = regexprep(blk, '/1$', '');
b = [sys '/' strrep(blk, '/', '//')];
pos = get_param(b, 'Position');
dy = y - py(sys, blk, kind, k);
set_param(b, 'Position', pos + [0 dy 0 dy]);
if py(sys, blk, kind, k) ~= y
    error('arch_fw_signals:align', '%s port %d did not land on y = %d', blk, k, y);
end
end

function tag(sys, name, pos, label, kind)
% A Goto or From look-alike drawn by a mask (thin outline, Avenir text): the Simulink tag idiom in the house font.
p = [sys '/' name];
add_block('built-in/Subsystem', p, 'Position', box(pos), 'ShowName', 'off');
if strcmp(kind, 'goto')
    add_block('built-in/Inport', [p '/i'], 'Position', [20 20 40 34]);
    add_block('built-in/Terminator', [p '/t'], 'Position', [80 20 94 34]);
    add_line(p, 'i/1', 't/1');
    xs = '[0 0.2 1 1 0.2 0]'; ys = '[0.5 1 1 0 0 0.5]'; xt = 0.6;
else
    add_block('built-in/Ground', [p '/g'], 'Position', [20 20 34 34]);
    add_block('built-in/Outport', [p '/o'], 'Position', [80 20 100 34]);
    add_line(p, 'g/1', 'o/1');
    xs = '[0 0.8 1 0.8 0 0]'; ys = '[1 1 0.5 0 0 1]'; xt = 0.4;
end
set_param(p, 'ContentPreviewEnabled', 'off');
m = Simulink.Mask.create(p);
m.IconFrame = 'off';
m.IconUnits = 'normalized';
m.Display = sprintf(['plot(%s, %s); text(%g, 0.5, ''[%s]'', ''horizontalAlignment'', ''center'', ' ...
    '''verticalAlignment'', ''middle'');'], xs, ys, xt, label);
end

function b = box(pos)
b = [pos(1) pos(2) pos(1) + pos(3) pos(2) + pos(4)];
end
