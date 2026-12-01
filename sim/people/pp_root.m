function r = pp_root()
%PP_ROOT  Repository root (this file lives in <root>/sim/people).
r = fileparts(fileparts(fileparts(mfilename('fullpath'))));
end
