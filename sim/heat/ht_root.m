function r = ht_root()
%HT_ROOT  Repository root (this file lives in <root>/sim/heat).
r = fileparts(fileparts(fileparts(mfilename('fullpath'))));
end
