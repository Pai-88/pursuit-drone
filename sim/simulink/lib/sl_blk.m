function h = sl_blk(sys, lib, name, pos, varargin)
%SL_BLK  Add one library block at pos = [left top width height] (pixels) with name-value parameters.
%   A '/' in the name is allowed (it is escaped). Names show below the block unless 'ShowName','off'.
full = [sys '/' strrep(name, '/', '//')];
h = add_block(lib, full, 'Position', [pos(1) pos(2) pos(1) + pos(3) pos(2) + pos(4)]);
if ~isempty(varargin)
    set_param(h, varargin{:});
end
end
