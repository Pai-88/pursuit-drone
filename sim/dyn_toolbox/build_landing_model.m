function build_landing_model()
%BUILD_LANDING_MODEL  Builds pursuit_landing.slx, a Simscape Multibody model of a landing on four foam soles.
%   The aircraft is one rigid body on a 6-DOF joint. Each foot is a point on the body with a Spatial Contact Force
%   against an infinite floor plane; its normal force comes from the sole's force-travel table and a rate term,
%   F = F_table(p) (1 + alpha dp/dt), the Hunt and Crossley contact law. Parameters come from the base workspace or a
%   Simulink.SimulationInput (see dt_landing_case).
here = fileparts(mfilename('fullpath'));
mdl = 'pursuit_landing';
if bdIsLoaded(mdl), close_system(mdl, 0); end
load_system('sm_lib'); load_system('nesl_utility'); load_system('fl_lib');
slx = fullfile(here, [mdl '.slx']);
if isfile(slx), delete(slx); end
new_system(mdl);
FT = sprintf('sm_lib/Frames and\nTransforms/');
set_param(mdl, 'Solver', 'ode23t', 'RelTol', '1e-4', 'AbsTol', '1e-7', 'MaxStep', '2e-5', 'StopTime', 't_stop', ...
    'SaveTime', 'on', 'SaveOutput', 'off', 'ReturnWorkspaceOutputs', 'on', 'ZoomFactor', '100');

w = add(mdl, [FT 'World Frame'], 'World', [40 210 80 250]);
set_param(mdl, 'SimMechanicsOpenEditorOnUpdate', 'off');   % no Mechanics Explorer window: it blocks a batch run
c = add(mdl, 'sm_lib/Utilities/Mechanism Configuration', 'Gravity', [40 90 100 130]);
s = add(mdl, 'nesl_utility/Solver Configuration', 'Solver', [40 300 100 340]);
fl = add(mdl, 'sm_lib/Curves and Surfaces/Infinite Plane', 'Floor', [190 330 250 390]);
set_param(fl, 'GraphicType', 'None');
pose = add(mdl, [FT 'Rigid Transform'], 'Release pose', [170 200 230 260]);
set_param(pose, 'RotationMethod', 'RotationMatrix', 'RotationMatrix', 'pose_R', ...
    'TranslationMethod', 'Cartesian', 'TranslationCartesianOffset', 'pose_t', 'TranslationCartesianOffsetUnits', 'm');
j = add(mdl, 'sm_lib/Joints/6-DOF Joint', 'Free flight', [300 195 370 265]);
for a = 'xyz'
    i = a - 'x' + 1;
    set_param(j, sprintf('P%cVelocityTargetSpecify', a), 'on', sprintf('P%cVelocityTargetPriority', a), 'High', ...
        sprintf('P%cVelocityTargetValue', a), sprintf('v_base(%d)', i), sprintf('P%cVelocityTargetValueUnits', a), 'm/s');
end
b = add(mdl, 'sm_lib/Body Elements/Inertia', 'Aircraft', [470 90 540 150]);
set_param(b, 'InertiaType', 'Custom', 'Mass', 'body_m', 'MassUnits', 'kg', 'CenterOfMass', '[0 0 0]', ...
    'CenterOfMassUnits', 'm', 'MomentsOfInertia', 'body_moi', 'MomentsOfInertiaUnits', 'kg*m^2', ...
    'ProductsOfInertia', 'body_poi', 'ProductsOfInertiaUnits', 'kg*m^2', 'GraphicType', 'None');
conn(mdl, w, 'R', 1, pose, 'L', 1);
conn(mdl, w, 'R', 1, c, 'R', 1);
conn(mdl, w, 'R', 1, s, 'R', 1);
conn(mdl, w, 'R', 1, fl, 'L', 1);
conn(mdl, pose, 'R', 1, j, 'L', 1);
conn(mdl, j, 'R', 1, b, 'R', 1);

% centre-of-gravity sensor
ts = add(mdl, [FT 'Transform Sensor'], 'CG sensor', [470 200 540 260]);
set_param(ts, 'MeasurementFrame', 'World', 'SenseZ', 'on', 'SenseZDot', 'on');
conn(mdl, w, 'R', 1, ts, 'L', 1);
conn(mdl, j, 'R', 1, ts, 'R', 1);
sink(mdl, ts, 2, 'm', 'zg', [590 195 630 215], [660 195 720 215]);
sink(mdl, ts, 3, 'm/s', 'vg', [590 240 630 260], [660 240 720 260]);

% lowest point of guard 1, for the clearance in a tilted landing
gt = add(mdl, [FT 'Rigid Transform'], 'Guard 1 edge', [470 300 530 350]);
set_param(gt, 'RotationMethod', 'None', 'TranslationMethod', 'Cartesian', 'TranslationCartesianOffset', 'guard_pt', ...
    'TranslationCartesianOffsetUnits', 'm');
gs = add(mdl, [FT 'Transform Sensor'], 'Guard sensor', [590 300 650 350]);
set_param(gs, 'MeasurementFrame', 'World', 'SenseZ', 'on');
conn(mdl, j, 'R', 1, gt, 'L', 1);
conn(mdl, gt, 'R', 1, gs, 'R', 1);
conn(mdl, w, 'R', 1, gs, 'L', 1);
sink(mdl, gs, 2, 'm', 'zguard', [700 315 740 335], [770 315 830 335]);

% four feet
for i = 1:4
    y0 = 420 + (i - 1) * 90;
    sub = foot(mdl, i, [330 y0 470 y0 + 60]);
    ph = get_param(sub, 'PortHandles');
    add_line(mdl, get_param(j, 'PortHandles').RConn(1), ph.LConn(1), 'autorouting', 'smart');
    add_line(mdl, get_param(fl, 'PortHandles').RConn(1), ph.LConn(2), 'autorouting', 'smart');
end
save_system(mdl, fullfile(here, [mdl '.slx']));
close_system(mdl, 0);
end

function sub = foot(mdl, i, pos)
FT = sprintf('sm_lib/Frames and\nTransforms/');
sub = add_block('built-in/Subsystem', sprintf('%s/Foot %d', mdl, i), 'Position', pos, 'ContentPreviewEnabled', 'off');
p = getfullname(sub);
pb = add_block('built-in/PMIOPort', [p '/Body'], 'Position', [30 60 60 74], 'Side', 'Left');
pf = add_block('built-in/PMIOPort', [p '/Floor'], 'Position', [30 180 60 194], 'Side', 'Left');
rt = add(p, [FT 'Rigid Transform'], 'Foot point', [110 45 170 95]);
set_param(rt, 'RotationMethod', 'None', 'TranslationMethod', 'Cartesian', ...
    'TranslationCartesianOffset', sprintf('foot_pts(%d,:)', i), 'TranslationCartesianOffsetUnits', 'm');
pt = add(p, 'sm_lib/Curves and Surfaces/Point', 'Sole point', [220 45 270 95]);
set_param(pt, 'GraphicType', 'None');
sc = add(p, sprintf('sm_lib/Forces and\nTorques/Spatial\nContact Force'), 'Foam contact', [340 150 430 240]);
set_param(sc, 'NormalForceType', 'ProvidedByInput', 'FrictionType', 'SmoothStickSlip', ...
    'CoefficientOfStaticFriction', '0.7', 'CoefficientOfDynamicFriction', '0.5', ...
    'FrictionalCriticalVelocity', '1e-3', 'FrictionalCriticalVelocityUnits', 'm/s', ...
    'SensePenetrationDepth', 'on', 'SenseNormalVelocity', 'on', 'SenseNormalForceMagnitude', 'on');
lut = add(p, 'fl_lib/Physical Signals/Lookup Tables/PS Lookup Table (1D)', 'Sole force table', [520 110 590 150]);
set_param(lut, 'x', 'tab_x', 'x_unit', 'm', 'f', 'tab_F', 'f_unit', 'N');
g = add(p, 'fl_lib/Physical Signals/Functions/PS Gain', 'Rate gain', [520 180 570 210]);
set_param(g, 'gain', '-hc_alpha', 'gain_unit', 's/m');   % normal velocity is positive when separating
k1 = add(p, 'fl_lib/Physical Signals/Sources/PS Constant', 'One', [520 235 560 265]);
set_param(k1, 'constant', '1', 'constant_unit', '1');
ad = add(p, 'fl_lib/Physical Signals/Functions/PS Add', 'Add', [620 190 650 230]);
pr = add(p, 'fl_lib/Physical Signals/Functions/PS Product', 'Product', [690 130 720 180]);
sa = add(p, 'fl_lib/Physical Signals/Nonlinear Operators/PS Saturation', 'No pull', [760 135 810 175]);
set_param(sa, 'upper_limit', '1e4', 'upper_limit_unit', 'N', 'lower_limit', '0', 'lower_limit_unit', 'N');
line_h(p, get_param(pb, 'PortHandles').RConn(1), get_param(rt, 'PortHandles').LConn(1));
line_h(p, get_param(rt, 'PortHandles').RConn(1), get_param(pt, 'PortHandles').LConn(1));
hc = get_param(sc, 'PortHandles');
hpt = get_param(pt, 'PortHandles');
pgeom = hpt.RConn; if isempty(pgeom), pgeom = hpt.LConn(end); end
line_h(p, get_param(pf, 'PortHandles').RConn(1), hc.LConn(1));
line_h(p, pgeom(1), hc.RConn(1));
line_h(p, hc.RConn(2), get_param(lut, 'PortHandles').LConn(1));
line_h(p, hc.RConn(4), get_param(g, 'PortHandles').LConn(1));
line_h(p, get_param(g, 'PortHandles').RConn(1), get_param(ad, 'PortHandles').LConn(1));
line_h(p, get_param(k1, 'PortHandles').RConn(1), get_param(ad, 'PortHandles').LConn(2));
line_h(p, get_param(lut, 'PortHandles').RConn(1), get_param(pr, 'PortHandles').LConn(1));
line_h(p, get_param(ad, 'PortHandles').RConn(1), get_param(pr, 'PortHandles').LConn(2));
line_h(p, get_param(pr, 'PortHandles').RConn(1), get_param(sa, 'PortHandles').LConn(1));
sao = get_param(sa, 'PortHandles').RConn(1);
line_h(p, sao, hc.LConn(2));
sink(p, sc, 2, 'm', sprintf('d%d', i), [520 300 560 320], [600 300 660 320]);
sink(p, sc, 3, 'N', sprintf('F%d', i), [520 350 560 370], [600 350 660 370]);
set_param(sub, 'ContentPreviewEnabled', 'off');
end

function h = add(sys, lib, name, pos)
h = add_block(lib, [sys '/' name], 'Position', pos);
end

function conn(sys, a, sa, ia, b, sb, ib)
pa = get_param(a, 'PortHandles'); pb = get_param(b, 'PortHandles');
if sa == 'R', x = pa.RConn(ia); else, x = pa.LConn(ia); end
if sb == 'R', y = pb.RConn(ib); else, y = pb.LConn(ib); end
add_line(sys, x, y, 'autorouting', 'smart');
end

function line_h(sys, a, b)
add_line(sys, a, b, 'autorouting', 'smart');
end

function sink(sys, blk, rport, unit, var, pos1, pos2)
n = matlab.lang.makeValidName(['to_' var]);
cv = add_block('nesl_utility/PS-Simulink Converter', [sys '/' n '_ps'], 'Position', pos1, 'ShowName', 'off');
set_param(cv, 'Unit', unit);
tw = add_block('simulink/Sinks/To Workspace', [sys '/' n], 'Position', pos2, 'VariableName', var, ...
    'SaveFormat', 'Timeseries', 'ShowName', 'off');
add_line(sys, get_param(blk, 'PortHandles').RConn(rport), get_param(cv, 'PortHandles').LConn(1), 'autorouting', 'smart');
add_line(sys, get_param(cv, 'PortHandles').Outport(1), get_param(tw, 'PortHandles').Inport(1), 'autorouting', 'smart');
end
