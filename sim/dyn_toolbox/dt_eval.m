function [H, gd_s] = dt_eval(blocks, f)
%DT_EVAL  Frequency response and group delay of a list of filter blocks at frequencies f (Hz).
%   Each block is evaluated at its own sample rate with the DSP System Toolbox freqz and grpdelay. A single
%   frequency is passed as a pair, because freqz reads a scalar as a number of points.
f = f(:)';
single = isscalar(f);
if single, f = [f f * 1.0001]; end
H = ones(numel(f), 1);
gd_s = zeros(numel(f), 1);
for k = 1:numel(blocks)
    h = freqz(blocks(k).obj, f, blocks(k).fs);
    g = grpdelay(blocks(k).obj, f, blocks(k).fs);
    H = H .* h(:);
    gd_s = gd_s + g(:) / blocks(k).fs;
end
if single, H = H(1); gd_s = gd_s(1); end
end
