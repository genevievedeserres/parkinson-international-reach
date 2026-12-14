"""Create the five manuscript tables from newly rebuilt results.

The explanatory labels in the provenance table are fixed documentation.
All counts, descriptive summaries, estimates and fit statistics are recalculated.
"""
import argparse
import csv
import html
import json
from pathlib import Path
import statistics

SNAPSHOT = 'parkinsons_research_20261121T200122_094848Z'


def read(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream, delimiter=';'))


def number(value, digits=3):
    return f'{float(value):.{digits}f}'.replace('-', '−')


def main(project):
    processed = project / 'data/processed' / SNAPSHOT
    data = json.loads((processed / '23_sponsor_dataset/sponsor_dataset_manifest.json').read_text())
    flow = {row['stage']: int(row['count']) for row in read(processed / '26_research_report/selection_flow.csv')}
    sponsors = read(processed / '23_sponsor_dataset/sponsor_analysis_provisional.csv')
    coefficients = read(processed / '24_logistic_regression/reference_coefficients.csv')
    models = read(processed / '24_logistic_regression/model_comparison.csv')
    tables = []
    tables.append(('Table 1. Construction of the reference cohort', ['Stage', 'Unit', 'Number'], [
        ['Broad registry extract', 'Unique trial records', f"{flow['RAW']:,}"],
        ['Advanced beyond initial structural screening', 'Trial records', f"{flow['SCREEN_RETAINED']:,}"],
        ['Set aside as noncommercial before focused clinical review', 'Trial records', f"{flow['SET_ASIDE']:,}"],
        ['Focused clinical decision register', 'Trial records', f"{flow['CLINICAL_REGISTER']:,}"],
        ['Recorded INCLUDE decisions', 'Trial records', f"{flow['INCLUDE']:,}"],
        ['Recorded EXCLUDE decisions', 'Trial records', f"{flow['EXCLUDE']:,}"],
        ['Unresolved PENDING decisions', 'Trial records', f"{flow['PENDING']:,}"],
        ['Sponsors with an included 2015–2019 registration', 'Mapped sponsors', f"{flow['BASELINE_SPONSORS']:,}"],
        ['Sponsors with classifiable international reach', 'Mapped sponsors', f"{flow['REFERENCE_MODEL']:,}"],
    ]))
    pending_text = 'four' if flow['PENDING'] == 4 else str(flow['PENDING'])
    tables.append(('Table 2. Provenance and treatment of the principal inputs',
                   ['Input', 'Identifier or source', 'Treatment in this study'], [
        ['Registry extract', 'ClinicalTrials.gov; NCT identifiers; snapshot dated 21 November 2026',
         f"Raw JSON retained locally; {flow['RAW']:,} unique records"],
        ['Clinical and commercial decisions', 'Versioned review registers linked to NCT and sponsor entries',
         f'Decisions and notes retained; {pending_text} unresolved records explicit'],
        ['Sponsor identities', 'Name/class map and documented identity cases', 'Reference mapping retained; alternatives examined separately'],
        ['Analytic outputs', 'Dataset and model manifests with SHA-256 hashes', 'Saved outputs checked against their recorded hashes'],
        ['Reuse terms', 'ClinicalTrials.gov Terms and Conditions', 'Source attribution and historical snapshot date stated; third-party rights remain relevant'],
    ]))
    groups = [[r for r in sponsors if r['international_reach'] == value] for value in ['0', '1', '']]
    def counts(group):
        return [int(r['baseline_trial_count']) for r in group]
    rows = [
        ['Sponsors'] + [str(len(group)) for group in groups],
        ['Sponsors with a further registration'] + [str(sum(int(r['continuation']) for r in group)) for group in groups],
        ['Observed continuation (%)'] + [f"{100 * sum(int(r['continuation']) for r in group) / len(group):.1f}" for group in groups],
        ['Mean baseline trial count'] + [f'{statistics.mean(counts(group)):.2f}' for group in groups],
        ['Median baseline trial count'] + [f'{statistics.median(counts(group)):g}' for group in groups],
        ['Baseline trial-count range'] + [f'{min(counts(group))}–{max(counts(group))}' for group in groups],
    ]
    tables.append(('Table 3. Baseline sponsors by reported international reach',
                   ['Characteristic', 'One country, no flagged gap', 'At least two countries', 'Unknown reach'], rows))
    labels = {'intercept': 'Intercept', 'international_reach': 'International reach',
              'log1p_baseline_trial_count': 'ln(1 + baseline trial count)'}
    rows = []
    for row in coefficients:
        rows.append([labels[row['term']], number(row['log_odds_coefficient']), number(row['standard_error']),
                     number(row['odds_ratio']) if row['odds_ratio'] else '—',
                     f"{number(row['or_ci95_low'])}–{number(row['or_ci95_high'])}" if row['odds_ratio'] else '—'])
    tables.append(('Table 4. Logistic regression of further registration activity',
                   ['Term', 'Coefficient', 'Standard error', 'Odds ratio', '95% odds-ratio interval'], rows))
    model_labels = {'INTERCEPT_ONLY': 'Intercept only', 'EARLIER_VOLUME_ONLY': 'Earlier volume only',
                    'INTERNATIONAL_REACH_AND_EARLIER_VOLUME': 'International reach and earlier volume'}
    rows = [[model_labels[row['model']], row['parameters_including_intercept'], number(row['log_likelihood']), number(row['aic'])]
            for row in models]
    tables.append(('Table 5. Same-sample model comparisons', ['Model', 'Parameters', 'Maximized log likelihood', 'AIC'], rows))
    output = project / 'paper_tables'
    output.mkdir(parents=True, exist_ok=True)
    markdown, html_tables = [], []
    for i, (title, headers, rows) in enumerate(tables, 1):
        with (output / f'table_{i}.csv').open('w', encoding='utf-8-sig', newline='') as stream:
            writer = csv.writer(stream, delimiter=';', lineterminator='\n')
            writer.writerow(headers)
            writer.writerows(rows)
        markdown.append(title + '\n\n| ' + ' | '.join(headers) + ' |\n| '
                        + ' | '.join(['---'] * len(headers)) + ' |\n'
                        + '\n'.join('| ' + ' | '.join(row) + ' |' for row in rows))
        html_tables.append('<h2>' + html.escape(title) + '</h2><table><thead><tr>'
                           + ''.join('<th>' + html.escape(cell) + '</th>' for cell in headers) + '</tr></thead><tbody>'
                           + ''.join('<tr>' + ''.join('<td>' + html.escape(cell) + '</td>' for cell in row) + '</tr>' for row in rows)
                           + '</tbody></table>')
    (output / 'paper_tables.md').write_text('\n\n'.join(markdown) + '\n', encoding='utf-8')
    page = ('<!doctype html><html lang="en"><meta charset="utf-8"><title>Reproduced paper tables</title>'
            '<style>body{font:16px/1.5 system-ui,sans-serif;max-width:1100px;margin:40px auto;padding:0 24px;color:#17212b}'
            'h1,h2{line-height:1.25}h2{margin-top:36px}table{border-collapse:collapse;width:100%;font-size:14px}'
            'th,td{border:1px solid #d7dde2;padding:10px;text-align:left}th{background:#eef3f6}img{max-width:100%}</style>'
            '<h1>Reproduced research tables and figure</h1>'
            '<p>Frozen ClinicalTrials.gov snapshot: 21 November 2026. Values are regenerated from recorded review decisions; '
            'four eligibility decisions and six baseline reach values remain unresolved. These are provisional associations.</p>'
            + '\n'.join(html_tables)
            + '<h2>Figure 1. Reference and exploratory reach estimates</h2>'
            '<iframe src="../robustness_comparison.html" title="Reach odds ratios and 95 percent intervals" style="width:100%;height:830px;border:0"></iframe>'
            '<p>The figure is regenerated by script 25. Different rows can change the unit or sample; they are not automatically ranked models.</p></html>')
    (output / 'paper_tables.html').write_text(page, encoding='utf-8')
    # Extra prose quantities are computed rather than copied from the manuscript.
    fit = json.loads((processed / '24_logistic_regression/regression24_manifest.json').read_text())
    a, b = groups[0], groups[1]
    events0, events1 = sum(int(r['continuation']) for r in a), sum(int(r['continuation']) for r in b)
    numbers = {'mcfadden_pseudo_r_squared': 1 - float(models[-1]['log_likelihood']) / float(models[0]['log_likelihood']),
               'unadjusted_reach_odds_ratio': (events1 / (len(b) - events1)) / (events0 / (len(a) - events0)),
               'unadjusted_probability_difference': events1 / len(b) - events0 / len(a),
               'adjusted_probability_contrast': fit['adjusted_probability_contrast'],
               'included_registrations': data['included_trial_registrations'],
               'included_baseline_registrations': data['included_baseline_registrations'],
               'included_followup_registrations': data['included_followup_registrations']}
    (output / 'paper_numbers.json').write_text(json.dumps(numbers, indent=2) + '\n', encoding='utf-8')
    print('Five paper tables exported as CSV, Markdown, and HTML.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project-dir', type=Path, required=True)
    main(parser.parse_args().project_dir.resolve())
