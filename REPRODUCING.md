# Reproducing the reported results

This note maps each script to the manuscript items it supports. The scripts write aggregate JSON/CSV files; they do not write row-level data.

## 1. Sonoma endpoint decomposition

```bash
python analysis/sonoma_robust.py
```

Reads `data/sonoma/network_daily.csv` (SHA-256 pinned). Asserts 17,849 monitor-days, 367 devices, 97 dates and 1,803 initially jointly high days, then writes `analysis/sonoma_robust.json`.

Expected cells:

| Cell | Days |
|---|---:|
| High under both assignments (certain) | 728 |
| High under exchange only (processing-dependent) | 728 |
| High under label-following only | 0 |
| High under neither (certain loss) | 347 |

Retained range 728–1,456; loss range 347–1,075. These counts support Table 4 and the endpoint counts discussed with Table 2.

## 2. Camp Fire endpoint decomposition

```bash
python analysis/campfire_robust.py
```

Reads the hashed Camp Fire archive at `data/camp_fire/external_replication_2018/` and writes `analysis/campfire_robust.json`.

Expected: 294 complete days; 195 certain, 77 processing-dependent, 0 label-only, 22 certain losses; retained range 195–272; loss range 22–99.

## 3. File-level ambiguity

```bash
python analysis/file_ambiguity.py
```

Reads the same frozen inputs and writes `analysis/file_ambiguity.json` and `analysis/verification_curve.csv`.

Expected:

- Sonoma: 229 of 264 device files contribute at least one ambiguous day; median 2 days; maximum 11; 66 device files reach half of the 728 dependent days.
- Camp Fire: 37 of 43 device files; median 2; maximum 4; 12 device files reach half of the 77 dependent days.

These results support Figure 2 and Table B8.

## 4. K-scheme, verification curve and bootstrap

```bash
python analysis/k_scheme.py
```

Writes `analysis/k_scheme.json`. It reports per-file minima and maxima, the top-k verification curve, a synthetic K=3 check, and a 10,000-replicate device-cluster bootstrap with seed 20261201.

Expected bootstrap intervals:

- Sonoma: lower endpoint 661–794; upper endpoint 1,342–1,568; width 665–795.
- Camp Fire: lower endpoint 157–232; upper endpoint 227–314; width 62–92.

These results support Table B10 and the budgeted-verification discussion in Section 4.7.

## Notes

- Run the scripts from the repository root, or use `run_all.sh` / `run_all.ps1`.
- `PURPLEAIR_DATA` must point to a directory laid out as described in `README.md`.
- The upstream script under `upstream/` is a provenance record; it is not needed for the four analysis scripts.
- Data are not redistributed. Download them from the source archives and observe their licences.
