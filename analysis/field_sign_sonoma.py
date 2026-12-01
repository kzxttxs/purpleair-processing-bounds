# -*- coding: utf-8 -*-
"""Field-sign diagnostic for the Sonoma 2020 hourly deposit.

At high concentrations the ATM-labelled field should be lower than the
CF=1-labelled field if the labels are faithful.  This script measures the
observed sign in the raw hourly files, by concentration bin and per device
file.  Aggregate output only.
"""
from pathlib import Path
import glob
import json
import os
import re

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
DATA = Path(os.environ.get("PURPLEAIR_DATA", HERE / "data"))
RAW = Path(os.environ.get("SONOMA_RAW", DATA / "sonoma/raw"))
DAILY = Path(os.environ.get("SONOMA_DAILY", DATA / "sonoma/network_daily.csv"))
OUT = HERE / "field_sign_sonoma.json"

START = pd.Timestamp("2020-08-01 00:00:00", tz="UTC")
END = pd.Timestamp("2020-11-07 00:00:00", tz="UTC")
BINS = [0, 5, 10, 20, 40, 80, 160, 1e9]


def load_file(path: Path):
    d = pd.read_csv(
        path,
        usecols=[
            "date (UTC)",
            "PM2.5 (ATM)",
            "PM2.5 (CF=1)",
        ],
    )
    d["t"] = pd.to_datetime(d["date (UTC)"], utc=True, errors="coerce")
    d = d[(d["t"] >= START) & (d["t"] < END)].copy()
    for c in ["PM2.5 (ATM)", "PM2.5 (CF=1)"]:
        d[c] = pd.to_numeric(d[c], errors="coerce")
    return d.dropna(subset=["PM2.5 (ATM)", "PM2.5 (CF=1)"])


def main():
    files = sorted(glob.glob(str(RAW / "PurpleAir_*.csv")))
    per_file = []
    hourly = []
    for p in files:
        path = Path(p)
        m = re.match(r"PurpleAir_(\d+)_", path.name)
        sid = int(m.group(1)) if m else -1
        d = load_file(path)
        if not len(d):
            per_file.append({"sid": sid, "high_hours": 0, "h1_gt_h2": 0,
                             "frac_h1_gt_h2": np.nan, "all_high_h1_gt_h2": False})
            continue
        a = d["PM2.5 (ATM)"].to_numpy()
        c = d["PM2.5 (CF=1)"].to_numpy()
        high = np.maximum(a, c) >= 40.0
        n_high = int(high.sum())
        gt = int((a[high] > c[high]).sum()) if n_high else 0
        per_file.append({
            "sid": sid,
            "high_hours": n_high,
            "h1_gt_h2": gt,
            "frac_h1_gt_h2": round(gt / n_high, 4) if n_high else np.nan,
            "all_high_h1_gt_h2": bool(n_high and gt == n_high),
        })
        lev = pd.cut(a, BINS)
        hourly.append(pd.DataFrame({"lev": lev, "gt": a > c, "diff": a - c}))

    pf = pd.DataFrame(per_file)
    pf.to_csv(HERE / "field_sign_sonoma_files.csv", index=False)
    h = pd.concat(hourly, ignore_index=True)
    by_lev = []
    for lev, z in h.groupby("lev", observed=True):
        by_lev.append({
            "level": str(lev),
            "hours": int(len(z)),
            "h1_gt_h2_pct": round(100 * float(z["gt"].mean()), 3),
            "median_diff": round(float(z["diff"].median()), 3),
        })

    d = pd.read_csv(DAILY)
    d["diff"] = d["H1"] - d["H2"]
    init = d[(d["H1"] >= 3) & (d["H2"] >= 3)].copy()
    daily_by_lev = []
    for lev, z in init.groupby(pd.cut(init["H1"], BINS), observed=True):
        daily_by_lev.append({
            "level": str(lev),
            "days": int(len(z)),
            "h1_gt_h2_pct": round(100 * float((z["diff"] > 0).mean()), 2),
            "median_diff": round(float(z["diff"].median()), 3),
        })

    files_high = pf[pf["high_hours"] > 0]
    out = {
        "raw_files": int(len(pf)),
        "files_with_high_hours": int(len(files_high)),
        "files_all_high_h1_gt_h2": int(files_high["all_high_h1_gt_h2"].sum()),
        "files_min_fraction": round(float(files_high["frac_h1_gt_h2"].min()), 4),
        "high_hours_total": int(files_high["high_hours"].sum()),
        "high_hours_h1_gt_h2": int(files_high["h1_gt_h2"].sum()),
        "high_hours_pct": round(100 * files_high["h1_gt_h2"].sum() / files_high["high_hours"].sum(), 3),
        "hourly_by_level": by_lev,
        "daily_initially_high": int(len(init)),
        "daily_initially_high_h1_gt_h2": int((init["diff"] > 0).sum()),
        "daily_initially_high_h1_lt_h2": int((init["diff"] < 0).sum()),
        "daily_initially_high_equal": int((init["diff"] == 0).sum()),
        "daily_by_level": daily_by_lev,
    }
    (OUT).write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
