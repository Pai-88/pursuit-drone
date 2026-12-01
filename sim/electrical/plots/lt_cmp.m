function lt_cmp(circuit, quantity, unit, lt, ng)
%LT_CMP  Append one compared quantity (LTspice against ngspice) to out/onboard_compare.csv and print it.
P = lt_on_setup();
f = fullfile(P.log, 'onboard_compare.csv');
new = ~exist(f, 'file');
fid = fopen(f, 'a');
if new
    fprintf(fid, 'circuit,quantity,unit,ltspice,ngspice,difference\n');
end
lt = lt(:); ng = ng(:);
for k = 1:numel(lt)
    fprintf(fid, '%s,%s,%s,%.9g,%.9g,%.3g\n', circuit, quantity, unit, lt(k), ng(k), lt(k) - ng(k));
end
fclose(fid);
fprintf('%s %-34s largest |LTspice - ngspice| %.3g %s over %d values\n', circuit, quantity, ...
    max(abs(lt - ng)), unit, numel(lt));
end
