% FINAL_NOISE  The sim/people rotor-noise estimate at the vehicle-CFD speeds (docs/record/notes/cfd.md 7.3, 7.4).
%   /Applications/MATLAB_R2026a.app/bin/matlab -batch "run('sim/people/final_noise.m')"
% Model unchanged (pp_gutin, pp_broadband, pp_noise through final_noise_op). Writes out_final/noise.json only.
maxNumCompThreads(2);
here = fileparts(mfilename('fullpath')); addpath(here);
P = pp_params(); rs = 36940 / 37060; R = struct([]);
% id, rpm, T per rotor (N), Q per rotor (N m), elevation of the followed person's ear above the rotor plane (deg)
Qh = 31.03 / 4 / (37060 * pi / 30) * rs^2; Th = mean([0.3116 0.3084 0.3105 0.3096]) * rs^2;
el = atan2d(0.6, 3.0);
ops = {'old_110g', NaN, NaN, NaN, el; 'hover_36940', 36940, Th, Qh, el; 'hover_30700', 30700, Th, Qh, el; ...
       'fwd_37060', 37060, 0.315, 30.82 / 4 / (37060 * pi / 30), el + 11.0; ...
       'fwd_36200', 36200, 0.315 * (36200 / 37060)^2, 28.7 / 4 / (36200 * pi / 30), el + 11.9};
for i = 1:size(ops, 1)
    P.ear_elev_deg = ops{i, 5};
    if isnan(ops{i, 2}), N = pp_noise(P); else
        op = struct('rpm', ops{i, 2}, 'T', ops{i, 3}, 'Q', ops{i, 4}, 'rpmv', ops{i, 2} * [1 1], 'Qv', ops{i, 4} * [1 1]);
        N = final_noise_op(P, op);
    end
    o = struct('id', ops{i, 1}, 'rpm', N.op.rpm, 'T', N.op.T_N, 'Q', N.op.Q, 'bpf', N.op.bpf, 'v_tip', N.op.v_tip, 'M_tip', N.op.M_tip, ...
        'bpf_plane_dB', N.bpf_L(N.i_plane), 'ear_deg', N.beta_ear, 'ear', [N.OA_A(N.i_ear) N.OA_A_lo(N.i_ear) N.OA_A_hi(N.i_ear)], ...
        'ear_tone', N.OA_A_tone(N.i_ear), 'ear_bb', N.OA_A_bb(N.i_ear), 'plane', [N.OA_A(N.i_plane) N.OA_A_lo(N.i_plane) N.OA_A_hi(N.i_plane)], ...
        'below45', [N.OA_A(N.i_below45) N.OA_A_lo(N.i_below45) N.OA_A_hi(N.i_below45)], 'axis', [N.OA_A(1) N.OA_A_lo(1) N.OA_A_hi(1)], ...
        'LWA', [N.LWA N.LWA_lo N.LWA_hi], 'LW', N.LW, 'LWA_tone', N.LWA_tone, 'LWA_bb', N.LWA_bb, 'ear3m', N.at(2).ear_A, 'ear3m_band', N.at(2).ear_A_band, ...
        'room3m', N.at(2).room_A, 'hall3m', N.at(2).hall_A, 'room1m', N.at(1).room_A, 'hall1m', N.at(1).hall_A, 'SIL', N.SIL, 'bb_Re', N.bb_info.Re_own, 'bb_dL', N.bb_info.dL);
    R = [R, o]; %#ok<AGROW>
end
fid = fopen(fullfile(here, 'out_final', 'noise.json'), 'w'); fprintf(fid, '%s', jsonencode(R, 'PrettyPrint', true)); fclose(fid);
for o = R
    fprintf('%-12s rpm %6.0f T %.4f Q %.6f BPF %6.1f tip %5.1f M %.3f | BPFplane %5.1f | ear@%2.0f %5.1f [%5.1f %5.1f] tone %5.1f bb %5.1f | plane %5.1f b45 %5.1f axis %5.1f | LWA %5.1f [%5.1f %5.1f] t %5.1f b %5.1f | 3m %5.1f [%5.1f %5.1f] room %5.1f hall %5.1f | SIL3 %4.1f room %4.1f hall %4.1f\n', ...
      o.id, o.rpm, o.T, o.Q, o.bpf, o.v_tip, o.M_tip, o.bpf_plane_dB, o.ear_deg, o.ear, o.ear_tone, o.ear_bb, o.plane(1), o.below45(1), o.axis(1), o.LWA, o.LWA_tone, o.LWA_bb, o.ear3m, o.ear3m_band, o.room3m, o.hall3m, o.SIL.ff_3m, o.SIL.room_3m, o.SIL.hall_3m);
end
