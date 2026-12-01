% ARCH_ML_FLIGHT_MODELS  docs/record/fig/arch_ml_flight_models.pdf and .png
%
%   vision/.venv/bin/python tools/figures/arch_cv/prep_vision.py       (writes data/arch_vision.json)
%   matlab -batch "run('tools/figures/arch_cv/arch_ml_flight_models.m')"
%
% The four networks the ground station runs, side by side at block level, every number read from the ONNX files by
% prep_vision.py: input shape, file size, parameters (values of the initializers that feed Conv, Gemm, MatMul,
% BatchNormalization and PRelu nodes), each stage's output shape and parameters (the bar under each box is the
% stage's share of its model), the outputs from a run of the graph on zeros, and the node count with the commonest
% operators. Stage boundaries were read off each graph (prep_vision.py STAGES).

[S, D] = ac_init('arch_vision');
M = D.onnx;
if ~iscell(M), M = num2cell(M); end
num = @(v) regexprep(sprintf('%d', round(v)), '(\d)(?=(\d{3})+$)', '$1,');
shp = @(v) strjoin(arrayfun(@(x) sprintf('%d', x), v(:)', 'UniformOutput', false), ' x ');

W = 482; H = 474;
[f, ax] = ac_canvas(W, H);
cw = 116; cg = (W - 4 * cw) / 3;
C = cell(1, 4);

% ------------------------------------------------------------------------------------------------ YOLO11s --
y = M{1}; lv = y.levels;
st = struct('backbone', y.stages(1).params, 'neck', y.stages(2).params, 'head', y.stages(3).params);
b = {};
P = {'P1', 'P2', 'P3', 'P4', 'P5'};
what = {'Conv', 'Conv, C3k2', 'Conv, C3k2', 'Conv, C3k2', 'Conv, C3k2, SPPF, C2PSA'};
for k = 1:5
    s = lv(k).name; strd = regexp(s, '/(\d+)', 'tokens', 'once');
    if numel(what{k}) > 12                          % long block list: own line
        L = {sprintf('%s, stride %s', P{k}, strd{1}), what{k}};
    else
        L = {sprintf('%s, stride %s: %s', P{k}, strd{1}, what{k})};
    end
    b(end + 1, :) = {[L, {sprintf('%s, %s', shp(lv(k).output(2:end)), num(lv(k).params))}], lv(k).params, ...
                     sprintf('backbone, %s', num(st.backbone))}; %#ok<SAGROW>
end
hi = y.head_inputs;
b(end + 1, :) = {{'up and down paths, C3k2', sprintf('%d, %d, %d channels', hi(1).shape(2), hi(2).shape(2), ...
                  hi(3).shape(2)), sprintf('at strides 8, 16, 32, %s', num(st.neck))}, st.neck, 'neck'};
b(end + 1, :) = {{'Detect: box as 4 x 16 bins,', '80 class scores, 3 scales', num(st.head)}, st.head, 'head'};
o = y.outputs_run_on_zeros;
places = cellfun(@(s) prod(s(3:4)), {hi.shape});
C{1} = struct('role', 'person detector', 'name', 'YOLO11s', 'file', y.file, 'model', y, ...
    'input', {{sprintf('input %s', shp(y.inputs(1).shape)), 'RGB, 0 to 1, letterboxed'}}, 'boxes', {b}, ...
    'output', {{shp(o(1).shape), sprintf('4 box + 80 class values at'), ...
                sprintf('%s + %s + %s places', num(places(1)), num(places(2)), num(places(3)))}});

% ------------------------------------------------------------------------------------------------- SCRFD --
y = M{2}; s = y.stages;
b = {};
nb = arrayfun(@(t) t.residual_adds, s);
g = sprintf('backbone, %s', num(sum([s(1:5).params])));
b(end + 1, :) = {{'stem: 3 conv, max pool', sprintf('%s, %s', shp(s(1).output(2:end)), num(s(1).params))}, ...
                 s(1).params, g};
for k = 2:5
    b(end + 1, :) = {{sprintf('stage %d: %d residual blocks', k - 1, nb(k)), ...
                      sprintf('%s, %s', shp(s(k).output(2:end)), num(s(k).params))}, s(k).params, ...
                     g}; %#ok<SAGROW>
end
b(end + 1, :) = {{'up and down paths', sprintf('%d channels at strides', s(6).max_conv_channels), ...
                  sprintf('8, 16, 32, %s', num(s(6).params))}, s(6).params, 'neck'};
hp = sum([s(7:9).params]);
b(end + 1, :) = {{'a head per stride:', '3 conv of 80 channels', num(hp)}, hp, 'heads'};
o = y.outputs_run_on_zeros;
o6 = y.outputs_at_640;
C{2} = struct('role', 'face detector', 'name', 'SCRFD 10G', 'file', y.file, 'model', y, ...
    'input', {{sprintf('input %s', shp(y.inputs(1).shape)), 'one head region'}}, 'boxes', {b}, ...
    'output', {{sprintf('%s + %s + %s anchors', num(o(1).shape(1)), num(o(2).shape(1)), num(o(3).shape(1))), ...
                sprintf('each a score, %d box and', o(4).shape(2)), sprintf('%d landmark values', o(7).shape(2)), ...
                sprintf('at 640: %s + %s + %s', num(o6(1).shape(1)), num(o6(2).shape(1)), num(o6(3).shape(1)))}});

% ----------------------------------------------------------------------------------------------- ArcFace --
y = M{3}; s = y.stages;
b = {};
g = sprintf('residual stages, %s', num(sum([s(1:5).params])));
b(end + 1, :) = {{'stem: conv 3 x 3', sprintf('%s, %s', shp(s(1).output(2:end)), num(s(1).params))}, ...
                 s(1).params, g};
for k = 2:5
    b(end + 1, :) = {{sprintf('stage %d: %d residual blocks', k - 1, s(k).residual_adds), ...
                      sprintf('%s, %s', shp(s(k).output(2:end)), num(s(k).params))}, s(k).params, ...
                     g}; %#ok<SAGROW>
end
fl = prod(s(5).output(2:end));
b(end + 1, :) = {{sprintf('flatten %s, fully', num(fl)), 'connected, batch norm', num(s(6).params)}, ...
                 s(6).params, 'embedding'};
o = y.outputs_run_on_zeros;
C{3} = struct('role', 'face embedding', 'name', 'ArcFace R50', 'file', y.file, 'model', y, ...
    'input', {{'input N x 3 x 112 x 112', 'aligned face, -1 to 1'}}, 'boxes', {b}, ...
    'output', {{shp(o(1).shape), sprintf('%d values, scaled to unit', o(1).shape(2)), 'length in face.py'}});

% ------------------------------------------------------------------------------------- re-identification --
y = M{4}; s = y.stages;
b = {};
g = sprintf('bottleneck stages, %s', num(sum([s(1:5).params])));
b(end + 1, :) = {{'stem: conv 7 x 7, max pool', sprintf('%s, %s', shp(s(1).output(2:end)), num(s(1).params))}, ...
                 s(1).params, g};
for k = 2:5
    nm = sprintf('stage %d: %d bottlenecks', k - 1, s(k).residual_adds);
    if k == 5, nm = sprintf('stage 4: %d blocks, stride 1', s(k).residual_adds); end
    b(end + 1, :) = {{nm, sprintf('%s, %s', shp(s(k).output(2:end)), num(s(k).params))}, s(k).params, ...
                     g}; %#ok<SAGROW>
end
b(end + 1, :) = {{'average and max pool,', sprintf('%s; 1 x 1 conv,', num(2 * s(5).output(2))), ...
                  sprintf('batch norm, %s', num(s(6).params))}, s(6).params, 'head'};
o = y.outputs_run_on_zeros;
C{4} = struct('role', 'person re-identification', 'name', 'ResNet-50 bottlenecks', 'file', y.file, 'model', y, ...
    'input', {{'input N x 3 x 256 x 128', 'person box, ImageNet scaling'}}, 'boxes', {b}, ...
    'output', {{'N x 768 x 1 x 1', sprintf('%d values, scaled to unit', o(1).shape(2)), 'length in reid.py'}});

% ------------------------------------------------------------------------------------------------- draw --
fs1 = 8.5; fs2 = 7.5; fs3 = 7;
for c = 1:4
    x0 = (c - 1) * (cw + cg);
    K = C{c};
    m = K.model;
    yy = H - 8;
    ac_text(ax, x0, yy, K.role, fs1, S.ink, 'left', 'top');
    ac_text(ax, x0, yy - 11, K.name, fs1, S.accent, 'left', 'top');
    [~, fn, ext] = fileparts(K.file);
    ac_text(ax, x0, yy - 22.5, [fn ext], fs3, S.dark, 'left', 'top');
    ac_text(ax, x0, yy - 32, sprintf('%.1f MB, %s parameters', m.bytes / 1e6, num(m.learned_values)), fs3, ...
            S.dark, 'left', 'top');
    yy = yy - 46;
    yy = box(ax, x0, yy, cw, K.input, struct('edge', S.mid, 'face', [0.96 0.96 0.96]), fs2, 0, S);
    total = m.learned_values;
    grp = K.boxes(:, 3);
    k = 1;
    while k <= size(K.boxes, 1)
        g = grp{k};
        j = k;
        while j < size(K.boxes, 1) && strcmp(grp{j + 1}, g), j = j + 1; end
        ac_arrow(ax, [x0 + cw / 2, yy; x0 + cw / 2, yy - 9], S.ink, 0.6, '-', [3.5 1.6]);
        yy = yy - 9;
        if j > k                                      % a group of stages: light panel with its name
            yStart = yy;
            ac_text(ax, x0 + 3, yy - 1.5, g, fs3, S.dark, 'left', 'top');
            yy = yy - 13;
            for i = k:j
                if i > k
                    ac_arrow(ax, [x0 + cw / 2, yy; x0 + cw / 2, yy - 5], S.ink, 0.6, '-', [3.2 1.5]);
                    yy = yy - 5;
                end
                yy = box(ax, x0 + 4, yy, cw - 8, K.boxes{i, 1}, struct('edge', S.ink, 'face', 'w'), fs2, ...
                         max(K.boxes{i, 2} / total, 1e-6), S);
            end
            yy = yy - 4;
            h = rectangle(ax, 'Position', [x0, yy, cw, yStart - yy], 'FaceColor', [0.955 0.955 0.955], ...
                          'EdgeColor', 'none');
            uistack(h, 'bottom');
        else
            ac_text(ax, x0 + cw / 2 + 5, yy + 4.5, g, fs3, S.dark, 'left', 'middle');
            yy = box(ax, x0, yy, cw, K.boxes{k, 1}, struct('edge', S.ink, 'face', 'w'), fs2, ...
                     max(K.boxes{k, 2} / total, 1e-6), S);
        end
        k = j + 1;
    end
    ac_arrow(ax, [x0 + cw / 2, yy; x0 + cw / 2, yy - 9], S.ink, 0.6, '-', [3.5 1.6]);
    yy = box(ax, x0, yy - 9, cw, K.output, struct('edge', S.accent, 'col', S.ink, 'lw', 0.9), fs2, 0, S);
    % operators, every type, wrapped to the column
    ops = m.ops; on = fieldnames(ops); ov = cellfun(@(q) ops.(q), on);
    parts = arrayfun(@(i) sprintf('%s %d', on{i}, ov(i)), 1:numel(on), 'UniformOutput', false);
    lines = {sprintf('%d nodes, opset %d:', m.nodes, m.opset(1))};
    cur = '';
    for i = 1:numel(parts)
        cand = strjoin([{cur}, parts(i)], ', ');
        if isempty(cur), cand = parts{i}; end
        if numel(cand) > 30 && ~isempty(cur)
            lines{end + 1} = [cur ',']; %#ok<SAGROW>
            cand = parts{i};
        end
        cur = cand;
    end
    lines{end + 1} = cur;
    for i = 1:numel(lines)
        ac_text(ax, x0, yy - 8 - 9 * (i - 1), lines{i}, fs3, S.dark, 'left', 'top');
    end
end

rec_export(f, 'arch_ml_flight_models');

% ===================================================================================================== local ==
function yb = box(ax, x, ytop, w, lines, o, fs, share, S)
% Box hanging from ytop with the given lines; returns its bottom. share > 0 draws the parameter-share bar.
n = numel(lines);
h = n * fs * 1.2 + 5 + 3 * (share > 0);
o.fs = fs;
if ~isfield(o, 'col'), o.col = [repmat({S.ink}, 1, 1), repmat({S.dark}, 1, n - 1)]; end
if ~iscell(o.col), o.col = repmat({o.col}, 1, n); end
o.dy = 1.5 * (share > 0);
ac_box(ax, [x, ytop - h, w, h], lines, o);
if share > 0
    bw = max(share * (w - 8), 0.8);
    rectangle(ax, 'Position', [x + 4, ytop - h + 2.2, bw, 2.2], 'FaceColor', S.accent, 'EdgeColor', 'none');
    rectangle(ax, 'Position', [x + 4, ytop - h + 2.2, w - 8, 2.2], 'FaceColor', 'none', 'EdgeColor', S.light, ...
              'LineWidth', 0.3);
end
yb = ytop - h;
end
