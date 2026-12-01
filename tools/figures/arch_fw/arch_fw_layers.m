function arch_fw_layers()
%ARCH_FW_LAYERS  docs/record/fig/arch_fw_layers.{pdf,png}: the companion's software layers and the host tests.
%   Rows: the companion's source files in three layers. The logic and the shared headers compile into both programs
%   (platformio.ini: env companion for the XIAO ESP32-S3, env native for the host); the ESP32 back end
%   (main_companion.cpp, led_strip_rmt.cpp) only into the first: env native filters main_companion.cpp out and
%   led_strip_rmt.cpp is inside #if defined(ARDUINO). Columns: the host suites in firmware/test.
%   Everything is read from the files at draw time: the test counts are the RUN_TEST lines of each suite (all of
%   them compile in env native, PURSUIT_BOARD_REV 4); a dot means the suite's source names the module's symbols
%   (filled), or drives Companion::step, which calls it (open).
here = fileparts(mfilename('fullpath'));
addpath(fileparts(here));
S = pf_style();
root = pf_root();
tdir = fullfile(root, 'firmware', 'test');

% ------------------------------------------------------------------------------------------------ suites, counts
d = dir(tdir); d = d([d.isdir] & ~startsWith({d.name}, '.'));
names = {d.name}; cnt = zeros(1, numel(names)); src = cell(1, numel(names)); comp = false(1, numel(names));
for k = 1:numel(names)
    fs = [dir(fullfile(tdir, names{k}, '*.cpp')); dir(fullfile(tdir, names{k}, '*.h'))];
    txt = '';
    for j = 1:numel(fs), txt = [txt fileread(fullfile(fs(j).folder, fs(j).name)) newline]; end %#ok<AGROW>
    src{k} = txt;
    cnt(k) = numel(regexp(txt, '^\s*RUN_TEST\(', 'lineanchors'));
    comp(k) = ~isempty(regexp(txt, '#include\s+"(companion/|alt_hold\.h)', 'once'));
end
total = sum(cnt);
order = {'test_companion', 'test_vision_link', 'test_status_light', 'test_altitude', 'test_interop'};
ci = cellfun(@(n) find(strcmp(names, n)), order);
if any(~comp(ci)) || sum(comp) ~= numel(order)
    error('arch_fw_layers:suites', 'the companion suites in firmware/test are not the five this figure expects');
end
others = find(~comp);
fprintf('arch_fw_layers: %d suites, %d tests; companion suites %d tests; others %d tests\n', numel(names), total, ...
        sum(cnt(ci)), sum(cnt(others)));

% ------------------------------------------------------------------------------------------------ rows (modules)
% group, file, what it holds, symbols that name it in a test, run by Companion::step
rows = {
 1, 'companion.cpp',      'state machine, sticks',                    '\<Companion\>',                                       false
 1, 'link_policy.cpp',    'link_loss_policy',                         'link_loss_policy',                                  true
 1, 'estimator.cpp',      'HeightKF, FlowVelocity, AccScaleLearner',  'HeightKF|FlowVelocity|AccScaleLearner|FlowCalibrator', true
 1, 'alt_hold.cpp',       'AltitudeHold',                             'AltitudeHold|pursuit_clamp_alt_setpoint',           true
 1, 'fc_link.cpp',        'FcLink: poll schedule, MSP decode',        'FcLink|msp_status_mode_bit',                        false
 1, 'msp.cpp',            'MspParser, SET_RAW_RC encoder',            'MspParser|msp_v1_encode|msp_set_raw_rc',            false
 1, 'source_arbiter.cpp', 'CommandArbiter',                           'CommandArbiter|arbitrate_source|SourceTracker',     false
 1, 'uart_frame.cpp',     'UartDeframer',                             'UartDeframer|uart_frame_encode',                    false
 1, 'status_light.cpp',   'light_for, light_render',                  'light_for|light_render|light_input',                false
 2, 'companion.h',        'CompanionInput, CompanionOutput',          'CompanionInput|CompanionOutput|CompanionConfig',    true
 2, 'companion_io.h',     'SeqGate, FlowAccumulator, RangeSample',    'SeqGate|FlowAccumulator|RangeSample|loop_next|RateMeter', false
 2, 'pursuit_link.h',     'packets and CRC, from protocol.py',        'pursuit_cmd_valid|pursuit_crc16|pursuit_seq_newer', false
 2, 'led_strip.h',        'strip calls (ESP32 body only)',            'led_strip_begin|led_strip_show',                    false
 3, 'main_companion.cpp', 'Wi-Fi, UDP, UART0 to 2, NVS, 50 Hz loop',  'NO_HOST_BUILD',                                     false
 3, 'led_strip_rmt.cpp',  'WS2812 frames on the RMT',                 'NO_HOST_BUILD',                                     false
 4, 'betaflight_matrix1s.txt', 'Betaflight CLI file',                 'betaflight_matrix1s',                               false
};
groups = {'logic: portable C++, in both programs', 'interface: headers, in both programs', ...
          'ESP32-S3 back end: env companion only', 'deployment file read by a host test'};

% ------------------------------------------------------------------------------------------------ layout (pt)
W = 483;
x0 = 4; xc = 214; cw = 44;                                   % row names from x0; first column centre xc; pitch cw
ncol = numel(order) + 1;
rh = 19.5; gh = 15; y = 52;                                  % row height, group header height, first y (top)
ys = zeros(size(rows, 1), 1); gy = zeros(1, 4); g_prev = 0;
for k = 1:size(rows, 1)
    if rows{k, 1} ~= g_prev
        gy(rows{k, 1}) = y; y = y + gh; g_prev = rows{k, 1};
    end
    ys(k) = y + rh / 2; y = y + rh;
end
H = y + 30;
f = pf_figure(W / 72, H / 72);
ax = axes(f, 'Units', 'normalized', 'Position', [0 0 1 1]);
hold(ax, 'on'); axis(ax, 'off');
set(ax, 'XLim', [0 W], 'YLim', [0 H], 'YDir', 'reverse', 'DataAspectRatio', [1 1 1], 'Clipping', 'off');
xcol = xc + (0:ncol - 1) * cw;

% back-end band: the rows the host build never compiles
b3 = find(cell2mat(rows(:, 1)) == 3);
patch(ax, [x0 W - 4 W - 4 x0], [ys(b3(1)) - rh / 2, ys(b3(1)) - rh / 2, ys(b3(end)) + rh / 2, ys(b3(end)) + rh / 2], ...
      [0.965 0.965 0.965], 'EdgeColor', 'none');

% column headers: the host back end
text(ax, mean(xcol), 6, sprintf('host back end: env native, Unity; %d suites, %d tests', numel(names), total), ...
     'HorizontalAlignment', 'center', 'VerticalAlignment', 'top', 'FontName', S.font, 'FontSize', S.fs, 'Color', S.ink);
heads = [cellfun(@(n) strrep(n, 'test_', ''), order, 'UniformOutput', false), {sprintf('%d other suites', numel(others))}];
sub = [arrayfun(@(c) sprintf('%d tests', c), cnt(ci), 'UniformOutput', false), {sprintf('%d tests', sum(cnt(others)))}];
heads{2} = 'vision_link'; heads{3} = 'status_light';
for j = 1:ncol
    col = S.ink; if j == ncol, col = S.mid; end
    text(ax, xcol(j), 24, heads{j}, 'HorizontalAlignment', 'center', 'VerticalAlignment', 'top', 'FontName', S.font, ...
         'FontSize', 7.5, 'Color', col, 'Interpreter', 'none');
    text(ax, xcol(j), 34, sub{j}, 'HorizontalAlignment', 'center', 'VerticalAlignment', 'top', 'FontName', S.font, ...
         'FontSize', 7.5, 'Color', S.mid, 'Interpreter', 'none');
end

% groups and rows
for g = 1:4
    text(ax, x0, gy(g) + gh - 3, groups{g}, 'VerticalAlignment', 'bottom', 'FontName', S.font, 'FontSize', 7.5, ...
         'Color', S.mid);
    plot(ax, [x0 W - 4], [gy(g) + gh - 1.5, gy(g) + gh - 1.5], '-', 'Color', S.light, 'LineWidth', 0.5);
end
nd = 0;
for k = 1:size(rows, 1)
    text(ax, x0, ys(k) - 4.2, rows{k, 2}, 'VerticalAlignment', 'middle', 'FontName', S.font, 'FontSize', S.fs, ...
         'Color', S.ink, 'Interpreter', 'none');
    text(ax, x0, ys(k) + 5.2, rows{k, 3}, 'VerticalAlignment', 'middle', 'FontName', S.font, 'FontSize', 7, ...
         'Color', S.dark, 'Interpreter', 'none');
    for j = 1:ncol
        if j < ncol, txt = src{ci(j)}; else, txt = strjoin(src(others), newline); end
        direct = ~isempty(regexp(txt, rows{k, 4}, 'once'));
        viastep = rows{k, 5} && j < ncol && ~isempty(regexp(txt, '\<Companion\>', 'once'));
        if direct
            plot(ax, xcol(j), ys(k), 'o', 'MarkerSize', 5.2, 'MarkerFaceColor', S.accent, 'MarkerEdgeColor', S.accent);
            nd = nd + 1;
        elseif viastep
            plot(ax, xcol(j), ys(k), 'o', 'MarkerSize', 5.2, 'MarkerFaceColor', 'w', 'MarkerEdgeColor', S.accent, ...
                 'LineWidth', 0.9);
        else
            plot(ax, xcol(j), ys(k), '.', 'MarkerSize', 3, 'Color', S.light);
        end
    end
end
text(ax, x0, H - 14, ['filled: the suite calls it; open: the suite runs Companion::step, which calls it. ' ...
     'Of these files the host build leaves out only the ESP32 back end.'], 'VerticalAlignment', 'middle', ...
     'FontName', S.font, 'FontSize', 7.5, 'Color', S.dark);
fprintf('arch_fw_layers: %d filled dots\n', nd);

base = fullfile(root, 'docs', 'record', 'fig', 'arch_fw_layers');
exportgraphics(f, [base '.pdf'], 'ContentType', 'vector', 'BackgroundColor', 'white', 'Padding', 'figure');
exportgraphics(f, [base '.png'], 'Resolution', 300, 'BackgroundColor', 'white', 'Padding', 'figure');
close(f);
fprintf('wrote %s.pdf and .png\n', base);
end
