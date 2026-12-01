function r = pf_root()
%PF_ROOT  Repository root (this file lives in <root>/tools/figures).
r = fileparts(fileparts(fileparts(mfilename('fullpath'))));
end
