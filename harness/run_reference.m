function run_reference()
% run_reference  Produce golden reference outputs from the ORIGINAL MATLAB.
%
%   Loads every fixture in  ../fixtures/inputs_*.mat, calls the UNMODIFIED
%   Mie code in ./matlab_src/ (sibling of this script), and writes:
%       ../reference_outputs/ref_mie.mat          (-v7)
%       ../reference_outputs/ref_mie_abcd.mat     (-v7)
%       ../reference_outputs/ref_getMieScatter.mat(-v7)
%       ../reference_outputs/env.json             (engine / platform metadata)
%
%   The originals are named  mie-v1.m / mie_abcd-v1.m / getMieScatter-v1.m.
%   Hyphens are illegal MATLAB identifiers, so the functions cannot be called
%   under those names. This script COPIES them into a temporary staging dir
%   under valid names (mie.m, mie_abcd.m, getMieScatter.m) and runs from there.
%   *** Files in ./matlab_src/ are never modified. ***
%
%   Octave- and MATLAB-compatible. Run:  run_reference
%
%   See docs/VERIFICATION_NOTES.md; consumed by harness/compare.py (Phase 5).

    here    = this_dir();               % harness/ (this script's own dir)
    root    = fileparts(here);          % repository root
    srcdir  = fullfile(here, 'matlab_src');
    fixdir  = fullfile(root, 'fixtures');
    outdir  = fullfile(root, 'reference_outputs');
    if ~exist(outdir, 'dir'); mkdir(outdir); end
    if ~exist(fixdir, 'dir')
        error('run_reference:nofixtures', ...
              'Missing %s. Run generate_fixtures first.', fixdir);
    end

    % ---- stage originals under callable names -----------------------------
    stage = stage_originals(srcdir);
    addpath(stage);
    safe_rehash();
    cleanupObj = onCleanup(@() cleanup_stage(stage));  %#ok<NASGU>

    % ---- run each function group -----------------------------------------
    run_mie(fixdir, outdir);
    run_mie_abcd(fixdir, outdir);
    run_getMieScatter(fixdir, outdir);

    % ---- environment metadata --------------------------------------------
    write_env(fullfile(outdir, 'env.json'), srcdir, fixdir);

    fprintf('Reference outputs written to %s\n', outdir);
end

% ==========================================================================
% mie  ->  1x9 real vector per fixture
% ==========================================================================
function run_mie(fixdir, outdir)
    D = load(fullfile(fixdir, 'inputs_mie.mat'));   % ids, m, x
    N = numel(D.ids);
    ids     = D.ids(:);      %#ok<NASGU>
    m       = D.m(:);
    x       = D.x(:);
    results = nan(N, 9);
    status  = cell(N, 1);
    for k = 1:N
        try
            r = mie(m(k), x(k));            % ORIGINAL code
            results(k, :) = r(:).';
            status{k} = 'ok';
        catch err
            status{k} = ['error: ' err.message];
        end
    end
    fname = fullfile(outdir, 'ref_mie.mat');
    if is_octave()
        save('-v7', fname, 'ids', 'm', 'x', 'results', 'status');
    else
        save(fname, 'ids', 'm', 'x', 'results', 'status', '-v7');
    end
    fprintf('  mie:           %d fixtures\n', N);
end

% ==========================================================================
% mie_abcd  ->  4 x nmax complex matrix per fixture (ragged -> cell array)
% ==========================================================================
function run_mie_abcd(fixdir, outdir)
    D = load(fullfile(fixdir, 'inputs_mie_abcd.mat'));  % ids, m, x
    N = numel(D.ids);
    ids    = D.ids(:);      %#ok<NASGU>
    m      = D.m(:);
    x      = D.x(:);
    coeffs = cell(N, 1);
    nmax   = zeros(N, 1);
    status = cell(N, 1);
    for k = 1:N
        try
            c = mie_abcd(m(k), x(k));         % ORIGINAL code, 4 x nmax
            coeffs{k} = c;
            nmax(k)   = size(c, 2);
            status{k} = 'ok';
        catch err
            coeffs{k} = [];
            status{k} = ['error: ' err.message];
        end
    end
    fname = fullfile(outdir, 'ref_mie_abcd.mat');
    if is_octave()
        save('-v7', fname, 'ids', 'm', 'x', 'coeffs', 'nmax', 'status');
    else
        save(fname, 'ids', 'm', 'x', 'coeffs', 'nmax', 'status', '-v7');
    end
    fprintf('  mie_abcd:      %d fixtures\n', N);
end

% ==========================================================================
% getMieScatter  ->  1x3 real vector per fixture (+ captured stdout line)
% ==========================================================================
function run_getMieScatter(fixdir, outdir)
    D = load(fullfile(fixdir, 'inputs_getMieScatter.mat'));  % ids,lambda,...
    N = numel(D.ids);
    ids     = D.ids(:);     %#ok<NASGU>
    lambda  = D.lambda(:);
    dia     = D.dia(:);
    fv      = D.fv(:);
    npar    = D.npar(:);
    nmed    = D.nmed(:);
    results = nan(N, 3);
    printed = cell(N, 1);
    status  = cell(N, 1);
    for k = 1:N
        try
            [musgp, out] = call_capture(lambda(k), dia(k), fv(k), ...
                                        npar(k), nmed(k));   % ORIGINAL code
            results(k, :) = musgp(:).';
            printed{k}    = out;
            status{k}     = 'ok';
        catch err
            printed{k} = '';
            status{k}  = ['error: ' err.message];
        end
    end
    fname = fullfile(outdir, 'ref_getMieScatter.mat');
    if is_octave()
        save('-v7', fname, 'ids', 'lambda', 'dia', 'fv', 'npar', 'nmed', ...
             'results', 'printed', 'status');
    else
        save(fname, 'ids', 'lambda', 'dia', 'fv', 'npar', 'nmed', ...
             'results', 'printed', 'status', '-v7');
    end
    fprintf('  getMieScatter: %d fixtures\n', N);
end

function [musgp, out] = call_capture(lambda, dia, fv, npar, nmed)
% Call getMieScatter, capturing its stdout fprintf line if evalc is available.
    try
        out = evalc('musgp = getMieScatter(lambda, dia, fv, npar, nmed);');
    catch
        musgp = getMieScatter(lambda, dia, fv, npar, nmed);
        out = '';
    end
end

% ==========================================================================
% staging: copy originals under callable names (never touch matlab_src)
% ==========================================================================
function stage = stage_originals(srcdir)
    stage = fullfile(tempdir(), sprintf('mie_ref_%d', round(1e6*mod(now,1))));
    if ~exist(stage, 'dir'); mkdir(stage); end
    map = { 'mie-v1.m',           'mie.m'; ...
            'mie_abcd-v1.m',      'mie_abcd.m'; ...
            'getMieScatter-v1.m', 'getMieScatter.m' };
    for k = 1:size(map, 1)
        s = fullfile(srcdir, map{k, 1});
        d = fullfile(stage,  map{k, 2});
        if ~exist(s, 'file')
            error('run_reference:missing', 'Original not found: %s', s);
        end
        [ok, msg] = copyfile(s, d);
        if ~ok
            error('run_reference:copyfail', 'copy %s -> %s: %s', s, d, msg);
        end
    end
end

function cleanup_stage(stage)
    rmpath(stage);
    if exist(stage, 'dir')
        try
            delete(fullfile(stage, '*.m'));
            rmdir(stage);
        catch
            % best-effort cleanup; leave temp files if the OS is fussy
        end
    end
end

function safe_rehash()
    try; rehash; catch; end   % force MATLAB to notice freshly-copied files
end

% ==========================================================================
% env.json (hand-rolled; no jsonencode dependency)
% ==========================================================================
function write_env(fname, srcdir, fixdir)
    if is_octave()
        engine = 'Octave'; verstr = OCTAVE_VERSION;
    else
        engine = 'MATLAB'; vv = ver('MATLAB'); verstr = vv(1).Version;
    end
    fid = fopen(fname, 'w');
    if fid < 0; error('run_reference:io', 'cannot open %s', fname); end
    p = @(varargin) fprintf(fid, varargin{:});
    p('{\n');
    p('  "engine": "%s",\n', engine);
    p('  "version": "%s",\n', jesc(char(verstr)));
    p('  "computer": "%s",\n', jesc(computer()));
    p('  "generated": "%s",\n', jesc(datestr(now, 'yyyy-mm-dd HH:MM:SS')));
    p('  "matlab_src": "%s",\n', jesc(srcdir));
    p('  "originals": [\n');
    origs = {'mie-v1.m','mie_abcd-v1.m','getMieScatter-v1.m','demoMie-v1.m'};
    for k = 1:numel(origs)
        f = fullfile(srcdir, origs{k});
        b = -1; if exist(f,'file'); d = dir(f); b = d.bytes; end
        comma = ','; if k == numel(origs); comma = ''; end
        p('    {"file": "%s", "bytes": %d}%s\n', origs{k}, b, comma);
    end
    p('  ],\n');
    p('  "fixture_files": [\n');
    fx = {'inputs_mie.mat','inputs_mie_abcd.mat','inputs_getMieScatter.mat'};
    for k = 1:numel(fx)
        comma = ','; if k == numel(fx); comma = ''; end
        p('    "%s"%s\n', fx{k}, comma);
    end
    p('  ]\n');
    p('}\n');
    fclose(fid);
end

function s = jesc(str)
    s = strrep(char(str), '\', '\\');
    s = strrep(s, '"', '\"');
end

% ==========================================================================
% environment helpers
% ==========================================================================
function tf = is_octave()
    tf = exist('OCTAVE_VERSION', 'builtin') ~= 0;
end

function d = this_dir()
    d = fileparts(mfilename('fullpath'));
    if isempty(d); d = pwd; end
end
