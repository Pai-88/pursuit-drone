function K = ht_keys(R)
%HT_KEYS  Key temperatures of a run (C), their peaks and the times they are reached.
%   seat     PLA surface under the motor base: (Gc T_B + Gh T_Pt) / (Gc + Gh), Gc the contact,
%            Gh the PLA from the surface to the centre of the 0.4 mm layer (k A / 0.2 mm)
%   winding, magnets (rotor node), base, leads, fet (ESC junctions), pcb, vtx, bec,
%   esp (chip under the XIAO shield), xiao (XIAO board), camera, cradle (PLA cheeks), flow,
%   cell (can surface), canopy (hottest shell strip), saddle, bayair, plate
%   For several motor groups each motor quantity is the hottest group; group 1 alone is in
%   K.g1 (the jammed motor in the locked-rotor runs).
M = R.M; p = R.p; T = R.T; id = M.id;
Gc = p.h_c * p.A_seat; Gh = p.k_pla * p.A_seat / 0.2e-3;
mot = {'winding', 'W'; 'stator', 'S'; 'magnets', 'R'; 'base', 'B'; 'leads', 'L'; 'fet', 'F'};
for g = 1:M.ng
    i = M.gid{g};
    s.seat = (Gc * T(i.B, :) + Gh * T(i.Pt, :)) / (Gc + Gh);
    for k = 1:size(mot, 1), s.(mot{k, 1}) = T(i.(mot{k, 2}), :); end
    s.pod = T(i.Pr, :);
    G{g} = s; %#ok<AGROW>
end
f = fieldnames(G{1});
for k = 1:numel(f)
    v = G{1}.(f{k});
    for g = 2:M.ng, v = max(v, G{g}.(f{k})); end
    K.s.(f{k}) = v;
end
K.g1 = G{1};
if M.ng > 1, K.g2 = G{2}; end
K.s.pcb = T(id.PCB, :); K.s.vtx = T(id.VTX, :); K.s.bec = T(id.BEC, :);
K.s.esp = T(id.Xd, :); K.s.xiao = T(id.Xp, :); K.s.camera = T(id.Cam, :);
K.s.cradle = T(id.Ck, :); K.s.flow = T(id.Fs, :); K.s.cell = T(id.cell, :);
K.s.canopy = max(T(id.shell, :), [], 1); K.s.saddle = T(id.saddle, :);
K.s.bayair = T(id.bayair, :); K.s.plate = T(id.plate, :);
f = fieldnames(K.s);
for k = 1:numel(f)
    [K.peak.(f{k}), j] = max(K.s.(f{k}));
    K.tpeak.(f{k}) = R.t(j);
end
end
