addpath(fileparts(mfilename('fullpath')));
Q = struct('lat', {0.0575 0.0575 0.150 0.150 0.150}, 'drag', {0.08 0.05 0.05 0.08 0.05}, 'm', {0.1284 0.131 0.131 0.1284 0.125}, 'tauR', {0.03 0.03 0.03 0.03 0.04}, 'fe', {0 0 0 0 0}, 'rstd', {0.09 0.09 0.09 0.09 0.09});
names = {'cur', 'cur10', 'vff', 'vffhot', 'ffd', 'ffdhot'};
LL = {struct('law','cur'), struct('law','cur','kp',10,'kd',9), struct('law','vff'), struct('law','vff','kp',12,'kd',12,'tau',0), struct('law','ffd','tau',0,'qp',5), struct('law','ffd','kp',12,'kd',12,'tau',0.1,'lead',1)};
for i = 1:numel(LL), for q = Q
  [pm, gm, al, wc, dl] = ff_margin(LL{i}, q); fprintf('%-7s lat %3.0f drag %.2f: pm %5.1f gm %5.1f dB disk %.2f wc %.2f rad/s delay margin %.2f s\n', names{i}, q.lat*1e3, q.drag, pm, gm, al, wc, dl);
end, end
