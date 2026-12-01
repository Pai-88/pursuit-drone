function L = mc_ids()
%MC_IDS  The Monte Carlo case list: 14 scenarios on both thrust curves, then the second tier.
b = {'s01_gate3', 's14_charge', 's11_follow', 's04_link_050cm', 's04_link_100cm', 's13_walkat_norear', ...
    's08_range_100cm', 's12_draft', 's12_fast', 's12_fastclr', 's06_failsafe_flow', 's17_range_frozen', ...
    's05_dropout', 's18_front_dead'};
L = [strcat(b, '_go'), strcat(b, '_b'), {'s01_gate3_go@clr', 's01_gate3_b@clr'}];
end
