# Supplementary outputs

These files mirror the extended supplementary tables and the four-panel Figure 2 in the manuscript. They are derived aggregates; no raw observations or device coordinates are included.

| File | Corresponds to | Content |
|---|---|---|
| `B11_india_field_check.csv` | Table B11 | Daily-mean field disagreement, high-day counts and ALT ratios at Delhi, Hamirpur and Bangalore |
| `B12_threshold_sensitivity.csv` | Table B12 | Sonoma decomposition at five high-day cutoffs (35.5–150.5 µg m⁻³) |
| `B13_archive_inventory.csv` | Table B13 | Archives and sites, periods, units, monitor-days, references and roles |
| `Figure_2_processing_robustness.pdf` | Figure 2 | Vector four-panel figure: file contribution, bootstrap intervals, verification curve and cutoff sensitivity |
| `Figure_2_processing_robustness.png` | Figure 2 | 300-dpi raster version of the same figure |

## B11 source data

The three-site India check uses the public archive of Campmier et al. (2023), *Atmospheric Measurement Techniques*, 16, 4357–4374, https://doi.org/10.5194/amt-16-4357-2023. The hourly data are available at https://doi.org/10.6078/D1RQ70. We formed local daily means with at least 18 hourly records, classified both PurpleAir fields on the six-category scale, and counted days at or above 55.5 µg m⁻³. ALT is reported as the ratio to the ATM-labelled field. These sites are a descriptive external check; they do not enter the Sonoma or Camp Fire bounds.

## B12 and Figure 2 source data

B12 and Figure 2 panels A–D are computed from the frozen Sonoma device-day table (`network_daily.csv`, SHA-256 `44dfcaf8f0b1d8c17b7c038580700463524727b5f9770de3c6ff6eaf89758c85`) and the Camp Fire analysis outputs. The scripts in `analysis/` reproduce the underlying counts. The vector figure is generated independently of the manuscript document.

## Licence

These derived tables and figures follow the code licence (MIT). The source observations remain under the licences of their archives.
