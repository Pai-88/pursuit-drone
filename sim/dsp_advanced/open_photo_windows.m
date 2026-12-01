function open_photo_windows()
%OPEN_PHOTO_WINDOWS  Opens the three windows for the record photographs. Run it in a fresh interactive MATLAB.
%   (a) Filter Analyzer: default and comparison stacks, magnitude, phase and group delay
%   (b) Spectrum Analyzer: gyro spectrum before and after, frame modes and rotor lines visible
%   (c) the Simulink model, simulated, with its attitude scope
%   Under matlab -batch it runs everything except the window calls and reports what it checked.
here = fileparts(mfilename('fullpath'));
addpath(here);
isBatch = batchStartupOptionUsed || ~usejava('desktop');
P = da_params();
s = load(fullfile(here, 'out', 'stage_3.mat'));
chip = 'ICM42688P'; ch = P.chip.(chip); fs = ch.fs;
cD = da_cfg_default();
[cB, nameB] = da_comparison(s.best, s.best_is_default);
nameB = string(nameB);
X = da_noise_td(P, chip);
N = X.N;
Sd = placed(P, cD, N, ch); Sb = placed(P, cB, N, ch);
fD = dsp.SOSFilter('Numerator', Sd.g(:, 1:3), 'Denominator', Sd.g(:, 4:6));
fB = dsp.SOSFilter('Numerator', Sb.g(:, 1:3), 'Denominator', Sb.g(:, 4:6));
fv = logspace(log10(5), log10(0.49 * fs), 2048);
oMag = filterAnalysisOptions("magnitude", FrequencyRange="freqvector", FrequencyVector=fv, FrequencyVectorUnits="Hz", FrequencyScale="log");
oPh = filterAnalysisOptions("phase", FrequencyRange="freqvector", FrequencyVector=fv, FrequencyVectorUnits="Hz", ...
    FrequencyScale="log", PhaseUnits="degrees", ContinuousPhase=true);
oGd = filterAnalysisOptions("groupdelay", FrequencyRange="freqvector", FrequencyVector=fv, FrequencyVectorUnits="Hz", ...
    FrequencyScale="log", GroupDelayUnits="time");
Yd = da_td_run(P, cD, X); Yb = da_td_run(P, cB, X);
sig = [X.noise, Yd.yP, Yb.yP];
sa = spectrumAnalyzer(SampleRate=fs, PlotAsTwoSidedSpectrum=false, FrequencyScale="log", ...
    FrequencySpan="start-and-stop-frequencies", StartFrequency=20, StopFrequency=0.49 * fs, ...
    RBWSource="property", RBW=4, AveragingMethod="vbw", ShowLegend=true, ShowGrid=true, ...
    ChannelNames=["Raw gyro", "Default stack", nameB], Title="Gyro spectrum before and after filtering", ...
    Name="Gyro spectrum", Position=[60 80 1280 760]);
model = 'pursuit_gyro_filter';
load_system(fullfile(here, [model '.slx']));
if isBatch
    o = sim(model);
    assert(numel(o.yP_d) > 1000 && all(isfinite(o.yP_b(:))), 'model output not valid');
    release(sa);
    assert(isprop(get_param([model '/Attitude'], 'ScopeConfiguration'), 'Position'), 'scope has no Position property');
    fprintf('open_photo_windows check: filter objects, analysis options, spectrumAnalyzer and model simulation all valid.\n');
    fprintf('Filter Analyzer and the three windows open only in an interactive MATLAB.\n');
    close_system(model, 0);
    return
end
fa = filterAnalyzer(fD, fB, FilterNames=["Default_stack", "Comparison_stack"], SampleRates=[fs fs], ...
    LegendStrings=["Default stack", nameB], AnalysisOptions=oMag);
addDisplays(fa, AnalysisOptions=oPh, FilterNames=["Default_stack", "Comparison_stack"]);
addDisplays(fa, AnalysisOptions=oGd, FilterNames=["Default_stack", "Comparison_stack"]);
frame = 1024;
for k = 1:floor(size(sig, 1) / frame)
    sa(sig((k - 1) * frame + (1:frame), :));
end
open_system(model);
set_param(model, 'Location', [80 80 1380 820], 'ZoomFactor', 'FitSystem');
cfg = get_param([model '/Attitude'], 'ScopeConfiguration');
cfg.Position = [120 120 1100 620];
open_system([model '/Attitude']);
open_system([model '/Gyro spectrum']);
sim(model);
fprintf('Windows are ready.\n');
end

function S = placed(P, c, N, ch)
c0 = c; c0.dyn_notch_count = 0;
S0 = da_stack(c0, ch.fs, ch.hw_fc, P.throttle, N.f1);
S = da_stack(c, ch.fs, ch.hw_fc, P.throttle, N.f1, da_dyn_place(c, N, S0));
end
