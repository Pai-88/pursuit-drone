function t = tb_filters_get(P, name)
%TB_FILTERS_GET  One named filter tuning from tb_filters.
F = tb_filters(P);
t = F.(name);
end
