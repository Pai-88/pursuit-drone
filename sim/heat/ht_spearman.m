function rho = ht_spearman(X, Y)
%HT_SPEARMAN  Spearman rank correlation of every column of X with every column of Y (rows with
%   a non-finite value in that pair of columns left out; ties take the mean rank).
rho = nan(size(X, 2), size(Y, 2));
for j = 1:size(Y, 2)
    for i = 1:size(X, 2)
        k = isfinite(X(:, i)) & isfinite(Y(:, j));
        a = rnk(X(k, i)); b = rnk(Y(k, j));
        a = a - mean(a); b = b - mean(b);
        rho(i, j) = sum(a .* b) / sqrt(sum(a.^2) * sum(b.^2));
    end
end
end

function r = rnk(v)
[s, i] = sort(v); r = zeros(size(v)); r(i) = 1:numel(v);
[u, ~, g] = unique(s);
if numel(u) < numel(s)
    m = accumarray(g, (1:numel(s))', [], @mean); r(i) = m(g);
end
end
