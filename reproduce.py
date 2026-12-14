"""Run from this folder: python reproduce.py

Creates a private environment, unpacks frozen inputs into a new result folder,
refits the analysis, and verifies it against the saved reference results.
Only the Python standard library is needed to start this command.
"""
from pathlib import Path
import argparse
import csv
from datetime import datetime, timezone
import gzip
import hashlib
import importlib.metadata
import json
import math
import os
import platform
import shutil
import subprocess
import sys
import time
import venv

ROOT = Path(__file__).resolve().parent
SNAPSHOT = 'parkinsons_research_20261121T200122_094848Z'
STAGES = [
    ('23_build_provisional_sponsor_dataset.py', 'Build sponsor dataset'),
    ('24_fit_provisional_logistic_regression.py', 'Fit reference regression and eligibility/geography/influence checks'),
    ('25_check_identity_and_volume_choices.py', 'Run identity and volume checks; draw figure'),
    ('26_prepare_research_results_report.py', 'Build research report'),
    ('27_export_paper_tables.py', 'Export the five paper tables'),
]


def sha(path):
    result = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            result.update(chunk)
    return result.hexdigest()


def clean_env():
    env = os.environ.copy()
    # Prevent an unrelated project environment from supplying hidden dependencies.
    env.pop('PYTHONPATH', None)
    env.pop('PYTHONHOME', None)
    env.update(PYTHONUTF8='1', PYTHONNOUSERSITE='1', PYTHONDONTWRITEBYTECODE='1',
               PYTHONHASHSEED='2026', OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1',
               MKL_NUM_THREADS='1', MPLBACKEND='Agg')
    return env


def requirements():
    return dict(line.strip().split('==', 1) for line in (ROOT / 'requirements.txt').read_text().splitlines()
                if line.strip() and not line.startswith('#'))


def version_mismatches():
    problems = []
    for name, wanted in requirements().items():
        try:
            actual = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            actual = 'not installed'
        if actual != wanted:
            problems.append(f'{name}: expected {wanted}; found {actual}')
    return problems


def bootstrap(args):
    env_folder = ROOT / '.reproduce-venv'
    python = env_folder / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
    if not python.exists():
        if args.offline:
            raise RuntimeError('The private environment has not been set up. Run python reproduce.py once with internet access.')
        print('Creating a private Python environment in .reproduce-venv ...', flush=True)
        venv.EnvBuilder(with_pip=True).create(env_folder)
    # Version checks run in that interpreter, not in the user's active environment.
    probe = subprocess.run([str(python), str(Path(__file__).resolve()), '--check-environment'],
                           env=clean_env(), capture_output=True, text=True, encoding='utf-8')
    if probe.returncode:
        if args.offline:
            raise RuntimeError('The private environment needs package installation. Rerun without --offline.\n' + probe.stdout + probe.stderr)
        print('Installing the exact package versions listed in requirements.txt ...', flush=True)
        subprocess.run([str(python), '-m', 'pip', 'install', '--disable-pip-version-check',
                        '--only-binary=:all:',
                        '-r', str(ROOT / 'requirements.txt')], env=clean_env(), check=True)
    return subprocess.call([str(python), str(Path(__file__).resolve()), '--use-current-environment']
                           + (['--offline'] if args.offline else []), env=clean_env())


def verify_sources():
    inventory = json.loads((ROOT / 'checksums.json').read_text())
    for relative, expected in inventory['files'].items():
        path = ROOT / relative
        if not path.is_file() or sha(path) != expected:
            raise RuntimeError(f'Frozen package file missing or changed: {relative}. '
                               'Use an unmodified copy for reproduction; keep new research in a separate project.')
    return inventory


def copy_inputs(project):
    provenance = json.loads((ROOT / 'PROVENANCE.json').read_text())
    raw = project / 'data/raw' / SNAPSHOT / 'all_studies.json'
    raw.parent.mkdir(parents=True)
    with gzip.open(ROOT / 'inputs/raw' / SNAPSHOT / 'all_studies.json.gz', 'rb') as source, raw.open('wb') as target:
        shutil.copyfileobj(source, target)
    if sha(raw) != provenance['raw_uncompressed_sha256']:
        raise RuntimeError('Decompressed raw data do not match the frozen snapshot hash.')
    shutil.copytree(ROOT / 'inputs/review' / SNAPSHOT, project / 'data/review' / SNAPSHOT)
    screen = project / 'data/processed' / SNAPSHOT / 'trial_screening_audit.csv'
    screen.parent.mkdir(parents=True)
    shutil.copyfile(ROOT / 'inputs/screening/trial_screening_audit.csv', screen)


def table(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream, delimiter=';')
        return reader.fieldnames, list(reader)


def same_cell(expected, observed):
    if expected == observed:
        return True
    if not expected or not observed:
        return False
    try:
        a, b = float(expected), float(observed)
    except ValueError:
        return False
    return math.isfinite(a) and math.isfinite(b) and math.isclose(a, b, rel_tol=1e-7, abs_tol=1e-9)


def paper_table_cells(text):
    # Formatting alignment markers are immaterial; headings and every cell must match.
    return [[part.strip() for part in line.strip().strip('|').split('|')]
            for line in text.splitlines() if line.startswith('|')
            and not all(c in '|:- \t' for c in line)]


def compare_reference_csv(reference, rebuilt, relative):
    """Compare every cell, matching influence results by their omitted sponsor.

    The influence display is sorted by a floating-point result. Numerically tied
    refits can exchange positions across platforms, without changing a sponsor's
    result. Their stable identifiers, rather than display ranks, define the rows.
    All other reference CSV files retain the original positional comparison.
    """
    expected_fields, expected_rows = table(reference)
    actual_fields, actual_rows = table(rebuilt)
    if expected_fields != actual_fields or len(expected_rows) != len(actual_rows):
        raise RuntimeError(f'Reference table structure differs: {relative}')
    key = ('omitted_sponsor_id'
           if relative.as_posix() == '24_logistic_regression/leave_one_sponsor_out.csv'
           else None)
    if key:
        if key not in expected_fields:
            raise RuntimeError(f'Reference table has no {key}: {relative}')
        indexed = []
        for label, rows in [('reference', expected_rows), ('rebuilt', actual_rows)]:
            by_sponsor = {}
            for row in rows:
                sponsor_id = row[key]
                if not sponsor_id or sponsor_id in by_sponsor:
                    raise RuntimeError(f'Empty or duplicate {key} in {label} table: '
                                       f'{relative}: {sponsor_id!r}')
                by_sponsor[sponsor_id] = row
            indexed.append(by_sponsor)
        expected_by_sponsor, actual_by_sponsor = indexed
        if expected_by_sponsor.keys() != actual_by_sponsor.keys():
            missing = sorted(expected_by_sponsor.keys() - actual_by_sponsor.keys())
            unexpected = sorted(actual_by_sponsor.keys() - expected_by_sponsor.keys())
            raise RuntimeError(f'Reference sponsor IDs differ: {relative}; '
                               f'missing {missing}; unexpected {unexpected}')
        actual_rows = [actual_by_sponsor[row[key]] for row in expected_rows]
    compared_cells = 0
    for row_number, (a, b) in enumerate(zip(expected_rows, actual_rows), 1):
        identity = f'{key}={a[key]!r}' if key else f'row {row_number}'
        for field in expected_fields:
            if not same_cell(a[field], b[field]):
                raise RuntimeError(f'Reference mismatch in {relative}, {identity}, {field}: '
                                   f'expected {a[field]!r}; got {b[field]!r}')
            compared_cells += 1
    return ({'file': relative.as_posix(), 'rows': len(actual_rows), 'status': 'PASS',
             'row_matching': key or 'row_position'}, compared_cells)


def verify_results(project):
    processed = project / 'data/processed' / SNAPSHOT
    reports = []
    compared_cells = 0
    for reference in sorted((ROOT / 'reference_outputs').glob('*/*.csv')):
        relative = reference.relative_to(ROOT / 'reference_outputs')
        rebuilt = processed / relative
        report, cells = compare_reference_csv(reference, rebuilt, relative)
        compared_cells += cells
        reports.append(report)
    # Independently check all freshly generated output hashes, not old manifest hashes.
    manifests = {'23_sponsor_dataset': 'sponsor_dataset_manifest.json',
                 '24_logistic_regression': 'regression24_manifest.json',
                 '25_identity_volume_checks': 'robustness25_manifest.json',
                 '26_research_report': 'research_report26_manifest.json'}
    checked_outputs = 0
    for folder, name in manifests.items():
        manifest = json.loads((processed / folder / name).read_text())
        if manifest['status'] != 'COMPLETE':
            raise RuntimeError(f'Stage {folder} did not complete.')
        for output_name, expected_hash in manifest['output_sha256'].items():
            if sha(processed / folder / output_name) != expected_hash:
                raise RuntimeError(f'Rebuilt output hash mismatch: {folder}/{output_name}')
            checked_outputs += 1
    old_tables = (ROOT / 'reference_outputs/paper_tables.md').read_text(encoding='utf-8')
    new_tables = (project / 'paper_tables/paper_tables.md').read_text(encoding='utf-8')
    if paper_table_cells(old_tables) != paper_table_cells(new_tables):
        raise RuntimeError('The regenerated paper tables differ from the manuscript table cells.')
    # Link the main likelihood calculation to the recorded formula using stdlib only.
    manifest = json.loads((processed / '24_logistic_regression/regression24_manifest.json').read_text())
    _, sponsors = table(processed / '23_sponsor_dataset/regression_input_known_reach_provisional.csv')
    beta = manifest['coefficients']
    likelihood = 0.0
    for row in sponsors:
        eta = beta[0] + beta[1] * int(row['international_reach']) + beta[2] * math.log1p(int(row['baseline_trial_count']))
        log1pexp = max(0.0, eta) + math.log1p(math.exp(-abs(eta)))
        likelihood += int(row['continuation']) * eta - log1pexp
    if not math.isclose(likelihood, manifest['reference_model']['log_likelihood'], abs_tol=1e-9):
        raise RuntimeError('The independently recalculated log likelihood does not agree.')
    return {'status': 'PASS', 'reference_csv_files_compared': len(reports),
            'reference_csv_cells_compared': compared_cells,
            'numeric_relative_tolerance': 1e-7, 'numeric_absolute_tolerance': 1e-9,
            'fresh_output_hashes_verified': checked_outputs,
            'paper_tables_matching_manuscript': 5,
            'independent_log_likelihood': likelihood,
            'reference_model': manifest['reference_model'], 'csv_comparisons': reports}


def run_analysis():
    started = time.perf_counter()
    source_inventory = verify_sources()
    problems = version_mismatches()
    if problems:
        raise RuntimeError('Environment differs from the tested package:\n' + '\n'.join(problems)
                           + '\nRun python reproduce.py without --use-current-environment to set up the private environment.')
    # Includes microseconds to avoid collisions; every run starts without prior fitted outputs.
    run_id = datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S_%fZ')
    run_dir = ROOT / 'results' / run_id
    project = run_dir / 'project'
    run_dir.mkdir(parents=True)
    stages = []
    try:
        print('Checking frozen inputs: PASS', flush=True)
        print('Unpacking the cached snapshot into a new result folder ...', flush=True)
        copy_inputs(project)
        env = clean_env()
        # No random component is used. This seed also documents a stable project convention.
        for script, label in STAGES:
            print(label + ' ...', flush=True)
            before = time.perf_counter()
            completed = subprocess.run([sys.executable, str(ROOT / 'scripts' / script),
                                        '--project-dir', str(project)], cwd=ROOT, env=env,
                                       capture_output=True, text=True, encoding='utf-8', errors='replace')
            (run_dir / (script[:-3] + '.log')).write_text(completed.stdout + completed.stderr, encoding='utf-8')
            if completed.returncode:
                raise RuntimeError(f'{script} failed.\n{completed.stdout}\n{completed.stderr}')
            stages.append({'script': script, 'status': 'PASS', 'seconds': time.perf_counter() - before})
        print('Comparing rebuilt results with the saved analysis ...', flush=True)
        verification = verify_results(project)
        # Check again after fitting: no frozen data or source code may have been changed.
        if verify_sources() != source_inventory:
            raise RuntimeError('The frozen source inventory changed during the run.')
        processed = project / 'data/processed' / SNAPSHOT
        shutil.copyfile(processed / '26_research_report/research_results_report.html', run_dir / 'research_results_report.html')
        shutil.copyfile(processed / '25_identity_volume_checks/robustness_comparison.html', run_dir / 'robustness_comparison.html')
        shutil.copytree(project / 'paper_tables', run_dir / 'paper_tables')
        receipt = {'status': 'PASS', 'completed_at_utc': datetime.now(timezone.utc).isoformat(),
                   'analysis_seconds': time.perf_counter() - started,
                   'platform': platform.platform(), 'python': platform.python_version(),
                   'versions': {n: importlib.metadata.version(n) for n in requirements()},
                   'snapshot': SNAPSHOT, 'seed': 2026, 'random_estimation_used': False,
                   'run_id': run_id, 'stages': stages, 'verification': verification,
                   'limitations': ['Analysis reproduction from frozen recorded review decisions; not a new clinical/legal review.',
                                   'ClinicalTrials.gov is not queried by this command.',
                                   'Timestamps, environment metadata, and image bytes can differ while numerical results agree.']}
        (run_dir / 'verification.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        (ROOT / 'results/latest.json').write_text(json.dumps({'run_id': run_id, 'status': 'PASS'}, indent=2) + '\n', encoding='utf-8')
        reach = verification['reference_model']
        print('\nREPRODUCTION PASSED', flush=True)
        print(f"Sponsors: {reach['sponsors']} | Continuing: {reach['continuing']}")
        print(f"International reach odds ratio: {reach['international_reach_odds_ratio']:.3f}")
        print(f"95% CI: {reach['international_reach_or_ci95_low']:.3f} to {reach['international_reach_or_ci95_high']:.3f}")
        print(f"Adjusted probability difference: {100 * reach['adjusted_probability_difference']:.2f} percentage points")
        print(f"Reference CSV files matched: {verification['reference_csv_files_compared']}")
        print('Paper tables matched: 5/5')
        print(f"Analysis time: {receipt['analysis_seconds']:.1f} seconds")
        print('Open the report:', run_dir / 'research_results_report.html')
        print('Full verification:', run_dir / 'verification.json')
        return 0
    except Exception as error:
        (run_dir / 'verification.json').write_text(json.dumps({'status': 'FAIL', 'error': str(error), 'stages': stages}, indent=2) + '\n', encoding='utf-8')
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--use-current-environment', action='store_true',
                        help='Use this interpreter; requires every exact pinned package version.')
    parser.add_argument('--offline', action='store_true', help='Never install packages; the private environment must already be ready.')
    parser.add_argument('--check-environment', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    if sys.version_info[:2] != (3, 12):
        raise RuntimeError('This package was prepared for Python 3.12. Use py -3.12 reproduce.py on Windows.')
    if args.check_environment:
        problems = version_mismatches()
        if problems:
            print('\n'.join(problems))
        return int(bool(problems))
    # Validate the package before installing or running anything.
    verify_sources()
    if not args.use_current_environment:
        return bootstrap(args)
    return run_analysis()


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        print('\nREPRODUCTION FAILED\n' + str(error), file=sys.stderr)
        sys.exit(1)
