# src

Code for the project. Run all commands from the project folder (the repository root). Setup and settings are in `RUN_NOTE.md`.

- `generate_synthetic_data.py`: creates the synthetic dataset in `data/` (fixed seed 1141, so it always produces the same files).
- `reorder_analysis.py`: the analysis. It checks the raw data first and stops on blanks, bad values or missing days. It then writes the exploratory summary, reorder recommendations, demand estimate check (4-week average vs scikit-learn regression vs baseline), 84-day replay against the store rule, changed-setting check (including late deliveries), and figures to `evidence/`.
- `check_requirements.py`: tests the 15 functional requirements and saves the actual results to `evidence/`. Run it after `reorder_analysis.py`.
- `make_manifest.py`: rebuilds `manifest.json` from the files in the folder. Run it before zipping for D2L.

No credentials, keys or restricted data are used.