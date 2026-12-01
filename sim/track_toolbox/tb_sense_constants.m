function [Ps, G] = tb_sense_constants()
%TB_SENSE_CONSTANTS  The study's inputs and the ToF geometry, folded into the compiled sensor models at build time.
P = tb_params();
G = tb_tof_setup(P);
Ps = tb_sense_params(P);
end
