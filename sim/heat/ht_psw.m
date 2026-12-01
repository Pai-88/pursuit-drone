function P = ht_psw(p, V, I)
%HT_PSW  Switching-related loss of one ESC stage driving a motor current I from a supply V.
%   One phase pair switches at f_pwm (six-step, synchronous): overlap loss V I f t_sw, body
%   diode conduction in two dead times per period 2 V_body I t_dead f, and gate charge of the
%   two switched FETs 2 Qg Vg f. Scaled by p.sw_fac (est).
f = p.f_pwm;
P = p.sw_fac * (V .* I * f * p.t_sw + 2 * p.V_body * I * p.t_dead * f + 2 * p.Qg * p.Vg * f) .* (I > 0);
end
