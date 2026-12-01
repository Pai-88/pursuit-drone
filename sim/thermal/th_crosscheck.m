function X = th_crosscheck()
%TH_CROSSCHECK  Bare cell in still room air against published high-rate tests.
%   No published temperature log at 5 to 10 A was found for the P30B, so the
%   heat model and the cell heat capacity are checked where data exists, at 23
%   to 30 A. One node: C dT/dt = I * eta(Q, I) - (h + radiation) A (T - Troom),
%   with eta from the datasheet curve nearest the test current. The cooling of
%   the published tests is not stated; a bare cell in still air is assumed
%   (natural convection 7 W/(m2 K) on a horizontal 18.6 mm cylinder, est).
%
%   Rows:
%     1  30 A from 23 C to 2422 mAh, where the datasheet 30 A curve stops; the
%        data sheet gives an 80 C cut-off for 30 A.
%     2  22.8 A from 25 C to 2700 mAh: Batemo lists 22.8 A as the highest
%        current sustained to 2.5 V without passing 80 C on the surface.
%     3  30 A from 23 C to 2700 mAh: one tester reports about 78 C at 30 A down
%        to 2.5 V (search-result summary of the forum post; page not readable).

SIG = 5.670374e-8; H_FREE = 7.0; EPS = 0.90;
ref = {'data sheet, 30 A curve end, 80 C cut-off', 30.0, 23, 2422, 80;
       'Batemo, 22.8 A continuous limit, 80 C',     22.8, 25, 2700, 80;
       'tester, 30 A to 2.5 V, about 78 C',         30.0, 23, 2700, 78};
bounds = {'best', 'nominal', 'worst'};
X = struct('name', {}, 'I', {}, 'T_room', {}, 'Q_end', {}, 'T_ref', {}, 'T_sim', {});
for r = 1:size(ref, 1)
    I = ref{r, 2}; Troom = ref{r, 3} + 273.15; Qend = ref{r, 4};
    Tsim = zeros(1, 3);
    for b = 1:3
        p = th_params(bounds{b});
        g = th_geometry(p);
        A = g.A_lat + g.A_end; C = p.m_cell * p.cp_cell;
        f = @(t, T) (I * eta_at(I * t / 3.6, I) - H_FREE * A * (T - Troom) ...
                     - SIG * EPS * A * (T^4 - Troom^4)) / C;
        [~, T] = ode45(f, [0, Qend * 3.6 / I], Troom, odeset('RelTol', 1e-8));
        Tsim(b) = T(end) - 273.15;
    end
    X(r).name = ref{r, 1}; X(r).I = I; X(r).T_room = ref{r, 3};
    X(r).Q_end = Qend; X(r).T_ref = ref{r, 5}; X(r).T_sim = Tsim;   % best, nominal, worst cp and mass
end
end

function e = eta_at(Q, I)
[~, e] = p30b_polarisation(Q, I);
end
