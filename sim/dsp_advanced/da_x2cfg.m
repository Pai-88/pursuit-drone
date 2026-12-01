function c = da_x2cfg(x)
%DA_X2CFG  Decision vector of the class A search to a settings struct, rounded to what the firmware stores.
types = {'PT1', 'BIQUAD', 'PT2', 'PT3'};
c = da_cfg_default();
c.gyro_lpf1_type = types{round(x(1))};
c.gyro_lpf1_dyn_min_hz = round(x(2));
c.gyro_lpf1_static_hz = c.gyro_lpf1_dyn_min_hz;
c.gyro_lpf1_dyn_max_hz = min(1000, round(x(2) * x(3)));
c.gyro_lpf2_type = types{round(x(4))};
c.gyro_lpf2_static_hz = round(x(5));
c.rpm_filter_q = round(x(6));
c.rpm_filter_weights = round(x(7:9));
c.rpm_filter_min_hz = round(x(10));
c.rpm_filter_fade_range_hz = round(x(11));
c.dyn_notch_count = round(x(12));
c.dyn_notch_q = round(x(13));
c.dyn_notch_min_hz = round(x(14));
c.dyn_notch_max_hz = max(round(x(15)), 200);
c.dterm_lpf1_type = types{round(x(16))};
c.dterm_lpf1_dyn_min_hz = round(x(17));
c.dterm_lpf1_static_hz = c.dterm_lpf1_dyn_min_hz;
c.dterm_lpf1_dyn_max_hz = min(1000, round(x(17) * x(18)));
c.dterm_lpf2_type = types{round(x(19))};
c.dterm_lpf2_static_hz = round(x(20));
if x(21) >= 0.5
    c.gyro_notch1_hz = round(x(22));
    c.gyro_notch1_cutoff = min(round(x(22) * x(23)), c.gyro_notch1_hz - 1);
else
    c.gyro_notch1_hz = 0; c.gyro_notch1_cutoff = 0;
end
if x(24) >= 0.5
    c.gyro_notch2_hz = round(x(25));
    c.gyro_notch2_cutoff = min(round(x(25) * x(26)), c.gyro_notch2_hz - 1);
else
    c.gyro_notch2_hz = 0; c.gyro_notch2_cutoff = 0;
end
if x(27) >= 0.5
    c.dterm_notch_hz = round(x(28));
    c.dterm_notch_cutoff = min(round(x(28) * x(29)), c.dterm_notch_hz - 1);
else
    c.dterm_notch_hz = 0; c.dterm_notch_cutoff = 0;
end
end
