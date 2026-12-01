% ARCH_CV_LOCK  docs/record/fig/arch_cv_lock.pdf and .png
%
%   vision/.venv/bin/python tools/figures/arch_cv/prep_vision.py       (writes data/arch_vision.json)
%   matlab -batch "run('tools/figures/arch_cv/arch_cv_lock.m')"
%
% The target lock and its identity rules (vision/pursuit/lock.py TargetLock, identity.py IdentityConfig and
% PrototypeBank, facequality.py, the re-verification schedule in control.py FollowController.update). Top: the four
% states and what moves the lock between them. Middle: the rules applied to every LOCKED frame, in the order
% _update_locked applies them. Bottom: the face gate in front of every face decision, and the re-verification
% approach. Every threshold is read from arch_vision.json config, which prep_vision.py takes from the code; the
% frame-count settings of config.py appear as the seconds identity.py resolves them to at 30 frames a second.

[S, D] = ac_init('arch_vision');
C = D.config;
F = C.face; L = C.lock; B = C.body; I = C.identity_resolved; Q = C.face_quality; R = C.reverify_policy;
K = C.control;
g = @(v) num2str(v);                                   % plain numbers: 1.5, 15, 28
t2 = @(v) sprintf('%.2f', v);                          % similarity thresholds and margins: 0.36, 0.70
s3 = @(v) sprintf('%.3f', v);                          % seconds resolved from frame counts: 0.667

W = 482; H = 558;
[f, ax] = ac_canvas(W, H);
fsN = 8.5; fsD = 7.5;
lw = 0.7;

% ======================================================================================== states and moves ==
yc = H - 84; hS = 36; wS = 78;
xS = 4; xL = (W - wS) / 2; xC = W - 4 - wS;
st = @(x, lines, e) ac_box(ax, [x, yc - hS / 2, wS, hS], lines, struct('fs', [fsN repmat(fsD, 1, numel(lines) - 1)], ...
    'col', {[{S.ink}, repmat({S.dark}, 1, numel(lines) - 1)]}, 'edge', e, 'curv', 0.18, 'lw', 1.0));
st(xS, {'SEARCHING', 'hold, no yaw'}, S.ink);
st(xL, {'LOCKED', 'steer on the target'}, S.accent);
st(xC, {'COASTING', sprintf('prediction %s s,', s3(I.coast_s)), 'then hold'}, S.ink);
yLost = yc - 82;
ac_box(ax, [xC - 8, yLost - hS / 2, wS + 8, hS], {'LOST', sprintf('appearance kept %s s', g(L.reacquire_seconds))}, ...
       struct('fs', [fsN fsD], 'col', {{S.ink, S.dark}}, 'curv', 0.18, 'lw', 1.0));

yU = yc + 9; yD = yc - 9;
ac_arrow(ax, [xS + wS, yU; xL, yU], S.accent, 0.9);
ac_box(ax, [xS + wS + 2, yU + 1, xL - xS - wS - 4, 30], {'acquire: 5 readable face reads,', ...
       sprintf('each %s or more, on one track,', t2(F.match_thres)), ...
       sprintf('over %s s, gaps under %s s', s3(I.acquire_s), g(I.max_gap_s))}, ...
       struct('edge', [], 'face', 'none', 'fs', fsD, 'col', S.ink));
ac_arrow(ax, [xS + wS, yD; xL, yD], S.dark, lw);
ac_box(ax, [xS + wS + 2, yD - 40, xL - xS - wS - 4, 39], {sprintf('re-acquire, no face, within %s s:', ...
       g(L.reacquire_seconds)), sprintf('body %s or more and %s over', t2(L.reacquire_thres), t2(I.reid_margin)), ...
       'the next person, no overlap,', sprintf('%d frames over %s s', L.reacquire_frames, ...
       s3((L.reacquire_frames - 1) / 30))}, ...
       struct('edge', [], 'face', 'none', 'fs', fsD, 'col', S.dark));
ac_arrow(ax, [xL + wS, yU; xC, yU], S.ink, lw);
ac_box(ax, [xL + wS + 2, yU + 1, xC - xL - wS - 4, 20], {'no confirmation this', 'frame, or a veto'}, ...
       struct('edge', [], 'face', 'none', 'fs', fsD, 'col', S.ink));
ac_arrow(ax, [xC, yD; xL + wS, yD], S.accent, 0.9);
ac_box(ax, [xL + wS + 2, yD - 21, xC - xL - wS - 4, 20], {'a face or body', 'confirmation'}, ...
       struct('edge', [], 'face', 'none', 'fs', fsD, 'col', S.ink));
xm = xC + wS / 2;
ac_arrow(ax, [xm, yc - hS / 2; xm, yLost + hS / 2], S.ink, lw);
ac_text(ax, xm - 4, (yc - hS / 2 + yLost + hS / 2) / 2 - 3, sprintf('%s s unconfirmed', g(I.unlock_s)), fsD, ...
        S.ink, 'right', 'middle');
ac_arrow(ax, [xC - 8, yLost; xS + wS / 2, yLost; xS + wS / 2, yc - hS / 2], S.ink, lw);
ac_text(ax, (xS + wS / 2 + xC) / 2 + 30, yLost + 6, 'next frame; the aircraft holds level and height', fsD, ...
        S.ink, 'center', 'middle');
% transfer: a loop on LOCKED
xa = xL + 20; xb = xL + wS - 20; yt = yc + hS / 2 + 24;
plot(ax, [xa xa xb], [yc + hS / 2, yt, yt], '-', 'Color', S.ink, 'LineWidth', lw);
ac_arrow(ax, [xb, yt; xb, yc + hS / 2], S.ink, lw);
ac_box(ax, [xL - 70, yt + 1, wS + 140, 30], {sprintf('transfer: another track''s face %s or more', ...
       t2(F.match_thres)), sprintf('and %s above the target''s, %d reads over %s s,', t2(I.transfer_margin), ...
       I.transfer_min_hits, s3(I.transfer_min_s)), 'while the target''s own face does not confirm'}, ...
       struct('edge', [], 'face', 'none', 'fs', fsD, 'col', S.ink));

% ============================================================================== rules on every LOCKED frame ==
yTop = yLost - 34;
ac_text(ax, 4, yTop, 'each LOCKED frame, the first rule that holds:', fsN, S.ink, 'left', 'middle');
rules = {
  {'another track''s face completes the transfer reads'}, {'the lock moves to that track'}, S.ink
  {'no detection this frame: the box is a prediction'}, {'coast on the prediction'}, S.dark
  {sprintf('own readable face %s or more, in no other box', t2(F.match_thres))}, ...
     {'confirmed by face; stored as a face prototype', 'unless the boxes overlap'}, S.accent
  {sprintf('own readable face below %s', t2(F.veto_thres))}, {'veto: the appearance model is dropped; coast'}, S.ink
  {'boxes overlap, no own face read this frame, and', sprintf('own face confirmed in the last %s s', ...
     g(I.face_hold_s))}, {'stay LOCKED until the next face read'}, S.ink
  {sprintf('boxes overlap (IoU %s or more) or a transfer pends', t2(I.overlap_iou))}, {'identity frozen; coast'}, S.dark
  {sprintf('body %s or more and %s over the next person,', t2(B.reid_match_thres), t2(I.reid_margin)), ...
     'after 3 face confirmations'}, ...
     {'confirmed by body; a body prototype is stored only if', ...
      sprintf('nobody is within %s box heights and it scores %s', g(I.clear_heights), t2(I.body_anchor_thres)), ...
      'or more against a face prototype'}, S.accent
  {'none of these'}, {sprintf('a miss: coast; LOST after %s s', g(I.unlock_s))}, S.dark};
xR = 4; wR = 232; xO = xR + wR + 16;
y = yTop - 10;
for k = 1:size(rules, 1)
    r = rules{k, 1}; o = rules{k, 2}; c = rules{k, 3};
    nl = max(numel(r), numel(o));
    h = 6 + nl * fsD * 1.22;
    if k > 1
        ac_arrow(ax, [xR + 14, y + 4; xR + 14, y], S.mid, 0.6, '-', [2.6 1.4]);
    end
    ac_box(ax, [xR, y - h, wR, h], r, struct('fs', fsD, 'align', 'left', 'pad', 5, 'edge', S.ink, 'lw', 0.6));
    ac_arrow(ax, [xR + wR, y - h / 2; xO - 2, y - h / 2], c, 0.8, '-', [4 1.8]);
    for i = 1:numel(o)
        ac_text(ax, xO + 2, y - h / 2 + (numel(o) - 1) / 2 * fsD * 1.22 - (i - 1) * fsD * 1.22, o{i}, fsD, c, ...
                'left', 'middle');
    end
    y = y - h - 4;
end

% ============================================================================= face gate, re-verification ==
yB = y - 6;                                                % top of the bottom band
hB = yB - 6;
wG = 166;
gate = {'a face counts only if:', sprintf('%g px or more wide and high', Q.min_px), ...
        sprintf('SCRFD score %.2f or more', Q.min_score), sprintf('sharpness %.1f or more', Q.min_sharpness), ...
        sprintf('yaw %g deg or less', Q.max_yaw_deg), sprintf('pitch %g deg or less', Q.max_pitch_deg), ...
        'any other face is no face', '', 'faces are read every frame,', ...
        sprintf('every %s s while LOCKED', s3(I.face_interval_s))};
ac_box(ax, [4, 6, wG, hB], gate, struct('fs', [fsN repmat(fsD, 1, numel(gate) - 1)], 'align', 'left', 'pad', 7, ...
       'col', {[{S.ink}, repmat({S.dark}, 1, numel(gate) - 1)]}, 'edge', S.mid, 'lw', 0.6));

x0 = 4 + wG + 10; w0 = W - 4 - x0;
ac_box(ax, [x0, 6, w0, hB], {}, struct('edge', S.mid, 'lw', 0.6));
ac_text(ax, x0 + 7, yB - 9, 're-verification of a lock held by the body alone:', fsN, S.ink, 'left', 'middle');
lens = C.c04_lens_640x480; hgt = C.gallery(1).height_m;
rd = C.face_to_body_prior * hgt * lens.fy / Q.min_px;
steps = {
  {sprintf('%s s with no face', g(K.reverify_after_s)), 'confirmation'}
  {sprintf('standoff %.1f m drops', K.standoff_m), sprintf('to %s of the', t2(R.margin)), 'readable range'}
  {'a face confirms:', sprintf('back to %.1f m', K.standoff_m)}};
wsb = (w0 - 14 - 2 * 14) / 3; hsb = 34;
ysb = yB - 26 - hsb;
for i = 1:3
    xx = x0 + 7 + (i - 1) * (wsb + 14);
    ac_box(ax, [xx, ysb, wsb, hsb], steps{i}, struct('fs', fsD, 'edge', S.ink, 'lw', 0.6, 'curv', 0.1));
    if i < 3
        ac_arrow(ax, [xx + wsb, ysb + hsb / 2; xx + wsb + 14, ysb + hsb / 2], S.ink, 0.6, '-', [3.5 1.6]);
    end
end
notes = {sprintf('readable range: face-to-body ratio (%s until a face is seen) x', t2(C.face_to_body_prior)), ...
         sprintf('subject height x focal length / %g px; re-verification is off if', Q.min_px), ...
         sprintf('%s of it is under %s m, or faces are readable at the standoff', t2(R.margin), ...
                 g(R.min_safe_standoff_m)), ...
         sprintf('nominal C04 lens %.1f px, enrolled subject %.2f m: readable', lens.fy, hgt), ...
         sprintf('%.2f m, so it closes to %.2f m', rd, ...
                 R.margin * rd), ...
         sprintf('no face within %s s: gives up; after %d failed attempt, no more', g(K.reverify_give_up_s), ...
                 R.max_failed_attempts), 'until a face confirms by itself'};
yy = ysb - 12;
for i = 1:numel(notes)
    ac_text(ax, x0 + 7, yy - (i - 1) * fsD * 1.25, notes{i}, fsD, S.dark, 'left', 'middle');
end

rec_export(f, 'arch_cv_lock');
