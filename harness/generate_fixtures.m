function generate_fixtures()
% generate_fixtures  Build the input corpus for the Mie migration verification.
%
%   Writes  ../fixtures/inputs_mie.mat, ../fixtures/inputs_mie_abcd.mat,
%           ../fixtures/inputs_getMieScatter.mat (all -v7, scipy.io-readable)
%   and     ../fixtures/manifest.json            (human-readable description).
%
%   Fixtures contain INPUTS ONLY. Expected outputs are produced later by the
%   reference runner (Phase 3) so the corpus cannot be biased by the port.
%
%   The algorithms under test use no RNG; the randomized sweep below uses a
%   FIXED SEED (recorded in the manifest) purely to sample input points.
%
%   Ranges are the client-confirmed tissue-optics domain (2026-07-07):
%     lambda 0.4-14 um, dia 0.05-6 um, fv 0.001-0.1,
%     npar 1.30-1.60 + i*[0,0.1], nmed 1.00-1.40 (real), x = pi*dia*nmed/lambda
%     filtered to 0.05 <= x <= 50.
%
%   Octave- and MATLAB-compatible. Run from any directory:  generate_fixtures
%
%   See docs/VERIFICATION_NOTES.md sections 5.4-5.5 for rationale.

    % ---- reproducibility --------------------------------------------------
    SEED = 20260707;
    seed_rng(SEED);

    % ---- confirmed ranges -------------------------------------------------
    R.fv       = [0.001 0.1];   % dimensionless
    R.npar_re  = [1.30  1.60];
    R.npar_im  = [0.0   0.1];
    R.nmed_re  = [1.00  1.40];
    R.lambda   = [0.3  14.0];   % um (extended down to 0.3 to reach x~140)
    R.dia      = [0.05 10.0];   % um (extended to 10 um, demoMie-2009 scenario)
    R.x        = [0.05 150.0];  % size-parameter filter for the sweep (x<=150)
    N_SWEEP    = 220;           % >= 200 as specified

    % ---- containers (parallel arrays + metadata) --------------------------
    % (m,x) cases -> used for BOTH mie and mie_abcd (x==0 handled specially)
    MX = new_mx();
    % getMieScatter physical cases
    GM = new_gm();

    % ======================================================================
    % TYPICAL-USE fixtures
    % ======================================================================
    % demoMie: water sphere (npar=1.33) in air (nmed=1.0), dia=5 um, several
    % wavelengths spanning its 0.5:0.1:14 range.
    % NOTE: nmed is stored REAL (medium is non-absorbing in this band). A
    % complex nmed would make the size parameter complex -- outside the
    % verified envelope (docs/ORIGINAL_CODE_FINDINGS.md F4). npar may be complex
    % (absorbing particles).
    demo_lam = [0.5 1.0 2.5 8.0 14.0];
    for k = 1:numel(demo_lam)
        GM = add_gm(GM, sprintf('typ_demo_%02d',k), demo_lam(k), 5.0, 0.05, ...
                    1.33+0i, 1.00, 'typical', ...
                    'demoMie water-in-air, dia=5um, swept wavelength');
    end
    % Jacques/Brown docstring example: polystyrene in water.
    GM = add_gm(GM, 'typ_polystyrene', 0.633, 0.05, 0.05, 1.57+0i, 1.33, ...
                'typical', 'getMieScatter docstring: polystyrene-in-water');
    % demoMie-2009 tissue scenario: large sphere (dia=10um) in water (nmed=1.33)
    % at short wavelength -> large size parameter x ~ 139.
    GM = add_gm(GM, 'typ_tissue_large', 0.3, 10.0, 0.05, 1.40+0i, 1.33, ...
                'typical', 'demoMie-2009 tissue: dia=10um in water, x~139');
    GM = add_gm(GM, 'typ_air_large', 0.5, 10.0, 0.05, 1.33+0i, 1.00, ...
                'typical', 'large sphere in air, dia=10um, x~63');

    % Corresponding (m,x) typical points for mie / mie_abcd.
    for k = 1:numel(demo_lam)
        lam = demo_lam(k); nmed = 1.0; npar = 1.33;
        mm = npar/nmed; xx = pi*5.0*nmed/lam;
        MX = add_mx(MX, sprintf('typ_demo_%02d',k), mm, xx, 'typical', ...
                    'demoMie water-in-air, dia=5um');
    end
    MX = add_mx(MX, 'typ_polystyrene', (1.57)/(1.33), pi*0.05*1.33/0.633, ...
                'typical', 'polystyrene-in-water docstring point');

    % ======================================================================
    % EDGE / BOUNDARY fixtures
    % ======================================================================
    % x == 0 singularity branch (mie only; mie_abcd is never called with x=0)
    MX = add_mx(MX, 'edge_x0', 1.33+0i, 0.0, 'edge', ...
                'x==0 branch: expect [m'' m'''' 0 0 0 0 0 0 1.5]');

    % smallest physical x: verify nmax>=2 (no empty Bessel slice, R11)
    MX = add_mx(MX, 'edge_xsmall', 1.33+0i, 1e-3, 'edge', ...
                'tiny x -> nmax=2, tests non-empty bx(1:nmax-1) (R11)');

    % large x: high order, forward-peaked asymmetry (R2,R15). x=150 is the top
    % of the extended envelope (demoMie-2009 tissue scenario, dia=10um).
    MX = add_mx(MX, 'edge_xlarge', 1.40+0i, 50.0, 'edge', ...
                'x=50 -> nmax=67, high-order Bessel + forward peak');
    MX = add_mx(MX, 'edge_x100', 1.40+0i, 100.0, 'edge', ...
                'x=100 -> nmax~121, high-order Bessel series');
    MX = add_mx(MX, 'edge_x150', 1.40+0i, 150.0, 'edge', ...
                'x=150 -> nmax~173, top of extended envelope (demoMie-2009)');
    % large x WITH absorption: complex-arg Bessel at high order (worst R2 case)
    MX = add_mx(MX, 'edge_x150_absorb', 1.40+0.05i, 150.0, 'edge', ...
                'x=150, Im(m)=0.05 -> high-order complex-arg besselj (R2 worst)');

    % round() half-way ties: choose x so 2+x+4*x^(1/3) ~ integer+0.5 (R1)
    targets = [5.5 10.5 20.5 40.5 80.5 150.5];
    for k = 1:numel(targets)
        xt = invert_nmax_arg(targets(k));
        MX = add_mx(MX, sprintf('edge_round_half_%02d',k), 1.35+0i, xt, ...
                    'edge', sprintf(['round() tie: 2+x+4*x^(1/3)=%.1f, ' ...
                    'MATLAB round-half-away -> nmax=%d (R1)'], ...
                    targets(k), matlab_round(targets(k))));
    end

    % m == 1 (npar==nmed): qsca->0 -> asy,qratio = NaN (R8)
    MX = add_mx(MX, 'edge_m1', 1.0+0i, 10.0, 'edge', ...
                'm=1 -> qsca->0 -> asy,qratio NaN (equal-NaN compare, R8)');
    GM = add_gm(GM, 'edge_m1', 0.633, 1.0, 0.05, 1.33+0i, 1.33, 'edge', ...
                'npar==nmed -> m=1 -> qsca underflows, anisotropy indeterminate (R8)');

    % absorbing particles: growing Im(m), complex-argument Bessel (R2)
    absim = [1e-3 1e-2 5e-2 1e-1];
    for k = 1:numel(absim)
        MX = add_mx(MX, sprintf('edge_absorb_%02d',k), 1.40+1i*absim(k), 10.0, ...
                    'edge', sprintf(['absorbing particle Im(m)=%.3g, ' ...
                    'complex-arg besselj (R2)'], absim(k)));
    end

    % ======================================================================
    % RANDOMIZED SWEEP  (fixed seed)
    % ======================================================================
    % (m,x) sweep for mie / mie_abcd
    for k = 1:N_SWEEP
        npar = uni(R.npar_re) + 1i*uni(R.npar_im);
        nmed = uni(R.nmed_re);                 % medium non-absorbing
        mm   = npar/nmed;
        xx   = uni(R.x);
        MX = add_mx(MX, sprintf('sweep_%04d',k), mm, xx, 'randomized', ...
                    'uniform sweep over m (tissue optics) and x in [0.05,150]');
    end

    % physical sweep for getMieScatter (rejection-sample to keep x in range)
    got = 0; tries = 0; MAXTRIES = 100000;
    while got < N_SWEEP && tries < MAXTRIES
        tries = tries + 1;
        lam  = uni(R.lambda);
        dia  = uni(R.dia);
        nmed = uni(R.nmed_re);
        npar = uni(R.npar_re) + 1i*uni(R.npar_im);
        fv   = uni(R.fv);
        xx   = pi*dia*nmed/lam;
        if xx < R.x(1) || xx > R.x(2); continue; end
        got = got + 1;
        GM = add_gm(GM, sprintf('sweep_%04d',got), lam, dia, fv, ...
                    npar, nmed, 'randomized', ...
                    sprintf('uniform tissue-optics sweep (x=%.4g)', xx));
    end
    if got < N_SWEEP
        error('generate_fixtures:sweep', ...
              'Only %d of %d getMieScatter samples passed the x-filter.', ...
              got, N_SWEEP);
    end

    % ======================================================================
    % WRITE OUTPUTS
    % ======================================================================
    outdir = fullfile(fileparts(this_dir()), 'fixtures');  % ../fixtures (repo root)
    if ~exist(outdir, 'dir'); mkdir(outdir); end

    % mie: full MX set (includes edge_x0)
    write_mx(fullfile(outdir,'inputs_mie.mat'), MX, true);
    % mie_abcd: MX without x==0 (never called there)
    write_mx(fullfile(outdir,'inputs_mie_abcd.mat'), MX, false);
    % getMieScatter
    write_gm(fullfile(outdir,'inputs_getMieScatter.mat'), GM);

    % manifest (with SHA-256 of the saved .mat files for corpus auditability)
    write_manifest(fullfile(outdir,'manifest.json'), SEED, R, MX, GM, outdir);

    fprintf('Wrote %d mie / %d mie_abcd / %d getMieScatter fixtures to %s\n', ...
            numel(MX.id), numel(MX.id)-1, numel(GM.id), outdir);
end

% ==========================================================================
% containers
% ==========================================================================
function S = new_mx()
    S = struct('id',{{}}, 'm',[], 'x',[], 'kind',{{}}, 'rationale',{{}});
end
function S = add_mx(S, id, m, x, kind, rationale)
    S.id{end+1,1}        = id;
    S.m(end+1,1)         = m;
    S.x(end+1,1)         = x;
    S.kind{end+1,1}      = kind;
    S.rationale{end+1,1} = rationale;
end
function S = new_gm()
    S = struct('id',{{}}, 'lambda',[], 'dia',[], 'fv',[], ...
               'npar',[], 'nmed',[], 'kind',{{}}, 'rationale',{{}});
end
function S = add_gm(S, id, lambda, dia, fv, npar, nmed, kind, rationale)
    S.id{end+1,1}        = id;
    S.lambda(end+1,1)    = lambda;
    S.dia(end+1,1)       = dia;
    S.fv(end+1,1)        = fv;
    S.npar(end+1,1)      = npar;
    S.nmed(end+1,1)      = nmed;
    S.kind{end+1,1}      = kind;
    S.rationale{end+1,1} = rationale;
end

% ==========================================================================
% writers
% ==========================================================================
function write_mx(fname, S, include_x0)
    keep = true(numel(S.id),1);
    if ~include_x0
        for k = 1:numel(S.id)
            if S.x(k) == 0; keep(k) = false; end
        end
    end
    ids = S.id(keep);       %#ok<NASGU>
    m   = S.m(keep);        %#ok<NASGU>
    x   = S.x(keep);        %#ok<NASGU>
    if is_octave()
        save('-v7', fname, 'ids', 'm', 'x');
    else
        save(fname, 'ids', 'm', 'x', '-v7');
    end
end

function write_gm(fname, S)
    ids    = S.id;          %#ok<NASGU>
    lambda = S.lambda;      %#ok<NASGU>
    dia    = S.dia;         %#ok<NASGU>
    fv     = S.fv;          %#ok<NASGU>
    npar   = S.npar;        %#ok<NASGU>
    nmed   = S.nmed;        %#ok<NASGU>
    if is_octave()
        save('-v7', fname, 'ids', 'lambda', 'dia', 'fv', 'npar', 'nmed');
    else
        save(fname, 'ids', 'lambda', 'dia', 'fv', 'npar', 'nmed', '-v7');
    end
end

% ==========================================================================
% manifest (hand-rolled JSON so no jsonencode dependency is required)
% ==========================================================================
function write_manifest(fname, seed, R, MX, GM, outdir)
    fid = fopen(fname, 'w');
    if fid < 0; error('generate_fixtures:io','cannot open %s', fname); end
    p = @(varargin) fprintf(fid, varargin{:});

    p('{\n');
    p('  "generated_by": "generate_fixtures.m",\n');
    p('  "purpose": "input corpus for MATLAB->Python Mie migration verification",\n');
    p('  "seed": %d,\n', seed);
    p('  "notes": "Fixtures contain inputs only; expected outputs come from the reference runner. Algorithms use no RNG. Corpus is fully reproducible from the seed above; sha256 lets a third party confirm the .mat files are unmodified.",\n');
    matfiles = {'inputs_mie.mat','inputs_mie_abcd.mat','inputs_getMieScatter.mat'};
    p('  "sha256": {\n');
    for k = 1:numel(matfiles)
        h = sha256_file(fullfile(outdir, matfiles{k}));
        comma = ','; if k == numel(matfiles); comma = ''; end
        p('    "%s": "%s"%s\n', matfiles{k}, h, comma);
    end
    p('  },\n');
    p('  "ranges": {\n');
    p('    "lambda_um": [%g, %g],\n', R.lambda(1), R.lambda(2));
    p('    "dia_um": [%g, %g],\n',    R.dia(1),    R.dia(2));
    p('    "fv": [%g, %g],\n',        R.fv(1),     R.fv(2));
    p('    "npar_re": [%g, %g],\n',   R.npar_re(1),R.npar_re(2));
    p('    "npar_im": [%g, %g],\n',   R.npar_im(1),R.npar_im(2));
    p('    "nmed_re": [%g, %g],\n',   R.nmed_re(1),R.nmed_re(2));
    p('    "x": [%g, %g]\n',          R.x(1),      R.x(2));
    p('  },\n');
    p('  "counts": {"mie": %d, "mie_abcd": %d, "getMieScatter": %d},\n', ...
      numel(MX.id), count_nonzero_x(MX), numel(GM.id));
    p('  "fixtures": [\n');

    first = true;
    % mie / mie_abcd share (m,x); emit per applicable function
    for k = 1:numel(MX.id)
        funcs = {'mie','mie_abcd'};
        if MX.x(k) == 0; funcs = {'mie'}; end   % x==0 not passed to mie_abcd
        for fi = 1:numel(funcs)
            first = emit_comma(fid, first);
            emit_mx_record(fid, funcs{fi}, MX.id{k}, MX.m(k), MX.x(k), ...
                           MX.kind{k}, MX.rationale{k});
        end
    end
    for k = 1:numel(GM.id)
        first = emit_comma(fid, first);
        emit_gm_record(fid, GM.id{k}, GM.lambda(k), GM.dia(k), GM.fv(k), ...
                       GM.npar(k), GM.nmed(k), GM.kind{k}, GM.rationale{k});
    end

    p('\n  ]\n');
    p('}\n');
    fclose(fid);
end

function first = emit_comma(fid, first)
    if ~first; fprintf(fid, ',\n'); end
    first = false;
end

function emit_mx_record(fid, func, id, m, x, kind, rationale)
    fprintf(fid, '    {"id": "%s", "function": "%s", "kind": "%s", ', ...
            id, func, kind);
    fprintf(fid, '"inputs": {"m": %s, "x": %s}, ', cj(m), cj(x));
    fprintf(fid, '"derived": {"nmax": %s}, ', nmax_str(x));
    fprintf(fid, '"rationale": "%s"}', jesc(rationale));
end

function emit_gm_record(fid, id, lambda, dia, fv, npar, nmed, kind, rationale)
    xx = pi*dia*real(nmed)/lambda;
    fprintf(fid, '    {"id": "%s", "function": "getMieScatter", "kind": "%s", ', ...
            id, kind);
    fprintf(fid, ['"inputs": {"lambda": %s, "dia": %s, "fv": %s, ' ...
                  '"npar": %s, "nmed": %s}, '], ...
            cj(lambda), cj(dia), cj(fv), cj(npar), cj(nmed));
    fprintf(fid, '"derived": {"m": %s, "x": %.6g, "nmax": %s}, ', ...
            cj(npar/nmed), xx, nmax_str(xx));
    fprintf(fid, '"rationale": "%s"}', jesc(rationale));
end

function s = nmax_str(x)
    if x == 0; s = 'null'; else; s = sprintf('%d', matlab_round(2+x+4*x^(1/3))); end
end

% ==========================================================================
% JSON scalar formatting
% ==========================================================================
function s = cj(v)
% format a (possibly complex) scalar as JSON: real -> number, complex -> [re,im]
    if imag(v) ~= 0
        s = sprintf('[%s, %s]', num2json(real(v)), num2json(imag(v)));
    else
        s = num2json(real(v));
    end
end

function s = num2json(x)
    if isnan(x);      s = 'null';
    elseif isinf(x);  s = 'null';
    else;             s = sprintf('%.12g', x);
    end
end

function s = jesc(str)
    s = strrep(str, '\', '\\');
    s = strrep(s, '"', '\"');
end

% ==========================================================================
% numeric helpers (mirror the semantics the port must replicate)
% ==========================================================================
function y = matlab_round(x)
% MATLAB round(): half away from zero (NOT numpy banker's rounding).
    y = sign(x).*floor(abs(x)+0.5);
end

function x = invert_nmax_arg(target)
% Solve 2 + x + 4*x^(1/3) = target for x>0 (monotone increasing) via bisection.
    g = @(t) 2 + t + 4*t.^(1/3);
    lo = 0; hi = 1000;
    for it = 1:200
        mid = 0.5*(lo+hi);
        if g(mid) < target; lo = mid; else; hi = mid; end
    end
    x = 0.5*(lo+hi);
end

function n = count_nonzero_x(MX)
    n = 0;
    for k = 1:numel(MX.id)
        if MX.x(k) ~= 0; n = n + 1; end
    end
end

% ==========================================================================
% environment helpers
% ==========================================================================
function tf = is_octave()
    tf = exist('OCTAVE_VERSION', 'builtin') ~= 0;
end

function h = sha256_file(fname)
% SHA-256 of a file's raw bytes, hex lowercase. Cross-engine:
%   Octave -> built-in hash(); MATLAB -> java.security.MessageDigest.
    fid = fopen(fname, 'r');
    if fid < 0; error('generate_fixtures:io', 'cannot read %s', fname); end
    bytes = fread(fid, Inf, '*uint8');
    fclose(fid);
    if is_octave()
        h = hash('sha256', char(double(bytes(:))'));
    else
        md = java.security.MessageDigest.getInstance('SHA-256');
        md.update(bytes);
        dig = typecast(md.digest(), 'uint8');   % signed->unsigned bytes
        h = lower(sprintf('%02x', double(dig)));
    end
end

function d = this_dir()
    d = fileparts(mfilename('fullpath'));
    if isempty(d); d = pwd; end
end

function seed_rng(seed)
    if is_octave()
        rand('state', seed); randn('state', seed);
    else
        try
            rng(seed, 'twister');
        catch
            rand('state', seed); randn('state', seed);
        end
    end
end

function v = uni(range)
% uniform sample in [range(1), range(2)]
    v = range(1) + (range(2)-range(1)).*rand();
end
