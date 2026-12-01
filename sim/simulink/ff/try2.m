addpath(fileparts(mfilename('fullpath')));
A = jsondecode(fileread('laws_tune3.json')); B = jsondecode(fileread('laws_tune2.json'));
N = {'v15','f01','v01','f07','v05','v02','f13','v11','f27','f25','v09','v13'};
fprintf('cur   pm %.1f gm %.1f disk %.2f delay %.2f\n', margin_corners(B.cur));
for i = 1:numel(N), fprintf('%s pm %.1f gm %.1f disk %.2f delay %.2f\n', N{i}, margin_corners(A.(N{i}))); end
fprintf('t2 v08 pm %.1f gm %.1f disk %.2f delay %.2f\n', margin_corners(B.v08));
fprintf('t2 f18 pm %.1f gm %.1f disk %.2f delay %.2f\n', margin_corners(B.f18));
