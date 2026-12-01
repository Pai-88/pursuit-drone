function K = pp_cases(P, S)
%PP_CASES  The impact cases: contact speed (central and upper), energy, momentum, force, pressure, eye exposure.
%   Forces are for the skull and forehead (the stiffest region of the ISO/TS 15066 body model, so the highest
%   force for a given speed) with the face, abdomen and lower arm kept for the notes. Horizontal cases meet the
%   guard ring first; vertical cases one 4 mm foot.

def = {
 'drift', 'drift, 1 to 2 deg trim error, no flow', 'calc', 'guard', S.drift.nom, S.drift.hi;
 'follow', 'follow, closing when the person stops', 'sim', 'guard', S.follow.nom, S.follow.hi;
 'fault12', 'follow fault at the 12 deg limit, 3 m', 'calc', 'guard', S.fault12.nom, S.fault12.hi;
 'fault12w', 'same, person walking towards it', 'calc', 'guard', S.fault12w.nom, S.fault12w.hi;
 'rangeloss', 'range-loss landing from 1.0 m', 'sim', 'foot', S.rangeloss.nom, S.rangeloss.hi;
 'drop', 'motors stopped at 1.0 m (failsafe drop)', 'calc', 'foot', S.drop.nom, S.drop.hi;
 'fly_level', 'flyaway at 25 deg, height held, 3 m', 'calc', 'guard', S.fly_level.nom, S.fly_level.hi;
 'fly_up', 'flyaway at full output, at head height', 'calc', 'guard', S.fly_up_bf.nom, S.fly_up_bf.hi};
n = size(def, 1);
K = struct([]);
for i = 1:n
    K(i).id = def{i, 1}; K(i).label = def{i, 2}; K(i).tag = def{i, 3}; K(i).kind = def{i, 4};
    v = [def{i, 5}, def{i, 6}];
    K(i).v = v;
    h = pp_contact(P, v, K(i).kind, 'skull and forehead');
    K(i).KE = h.KE; K(i).p = h.p_aircraft;
    K(i).F_el = h.F_el; K(i).F_rigid = h.F_rigid; K(i).T_el = h.T_el; K(i).T_rigid = h.T_rigid;
    K(i).F_strength = h.F_strength; K(i).v_strength = h.v_strength; K(i).E_capacity = h.E_capacity;
    K(i).pressure_el = h.pressure_el; K(i).pressure_rigid = h.pressure_rigid;
    K(i).energy_density = h.energy_density; K(i).En_eye = h.En_eye;
    K(i).HIC = h.HIC_rigid; K(i).a_head_g = h.a_head_g;
    if strcmp(K(i).kind, 'guard')
        lo = pp_contact(P, v, 'guard', 'skull and forehead', P.k_guard_lo);
        hi = pp_contact(P, v, 'guard', 'skull and forehead', P.k_guard_hi);
        K(i).F_el_band = [lo.F_el(1), hi.F_el(2)];
        K(i).v_strike = h.v_strike;
    else
        K(i).F_el_band = h.F_el;
        K(i).v_strike = [NaN NaN];
    end
    f = pp_contact(P, v, K(i).kind, 'face');
    a = pp_contact(P, v, K(i).kind, 'abdomen');
    w = pp_contact(P, v, K(i).kind, 'lower arm and wrist');
    K(i).F_rigid_face = f.F_rigid; K(i).F_rigid_abdomen = a.F_rigid; K(i).F_rigid_arm = w.F_rigid;
    K(i).F_el_abdomen = a.F_el; K(i).F_el_face = f.F_el;
    K(i).guard_breaks = h.F_el(1) > h.F_strength(1);       % lower end of the strength band reached
    K(i).guard_breaks_surely = h.F_el(1) > h.F_strength(2);
end
end
