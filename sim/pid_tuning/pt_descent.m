function [xb, Jb, nev] = pt_descent(fun, x0, lb, ub, steps)
%PT_DESCENT  Integer compass search: maximises fun over a lattice, step sizes from coarse to 1.
xb = x0; Jb = fun(xb); nev = 1;
seen = containers.Map('KeyType', 'char', 'ValueType', 'double');
seen(mat2str(xb)) = Jb;
for st = steps
    improved = true;
    while improved
        improved = false;
        for k = 1:numel(xb)
            for sg = [-1 1]
                x = xb;
                x(k) = min(ub(k), max(lb(k), x(k) + sg * max(1, round(st * max(1, x0(k)) / 8))));
                key = mat2str(x);
                if isKey(seen, key), J = seen(key);
                else, J = fun(x); seen(key) = J; nev = nev + 1; end
                if J > Jb + 1e-4, xb = x; Jb = J; improved = true; end
            end
        end
    end
end
end
