# -*- coding: utf-8 -*-
"""Field-sign diagnostic for the 2018 external archive.

The archive carries two PM2.5 fields per channel, labelled CF_ATM (channel 1)
and CF_1 (channel 2).  If the labels are faithful, the CF=1 field should exceed
the ATM field at high concentrations.  This script measures the observed sign
on complete local days and on high hourly readings, for the Camp Fire cohort.

Output: aggregate counts only, no device identifiers or row-level data.
"""
from pathlib import Path
import os
import importlib.util
import json
import numpy as np
import pandas as pd

W = Path(os.environ.get("CAMP_ARCHIVE", DATA / "camp_fire/external_replication_2018"))
OUT = Path(__file__).resolve().parent / "field_sign_2018.json"

spec = importlib.util.spec_from_file_location("a18", W / "analyse.py")
a18 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(a18)

G = "Camp_CA"
zone, start, end = a18.WINDOW[G]
pairs = [
    (k[1], ls)
    for k, ls in a18.idx.items()
    if k[0] == G and sorted(x["channel"] for x in ls) == ["A", "B"]
]

daily = []
hourly_parts = []
hourly_high = {"n": 0, "h1_gt_h2": 0, "files": 0, "files_all_high_h1_gt_h2": 0}
flow = __import__("collections").Counter()

for token, ls in pairs:
    ds = {x["channel"]: a18.hour(x, x["channel"], flow) for x in ls}
    if any(v is None for v in ds.values()):
        continue
    m = a18.day_table(ds["A"], ds["B"], zone, start, end, False, flow)
    if len(m):
        m = m.copy()
        m["unit"] = token
        daily.append(m[["H1", "H2", "unit"]])

    # Hourly channel-mean fields on shared valid hours.
    a, b = ds["A"], ds["B"]
    j = a.join(b, how="inner", lsuffix="_a", rsuffix="_b")
    if len(j) == 0:
        continue
    h1 = (j["A1"] + j["B1"]) / 2.0
    h2 = (j["A2"] + j["B2"]) / 2.0
    ok = np.isfinite(h1) & np.isfinite(h2)
    high = ok & (np.maximum(h1, h2) >= 40.0)
    hourly_parts.append(pd.DataFrame({
        "lev": pd.cut(h1[ok], [0, 5, 10, 20, 40, 80, 160, 1e9]),
        "gt": h1[ok] > h2[ok],
        "diff": h1[ok] - h2[ok],
    }))
    n_high = int(high.sum())
    if n_high:
        gt = int((h1[high] > h2[high]).sum())
        hourly_high["n"] += n_high
        hourly_high["h1_gt_h2"] += gt
        hourly_high["files"] += 1
        if gt == n_high:
            hourly_high["files_all_high_h1_gt_h2"] += 1

d = pd.concat(daily, ignore_index=True) if daily else pd.DataFrame()
d = d[np.isfinite(d["H1"]) & np.isfinite(d["H2"])]
init = d[(d["H1"] >= 3) & (d["H2"] >= 3)].copy()
init["diff"] = init["H1"] - init["H2"]

bins = [0, 5, 10, 20, 40, 80, 160, 1e9]
init["lev"] = pd.cut(init["H1"], bins)
by_lev = []
for lev, z in init.groupby("lev", observed=True):
    by_lev.append(
        {
            "level": str(lev),
            "n": int(len(z)),
            "h1_gt_h2_pct": round(100 * float((z["diff"] > 0).mean()), 2),
            "median_diff": round(float(z["diff"].median()), 3),
        }
    )

h = pd.concat(hourly_parts, ignore_index=True) if hourly_parts else pd.DataFrame()
hourly_by_lev = []
for lev, z in h.groupby("lev", observed=True):
    hourly_by_lev.append({
        "level": str(lev),
        "hours": int(len(z)),
        "h1_gt_h2_pct": round(100 * float(z["gt"].mean()), 3),
        "median_diff": round(float(z["diff"].median()), 3),
    })

out = {
    "cohort": G,
    "pairs": len(pairs),
    "days_all": int(len(d)),
    "initially_high": int(len(init)),
    "initially_high_h1_gt_h2": int((init["diff"] > 0).sum()),
    "initially_high_h1_lt_h2": int((init["diff"] < 0).sum()),
    "initially_high_equal": int((init["diff"] == 0).sum()),
    "initially_high_pct_h1_gt_h2": round(100 * float((init["diff"] > 0).mean()), 2),
    "median_diff": round(float(init["diff"].median()), 3),
    "by_level": by_lev,
    "hourly_by_level": hourly_by_lev,
    "hourly_high": {
        **hourly_high,
        "pct_h1_gt_h2": round(100 * hourly_high["h1_gt_h2"] / hourly_high["n"], 3)
        if hourly_high["n"]
        else None,
    },
}
OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(out, ensure_ascii=False, indent=2))
