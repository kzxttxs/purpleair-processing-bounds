# -*- coding: utf-8 -*-
"""Sonoma list consequences and corrected concentrations under two assignments.

Reads the frozen device-day table (network_daily.csv) produced by the upstream
fixed-field workflow and records, for the 1,803 initially high days, how many
remain under exchange and under label-following, and the distribution of the
lower corrected field in each group.  Aggregate output only.
"""
from pathlib import Path
import json
import os

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
DATA = Path(os.environ.get("PURPLEAIR_DATA", HERE / "data"))
TABLE = Path(os.environ.get("SONOMA_DAILY", HERE.parents[1] / "EP_fixed_fields/run2/network_daily.csv"))
OUT = HERE / "sonoma_list_concentrations.json"

CUT = 55.5


def main():
    d = pd.read_csv(TABLE)
    raw = (d["H1"] >= CUT) & (d["H2"] >= CUT)
    b = d[raw].copy()
    ex = (b["cf_H1"] >= CUT) & (b["atm_H2"] >= CUT)
    lb = (b["atm_H1"] >= CUT) & (b["cf_H2"] >= CUT)
    b["mincorr"] = np.minimum(b["cf_H1"], b["atm_H2"])

    def desc(z):
        out = {"n": int(len(z))}
        for c in ["mincorr", "cf_H1", "atm_H2", "atm_H1", "cf_H2", "H1", "H2"]:
            out[c] = {
                "min": round(float(z[c].min()), 3),
                "median": round(float(z[c].median()), 3),
                "max": round(float(z[c].max()), 3),
            }
        return out

    certain = desc(b[ex & lb])
    error = desc(b[ex & ~lb])
    losses = desc(b[~ex])
    joint = desc(b[~ex & (b["cf_H1"] < CUT) & (b["atm_H2"] < CUT)])

    res = {
        "counts": {
            "initially_high": int(len(b)),
            "corrected_retained": int(ex.sum()),
            "label_retained": int(lb.sum()),
            "label_error": int((ex & ~lb).sum()),
            "true_losses": int((~ex).sum()),
            "joint_exits": int((~ex & (b["cf_H1"] < CUT) & (b["atm_H2"] < CUT)).sum()),
            "one_sided_exits": int((~ex & ~((b["cf_H1"] < CUT) & (b["atm_H2"] < CUT))).sum()),
            "label_losses": int((~lb).sum()),
        },
        "certain_retained": certain,
        "label_error": error,
        "true_losses": losses,
        "joint_exits": joint,
        "truncation": {
            "label_error_below_certain_min_pct": round(
                100 * float((b.loc[ex & ~lb, "mincorr"] < certain["mincorr"]["min"]).mean()), 2),
            "certain_above_label_error_max_pct": round(
                100 * float((b.loc[ex & lb, "mincorr"] > error["mincorr"]["max"]).mean()), 2),
            "label_error_share_of_corrected_pct": round(
                100 * float((ex & ~lb).sum() / ex.sum()), 2),
            "label_error_share_of_initial_pct": round(
                100 * float((ex & ~lb).sum() / len(b)), 2),
            "true_loss_share_initial_pct": round(100 * float((~ex).mean()), 2),
            "corrected_share_initial_pct": round(100 * float(ex.mean()), 2),
        },
        "corrected_percentiles": {
            str(q): round(float(np.percentile(b.loc[ex, "mincorr"], q)), 3)
            for q in (10, 25, 50, 75, 90, 95, 99)
        },
    }
    OUT.write_text(json.dumps(res, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(res["counts"], ensure_ascii=False))


if __name__ == "__main__":
    main()
