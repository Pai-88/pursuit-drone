function c = tb_link(i)
%TB_LINK  The named pipes to runner process i (tb_servers). Opening blocks until the runner has its end open.
d = fullfile(fileparts(mfilename('fullpath')), 'out', 'ipc');
c.out = fopen(fullfile(d, sprintf('m2p_%d', i)), 'w');       % lower-case w: every fwrite is flushed
c.in  = fopen(fullfile(d, sprintf('p2m_%d', i)), 'r');
if c.out < 0 || c.in < 0, error('tb_link: cannot open the pipes of runner %d', i); end
end
