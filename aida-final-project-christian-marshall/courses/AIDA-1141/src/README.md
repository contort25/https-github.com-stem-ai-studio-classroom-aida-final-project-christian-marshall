# src

Code for the project. Run all commands from the project folder (the repository root). Setup and settings are in `RUN_NOTE.md`.

- `generate_synthetic_data.py`: creates the synthetic dataset in `data/` (fixed seed 1141, so it always produces the same files).
- `reorder_analysis.py`: the analysis. It writes the reorder recommendations, demand estimate check (4-week average vs scikit-learn regression vs baseline), 84-day replay against the store rule, changed-setting check, and figures to `evidence/`.
- `make_manifest.py`: rebuilds `manifest.json` from the files in the folder. Run it before zipping for D2L.

No credentials, keys or restricted data are used.
