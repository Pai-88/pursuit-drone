function dump_draws(k1)
%DUMP_DRAWS  draws.csv: the drawn values for k = 1..k1 (mc_draw is the source).
T = table();
for k = 1:k1, T = [T; struct2table(mc_draw(k), 'AsArray', true)]; end %#ok<AGROW>
writetable(T, fullfile(fileparts(mfilename('fullpath')), 'draws.csv'));
end
