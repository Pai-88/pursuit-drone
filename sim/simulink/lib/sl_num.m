function s = sl_num(v, digits)
%SL_NUM  A number as the short literal written into a block parameter (shown on the block in the diagram).
if nargin < 2, digits = 4; end
if numel(v) > 1
    parts = arrayfun(@(x) sl_num(x, digits), v, 'UniformOutput', false);
    s = ['[' strjoin(parts, ' ') ']'];
    return;
end
s = sprintf(['%.' num2str(digits) 'g'], v);
end
