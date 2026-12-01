function dt_study2()
%DT_STUDY2  Runs the landing cases on pursuit_landing.slx and stores peak foot force and foam compression.
%   A screen of sole thickness on a rigid-body model: it gives foot force and bottoming, not frame stress. The
%   result of record for the drops is the Fusion Event simulation (E1 to E4, FUSION_PLAN section 2.7).
%   Each finished case is kept in out/study2_partial.mat, so a stopped run resumes where it left off.
here = fileparts(mfilename('fullpath'));
cd(here);
maxNumCompThreads(2);
c = fullfile(tempdir, 'pursuit_dyn_cache');
if ~isfolder(c), mkdir(c); end
Simulink.fileGenControl('set', 'CacheFolder', c, 'CodeGenFolder', c, 'createDir', true);
build_landing_model();
load_system('pursuit_landing');
A = dt_mass_props();
soles = {'tape4', 'tape5', 'tape6', 'eva5'};
cases = [0.5 0; 1.0 0; 1.44 0; 1.0 10];
L = {};
for s = 1:numel(soles)
    for k = 1:size(cases, 1), L{end + 1} = {soles{s}, cases(k, 1), cases(k, 2), struct(), 'main'}; end %#ok<AGROW>
end
for k = 1:size(cases, 1), L{end + 1} = {'eva5soft', cases(k, 1), cases(k, 2), struct(), 'eva grade'}; end %#ok<AGROW>
for s = {'tape6', 'eva5'}            % the two candidates, at the range-loss touchdown
    L{end + 1} = {s{1}, 1.44, 0, struct('k_frame', 34.0), 'frame 34 N/mm'}; %#ok<AGROW>
    for e = [0.7 1.3]
        L{end + 1} = {s{1}, 1.44, 0, struct('stress_scale', e), sprintf('foam stress x %.1f', e)}; %#ok<AGROW>
    end
    for a = [0.75 0.30]              % restitution about 0.5 and 0.8 at 1 m/s
        L{end + 1} = {s{1}, 1.44, 0, struct('alpha', a), sprintf('rate term %.2f s/m', a)}; %#ok<AGROW>
    end
end
for s = soles                        % no rate term: the bound on bottoming, all the energy goes into the foam
    L{end + 1} = {s{1}, 1.44, 0, struct('alpha', 0), 'no rate term'}; %#ok<AGROW>
end
for s = {'tape6', 'eva5'}
    L{end + 1} = {s{1}, 1.0, 10, struct('alpha', 0), 'no rate term'}; %#ok<AGROW>
end
part = fullfile(here, 'out', 'study2_partial.mat');
R = [];
if isfile(part), q = load(part); R = q.R; end
log = fopen(fullfile(here, 'out', 'study2.log'), 'a');
for n = numel(R) + 1:numel(L)
    x = L{n};
    r = dt_landing_case(A, x{1}, x{2}, x{3}, x{4});
    r.tag = x{5};
    keep = unique(round(linspace(1, numel(r.t), min(1500, numel(r.t)))));
    [~, ipk] = max(r.F, [], 1);
    keep = unique([keep ipk]);
    r.t = r.t(keep); r.F = r.F(keep, :); r.vg = r.vg(keep);
    R = [R r]; %#ok<AGROW>
    save(part, 'R');
    fprintf(log, '%2d/%d %-18s %-9s v %.2f tilt %2.0f: peak %6.2f N, strain %.2f of %.2f, bottomed %d, t_pk %.2f ms, rebound %.2f, guard %.1f mm\n', ...
        n, numel(L), x{5}, x{1}, x{2}, x{3}, r.peak_foot_N, max(r.strain_peak), r.limit_strain, r.bottomed_any, ...
        r.time_to_peak_ms(r.worst_foot), r.rebound_ms, r.guard_min_mm);
end
save(fullfile(here, 'out', 'study2.mat'), 'R', 'A', 'cases', 'soles');
Rj = rmfield(R, {'t', 'F', 'vg'});
fid = fopen(fullfile(here, 'out', 'study2.json'), 'w');
fprintf(fid, '%s', jsonencode(Rj, 'PrettyPrint', true));
fclose(fid);
delete(part);
fprintf(log, 'study 2 done: %d runs\n', numel(R));
fclose(log);
close_system('pursuit_landing', 0);
end
