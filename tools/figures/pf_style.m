function S = pf_style()
%PF_STYLE  House style for PURSUIT-1 document figures.
%   Standard light engineering plot: white ground, thin dark axes, no title,
%   no legend (series are labelled at their line ends), units on the axes,
%   Avenir, one accent colour plus greys.
S.font   = 'Avenir';
S.fs     = 8.5;                    % axis and label text, pt
S.accent = [0.106 0.424 0.659];    % #1b6ca8, the one accent colour
S.ink    = [0.13 0.13 0.13];       % text and axes
S.dark   = [0.30 0.30 0.30];       % second series
S.mid    = [0.55 0.55 0.55];       % third series, reference lines
S.light  = [0.78 0.78 0.78];       % fills, faint references
S.grid   = [0.91 0.91 0.91];
S.lw     = 1.3;                    % data lines
S.dpi    = 200;
end
