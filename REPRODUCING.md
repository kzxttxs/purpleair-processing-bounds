# Reproducing the reported results

This note maps each script to the manuscript items it supports. The scripts write aggregate JSON/CSV files; they do not write row-level data.

## 1. Field-sign diagnostic, Sonoma

```bash
python analysis/field_sign_sonoma.py
```

Reads the original root-level CSVs in `SONOMA_RAW` and the frozen daily table. Writes `analysis/field_sign_sonoma.json` and `analysis/field_sign_sonoma_files.csv`.

Expected: 89,560 high hours, 89,559 with H1 > H2; 357 files with high hours, 356 at 100%, one at 99.49%; daily medians 2.2, 13.6, 38.2 and 74.3 ug/m3 in the 20–40, 40–80, 80–160 and >160 bins. Supports Table 1, Figure 1 and B14.

## 2. Field-sign diagnostic, Camp Fire

```bash
python analysis/field_sign_2018.py
```

Imports `analyse.py` from `CAMP_ARCHIVE` and writes `analysis/field_sign_2018.json`.

Expected: 10,136 high hours, all with H1 > H2; 45 files, all at 100%; 819 days with both daily means at or above 3 ug/m3 (733 H1 > H2, 0 H1 < H2, 86 ties). Supports Table 1, Figure 1 and B14.

## 3. Sonoma list consequences

```bash
python analysis/sonoma_list_concentrations.py
```

Reads `network_daily.csv` and writes `analysis/sonoma_list_concentrations.json`.

Expected: 1,803 initially high; exchange 1,456 retained, 347 lost (323 joint, 24 one-sided); labels 728 retained, 1,075 lost; 728 label-error days at 55.5–89.1 ug/m3 (median 67.4). Supports Table 2, Table 3, Figure 2 and B15.

## 4. Camp Fire list consequences

```bash
python analysis/campfire_list_concentrations.py
```

Rebuilds the 294 complete days from the hashed archive and writes `analysis/campfire_list_concentrations.json`.

Expected: exchange 272 retained, 22 lost (17 joint, 5 one-sided); labels 195 retained, 99 lost; 77 label-error days at 55.5–81.2 ug/m3 (median 66.3). Supports Table 2, Table 3, Figure 2 and B15.

## 5. Producer trigger proxy

```bash
python analysis/trigger_proxy.py
```

Applies the documented whole-file rule to the hourly channel-A series and writes per-file and summary outputs.

Expected at 40 ug/m3: 1 of 375 files flagged, 3 initially high days, implied 729 retained; at 30: 2 files, 732 retained; at 50 and 60: none, 728. Supports B16.

## 6. Sonoma endpoint decomposition

```bash
python analysis/sonoma_robust.py
```

Reads `data/sonoma/network_daily.csv` (SHA-256 pinned). Asserts 17,849 monitor-days, 367 devices, 97 dates and 1,803 initially jointly high days, then writes `analysis/sonoma_robust.json`.

Expected cells:

| Cell | Days |
|---|---:|
| High under both assignments (certain) | 728 |
| High under exchange only | 728 |
| High under label-following only | 0 |
| High under neither (certain loss) | 347 |

Retained range 728–1,456; loss range 347–1,075.

## 7. Camp Fire endpoint decomposition

```bash
python analysis/campfire_robust.py
```

Reads the hashed Camp Fire archive at `data/camp_fire/external_replication_2018/` and writes `analysis/campfire_robust.json`.

Expected: 294 complete days; 195 certain, 77 exchange only, 0 label only, 22 certain losses; retained range 195–272; loss range 22–99.

## 8. File-level ambiguity

```bash
python analysis/file_ambiguity.py
```

Reads the same frozen inputs and writes `analysis/file_ambiguity.json` and `analysis/verification_curve.csv`.

Expected:

- Sonoma: 229 of 264 device files contribute at least one ambiguous day; median 2 days; maximum 11; 66 device files reach half of the 728 dependent days.
- Camp Fire: 37 of 43 device files; median 2; maximum 4; 12 device files reach half of the 77 dependent days.

Supports Table B8.

## 9. K-scheme, verification curve and bootstrap

```bash
python analysis/k_scheme.py
```

Writes `analysis/k_scheme.json`. It reports per-file minima and maxima, the top-k verification curve, a synthetic K=3 check, and a 10,000-replicate device-cluster bootstrap with seed 20261201.

Expected bootstrap intervals:

- Sonoma: lower endpoint 661–794; upper endpoint 1,342–1,568; width 665–795.
- Camp Fire: lower endpoint 157–232; upper endpoint 227–314; width 62–92.

Supports Table B9, Table B10 and §3.6.
