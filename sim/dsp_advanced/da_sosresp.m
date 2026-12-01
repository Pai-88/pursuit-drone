function H = da_sosresp(sos, f, fs)
%DA_SOSRESP  Complex response of second-order sections at frequencies f (Hz).
z = exp(-2i * pi * f(:) / fs);
H = ones(numel(f), 1);
for k = 1:size(sos, 1)
    H = H .* (sos(k, 1) + sos(k, 2) * z + sos(k, 3) * z.^2) ./ (sos(k, 4) + sos(k, 5) * z + sos(k, 6) * z.^2);
end
end
