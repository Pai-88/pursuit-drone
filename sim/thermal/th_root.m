function r = th_root()
%TH_ROOT  Repository root (this file lives in <root>/sim/thermal).
r = fileparts(fileparts(fileparts(mfilename('fullpath'))));
end
