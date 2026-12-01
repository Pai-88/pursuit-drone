% SIM_SIL_HANDBACK  docs/record/fig/sim_sil_handback.{pdf,png}
%
%   sim/deploy_sil/run_all.sh
%   matlab -batch "run('tools/figures/sim/sim_sil_handback.m')"
%
% Scenario 9: Betaflight stops answering in a 0.5 m hover; the pilot's throttle stick is parked on the hover
% mark and not touched. Top: height. Bottom: the throttle Betaflight applies. Three cases: only the replies
% are lost; the MSP port is dead both ways; the same at 3.40 V with the mark made on a full cell.

addpath(fileparts(mfilename('fullpath')));
ss_paths(); S = pf_style();
R = ss_read('s09_fc_silent_replies_vendor_gate3');
Q = ss_read('s09_fc_silent_port_vendor_gate3');
L = ss_read('s09_fc_silent_port_lowcell_vendor_gate3');
t0 = 30.0;
xl = [-0.5 3.0];
tH = R.t(find(R.mode == 5 & R.t > t0, 1)) - t0;                 % HANDBACK
tP = R.t(find(R.msp_in_control == 0 & R.t > t0, 1)) - t0;       % Betaflight on the pilot's sticks

f = pf_figure(6.4, 5.0);

ax = pf_axes(f, [0.095 0.52 0.60 0.45]);
yl = [0 0.7];
plot(ax, L.t - t0, L.z, '-', 'Color', S.mid, 'LineWidth', 1.0);
plot(ax, Q.t - t0, Q.z, '-', 'Color', S.dark, 'LineWidth', 1.0);
plot(ax, R.t - t0, R.z, '-', 'Color', S.accent, 'LineWidth', S.lw);
xlim(ax, xl); ylim(ax, yl);
ax.XTickLabel = [];
ylabel(ax, 'height (m)');
ss_vmark(ax, 0, '', 'bottom');
text(ax, 0, ax.YLim(1), 'last reply  ', 'Color', S.mid, 'HorizontalAlignment', 'right', ...
     'VerticalAlignment', 'bottom', 'FontSize', S.fs - 0.5);
ss_vmark(ax, tH, 'HANDBACK', 'top');
ss_vmark(ax, tP, 'pilot''s stick', 'bottom');
pf_endlabels(ax, [xl(2) xl(2) xl(2)], [Q.z(find(Q.t - t0 >= xl(2), 1)) 0.20 0.06], ...
    {'port dead both ways', 'replies lost only', 'port dead, 3.40 V, mark made full'}, ...
    {S.dark, S.accent, S.mid}, 11);

ax = pf_axes(f, [0.095 0.095 0.60 0.375]);
yl = [0.2 0.55];
plot(ax, L.t - t0, L.thr_bf, '-', 'Color', S.mid, 'LineWidth', 0.9);
plot(ax, Q.t - t0, Q.thr_bf, '-', 'Color', S.dark, 'LineWidth', 0.9);
plot(ax, R.t - t0, R.thr_bf, '-', 'Color', S.accent, 'LineWidth', 1.1);
xlim(ax, xl); ylim(ax, yl);
ax.YGrid = 'on';
xlabel(ax, 'time since Betaflight''s last reply (s)');
ylabel(ax, 'throttle Betaflight applies (0 to 1)');
ss_vmark(ax, 0, '', 'top'); ss_vmark(ax, tH, '', 'top'); ss_vmark(ax, tP, '', 'top');
pf_label(ax, 0.31, 0.273, 'range-loss sink held 300 ms', S.accent, 'left', 'top', -22, -4);
kq = Q.t - t0 > 1; kl = L.t - t0 > 1; 
pf_endlabels(ax, [xl(2) xl(2)], [mean(Q.thr_bf(kq)) + 0.035, mean(L.thr_bf(kl)) - 0.035], ...
    {'stick on the mark, 0.335', 'hover at 3.40 V needs 0.47'}, {S.dark, S.mid}, 11);

ss_note(f, 'curve b; the pilot does not move the stick; one noise seed of eight');
ss_export(f, 'sim_sil_handback');
