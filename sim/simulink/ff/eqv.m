% Equivalence: course a with law cur against mc/runs (s11_follow_go). Args by environment FF_STOCK.
H = fileparts(mfilename('fullpath')); U = fileparts(H);
addpath(U, fullfile(U, 'lib'), fullfile(U, 'blocks'), fullfile(U, 'mc')); addpath(H);
cd(getenv('FF_CACHE')); Simulink.fileGenControl('set', 'CacheFolder', pwd, 'CodeGenFolder', pwd, 'createDir', true);
L0 = struct('law', 'cur', 'clamp', 12, 'nocap', 0);
for k = [0 1 8 12]
  r = ff_run('a', k, L0, 'mc'); fprintf('ff  k %d frac_geo %.12f rmin %.12f rms %.12f\n', k, r.frac_geo, r.rmin, r.rms);
end
if ~isempty(getenv('FF_STOCK'))
rmpath(H); clear maixcam_reset maixcam_step; rehash
for k = [0 1 8 12]
  d = mc_draw(k); d.t_wind = 3; d.clr = 0; r = sil_cases_mc('s11_follow_go', d); fprintf('mc  k %d frac_geo %.12f rmin %.12f rms %.12f\n', k, r.frac_inside, r.range_min, r.rms_err);
end
end
bdclose('all');
