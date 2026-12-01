function out = tb_ref_core(op, tune, t, b, r, std_b, r_std, pa, va)
%#codegen
%TB_REF_CORE  A reference filter from the toolbox, one per compiled copy, used through tb_ref_call.
%   tune = [is_imm sig_a sig_a_ct sig_w p_cv p_ct]. op 5 builds the filter seeded on [bearing deg; range m], op 1
%   predicts to t, op 2 corrects from the odometric position pa. trackingEKF: Cartesian constant velocity. trackingIMM:
%   constant velocity and constant turn. A measurement outside the 99.9 % gate is skipped; after 0.2 s of rejection the
%   output asks for a re-seed, which tb_ref_call does by clearing this function and building it again.
%   out = [init valid bearing range bearing-rate range-rate coast updates 0 reseed]
persistent fe fi coast tf rej upd
isImm = tune(1) > 0.5;
x0 = [pa(1) + r * cosd(b); 0; pa(2) + r * sind(b); 0];
sp = sqrt(r_std^2 + (r * std_b * pi / 180)^2);
P0 = diag([sp^2, 1.5^2, sp^2, 1.5^2]);
if isempty(fe)
    fe = trackingEKF('State', x0, 'StateCovariance', P0, 'StateTransitionFcn', @constvel, ...
        'StateTransitionJacobianFcn', @constveljac, 'HasAdditiveProcessNoise', false, ...
        'ProcessNoise', tune(2)^2 * eye(2), 'MeasurementFcn', @cvmeas, 'MeasurementJacobianFcn', @cvmeasjac, ...
        'MeasurementNoise', eye(2));
end
if isempty(fi)
    fi = trackingIMM('TrackingFilters', {trackingEKF('State', x0, 'StateCovariance', P0, ...
        'StateTransitionFcn', @constvel, 'StateTransitionJacobianFcn', @constveljac, ...
        'HasAdditiveProcessNoise', false, 'ProcessNoise', tune(2)^2 * eye(2), 'MeasurementFcn', @cvmeas, ...
        'MeasurementJacobianFcn', @cvmeasjac, 'MeasurementNoise', eye(2)); ...
        trackingEKF('State', [x0; 0], 'StateCovariance', blkdiag(P0, 30^2), 'StateTransitionFcn', @constturn, ...
        'StateTransitionJacobianFcn', @constturnjac, 'HasAdditiveProcessNoise', false, ...
        'ProcessNoise', diag([tune(3)^2, tune(3)^2, tune(4)^2]), 'MeasurementFcn', @ctmeas, ...
        'MeasurementJacobianFcn', @ctmeasjac, 'MeasurementNoise', eye(2))}, 'ModelConversionFcn', @switchimm, ...
        'TransitionProbabilities', [tune(5), 1 - tune(5); 1 - tune(6), tune(6)], ...
        'ModelProbabilities', [0.9; 0.1], 'MeasurementNoise', eye(2));
end
if isempty(coast)
    coast = 0;  tf = t;  rej = 0;  upd = 1;
end

reseed = 0;
if op == 1                                       % predict
    dt = t - tf;
    if dt > 0
        if isImm, predict(fi, dt); else, predict(fe, dt); end
        coast = coast + dt;
        tf = t;
    end
elseif op == 2                                   % correct
    R = diag([std_b^2, r_std^2]);
    if isImm
        x = fi.State;  Pm = fi.StateCovariance;
    else
        x = fe.State;  Pm = fe.StateCovariance;
    end
    P4 = Pm(1:4, 1:4);
    dx = x(1) - pa(1);  dy = x(3) - pa(2);
    rp = max(hypot(dx, dy), 1e-3);
    zb = atan2d(dy, dx);
    y = [mod(b - zb + 180, 360) - 180; r - rp];
    c = 180 / pi / rp^2;
    H = [-dy * c, 0, dx * c, 0; dx / rp, 0, dy / rp, 0];
    if y' * ((H * P4 * H' + R) \ y) > 13.82      % chi-square, 2 degrees of freedom, 99.9 %
        rej = rej + 1;
        if rej >= 6, reseed = 1; end
    else
        rej = 0;
        mp = struct('Frame', 'spherical', 'OriginPosition', [pa(1); pa(2); 0], 'OriginVelocity', zeros(3, 1), ...
            'Orientation', eye(3), 'HasVelocity', false, 'HasElevation', false, 'HasAzimuth', true, ...
            'HasRange', true, 'IsParentToChild', false);
        z = [zb + y(1); r];
        if isImm
            fi.MeasurementNoise = R;
            correct(fi, z, mp);
        else
            fe.MeasurementNoise = R;
            correct(fe, z, mp);
        end
        coast = 0;
        upd = upd + 1;
    end
end

valid = coast <= 1.0;
eb = 0;  er = 0;  vb = 0;  rd = 0;
if valid
    if isImm, xs = fi.State; else, xs = fe.State; end
    ex = xs(1) - pa(1);  ey = xs(3) - pa(2);
    er = max(hypot(ex, ey), 1e-3);
    eb = atan2d(ey, ex);
    vx = xs(2) - va(1);  vy = xs(4) - va(2);
    rd = (ex * vx + ey * vy) / er;
    vb = (ex * vy - ey * vx) / er^2 * 180 / pi;
end
out = [double(valid), double(valid), eb, er, vb, rd, coast, upd, 0, reseed];
end
