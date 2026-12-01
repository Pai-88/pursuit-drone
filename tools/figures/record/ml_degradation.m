% ML_DEGRADATION  docs/record/fig/ml_degradation.pdf and .png
%
%   vision/.venv/bin/python tools/figures/record/prep_degradation.py          (writes the CSV)
%   matlab -batch "run('tools/figures/record/ml_degradation.m')"
%
% vision/tools/degradation_sweep.py, rerun: one public photo (vision/tests/data/zidane.jpg) degraded as the earlier
% OV2640 JPEG stream would degrade it, through the flight detector and face stage. Each point is the best score of
% a face found in the degraded frame against the same face in the clean photo. Every panel except the first starts
% from 800 x 600 at JPEG quality 12. One photo and one face: a check of the degradation path, not a rate.

addpath(fileparts(fileparts(mfilename('fullpath'))));    % tools/figures: the pf_ helpers
T = rec_read('ml_degradation');
S = pf_style();

mth = pf_meta(T, 'match_thres');
vth = pf_meta(T, 'veto_thres');

panels = {'resolution', 'stream width (px)'; 'quality', 'JPEG quality (OpenCV scale)'; ...
          'blur', 'horizontal motion blur (px)'; 'shear', 'rolling-shutter shear (px)'; ...
          'exposure', 'exposure gain'; 'combined', ''};
f = pf_figure(6.4, 4.7);
L = [0.085 0.405 0.725]; B = [0.615 0.19]; W = 0.255; H = 0.31;
yl = [-0.08 1.0];

for p = 1:6
    key = panels{p, 1};
    ax = pf_axes(f, [L(mod(p - 1, 3) + 1) B(ceil(p / 3)) W H]);
    [x, m] = pf_get(T, key, 'match');
    lab = T.label(T.panel == key & T.series == "match");
    if strcmp(key, 'combined'), xs = (1:numel(x))'; else, xs = x; end
    lost = isnan(m);
    other = false(size(m));
    if strcmp(key, 'resolution'), other = (x == 320); end   % the one face found is the other man's
    switch key
        case 'resolution'
            set(ax, 'XScale', 'log'); xl = [120 1600];
            xticks(ax, [160 320 640 1280]); xticklabels(ax, {'160', '320', '640', '1280'});
            ax.XMinorTick = 'off';
        case 'quality',  xl = [3 32]; xticks(ax, [5 8 12 20 30]);
        case 'blur',     xl = [-1 16]; xticks(ax, [0 3 5 9 15]);
        case 'shear',    xl = [-2 34]; xticks(ax, [0 4 8 16 32]);
        case 'exposure'
            set(ax, 'XScale', 'log'); xl = [0.3 2.6];
            xticks(ax, [0.35 0.5 1 2.2]); xticklabels(ax, {'0.35', '0.5', '1', '2.2'}); ax.XMinorTick = 'off';
        case 'combined', xl = [0.5 numel(x) + 0.5]; xticks(ax, xs');
            xticklabels(ax, {});
    end
    plot(ax, xl, [mth mth], '-', 'Color', S.ink, 'LineWidth', 0.7);
    plot(ax, xl, [vth vth], '--', 'Color', S.ink, 'LineWidth', 0.6);
    if strcmp(key, 'combined')
        plot(ax, xs(~lost), m(~lost), 'o', 'Color', S.accent, 'MarkerFaceColor', S.accent, 'MarkerSize', 4.5);
    else
        k = ~lost & ~other;
        plot(ax, xs(k), m(k), '-o', 'Color', S.accent, 'LineWidth', S.lw, 'MarkerSize', 4, ...
             'MarkerFaceColor', S.accent);
        plot(ax, xs(other), m(other), 'o', 'Color', S.dark, 'MarkerFaceColor', 'w', 'MarkerSize', 4.5, ...
             'LineWidth', 1.0);
    end
    if any(lost)                                         % no face found at all
        plot(ax, xs(lost), 0 * xs(lost), 'x', 'Color', S.dark, 'MarkerSize', 6, 'LineWidth', 1.2);
        i = find(lost, 1);
        pf_label(ax, xs(i), 0, 'no face', S.dark, 'left', 'bottom', 3, 5);
    end
    xlim(ax, xl); ylim(ax, yl);
    yticks(ax, 0:0.2:1);
    ax.YGrid = 'on';
    if mod(p - 1, 3) == 0
        ylabel(ax, 'score against the clean face');
    else
        ax.YTickLabel = [];
    end
    if ~isempty(panels{p, 2}), xlabel(ax, panels{p, 2}); end
    if p == 1
        pf_label(ax, xl(2), mth, sprintf('match %.2f', mth), S.ink, 'right', 'bottom', -2, 1);
        pf_label(ax, xl(2), vth, sprintf('veto %.2f', vth), S.ink, 'right', 'bottom', -2, 1);
    end
    if strcmp(key, 'resolution')
        pf_label(ax, 320, m(x == 320), 'other face', S.dark, 'left', 'middle', 6, 0);
    end
    if strcmp(key, 'combined')
        text(ax, xl(1), yl(2), '  combined cases', 'Color', S.dark, 'VerticalAlignment', 'top', ...
             'FontName', S.font, 'FontSize', S.fs);
        names = {'SVGA calm', 'SVGA moving', 'SVGA hard', 'VGA moving', 'QVGA moving'};
        old = ax.Units; ax.Units = 'points'; ph = ax.Position(4); ax.Units = old;
        for i = 1:numel(names)                           % read upward, ending just under the axis
            text(ax, xs(i), yl(1) - 4 / ph * diff(yl), names{i}, 'Rotation', 90, ...
                 'HorizontalAlignment', 'right', 'VerticalAlignment', 'middle', 'FontName', S.font, ...
                 'FontSize', S.fs, 'Color', S.ink, 'Clipping', 'off');
        end
    end
end

rec_export(f, 'ml_degradation');
