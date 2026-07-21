function bench_matlab()
% bench_matlab  Time the ORIGINAL MATLAB mie() over representative x values.
%   Writes bench/matlab_timing.json (read by bench/benchmark.py).
%   Uses MATLAB's timeit (auto warmup + best-of-many). Never modifies harness/matlab_src.
%   Octave/MATLAB compatible.

    here   = fileparts(mfilename('fullpath'));
    root   = fileparts(here);
    srcdir = fullfile(root, 'harness', 'matlab_src');

    % stage the original mie/mie_abcd under callable (hyphen-free) names
    stage = fullfile(tempdir(), sprintf('mie_bench_%d', round(1e6*mod(now,1))));
    if ~exist(stage,'dir'); mkdir(stage); end
    copyfile(fullfile(srcdir,'mie-v1.m'),      fullfile(stage,'mie.m'));
    copyfile(fullfile(srcdir,'mie_abcd-v1.m'), fullfile(stage,'mie_abcd.m'));
    addpath(stage);
    cleaner = onCleanup(@() cleanup(stage));  %#ok<NASGU>
    try; rehash; catch; end

    xs = [1 10 50 100 150];
    m  = 1.4 + 0.01i;              % mildly absorbing, exercises complex Bessel
    t_us = zeros(1, numel(xs));
    nmax = zeros(1, numel(xs));
    for k = 1:numel(xs)
        x = xs(k);
        nmax(k) = round(2 + x + 4*x^(1/3));
        f = @() mie(m, x);
        f();                       % warmup
        if is_octave()
            N = 2000; tic;
            for i = 1:N; mie(m, x); end
            t_us(k) = 1e6 * toc / N;
        else
            t_us(k) = 1e6 * timeit(f);   % seconds -> microseconds
        end
    end

    if is_octave()
        eng = 'Octave'; verstr = OCTAVE_VERSION;
    else
        eng = 'MATLAB'; vv = ver('MATLAB'); verstr = vv(1).Version;
    end
    fid = fopen(fullfile(here,'matlab_timing.json'),'w');
    fprintf(fid,'{\n');
    fprintf(fid,'  "engine": "%s",\n', eng);
    fprintf(fid,'  "version": "%s",\n', char(verstr));
    fprintf(fid,'  "computer": "%s",\n', computer());
    fprintf(fid,'  "x": [%s],\n', join_num(xs));
    fprintf(fid,'  "nmax": [%s],\n', join_num(nmax));
    fprintf(fid,'  "time_us": [%s]\n', join_num(t_us));
    fprintf(fid,'}\n');
    fclose(fid);
    fprintf('wrote %s\n', fullfile(here,'matlab_timing.json'));
end

function s = join_num(v)
    parts = arrayfun(@(z) sprintf('%.6g', z), v, 'UniformOutput', false);
    s = strjoin(parts, ', ');
end

function tf = is_octave()
    tf = exist('OCTAVE_VERSION','builtin') ~= 0;
end

function cleanup(stage)
    rmpath(stage);
    try; delete(fullfile(stage,'*.m')); rmdir(stage); catch; end
end
