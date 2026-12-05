# purpleair-processing-bounds

Analysis code for the manuscript:

> Kang, Z., Li, J., & Song, C. *Swapped field labels silently remove high-PM2.5 days from a public PurpleAir archive.* Companion code for a manuscript prepared for submission to **Environmental Pollution**.

This repository contains the scripts used to compute the aggregate results from two public archives. It does **not** redistribute raw observations, device coordinates or the producer's subhourly notebook inputs.

## What is here

| Path | Purpose |
|---|---|
| `analysis/field_sign_sonoma.py` | Hourly and daily sign of the ATM-labelled minus CF=1-labelled field by concentration bin, plus per-file concordance. |
| `analysis/field_sign_2018.py` | The same diagnostic for the Camp Fire archive, using `CAMP_ARCHIVE/analyse.py` for eligibility and daily aggregation. |
| `analysis/sonoma_list_concentrations.py` | Counts and corrected-concentration distributions for the 1,803 initially high Sonoma days under exchange and label-following. |
| `analysis/campfire_list_concentrations.py` | Rebuilds the 294 complete Camp Fire days and writes the same counts and distributions. |
| `analysis/trigger_proxy.py` | Hourly proxy for the producer's whole-file 40 ug/m3 exchange rule and its threshold sensitivity. |
| `analysis/sonoma_robust.py` | Exact 2x2 decomposition of the 1,803 initially jointly high Sonoma days; asserts the pinned table hash and the 728/1,456/728 counts. |
| `analysis/campfire_robust.py` | The same decomposition for the 294 complete Camp Fire days, rebuilt from the hashed raw archive. |
| `analysis/file_ambiguity.py` | Per-device-file ambiguity A(f), its distribution and the cumulative curve. |
| `analysis/k_scheme.py` | Per-file minima and maxima, top-k verification curve, synthetic K=3 check and 10,000-replicate device-cluster bootstrap. |
| `upstream/analyse_fixed_fields.py` | Provenance script for the frozen device-day table. It expects the original project layout and historical input hashes; see `upstream/protocol.md`. |
| `upstream/analyse_2018.py` | Copy of the upstream 2018 helper imported by `field_sign_2018.py` and `campfire_list_concentrations.py`; place it as `analyse.py` in `CAMP_ARCHIVE`. |
| `expected_outputs/` | Outputs of a successful run, for comparison. |
| `supplementary/` | Extended tables B11–B13 and the two manuscript figures, as PDF and PNG (files keep the earlier Figure_2/Figure_3 names). |

The five new `analysis/` scripts reproduce the field-sign diagnostic (Table 1, Figure 1, B14), the list consequences (Table 2, Figure 2, B15) and the trigger proxy (B16). The four earlier scripts reproduce the endpoint decomposition, the file-level ambiguity curve and the K-scheme and bootstrap results that remain in Supplementary Files 1 and 2.

The `supplementary/` directory mirrors the added supplement: a three-site India field and ALT check (B11), a five-cutoff sensitivity table for Sonoma (B12), an archive and site inventory (B13), and the two manuscript figures (files named Figure_2 and Figure_3 under the earlier numbering). These are derived aggregates; the raw India hourly records remain at their source archive.

## Data

The scripts read two public archives:

- **Sonoma 2020** hourly PurpleAir and Sebastopol station records: Chunga Pizarro et al. (2024), version 1, DOI [10.5065/xq6t-v944](https://doi.org/10.5065/xq6t-v944), CC BY 4.0.
- **2018 Camp Fire** sensor and Red Bluff station records: Delp (2019), DOI [10.17632/7symfdcmkc.1](https://doi.org/10.17632/7symfdcmkc.1).
- **India three-site check (B11)**: Campmier et al. (2023), *Atmospheric Measurement Techniques*, 16, 4357–4374, [10.5194/amt-16-4357-2023](https://doi.org/10.5194/amt-16-4357-2023); hourly data at [10.6078/D1RQ70](https://doi.org/10.6078/D1RQ70). Only the derived daily aggregates are included in `supplementary/`.

Raw observations are not redistributed here. Download them from the source archives and arrange the frozen inputs as:

```text
data/
  sonoma/
    raw/                      # original root-level PurpleAir CSVs
    network_daily.csv         # frozen device-day table
  camp_fire/
    external_replication_2018/
      analyse.py              # upstream 2018 helper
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
# export SONOMA_RAW=/path/to/sonoma/raw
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

Run all nine analysis scripts:

```bash
bash run_all.sh
```

Or run them individually:

```bash
python analysis/field_sign_sonoma.py
python analysis/field_sign_2018.py
python analysis/sonoma_list_concentrations.py
python analysis/campfire_list_concentrations.py
python analysis/trigger_proxy.py
python analysis/sonoma_robust.py
python analysis/campfire_robust.py
python analysis/file_ambiguity.py
python analysis/k_scheme.py
```

Each script writes its JSON or CSV output next to itself in `analysis/`. Compare those files with `expected_outputs/`.

## Expected values

The scripts assert the main counts; a successful run should report:

- **Field sign, Sonoma:** 89,559 of 89,560 high hours with H1 > H2; 356 of 357 files at 100%, one at 99.49%; daily median gaps 2.2, 13.6, 38.2 and 74.3 ug/m3 in the 20–40, 40–80, 80–160 and >160 bins.
- **Field sign, Camp Fire:** 10,136 of 10,136 high hours; 45 of 45 files at 100%; daily median gaps 4.7, 13.3, 40.1 and 74.9 ug/m3.
- **Sonoma list:** 1,803 initially high; exchange 1,456 retained and 347 lost (323 joint, 24 one-sided); labels 728 retained; 728 label-error days at 55.5–89.1 ug/m3 (median 67.4).
- **Camp Fire list:** 294 initially high; exchange 272 retained and 22 lost (17 joint, 5 one-sided); labels 195 retained; 77 label-error days at 55.5–81.2 ug/m3 (median 66.3).
- **Trigger proxy (40 ug/m3):** 1 of 375 files flagged; 3 initially high days; implied 729 retained.
- **Endpoint decomposition:** Sonoma cells 728 / 728 / 0 / 347; Camp Fire 195 / 77 / 0 / 22.
- **File ambiguity:** Sonoma 229 of 264 device files, median 2 days, maximum 11, 66 files to half the width; Camp Fire 37 of 43 device files, median 2, maximum 4, 12 files to half.
- **Bootstrap:** Sonoma width 665–795 days; Camp Fire width 62–92 days (10,000 replicates, seed 20261201).

## Reproducibility notes

- The `analysis/` scripts operate on the frozen `network_daily.csv` or the hashed Camp Fire archive and write aggregate JSON/CSV only.
- `upstream/analyse_fixed_fields.py` is a provenance record. It reads the original project layout (`aqi_reanalysis/run1`, historical input hashes) and is not required to run the analysis scripts.
- `field_sign_2018.py` and `campfire_list_concentrations.py` import `analyse.py` from `CAMP_ARCHIVE`; copy `upstream/analyse_2018.py` there as `analyse.py`.
- The bootstrap describes sampling precision of the endpoint estimates; it does not widen or narrow the identification bounds.
- The trigger proxy is evaluated at hourly resolution and cannot reproduce the producer's file list.
- Data remain under the licences of the source archives. Check those licences before redistributing derived row-level data.

## Licence

Code is released under the MIT License. See [LICENSE](LICENSE). Data remain under the licences of the source archives.

## Citation

If you use this code, please cite the article above and this repository. A `CITATION.cff` file is provided. The version described here is release v1.1.0 (https://github.com/kzxttxs/purpleair-processing-bounds/releases/tag/v1.1.0), archived at Zenodo: https://doi.org/10.5281/zenodo.24728283 (v1.1.0, with all analysis scripts). The concept DOI https://doi.org/10.5281/zenodo.24724504 resolves to the latest archived version. The earlier v1.0.2 archive is at https://doi.org/10.5281/zenodo.24724505.
