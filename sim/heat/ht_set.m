function p = ht_set(p, name, v)
%HT_SET  Set one uncertain input of p from a value in the units of ht_params' table U.
switch name
    case {'R_mot', 'R_conn', 'R_ds', 'R_pcb'}, p.(name) = v * 1e-3;     % mOhm to ohm
    case 'm_cu',     p.m_cu = v * 1e-3;                                % g to kg
    case 'Vdot_bay', p.Vdot_bay = v * 1e-6;                            % cm3/s to m3/s
    otherwise,       p.(name) = v;
end
end
