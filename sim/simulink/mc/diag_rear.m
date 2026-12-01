H = fileparts(fileparts(mfilename('fullpath'))); addpath(H, fullfile(H, 'lib'), fullfile(H, 'blocks'), fullfile(H, 'mc'));
for k=[27 4 40 43 26 55 23 42], d=mc_draw(k); d.t_wind=3;
 for rf=[0 1], d.rear=rf;, d.wmag=mc_draw(k).wmag; [r,o]=sil_cases_mc('s06_failsafe_flow_go',d); q(r,o,k,sprintf('rear %d',rf)); end
 d.rear=0; d.wmag=0; [r,o]=sil_cases_mc('s06_failsafe_flow_go',d); q(r,o,k,'no draft');
end
function q(r,o,k,nm)
s=o.t>8&o.t<22; p=(o.c(:,6)-1500)/500*25; cp=o.c(:,50); w=o.t>8&o.t<14;
fprintf('%d %-9s pass %d left %s range at 22 s %.2f min %.2f | 8-14 s: asked pitch mean %.2f sent %.2f vn %.3f | %s\n',k,nm,r.pass,num2str(o.t(find(o.t>8&o.mode~=1,1))),o.range_true(find(o.t>=22,1)),min(o.range_true(s)),mean(cp(w)),mean(p(w)),mean(o.vn(w)),r.modes);
end
