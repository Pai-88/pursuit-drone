function Ps = tb_sense_params(P)
%TB_SENSE_PARAMS  The numeric part of the study's inputs that the compiled sensor models take.
Ps.room = P.room;  Ps.cam = P.cam;  Ps.det = P.det;  Ps.people = P.people;
Ps.tof = rmfield(P.tof, 'order');
end
