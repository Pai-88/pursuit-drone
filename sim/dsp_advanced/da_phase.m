function T = da_phase(P, S, chipname, fq)
%DA_PHASE  Phase lag (deg) and group delay (ms) of the P path and the D-input path at fq (Hz), sensor included.
if nargin < 4, fq = [50 80 100]; end
chip = P.chip.(chipname);
df = 0.25;
Hp = @(f) resp(S, f, false) .* exp(-2i * pi * f * chip.hw_delay);
Hd = @(f) resp(S, f, true) .* exp(-2i * pi * f * chip.hw_delay);
T.lagP = -unwrap_at(Hp, fq);
T.lagD = -unwrap_at(Hd, fq);
T.gdP = gd(Hp, fq, df);
T.gdD = gd(Hd, fq, df);
end

function H = resp(S, f, withD)
f = f(:);
H = da_sosresp(S.g, f, S.fs);
if isfield(S, 'Hfun') && ~isempty(S.Hfun), H = H .* S.Hfun(f); end
if withD, H = H .* da_sosresp(S.d, f, S.fs); end
end

function p = unwrap_at(H, fq)
f = (0.5:0.5:max(fq))';
ph = unwrap(angle(H(f))) * 180 / pi;
p = interp1(f, ph, fq(:))';
end

function g = gd(H, fq, df)
g = zeros(size(fq));
for k = 1:numel(fq)
    a = H(fq(k) - df); b = H(fq(k) + df);
    g(k) = -angle(b ./ a) / (2 * pi * 2 * df) * 1000;
end
end
