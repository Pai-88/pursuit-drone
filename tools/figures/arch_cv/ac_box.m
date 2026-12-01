function ac_box(ax, r, lines, o)
%AC_BOX  Rectangle r = [x y w h] (points) with lines of text, centred (or left aligned) as a block.
%   o (optional struct): edge, face, lw, ls, curv, fs (one value or one per line), col (one RGB or a cell per
%   line), align ('center' or 'left'), pad (points, left inset for 'left'), gap (line pitch as a multiple of fs),
%   dy (shift of the text block, points).
S = pf_style();
if nargin < 4, o = struct(); end
d = struct('edge', S.ink, 'face', 'w', 'lw', 0.7, 'ls', '-', 'curv', 0, 'fs', S.fs, 'col', S.ink, ...
           'align', 'center', 'pad', 5, 'gap', 1.22, 'dy', 0);
fn = fieldnames(d);
for k = 1:numel(fn)
    if ~isfield(o, fn{k}), o.(fn{k}) = d.(fn{k}); end
end
if ~isempty(o.edge) || ~(ischar(o.face) && strcmp(o.face, 'none'))
    edge = o.edge; if isempty(edge), edge = 'none'; end
    rectangle(ax, 'Position', r, 'EdgeColor', edge, 'FaceColor', o.face, 'LineWidth', o.lw, ...
              'LineStyle', o.ls, 'Curvature', o.curv);
end
if isempty(lines), return; end
if ischar(lines), lines = {lines}; end
n = numel(lines);
fs = o.fs; if isscalar(fs), fs = repmat(fs, 1, n); end
col = o.col; if ~iscell(col), col = repmat({col}, 1, n); end
pitch = o.gap * fs;
htot = sum(pitch);
y = r(2) + r(4) / 2 + htot / 2 + o.dy;
for i = 1:n
    yc = y - pitch(i) / 2;
    if strcmp(o.align, 'left')
        ac_text(ax, r(1) + o.pad, yc, lines{i}, fs(i), col{i}, 'left', 'middle');
    else
        ac_text(ax, r(1) + r(3) / 2, yc, lines{i}, fs(i), col{i}, 'center', 'middle');
    end
    y = y - pitch(i);
end
end
