function K = rf_fb_clearance()
%RF_FB_CLEARANCE  Clearance of the ELRS antenna to the packs, the MaixCAM and the motors, from the r3 layout numbers.
%   Surface-to-surface distance (calc): conductor axis to box or cylinder, less the conductor radius. The r3 check
%   (cad/concepts2/quatrefoil_r3/build/r3_checks.py, wire()) uses WIRE_R 0.57 mm on the drawn element; it is repeated
%   here first, then each modelled antenna path with its own radius. Rule: no pack, lead or tall part within 15 mm
%   (PCB_SPEC section 15, hardware/carrier/constraints.md). Canopy top 23.3 mm over the antenna (calc, heights.json).

S = rf_fb_inputs();
boxes = {'pack 1', S.pack(1).lo, S.pack(1).hi; 'pack 2', S.pack(2).lo, S.pack(2).hi; 'MaixCAM', S.maix.lo, S.maix.hi};
dbox = @(p, lo, hi) vecnorm(max(max(lo - p, p - hi), 0), 2, 2);
dmot = @(p, c) vecnorm(max([vecnorm(p(:,1:2) - c, 2, 2) - S.motor_r, max(S.motor_z(1) - p(:,3), p(:,3) - S.motor_z(2))], 0), 2, 2);

paths = {
  'r3 check: drawn element, WIRE_R 0.57',  S.wire_r3,                                          S.wire_r3_R;
  'lying: drawn element (0.15 radius)',    S.wire_r3,                                          S.wire_d/2;
  'lying: coax, exit to element root',     [S.exit; S.wire_r3(1,:)],                           S.coax_d/2;
  'standing up: wire at the exit',         [S.exit; S.exit + [0 0 S.wire_len]],                S.wire_d/2;
  'mast: element vertical at the root',    [S.wire_r3(1,:); S.wire_r3(1,:) + [0 0 S.wire_len]], S.wire_d/2};
fid = fopen(fullfile(S.resdir, 'rf_fb_clearance.csv'), 'w');
fprintf(fid, 'path,radius_mm,to_pack1_mm,to_pack2_mm,to_maixcam_mm,to_motor_mm,margin_to_15mm,tip_above_canopy_mm\n');
K = struct([]);
for i = 1:size(paths,1)
    q = paths{i,2}; a = paths{i,3};
    u = linspace(0, 1, 4001).';
    pts = q(1,:) + u.*(q(2,:) - q(1,:));
    d = zeros(1,3);
    for b = 1:3, d(b) = min(dbox(pts, boxes{b,2}, boxes{b,3})) - a; end
    dm = inf; for m = 1:size(S.motor_xy,1), dm = min(dm, min(dmot(pts, S.motor_xy(m,:))) - a); end
    tip = max(q(:,3)) - 23.3;
    K(i).path = paths{i,1}; K(i).a = a; K(i).d = d; K(i).dm = dm; K(i).margin = min([d dm]) - 15; K(i).tip = tip; %#ok<AGROW>
    fprintf(fid, '"%s",%.3f,%.2f,%.2f,%.2f,%.2f,%.2f,%.1f\n', paths{i,1}, a, d, dm, min([d dm]) - 15, tip);
    fprintf('%-40s a %.3f: pack1 %.2f, pack2 %.2f, MaixCAM %.2f, motor %.2f mm; margin to 15 mm %+.2f mm; tip %+.1f mm vs canopy\n', ...
        paths{i,1}, a, d, dm, min([d dm]) - 15, tip);
end
fclose(fid);
end
