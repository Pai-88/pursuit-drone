% ARCH_ML_DECISION  docs/record/fig/arch_ml_decision.pdf and .png
%
%   vision/.venv/bin/python tools/figures/arch_cv/prep_vision.py       (writes data/arch_vision.json)
%   matlab -batch "run('tools/figures/arch_cv/arch_ml_decision.m')"
%
% From one tracked person to one face decision, as the ground station does it (vision/pursuit/face.py head_roi,
% detect_in_rois, align_face, embed; facequality.py; gallery.py Identity.similarity; lock.py): the head region, SCRFD's
% box and 5 landmarks, the quality gate, the similarity transform onto the 112 x 112 template (the 5 points drawn are
% face.py ARCFACE_TEMPLATE), the pixel scaling, ArcFace and the unit-length vector, the cosine against the target's
% enrolled vectors with the mean of the top 3, the two thresholds and what each zone does to the lock. Schematic
% boxes and points only: no face is drawn.

[S, D] = ac_init('arch_vision');
C = D.config; F = C.face; Q = C.face_quality; I = C.identity_resolved;
t2 = @(v) sprintf('%.2f', v);
s3 = @(v) sprintf('%.3f', v);

W = 482; H = 326;
[f, ax] = ac_canvas(W, H);
fsN = 8.5; fsD = 7.5;
lt = [0.93 0.95 0.97];                                    % light tint of the accent

% ================================================================================= top row: six steps ==
pw = 70; gap = (W - 6 * pw) / 5;
yTop = H - 6; hs = 58;                                    % sketch band
ysk = yTop - hs;                                          % bottom of the sketch band
cap = @(i, lines) ac_box(ax, [(i - 1) * (pw + gap), ysk - 36, pw, 32], lines, ...
    struct('edge', [], 'face', 'none', 'fs', fsD, 'col', {[{S.ink}, repmat({S.dark}, 1, numel(lines) - 1)]}));
xo = @(i) (i - 1) * (pw + gap);

% 1 head region: person box and the head_roi rectangle (pad 0.35), proportions from face.py
x = xo(1); bw = 20; bh = 50; px = x + pw / 2 - bw / 2; py = ysk + 2;
rectangle(ax, 'Position', [px py bw bh], 'EdgeColor', S.mid, 'LineWidth', 0.7);
hw = bw * (0.5 + 0.35); cx = px + bw / 2;
rectangle(ax, 'Position', [cx - hw, py + bh - 0.42 * bh, 2 * hw, (0.42 + 0.08) * bh], 'EdgeColor', S.accent, ...
          'LineWidth', 0.9, 'LineStyle', '--');
cap(1, {'head region of a', 'tracked person,', sprintf('to %d x %d', F.roi_size, F.roi_size)});

% 2 SCRFD: the region, a face box, 5 landmarks (template proportions)
x = xo(2); sq = 50; sx = x + (pw - sq) / 2; sy = ysk + 4;
rectangle(ax, 'Position', [sx sy sq sq], 'EdgeColor', S.mid, 'LineWidth', 0.6);
T = C.arcface_template_112;                               % 5 x 2, pixels in a 112 x 112 crop, y down
fb = [sx + 14, sy + 10, 22, 28];
rectangle(ax, 'Position', fb, 'EdgeColor', S.accent, 'LineWidth', 0.9);
lm = [fb(1) + T(:, 1) / 112 * fb(3), fb(2) + fb(4) - T(:, 2) / 112 * fb(4)];
plot(ax, lm(:, 1), lm(:, 2), 'o', 'MarkerSize', 2.2, 'MarkerFaceColor', S.ink, 'MarkerEdgeColor', 'none');
cap(2, {'SCRFD: face box,', '5 landmarks,', sprintf('score %s or more', t2(F.det_thres))});

% 3 quality gate
x = xo(3);
ac_box(ax, [x, ysk + 2, pw, hs - 4], {sprintf('%g px or more', Q.min_px), sprintf('score %s', t2(Q.min_score)), ...
       sprintf('sharpness %.1f', Q.min_sharpness), sprintf('yaw %g deg,', Q.max_yaw_deg), ...
       sprintf('pitch %g deg', Q.max_pitch_deg)}, struct('fs', fsD, 'col', S.dark, 'edge', S.ink, 'lw', 0.6));
cap(3, {'quality gate:', 'a face that fails', 'is no face'});

% 4 alignment: the 5 template points in the 112 x 112 crop
x = xo(4); sq = 50; sx = x + (pw - sq) / 2; sy = ysk + 4;
rectangle(ax, 'Position', [sx sy sq sq], 'EdgeColor', S.ink, 'LineWidth', 0.7, 'FaceColor', 'w');
tp = [sx + T(:, 1) / 112 * sq, sy + sq - T(:, 2) / 112 * sq];
plot(ax, tp(:, 1), tp(:, 2), 'o', 'MarkerSize', 2.6, 'MarkerFaceColor', S.accent, 'MarkerEdgeColor', 'none');
cap(4, {'similarity transform', 'onto the 5-point', 'template, 112 x 112'});

% 5 pixel scaling
x = xo(5);
ac_box(ax, [x, ysk + 2, pw, hs - 4], {'BGR to RGB', '(x - 127.5)', '/ 127.5', '1 x 3 x 112', 'x 112'}, ...
       struct('fs', fsD, 'col', S.dark, 'edge', S.ink, 'lw', 0.6));
cap(5, {'pixels scaled', 'to -1 to 1'});

% 6 ArcFace and unit length
x = xo(6);
ac_box(ax, [x, ysk + 2, pw, hs - 4], {'ArcFace R50', '512 values', 'divided by', 'their length'}, ...
       struct('fs', [fsN fsD fsD fsD], 'col', {{S.accent, S.dark, S.dark, S.dark}}, 'edge', S.accent, 'lw', 0.9));
cap(6, {'unit-length', 'face vector e'});

ym = ysk + hs / 2;
for i = 1:5
    ac_arrow(ax, [xo(i) + pw + 1, ym; xo(i + 1) - 1, ym], S.ink, 0.6, '-', [3.5 1.6]);
end

% ================================================================================ bottom row: decision ==
yR = ysk - 46;                                            % carriage return from step 6 to the similarity
xs = 4; ws = 150;
ac_arrow(ax, [xo(6) + pw / 2, ysk - 37; xo(6) + pw / 2, yR; xs + ws / 2, yR; xs + ws / 2, yR - 12], S.ink, 0.6, ...
         '-', [3.5 1.6]);                                % e, from under its caption, down to the comparison
yB = yR - 12;

% similarity: N enrolled vectors, N cosines, mean of the top 3
hb = 140;
ac_box(ax, [xs, yB - hb, ws, hb], {}, struct('edge', S.mid, 'lw', 0.6));
ac_text(ax, xs + 7, yB - 10, 'the target''s enrolled vectors', fsN, S.ink, 'left', 'middle');
nv = C.gallery(1).vectors;
q = 7.2; g = 2.2;
ncol = 8; nrow = ceil(nv / ncol);
top3 = round(linspace(2, nv - 2, C.gallery_top_k));     % schematic: the 3 largest cosines, anywhere in the set
gx = xs + 10; gy = yB - 26;
for i = 1:nv
    r = floor((i - 1) / ncol); c = mod(i - 1, ncol);
    fc = 'w'; if any(i == top3), fc = S.accent; end
    rectangle(ax, 'Position', [gx + c * (q + g), gy - r * (q + g) - q, q, q], 'EdgeColor', S.dark, ...
              'LineWidth', 0.5, 'FaceColor', fc);
end
yy = gy - nrow * (q + g) - 8;
L = {sprintf('%d for the owner, %d for a', C.gallery(1).vectors, C.gallery(2).vectors), ...
     sprintf('second person, %d values each', C.gallery(1).dim), '', ...
     'cosine of e with each: a dot', 'product of unit vectors', '', ...
     sprintf('score s = mean of the %d', C.gallery_top_k), 'largest (accent above)'};
for i = 1:numel(L)
    ac_text(ax, xs + 7, yy - (i - 1) * 9.2, L{i}, fsD, S.dark, 'left', 'middle');
end
% score axis with the two thresholds
x0 = xs + ws + 18; x1 = W - 6; ya = yB - 26;
ac_arrow(ax, [xs + ws, ya + 5; x0 - 3, ya + 5], S.ink, 0.6, '-', [3.5 1.6]);
lo = -0.2; hi = 1.0;
sc = @(v) x0 + (v - lo) / (hi - lo) * (x1 - x0);
ac_text(ax, x0, yB - 8, 'score s of a readable face', fsN, S.ink, 'left', 'middle');
zh = 10;
rectangle(ax, 'Position', [sc(lo), ya, sc(F.veto_thres) - sc(lo), zh], 'FaceColor', [0.86 0.86 0.86], 'EdgeColor', 'none');
rectangle(ax, 'Position', [sc(F.veto_thres), ya, sc(F.match_thres) - sc(F.veto_thres), zh], 'FaceColor', 'w', ...
          'EdgeColor', S.light, 'LineWidth', 0.5);
rectangle(ax, 'Position', [sc(F.match_thres), ya, sc(hi) - sc(F.match_thres), zh], 'FaceColor', lt, ...
          'EdgeColor', S.accent, 'LineWidth', 0.6);
plot(ax, [sc(lo) sc(hi)], [ya ya], '-', 'Color', S.ink, 'LineWidth', 0.6);
for v = [0 F.veto_thres F.match_thres 0.5 1]
    plot(ax, [sc(v) sc(v)], [ya - 2.5, ya], '-', 'Color', S.ink, 'LineWidth', 0.6);
end
ac_text(ax, sc(0), ya - 4, '0', fsD, S.ink, 'center', 'top');
ac_text(ax, sc(F.veto_thres), ya - 4, t2(F.veto_thres), fsD, S.ink, 'center', 'top');
ac_text(ax, sc(F.match_thres), ya - 4, t2(F.match_thres), fsD, S.accent, 'center', 'top');
ac_text(ax, sc(0.5), ya - 4, '0.5', fsD, S.ink, 'center', 'top');
ac_text(ax, sc(1), ya - 4, '1', fsD, S.ink, 'center', 'top');
ac_text(ax, (sc(lo) + sc(F.veto_thres)) / 2, ya + zh / 2, 'veto', fsD, S.ink, 'center', 'middle');
ac_text(ax, (sc(F.match_thres) + sc(hi)) / 2, ya + zh / 2, 'match', fsD, S.accent, 'center', 'middle');
ac_text(ax, (sc(F.veto_thres) + sc(F.match_thres)) / 2, ya + zh / 2, 'neither', fsD, S.mid, 'center', 'middle');

% what each zone does to the lock
yo = ya - 22;
out = {
  S.accent, sprintf('match, %s or more', t2(F.match_thres)), ...
      {'on a track, its face in no other box: one confirmation;', ...
       sprintf('%d in a row over %s s acquire the target; while', I.acquire_min_hits, s3(I.acquire_s)), ...
       'LOCKED, one is enough to confirm the lock'}
  S.dark, sprintf('between %s and %s', t2(F.veto_thres), t2(F.match_thres)), ...
      {'not a confirmation: the body channel decides; while the', ...
       'boxes overlap, identity is frozen and the lock coasts'}
  S.ink, sprintf('veto, below %s', t2(F.veto_thres)), ...
      {'on the target''s own track: evidence against the lock;', ...
       'the appearance model is dropped and the lock coasts'}
  S.accent, 'on another track', ...
      {sprintf('match and %s above the target''s own score, %d reads', t2(I.transfer_margin), I.transfer_min_hits), ...
       sprintf('over %s s: the lock moves to that track', s3(I.transfer_min_s))}};
for k = 1:size(out, 1)
    ac_text(ax, x0, yo, out{k, 2}, fsD, out{k, 1}, 'left', 'middle');
    L = out{k, 3};
    for i = 1:numel(L)
        ac_text(ax, x0 + 8, yo - i * 9.2, L{i}, fsD, S.dark, 'left', 'middle');
    end
    yo = yo - (numel(L) + 1) * 9.2 - 5;
end
ac_text(ax, x0, yo + 1, sprintf('faces are read every frame, every %s s while LOCKED', s3(I.face_interval_s)), ...
        fsD, S.mid, 'left', 'middle');

rec_export(f, 'arch_ml_decision');
