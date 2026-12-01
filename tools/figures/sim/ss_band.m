function ss_band(ax, xl, y0, y1)
%SS_BAND  Light grey horizontal band between y0 and y1 across xl (a tolerance), drawn under the data.
S = pf_style();
patch(ax, [xl(1) xl(2) xl(2) xl(1)], [y0 y0 y1 y1], S.grid, 'EdgeColor', 'none', 'FaceAlpha', 1);
end
