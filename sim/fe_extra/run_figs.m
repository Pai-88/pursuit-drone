function run_figs(which)
%RUN_FIGS  All drop_ and fat_ figures of sim/fe_extra into docs/record/fig (vector PDF and 300 dpi PNG).
%   matlab -batch "run_figs"            every figure
%   matlab -batch "run_figs('fat_sn')"  one of them
names = {'drop_speed', 'drop_field', 'drop_ladder', 'fat_sn', 'fat_goodman', 'fat_life_temp'};
if nargin > 0, names = cellstr(which); end
fx_util();
for k = 1:numel(names)
    try
        feval(names{k});
    catch err
        fprintf(2, '%s failed: %s\n', names{k}, getReport(err, 'extended', 'hyperlinks', 'off'));
    end
end
end
