function file = da_make_test_csv()
%DA_MAKE_TEST_CSV  A CSV in the decoded blackbox layout, filled from the noise model. Format check only: not flight data.
here = fileparts(mfilename('fullpath'));
P = da_params();
X = da_noise_td(P, 'ICM42688P', 'T', 3);
step = 2;                                  % logged at half the gyro rate
i = (1:step:numel(X.t))';
n = numel(i);
A = zeros(n, 2 + 3 + 3 + 4);
A(:, 1) = (0:n - 1)' * step;
A(:, 2) = round(X.t(i) * 1e6);
A(:, 3) = round(X.noise(i) * 10) / 10;
A(:, 4:5) = 0;
A(:, 6) = 0; A(:, 7:8) = 0;
A(:, 9:12) = round(X.ftrue(i, :) * 60 * 6 / 100);    % eRPM / 100, 12 poles = 6 pole pairs
names = {'loopIteration', 'time (us)', 'gyroUnfilt[0]', 'gyroUnfilt[1]', 'gyroUnfilt[2]', 'gyroADC[0]', 'gyroADC[1]', ...
    'gyroADC[2]', 'eRPM[0]', 'eRPM[1]', 'eRPM[2]', 'eRPM[3]'};
file = fullfile(here, 'out', 'format_check_model_data_not_flight.csv');
fid = fopen(file, 'w');
fprintf(fid, '%s\n', strjoin(names, ', '));
fclose(fid);
writematrix(A, file, 'WriteMode', 'append');
end
