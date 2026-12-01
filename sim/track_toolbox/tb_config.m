function c = tb_config(name, tune, range, L, opt)
%TB_CONFIG  One configuration of the study. All share the same fields, so they form a struct array.
%   opt (sensitivity runs only): rho1 clothes, rhow wall, partz sensor part in sigma, closest target order, k5 daylit
%   room, margin of the camera gate, onset 0 to switch off the flight code's crouch-onset rule. NaN or false keeps the
%   study's value.
o = struct('rho1', NaN, 'rhow', NaN, 'partz', NaN, 'closest', false, 'k5', false, 'margin', NaN, 'onset', NaN);
if nargin > 4
    f = fieldnames(opt);
    for i = 1:numel(f), o.(f{i}) = opt.(f{i}); end
end
c = struct('name', name, 'tune', tb_tune_full(tune), 'range', range, 'L', L, 'opt', o);
end
