function C = cells_data()
%CELLS_DATA  Candidate cells, manufacturer data sheet values (spec). NaN = not found on the sheets read.
%   cap_mAh   capacity used: typical where the sheet prints one, else the printed minimum
%   mass_g    cell mass used: the sheet's maximum, else typical plus printed tolerance (conservative)
%   I_rated   continuous discharge used for the burst verdict: the lower figure where the sheet gives two
%   I_cut     continuous discharge with the 80 C temperature cut where the sheet gives both figures
%   R_mOhm    cell resistance used in the model: DC where the sheet prints it, else the 1 kHz AC limit
%   Rsrc      'DC' printed DC resistance; 'ACmax' AC limit used as stand-in (est); 'none' not found, P30B DC used (est)
%   form      18 = 18650, 21 = 21700
n = {'P30B','P28A','VTC6','35E','M35A','MJ1','P45B','P50B','40T','50S'};
full = {'Molicel INR-18650-P30B','Molicel INR-18650-P28A','Murata/Sony US18650VTC6','Samsung INR18650-35E', ...
        'Molicel INR-18650-M35A','LG INR18650 MJ1','Molicel INR-21700-P45B','Molicel INR-21700-P50B', ...
        'Samsung INR21700-40T','Samsung INR21700-50S'};
form    = [18 18 18 18 18 18 21 21 21 21];
cap     = [3000 2800 3000 3350 3450 3500 4500 5000 4000 5000];
capmin  = [2900 2700 3000 3350 3350 3350 NaN 4850 4000 4800];
mass    = [47 46 48.1 50 48 49 70 71 70 72];
Irated  = [30 35 15 8 10 10 45 60 35 25];
Icut    = [30 35 30 NaN NaN NaN 45 60 45 45];
AC      = [8 20 18 35 NaN 40 7 6.5 12 14];
DC      = [17 20 NaN NaN NaN NaN 15 12.8 NaN NaN];
R       = DC; Rsrc = repmat({'DC'}, 1, 10);
for k = 1:10
    if isnan(R(k)) && ~isnan(AC(k)), R(k) = AC(k); Rsrc{k} = 'ACmax'; end
    if isnan(R(k)), R(k) = 17; Rsrc{k} = 'none'; end
end
C = struct('name', n, 'full', full, 'form', num2cell(form), 'cap_mAh', num2cell(cap), ...
    'cap_min', num2cell(capmin), 'mass_g', num2cell(mass), 'I_rated', num2cell(Irated), ...
    'I_cut', num2cell(Icut), 'AC', num2cell(AC), 'DC', num2cell(DC), 'R_mOhm', num2cell(R), 'Rsrc', Rsrc);
end
