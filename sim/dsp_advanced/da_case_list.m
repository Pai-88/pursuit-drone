function L = da_case_list()
%DA_CASE_LIST  Vibration cases every candidate must hold up on. 1/rev 465 Hz, 392 to 565 Hz (est).
L = {{}, {'mscale', 0.85}, {'mscale', 1.15}, {'mcase', 'slip'}, {'f1_scale', 392 / 465}, {'f1_scale', 565 / 465}};
end
