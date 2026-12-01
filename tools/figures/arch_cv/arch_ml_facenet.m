% ARCH_ML_FACENET  docs/record/fig/arch_ml_facenet.pdf and .png
%
%   ml/.venv/bin/python tools/figures/arch_cv/prep_facenet.py           (writes data/arch_facenet.json)
%   matlab -batch "run('tools/figures/arch_cv/arch_ml_facenet.m')"
%
% The face-embedding network trained here (ml/train_face_embed.py Embedder, weights ml/runs/face_embed.pt): every
% layer with its output shape (channels x height x width) and parameter count, the three convolution blocks
% bracketed, the feature maps drawn to scale on the right (1 pt per pixel), and the two ends: the unit-length
% 128-value embedding that decisions use, and the classifier over the training people that exists only to train it.

[S, D] = ac_init('arch_facenet');
R = D.rows;
n = numel(R);

W = 482; H = 486;
[f, ax] = ac_canvas(W, H);
fsT = 8.5; fsS = 7.5;
xB = 66; wB = 178;                         % layer boxes
xO = 252;                                  % output shape column (left aligned)
xP = 352;                                  % parameter column (right aligned)
xM = 372;                                  % feature maps to scale
pitch = 14.4; hbox = 11.2;

ytop = H - 22;
ac_text(ax, xB + wB / 2, ytop, 'layer', fsT, S.dark);
ac_text(ax, xO, ytop, 'output', fsT, S.dark, 'left');
ac_text(ax, xP, ytop, 'parameters', fsT, S.dark, 'right');
ac_text(ax, xM + 4, ytop, 'maps to scale', fsT, S.dark, 'left');

shape = @(v) strjoin(arrayfun(@(x) sprintf('%d', x), v(:)', 'UniformOutput', false), ' x ');
num = @(v) regexprep(sprintf('%d', v), '(\d)(?=(\d{3})+$)', '$1,');

% input
y = ytop - 17;
ac_box(ax, [xB y - hbox / 2 wB hbox], 'input photo, values 0 to 1', struct('fs', fsT, 'edge', S.mid, ...
       'face', [0.96 0.96 0.96]));
ac_text(ax, xO, y, shape(D.input), fsT, S.ink, 'left');
ac_text(ax, xP, y, '0', fsT, S.mid, 'right');
yIn = y;

yrow = zeros(n, 1);
for k = 1:n
    if strcmp(R(k).name, 'head'), continue; end
    y = y - pitch;
    yrow(k) = y;
    t = R(k).type;
    switch t
        case 'Conv2d', e = S.ink; c = S.ink; fc = 'w';
        case {'BatchNorm2d', 'ReLU'}, e = S.light; c = S.dark; fc = 'w';
        case {'MaxPool2d', 'AdaptiveAvgPool2d'}, e = S.mid; c = S.ink; fc = [0.96 0.96 0.96];
        otherwise, e = S.ink; c = S.ink; fc = 'w';
    end
    ac_box(ax, [xB y - hbox / 2 wB hbox], R(k).what, struct('fs', fsT, 'edge', e, 'col', c, 'face', fc));
    ac_text(ax, xO, y, shape(R(k).output), fsT, S.ink, 'left');
    ac_text(ax, xP, y, num(R(k).params), fsT, ifelse(R(k).params > 0, S.ink, S.mid), 'right');
end
% unit length, the functional step in Embedder.embed
y = y - pitch;
yNorm = y;
ac_box(ax, [xB y - hbox / 2 wB hbox], 'scale to unit length', struct('fs', fsT, 'edge', S.accent, ...
       'col', S.accent));
ac_text(ax, xO, y, sprintf('%d', D.embedding.values), fsT, S.accent, 'left');
ac_text(ax, xP, y, '0', fsT, S.mid, 'right');

% blocks: brackets on the left
for b = 1:3
    sel = find(startsWith({R.name}, sprintf('features.%d.', b - 1)));
    y1 = yrow(sel(1)) + hbox / 2; y0 = yrow(sel(end)) - hbox / 2;
    xb = xB - 8;
    plot(ax, [xb xb], [y0 y1], '-', 'Color', S.ink, 'LineWidth', 0.7);
    plot(ax, [xb xb + 4], [y1 y1], '-', 'Color', S.ink, 'LineWidth', 0.7);
    plot(ax, [xb xb + 4], [y0 y0], '-', 'Color', S.ink, 'LineWidth', 0.7);
    ym = (y0 + y1) / 2;
    ac_text(ax, xb - 5, ym + 6, sprintf('block %d', b), fsT, S.ink, 'right');
    ac_text(ax, xb - 5, ym - 6, num(D.blocks(b).params), fsS, S.dark, 'right');
end

% feature maps to scale (1 pt per pixel), centred on the rows they belong to, channels below
maps = cell(0, 3);
for b = 1:3
    sel = find(startsWith({R.name}, sprintf('features.%d.', b - 1)));
    maps(end + 1, :) = {R(sel(1)).output, mean(yrow(sel(1:end - 1))), ''}; %#ok<SAGROW>
end
ip = find(strcmp({R.name}, 'features.2.6'));
maps(end + 1, :) = {R(ip).output, yrow(ip), ''};
xc = xM + 34;
for i = 1:size(maps, 1)
    s = maps{i, 1}; ch = s(1); hh = s(2); ww = s(3);
    yc = maps{i, 2};
    rectangle(ax, 'Position', [xc - ww / 2, yc - hh / 2, ww, hh], 'FaceColor', [0.93 0.95 0.97], ...
              'EdgeColor', S.accent, 'LineWidth', 0.6);
    ac_text(ax, xc + max(ww, 11) / 2 + 5, yc, sprintf('%d x %d,', hh, ww), fsS, S.dark, 'left', 'bottom');
    ac_text(ax, xc + max(ww, 11) / 2 + 5, yc, sprintf('%d channels', ch), fsS, S.dark, 'left', 'top');
end

% the two ends
yE = yNorm - 46;
hE = 34;
xE1 = xB - 40; wE1 = 205;
ac_arrow(ax, [xB + 60, yNorm - hbox / 2; xB + 60, yE + hE / 2], S.accent);
ac_box(ax, [xE1 yE - hE / 2 wE1 hE], {sprintf('embedding: %d values, unit length', D.embedding.values), ...
       'decisions compare two by cosine similarity'}, struct('fs', [fsT fsS], 'edge', S.accent, ...
       'col', {{S.accent, S.dark}}, 'lw', 1.0));
xE2 = xE1 + wE1 + 18; wE2 = W - 6 - xE2;
ac_arrow(ax, [xB + wB - 30, yNorm - hbox / 2; xB + wB - 30, yNorm - 19; xE2 + 40, yNorm - 19; ...
          xE2 + 40, yE + hE / 2], S.mid);
hd = R(strcmp({R.name}, 'head'));
ac_box(ax, [xE2 yE - hE / 2 wE2 hE], {sprintf('%s: %s parameters', hd.what, num(hd.params)), ...
       sprintf('scores for the %d training people, training only', D.classifier.classes)}, ...
       struct('fs', [fsT fsS], 'edge', S.mid, 'ls', '--', 'col', {{S.ink, S.dark}}));

% totals
yT = yE - hE / 2 - 16;
ac_text(ax, xE1, yT, sprintf(['%s parameters, %.2f MB as 32-bit floats: %s in the embedding path, %s in the ' ...
        'classifier'], num(D.params_total), D.bytes_fp32 / 1e6, num(D.params_without_classifier), ...
        num(D.classifier.params)), fsT, S.ink, 'left');

rec_export(f, 'arch_ml_facenet');

function v = ifelse(c, a, b)
if c, v = a; else, v = b; end
end
