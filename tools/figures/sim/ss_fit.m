function ss_fit(f)
%SS_FIT  Keep every label inside the figure and clear of the provenance note.
%   1. Text that runs past the right edge (end labels sit right of the axes, clipping off): narrow every axes
%      until it fits.
%   2. The note sits in the bottom strip: lift and compress the stack of axes until the lowest axes' tick labels
%      and x label clear it.
axs = findobj(f, 'Type', 'axes');
if isempty(axs), return; end
set(axs, 'Units', 'normalized');
drawnow;
for pass = 1:4
    over = 0;
    for ax = axs'
        for h = findobj(ax, 'Type', 'text')'
            if isempty(h.String), continue; end
            u = h.Units; h.Units = 'normalized'; e = h.Extent; h.Units = u;
            over = max(over, ax.Position(1) + (e(1) + e(3)) * ax.Position(3) - 0.95);
        end
    end
    if over <= 0, break; end
    for ax = axs'
        ax.Position(3) = ax.Position(3) - over - 0.004;
    end
    drawnow;
end
u = f.Units; f.Units = 'inches'; fh = f.Position(4); f.Units = u;
note_h = 0.20 / fh;
pos = zeros(numel(axs), 4); ti = zeros(numel(axs), 4);
for k = 1:numel(axs)
    pos(k, :) = axs(k).Position; ti(k, :) = axs(k).TightInset;
end
[~, lo] = min(pos(:, 2));
need = ti(lo, 2) + note_h;
if pos(lo, 2) < need
    top = max(pos(:, 2) + pos(:, 4));
    s = (top - need) / (top - pos(lo, 2));
    for k = 1:numel(axs)
        axs(k).Position = [pos(k, 1), need + (pos(k, 2) - pos(lo, 2)) * s, pos(k, 3), pos(k, 4) * s];
    end
end
end
