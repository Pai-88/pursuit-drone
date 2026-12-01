function out = sil_sim(R, M, t_end)
%SIL_SIM  One run of pursuit_sil.slx: returns the 50 Hz logs (plant, companion, Betaflight).
if ~bdIsLoaded('pursuit_sil')
    load_system(fullfile(fileparts(fileparts(mfilename('fullpath'))), 'pursuit_sil.slx'));
end
maixcam_reset(R);
in = Simulink.SimulationInput('pursuit_sil');
in = in.setVariable('R', R);
in = in.setVariable('scn', M);
in = in.setModelParameter('StopTime', num2str(t_end), 'SimulationMode', 'accelerator');
s = sim(in);
out.p = s.logp;
out.c = s.logc;
out.b = s.logb;
out.R = R;
end
