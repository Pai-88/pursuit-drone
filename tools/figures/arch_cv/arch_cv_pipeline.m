% ARCH_CV_PIPELINE  docs/record/fig/arch_cv_pipeline.pdf and .png
%
%   vision/.venv/bin/python tools/figures/arch_cv/stage_timing.py      (measured stage times)
%   vision/.venv/bin/python tools/figures/arch_cv/prep_vision.py       (writes data/arch_vision.json)
%   matlab -batch "run('tools/figures/arch_cv/arch_cv_pipeline.m')"
%
% The ground station's dataflow from one USB video frame to one UDP command, as a Simulink block diagram built
% here from base blocks (masked Subsystem, Inport, Outport, Area) and printed with sim/simulink/lib/export_diagram.m.
% The model is a drawing: it is built in memory, printed and closed without saving, and it does not simulate.
%
% One block per stage of vision/pursuit, named by its module, with its model, input size, rate and the time measured
% on this laptop where one exists (tools/figures/arch_cv/data/stage_timing.json, through Pipeline.process Timings):
%   row 1  video in -> front end (frontend.py) -> person detector (detect.py) -> tracker (bytetrack.py)
%   row 2  face identity, right to left: SCRFD -> alignment and ArcFace (face.py) -> quality gate (facequality.py)
%          -> gallery match (gallery.py)
%   row 3  body re-identification, right to left: person re-identification (reid.py) -> prototype bank
%          (identity.py); and the lock (lock.py), fed by the face score, the tracks and the body score
%   row 4  target filter (geometry.py, target_kf.py) -> follow law (control.py) -> arbiter (arbiter.py) -> command
%          pump and link (link.py, protocol.py) -> UDP command
%   row 5  side outputs and inputs: the display (hud.py), telemetry, the pilot's controller
% export_diagram prints 1 px of the diagram as about 1 pt; the PDF is then scaled to 483 pt wide with Ghostscript
% (pdfwrite keeps it vector) and the PNG made from it at 300 dpi.

[S, D] = ac_init('arch_vision');
here = fileparts(mfilename('fullpath'));
root = fileparts(fileparts(fileparts(here)));
addpath(fullfile(root, 'sim', 'simulink', 'lib'));       % export_diagram, sl_route
C = D.config; TM = jsondecode(fileread(fullfile(here, 'data', 'stage_timing.json')));
SM = TM.summary.all_frames; SF = TM.summary.all_face_frames;
reid1 = TM.microbenchmarks.reid_embed_many_1_boxes_ms.median;
ms = @(v) sprintf('%.*f ms', 1 + (v < 1), v);
t2 = @(v) sprintf('%.2f', v);

mdl = 'arch_cv_pipeline_mdl';
if bdIsLoaded(mdl), close_system(mdl, 0); end
new_system(mdl);
fsB = 10.5; fsL = 9;
set_param(mdl, 'DefaultBlockFontName', 'Avenir', 'DefaultBlockFontSize', fsB, 'DefaultLineFontName', 'Avenir', ...
    'DefaultLineFontSize', fsL, 'DefaultAnnotationFontName', 'Avenir', 'DefaultAnnotationFontSize', fsL);
ink = sprintf('[%g %g %g]', S.ink); acc = sprintf('[%g %g %g]', S.accent);

% ------------------------------------------------------------------------------------------------ grid --
% Simulink snaps blocks to a 5 px grid and puts each port 5 px outside its edge, so every size and position here
% is a multiple of 5 and the routes below are built from the measured port positions (pp).
cw = 125; g = 20; h = 60;
c = @(k) (k - 1) * (cw + g);                             % left edge of column k: 0, 145, 290, 435
R1 = 0; R2 = 120; R3 = 250; R4 = 365; R5 = 480;
xbus = c(4) + cw + 20;                                   % 580: the tracker's output runs down the right side
xl = -15;                                                % the lock's output runs down the left side
xt = -10;                                                % telemetry comes up beside it

% ------------------------------------------------------------------------------------------------ row 1 --
port(mdl, 'Inport', 'video', [0, R1 + 23, 30, R1 + 37], 'right');
blk(mdl, 'front end', [55, R1, c(2) + cw - 55, h], 1, 1, 'right', ...
    {'front end, frontend.py', sprintf('USB receiver, %d x %d YUYV, %d Hz', C.frontend.fpv_width, ...
     C.frontend.fpv_height, C.frontend.fpv_fps), 'newest frame kept, time-stamped', ...
     sprintf('health test %s; %d ms bad: hold', ms(SM.health.median), round(1000 * C.frontend.video_fail_s))}, ink);
blk(mdl, 'person detector', [c(3), R1, cw, h], 1, 1, 'right', {'person detector', 'detect.py, YOLO11s', ...
    sprintf('%d x %d, CoreML', D.onnx{1}.inputs.shape(3), D.onnx{1}.inputs.shape(4)), ...
    sprintf('every frame, %s', ms(SM.detect.median))}, ink);
blk(mdl, 'tracker', [c(4), R1, cw, h], 1, 1, 'right', {'tracker', 'bytetrack.py', ...
    'Kalman, 3 passes', sprintf('every frame, %s', ms(SM.track.median))}, ink);

% ------------------------------------------------------------------------------- row 2: face identity --
blk(mdl, 'face detector', [c(4), R2, cw, h], 1, 1, 'left', {'face detector', 'face.py, SCRFD 10G', ...
    sprintf('%d x %d per head', C.face.roi_size, C.face.roi_size), '1.2 ms per region'}, ink);
blk(mdl, 'face embedding', [c(3), R2, cw, h], 1, 1, 'left', {'face embedding', 'face.py, ArcFace R50', ...
    'aligned, 112 x 112', '512, unit length'}, ink);
blk(mdl, 'quality gate', [c(2), R2, cw, h], 1, 1, 'left', {'quality gate', 'facequality.py', ...
    sprintf('%g px, score %s,', C.face_quality.min_px, t2(C.face_quality.min_score)), 'blur, yaw, pitch'}, ink);
blk(mdl, 'gallery match', [0, R2, 120, h], 1, 1, 'down', {'gallery match', 'gallery.py, cosine', ...
    sprintf('mean of top %d', C.gallery_top_k), sprintf('match %s, veto %s', t2(C.face.match_thres), ...
    t2(C.face.veto_thres))}, ink);

% -------------------------------------------------------------------------- row 3: body, and the lock --
blk(mdl, 're-identification', [c(4), R3, cw, h], 1, 1, 'left', {'re-identification', 'reid.py, ResNet-50', ...
    '256 x 128 to 768', sprintf('%s per crop', ms(reid1))}, ink);
blk(mdl, 'prototype bank', [c(3), R3, cw, h], 1, 1, 'left', {'prototype bank', 'identity.py', ...
    sprintf('%d face, %d body', C.identity_resolved.face_protos, C.identity_resolved.body_protos), ...
    sprintf('%s, margin %s', t2(C.body.reid_match_thres), t2(C.identity_resolved.reid_margin))}, ink);
blk(mdl, 'lock', [20, R3, 240, h], 3, 1, 'down', {'lock, lock.py', ...
    'SEARCHING, LOCKED, COASTING, LOST', sprintf('acquire %d face reads; release %g s', ...
    C.identity_resolved.acquire_min_hits, C.identity_resolved.unlock_s), ...
    sprintf('every frame, %s', ms(SM.lock.median))}, acc);

% ------------------------------------------------------------------------------- row 4: flight setpoints --
blk(mdl, 'target filter', [c(1), R4, cw, h], 2, 1, 'right', {'target filter', 'geometry.py lens', ...
    'target_kf.py Kalman', 'angles and range'}, ink);
blk(mdl, 'follow law', [c(2), R4, cw, h], 1, 1, 'right', {'follow law', 'control.py', 'yaw, range, height', ...
    sprintf('PD, %s', ms(SM.control.median))}, ink);
blk(mdl, 'arbiter', [c(3), R4 + 15, cw, h], 2, 1, 'right', {'arbiter, arbiter.py', 'MANUAL, ASSIST,', ...
    'FOLLOW; deadman', sprintf('stick over %s: pilot', t2(C.arbiter_override_threshold))}, ink);
blk(mdl, 'link', [c(4), R4 + 15, cw, h], 1, 1, 'right', {'pump and link', 'link.py, protocol.py', ...
    sprintf('%d bytes, CRC16, %g Hz', C.protocol.cmd_bytes, C.link.send_hz), ...
    sprintf('%g ms old: hold', C.pump_stale_ms)}, ink);

% -------------------------------------------------------------------------------- row 5: side in and out --
blk(mdl, 'display', [c(1), R5, cw, 40], 1, 0, 'right', {'display', 'hud.py, main thread'}, ink);
port(mdl, 'Inport', 'telemetry', [150, R5, 165, R5 + 30], 'up');
port(mdl, 'Inport', 'pilot', [235, R5, 250, R5 + 30], 'up');
port(mdl, 'Outport', 'UDP command', [xbus - 20, R5, xbus - 5, R5 + 30], 'down');
set_param([mdl '/UDP command'], 'NamePlacement', 'alternate');

% ------------------------------------------------------------------------------------------------ areas --
area(mdl, sprintf('face identity: every frame, every %.3f s while LOCKED; %s a frame when it runs', ...
     C.identity_resolved.face_interval_s, ms(SF.face.median)), [-5, R2 - 35, c(4) + cw + 10, R2 + h + 10], S);
area(mdl, 'body re-identification: LOCKED frames', [c(3) - 10, R3 - 20, c(4) + cw + 10, R3 + h + 10], S);

% ------------------------------------------------------------------------------------------------ lines --
pin = @(b, k) pp(mdl, b, 'Inport', k);
pout = @(b, k) pp(mdl, b, 'Outport', k);
sl_route(mdl, 'video/1', 'front end/1');
sl_route(mdl, 'front end/1', 'person detector/1');
sl_route(mdl, 'person detector/1', 'tracker/1');
sl_route(mdl, 'tracker/1', 're-identification/1', {'h', xbus});
q = pin('face detector', 1);
sl_route(mdl, [xbus, q(2)], 'face detector/1');
yt = R3 - 35;                                            % tracks to the lock's middle input
q = pin('lock', 2);
sl_route(mdl, [xbus, yt], 'lock/2', {'h', q(1)});
sl_route(mdl, 'face detector/1', 'face embedding/1');
sl_route(mdl, 'face embedding/1', 'quality gate/1');
q = pin('gallery match', 1); o = pout('quality gate', 1);
sl_route(mdl, 'quality gate/1', 'gallery match/1', {'h', o(1) - 10, 'v', q(2) - 10, 'h', q(1)});
sl_route(mdl, 'gallery match/1', 'lock/1');
sl_route(mdl, 're-identification/1', 'prototype bank/1');
q = pin('lock', 3); o = pout('prototype bank', 1);
sl_route(mdl, 'prototype bank/1', 'lock/3', {'h', o(1) - 10, 'v', q(2) - 15, 'h', q(1)});
o = pout('lock', 1); ylo = o(2) + 20;                    % the lock's output turns left here
sl_route(mdl, 'lock/1', 'target filter/1', {'v', ylo, 'h', xl});
q = pin('display', 1);
sl_route(mdl, [xl, ylo + 30], 'display/1', {'v', q(2)});
sl_route(mdl, 'target filter/1', 'follow law/1');
sl_route(mdl, 'follow law/1', 'arbiter/1');
sl_route(mdl, 'arbiter/1', 'link/1');
q = pin('UDP command', 1);
sl_route(mdl, 'link/1', 'UDP command/1', {'h', q(1)});
sl_route(mdl, 'telemetry/1', 'target filter/2', {'v', R5 - 25, 'h', xt});
q = pin('arbiter', 2);
sl_route(mdl, 'pilot/1', 'arbiter/2', {'v', R5 - 15, 'h', q(1) - 8, 'v', q(2)});

% ------------------------------------------------------------------------------------------------ notes --
note(mdl, 'tracks', [c(3) + 20, yt - 10], 'left');
q = pin('lock', 1);
note(mdl, 'face score', [q(1) + 5, q(2) - 25], 'left');
note(mdl, 'target box, state', [0, ylo - 10], 'left');
note(mdl, sprintf('attitude, heading, round trip, %g Hz', 1 / C.companion_period_s), [0, R5 - 37], 'left');

% ------------------------------------------------------------------------------------------------ print --
tmp = tempname;
export_diagram(mdl, tmp);
close_system(mdl, 0);
out = fullfile(root, 'docs', 'record', 'fig', 'arch_cv_pipeline');
[~, info] = system(sprintf('/opt/homebrew/bin/pdfinfo "%s.pdf"', tmp));
tok = regexp(info, 'Page size:\s+([\d.]+ x [\d.]+)', 'tokens', 'once');
wh = sscanf(tok{1}, '%f x %f');
wt = 483; ht = round(wh(2) * wt / wh(1));
cmd = sprintf(['/opt/homebrew/bin/gs -q -o "%s.pdf" -sDEVICE=pdfwrite -dDEVICEWIDTHPOINTS=%d ' ...
               '-dDEVICEHEIGHTPOINTS=%d -dFIXEDMEDIA -dPDFFitPage -dEmbedAllFonts=true "%s.pdf"'], out, wt, ht, tmp);
[st, msg] = system(cmd);
if st ~= 0, error('arch_cv_pipeline:gs', '%s', msg); end
[st, msg] = system(sprintf('/opt/homebrew/bin/pdftoppm -r 300 -png -singlefile "%s.pdf" "%s"', out, out));
if st ~= 0, error('arch_cv_pipeline:pdftoppm', '%s', msg); end
delete([tmp '.pdf']); delete([tmp '.png']);
fprintf('wrote %s.pdf and .png: %g x %g pt printed, scaled by %.3f to %d x %d pt\n', out, wh(1), wh(2), ...
        wt / wh(1), wt, ht);

% ======================================================================================================= local ==
function blk(sys, name, r, nin, nout, orient, lines, col)
% Masked Subsystem at r = [x y w h] (pixels, y down) with nin inputs and nout outputs, its lines of text centred.
h = add_block('built-in/Subsystem', [sys '/' name]);
for k = 1:nin
    add_block('built-in/Inport', sprintf('%s/%s/in%d', sys, name, k), 'Position', [20 40 * k 40 40 * k + 14]);
end
for k = 1:nout
    add_block('built-in/Outport', sprintf('%s/%s/out%d', sys, name, k), 'Position', [140 40 * k 160 40 * k + 14]);
end
if nin > 0 && nout > 0
    add_line([sys '/' name], 'in1/1', 'out1/1');
end
set_param(h, 'Orientation', orient);
set_param(h, 'Position', round([r(1), r(2), r(1) + r(3), r(2) + r(4)]));
n = numel(lines);
pitch = 12.3 / r(4);
cmd = '';
for i = 1:n
    y = 0.5 + ((n + 1) / 2 - i) * pitch;
    cmd = [cmd sprintf('text(0.5, %.4f, ''%s'', ''horizontalAlignment'', ''center'', ''verticalAlignment'', ''middle'');\n', ...
                       y, strrep(lines{i}, '''', ''''''))]; %#ok<AGROW>
end
set_param(h, 'Mask', 'on', 'MaskIconUnits', 'normalized', 'MaskDisplay', cmd, 'ShowName', 'off', ...
    'ContentPreviewEnabled', 'off', 'BackgroundColor', 'white', 'ForegroundColor', col, 'DropShadow', 'off');
end

function p = pp(sys, b, type, k)
% Position of port k of block b, as Simulink placed it.
ph = get_param([sys '/' b], 'PortHandles');
p = get_param(ph.(type)(k), 'Position');
end

function port(sys, type, name, r, orient)
h = add_block(['built-in/' type], [sys '/' name]);
set_param(h, 'Orientation', orient);
set_param(h, 'Position', round(r), 'ForegroundColor', '[0.13 0.13 0.13]');
end

function area(sys, label, r, S)
a = add_block('built-in/Area', [sys '/' label], 'Position', round(r));
set_param(a, 'ForegroundColor', sprintf('[%g %g %g]', S.dark), 'BackgroundColor', '[0.965 0.965 0.965]', ...
    'FontSize', 10);
end

function note(sys, txt, xy, align)
a = Simulink.Annotation([sys '/' txt]);
a.HorizontalAlignment = align;
a.FontName = 'Avenir'; a.FontSize = 10;
a.ForegroundColor = '[0.3 0.3 0.3]';
w = 8 + 5.4 * numel(txt);
a.Position = [xy(1), xy(2) - 7, xy(1) + w, xy(2) + 7];
end
