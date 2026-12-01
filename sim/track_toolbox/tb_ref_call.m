function [o, h] = tb_ref_call(name, h, kind, tv, t, b, r, std_b, r_std, pa, va)
%TB_REF_CALL  One call from the runner to a reference filter. kind 1 predict, 2 correct, 3 reset.
%   h.init, h.resets are kept here; building the filter again is how it is re-seeded.
f = str2func(name);
o = zeros(1, 10);
switch kind
    case 1
        if h.init
            o = f(1, tv, t, 0, 0, 0, 0, pa, va);
            if o(1) == 0, h.init = false;  h.resets = h.resets + 1; end
        end
    case 2
        if h.init
            o = f(2, tv, t, b, r, std_b, r_std, pa, va);
            if o(10) > 0
                clear(name);
                o = f(5, tv, t, b, r, std_b, r_std, pa, va);
                h.resets = h.resets + 1;
            end
        else
            clear(name);
            o = f(5, tv, t, b, r, std_b, r_std, pa, va);
            h.init = true;
        end
    otherwise
        if h.init, h.resets = h.resets + 1; end
        h.init = false;
end
end
