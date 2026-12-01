% FINAL_CONTACT  People-contact cases of the final build at 128.42 g, with the sim/people model unchanged.
%   /Applications/MATLAB_R2026a.app/bin/matlab -batch "run('sim/people/final_contact.m')"
% Speeds: saved Monte Carlo (sim/simulink/mc/runs) and rear-study (sim/simulink/ff/runs, stems kb0, kbC) rows, through
% final_speeds.py -> out_final/speeds.json; the fault and fall cases are pp_speeds.m's point-mass models (final_speeds_calc.m) at 128.42 g.
% Contact: pp_contact.m. Frame B inputs (guard spring, foot, strengths) are kept: no r5 guard squeeze case exists.
% Writes out_final/contact.csv and contact.json only.
maxNumCompThreads(2);
here = fileparts(mfilename('fullpath')); addpath(here);
P = pp_params(); P.m = 0.12842;
J = jsondecode(fileread(fullfile(here, 'out_final', 'speeds.json')));
S = final_speeds_calc(P);
c = {};                                        % id, label, tag, kind, v central, v upper
for i = 1:numel(J.cases)
    q = J.cases(i); c(end + 1, :) = {q.id, q.label, q.tag, q.kind, q.v(1), q.v(2)}; %#ok<SAGROW>
end
c(end + 1, :) = {'fault12', 'shield failed, 12 deg held, 3 m', 'calc', 'guard', S.fault12.nom, S.fault12.hi};
c(end + 1, :) = {'fault12w', 'same, person walking 1.2 m/s', 'calc', 'guard', S.fault12w.nom, S.fault12w.hi};
c(end + 1, :) = {'fly_level', 'flyaway 25 deg, height held, 3 m', 'calc', 'guard', S.fly_level.nom, S.fly_level.hi};
c(end + 1, :) = {'fly_up', 'flyaway full output, at 1.6 m', 'calc', 'guard', S.fly_up_bf.nom, S.fly_up_bf.hi};
c(end + 1, :) = {'drop', 'motors stopped at 1.0 m', 'calc', 'foot', S.drop.nom, S.drop.hi};
out = struct([]); regs = {'skull and forehead', 'face', 'chest', 'abdomen', 'lower arm and wrist', 'hand and fingers', 'lower legs'};
for i = 1:size(c, 1)
    v = [c{i, 5}, c{i, 6}];
    o = struct('id', c{i, 1}, 'label', c{i, 2}, 'tag', c{i, 3}, 'kind', c{i, 4}, 'v', v);
    h = pp_contact(P, v, c{i, 4}, regs{1});
    o.KE = h.KE; o.KE_rel = h.KE_rel; o.p = h.p_aircraft; o.F_el = h.F_el; o.F_rigid = h.F_rigid;
    o.F_strength = h.F_strength; o.T_el_ms = 1e3 * h.T_el; o.T_rigid_ms = 1e3 * h.T_rigid; o.HIC = h.HIC_rigid; o.a_g = h.a_head_g;
    o.En_eye = h.En_eye; o.ED = h.energy_density(:, 1)';
    if strcmp(c{i, 4}, 'guard')
        a = pp_contact(P, v, 'guard', regs{1}, P.k_guard_lo); b = pp_contact(P, v, 'guard', regs{1}, P.k_guard_hi);
        o.F_el_band = [a.F_el(1), b.F_el(2)];
    else, o.F_el_band = h.F_el; end
    for r = 1:numel(regs)
        f = pp_contact(P, v, c{i, 4}, regs{r});
        o.region(r) = struct('name', regs{r}, 'F_el', f.F_el, 'F_rigid', f.F_rigid, 'F_pain', f.F_pain);
    end
    out = [out, o]; %#ok<AGROW>
end
% speeds at which the rigid bound and the series value reach the ISO/TS 15066 quasi-static force, and the guard its strength
lim = struct([]);
for r = 1:numel(regs)
    f = pp_contact(P, 1, 'guard', regs{r});
    lim = [lim, struct('region', regs{r}, 'v_rigid_at_limit', f.F_pain / f.F_rigid, 'v_series_at_limit', f.F_pain / f.F_el, 'v_guard_strength', f.v_strength)]; %#ok<AGROW>
end
S2 = rmfield(S.fault12, 'trace');
R = struct('m_kg', P.m, 'cases', out, 'limits', lim, 'term12', S.term12, 'fault12', S2, 'fly_level', S.fly_level, 'drop', S.drop, ...
    'fly_up_bf', S.fly_up_bf, 'E_faa_cat2', P.E_faa_cat2, 'E_faa_cat3', P.E_faa_cat3, 'E_navair', P.E_navair, 'F_skull_min', P.F_skull_min, ...
    'v_tip_36940', 36940 * pi / 30 * P.prop_d_mm / 2e3, 'v_tip_37060', 37060 * pi / 30 * P.prop_d_mm / 2e3);
w = 36940 * pi / 30; R.E_rotor_36940 = 0.5 * (P.m_prop * (P.prop_d_mm * 1e-3)^2 / 12 + P.m_bell * P.rg_bell^2) * w^2;
fid = fopen(fullfile(here, 'out_final', 'contact.json'), 'w'); fprintf(fid, '%s', jsonencode(R, 'PrettyPrint', true)); fclose(fid);
fid = fopen(fullfile(here, 'out_final', 'contact.csv'), 'w');
fprintf(fid, 'id,tag,kind,v_nom,v_hi,KE_nom,KE_hi,p_nom,p_hi,Fseries_nom,Fseries_hi,Fseries_band_lo,Fseries_band_hi,Frigid_forehead_nom,Frigid_forehead_hi,Frigid_face_nom,Frigid_face_hi,Frigid_chest_nom,Frigid_chest_hi,Frigid_abdomen_nom,Frigid_abdomen_hi,Frigid_lowerleg_nom,Frigid_lowerleg_hi,HIC_hi,a_hi_g,En_eye_hi\n');
for o = out
    fprintf(fid, '%s,%s,%s,%.3f,%.3f,%.4f,%.4f,%.4f,%.4f,%.1f,%.1f,%.1f,%.1f', o.id, o.tag, o.kind, o.v, o.KE, o.p, o.F_el, o.F_el_band);
    for r = [1 2 3 4 7], fprintf(fid, ',%.1f,%.1f', o.region(r).F_rigid); end
    fprintf(fid, ',%.3f,%.1f,%.0f\n', o.HIC(2), o.a_g(2), o.En_eye(2));
end
fclose(fid);
