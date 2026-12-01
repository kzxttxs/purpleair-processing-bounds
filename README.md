# purpleair-processing-bounds

Analysis code for the manuscript:

> Kang, Z., Li, J., & Song, C. *Agreement between PurpleAir fields can conceal losses from high-PM2.5 monitor-day lists: processing-robust bounds for archive reuse.* Companion code for a manuscript prepared for submission to **Environmental Pollution**.

This repository contains the scripts used to compute the aggregate results from two public archives. It does **not** redistribute raw observations, device coordinates or the producer's subhourly notebook inputs.

## What is here

| Path | Purpose |
|---|---|
| `analysis/sonoma_robust.py` | Exact 2x2 decomposition of the 1,803 initially jointly high Sonoma days; asserts the pinned table hash and the 728/1,456/728 counts. |
| `analysis/campfire_robust.py` | The same decomposition for the 294 complete Camp Fire days, rebuilt from the hashed raw archive. |
| `analysis/file_ambiguity.py` | Per-device-file ambiguity A(f), its distribution and the cumulative curve. |
| `analysis/k_scheme.py` | Per-file minima and maxima, top-k verification curve, synthetic K=3 check and 10,000-replicate device-cluster bootstrap. |
| `upstream/analyse_fixed_fields.py` | Provenance script for the frozen device-day table. It expects the original project layout and historical input hashes; see `upstream/protocol.md`. |
| `expected_outputs/` | Outputs of a successful run, for comparison. |
| `supplementary/` | Extended tables B11–B13 and the four-panel Figure 2, as CSV, PDF and PNG. |

The four scripts in `analysis/` reproduce the endpoint decomposition (Table 4 and the counts behind Table 2), the file-level ambiguity curve (Figure 2 and Table B8), and the K-scheme and bootstrap results (Table B10). Table 1 and Table 3 depend on the upstream fixed-field workflow and the colocated-reference screen; the upstream script is included for provenance.

The `supplementary/` directory mirrors the added supplement: a three-site India field and ALT check (B11), a five-cutoff sensitivity table for Sonoma (B12), an archive and site inventory (B13), and the four-panel Figure 2. These are derived aggregates; the raw India hourly records remain at their source archive.

## Data

The scripts read two public archives:

- **Sonoma 2020** hourly PurpleAir and Sebastopol station records: Chunga Pizarro et al. (2024), version 1, DOI [10.5065/xq6t-v944](https://doi.org/10.5065/xq6t-v944), CC BY 4.0.
- **2018 Camp Fire** sensor and Red Bluff station records: Delp (2019), DOI [10.17632/7symfdcmkc.1](https://doi.org/10.17632/7symfdcmkc.1).
- **India three-site check (B11)**: Campmier et al. (2023), *Atmospheric Measurement Techniques*, 16, 4357–4374, [10.5194/amt-16-4357-2023](https://doi.org/10.5194/amt-16-4357-2023); hourly data at [10.6078/D1RQ70](https://doi.org/10.6078/D1RQ70). Only the derived daily aggregates are included in `supplementary/`.

Raw observations are not redistributed here. Download them from the source archives and arrange the frozen inputs as:

```text
data/
  sonoma/
    network_daily.csv
  camp_fire/
    external_replication_2018/
      analyse.py
      ... source files ...
```

`network_daily.csv` is the frozen device-day table produced by the upstream fixed-field workflow. Its SHA-256 is:

```text
44dfcaf8f0b1d8c17b7c038580700463524727b5f9770de3c6ff6eaf89758c85
```

Set the data root before running:

```bash
export PURPLEAIR_DATA=/path/to/data
# Optional overrides:
# export SONOMA_DAILY=/path/to/network_daily.csv
# export CAMP_ARCHIVE=/path/to/external_replication_2018
```

On Windows PowerShell:

```powershell
$env:PURPLEAIR_DATA = "F:\path\to\data"
```

## Environment

Python 3.11.9 with pandas and NumPy:

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Run

Run all four analysis scripts:

```bash
bash run_all.sh
```

Or run them individually:

```bash
python analysis/sonoma_robust.py
python analysis/campfire_robust.py
python analysis/file_ambiguity.py
python analysis/k_scheme.py
```

Each script writes its JSON or CSV output next to itself in `analysis/`. Compare those files with `expected_outputs/`.

## Expected values

The scripts assert the main counts; a successful run should report:

- **Sonoma:** 17,849 monitor-days, 367 devices, 97 dates; 1,803 initially jointly high days; cells 728 / 728 / 0 / 347; retained range 728–1,456; loss range 347–1,075.
- **Camp Fire:** 294 complete days; 195 / 77 / 0 / 22; retained range 195–272; loss range 22–99.
- **File ambiguity:** Sonoma 229 of 264 device files, median 2 days, maximum 11, 66 files to half the width; Camp Fire 37 of 43 device files, median 2, maximum 4, 12 files to half.
- **Bootstrap:** Sonoma width 665–795 days; Camp Fire width 62–92 days (10,000 replicates, seed 20261201).

## Reproducibility notes

- The four `analysis/` scripts operate on the frozen `network_daily.csv` or the hashed Camp Fire archive and write aggregate JSON/CSV only.
- `upstream/analyse_fixed_fields.py` is a provenance record. It reads the original project layout (`aqi_reanalysis/run1`, historical input hashes) and is not required to run the four analysis scripts.
- The bootstrap describes sampling precision of the endpoint estimates; it does not widen or narrow the identification bounds.
- Data remain under the licences of the source archives. Check those licences before redistributing derived row-level data.

## Licence

Code is released under the MIT License. See [LICENSE](LICENSE). Data remain under the licences of the source archives.

## Citation

If you use this code, please cite the article above and this repository. A `CITATION.cff` file is provided; GitHub will show a "Cite this repository" button once the file is on the default branch. Archived at Zenodo: https://doi.org/10.5281/zenodo.24724505 (version v1.0.2). The `supplementary/` aggregates were added after that archive; the archived analysis code and its expected outputs remain v1.0.2.
