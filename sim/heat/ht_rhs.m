function dy = ht_rhs(~, y, M, p, S, cal)
%HT_RHS  Time derivative of the network: node temperatures, charge drawn, energy books.
%   States: y(1:N) node temperatures (K, one copy per motor group), y(N+1) charge drawn (mAh),
%   y(N+2) heat generated in all nodes (J), y(N+3) heat given to the room and floor (J).
%   A link carries q = G (Ti - Tj) (+ K (Ti^4 - Tj^4)); node i loses wi q and node j gains wj q,
%   so a link from one motor copy to a shared node delivers mult copies to the shared node.
N = M.N;
T = y(1:N);
Tx = [T; S.Tamb];
net = zeros(N + 1, 1);

c = M.cd;
q = c(:, 3) .* (Tx(c(:, 1)) - Tx(c(:, 2)));
net = net - accumarray(c(:, 1), c(:, 4) .* q, [N + 1, 1]) + accumarray(c(:, 2), c(:, 5) .* q, [N + 1, 1]);

r = M.rd;
q = r(:, 3) .* (Tx(r(:, 1)).^4 - Tx(r(:, 2)).^4);
net = net - accumarray(r(:, 1), r(:, 4) .* q, [N + 1, 1]) + accumarray(r(:, 2), r(:, 5) .* q, [N + 1, 1]);

h = ht_hcv(M, S, Tx);
q = h .* M.cvA .* (Tx(M.cvi) - Tx(M.cvj));
net = net - accumarray(M.cvi, M.cvwi .* q, [N + 1, 1]) + accumarray(M.cvj, M.cvwj .* q, [N + 1, 1]);

f = M.fl;
a = ht_air(S.Tamb);
q = a.rho * a.cp * S.Vdot .* (Tx(f(:, 1)) - Tx(f(:, 2)));
net = net - accumarray(f(:, 1), f(:, 4) .* q, [N + 1, 1]) + accumarray(f(:, 2), f(:, 5) .* q, [N + 1, 1]);

f = M.fn;
q = S.Gfn .* (Tx(f(:, 1)) - Tx(f(:, 2)));
net = net - accumarray(f(:, 1), f(:, 4) .* q, [N + 1, 1]) + accumarray(f(:, 2), f(:, 5) .* q, [N + 1, 1]);

cn = M.cn(S.cnmode);
q = cn.G .* (Tx(cn.i) - Tx(cn.j)) + cn.K .* (Tx(cn.i).^4 - Tx(cn.j).^4);
net = net - accumarray(cn.i, q, [N + 1, 1]) + accumarray(cn.j, q, [N + 1, 1]);

[src, I_b] = ht_src(T, y(N + 1), M, p, S, cal);
C = M.C0 .* ht_cpratio(M.ck, T);
dy = [(net(1:N) + src) ./ C; I_b / 3.6; sum(M.mult .* src); net(N + 1)];
end
