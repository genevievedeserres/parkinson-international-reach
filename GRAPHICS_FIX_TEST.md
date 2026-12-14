# Graphics compatibility update — 13 December 2026

The user's Windows run successfully installed the original requirements and completed stages 23 and 24. It stopped in stage 25 when Windows application control blocked Pillow's `_imaging` DLL while Matplotlib was drawing the PNG chart.

## What changed

The figure is now a self-contained Plotly HTML file, `robustness_comparison.html`. Python writes the chart data and bundled JavaScript; the browser draws the figure. No Pillow or Matplotlib import is needed. The report embeds the same chart, and the paper-tables report links to it. The chart uses the original 11 odds ratios and confidence intervals on a logarithmic odds-ratio axis. Its camera button is configured to export SVG from the browser.

The numerical regression and sensitivity calculations were not changed. Scientific Python versions remain pinned; Plotly 6.5.0 is added. Unneeded plotting dependencies are removed from the requirements. Existing copies of those dependencies can remain in the local environment; the runner does not import them. Source-file checksums are updated for the authorized code change; input data and reference-result hashes remain unchanged.

## How to apply the small update

1. Save `NeuroSensia_Reproduction_Chart_Fix.zip` in Downloads and leave it zipped.
2. Keep the terminal in the project folder that already contains `reproduce.py`.
3. Run the following commands one at a time in PowerShell:

```powershell
Expand-Archive -LiteralPath "$env:USERPROFILE\Downloads\NeuroSensia_Reproduction_Chart_Fix.zip" -DestinationPath . -Force
python reproduce.py
```

This replaces only the listed program/documentation files. It does not replace the raw snapshot, decision registers, sponsor identities, prior result folders, or private environment. The runner automatically installs the new Plotly dependency if it is missing.

## Tests completed

The update was applied over a fresh extraction of the original delivered ZIP, then the whole analysis was run using the pinned Python 3.12 environment. An import hook deliberately raised an error for `PIL._imaging` and Matplotlib, simulating the graphics restriction. Python network connections were also denied during the analysis.

- Full reproduction: **PASS**, 14.6 seconds after environment setup.
- Saved numerical CSV results: **26/26 matched**, covering 96,631 cells.
- Generated paper tables: **5/5 matched** the manuscript's displayed cells.
- Newly generated output hashes: **33/33 verified**.
- Blocked graphics imports attempted: **zero**.
- All 11 chart points and confidence-interval endpoints: **33/33 numerical values matched** the rebuilt model output.
- Chart axis: logarithmic, as in the original figure.
- Report iframe: embeds the exact generated chart, with its JavaScript bundled locally.
- Paper-table report: links to the generated chart file.
- SVG export: configured through the Plotly browser toolbar.

These execution tests were run in Linux with the error condition simulated. Actual execution of the update on the user's Windows computer remains to be confirmed. A visual browser execution test was not completed because the cloud environment did not have a working Chromium binary; the serialized chart data, configuration, and report embedding were checked directly. No Windows application-control setting was changed or needs to be disabled for this update.

Machine-readable evidence is in `test_records/graphics_fix_test.json` and `test_records/chart_specification_test.json`. The older `REPRODUCTION_TEST.md` documents the original package's earlier test.
