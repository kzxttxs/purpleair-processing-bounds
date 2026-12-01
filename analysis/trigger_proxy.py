# -*- coding: utf-8 -*-
"""Hourly proxy for the producer's whole-file field-exchange rule.

The producer's notebook exchanges the ATM and CF=1 fields for a whole device
file when a channel-A CF=1 reading exceeds both 40 ug/m3 and the corresponding
ATM reading.  The exact trigger is evaluated on subhourly readings that the
hourly deposit does not retain.  This script applies the documented rule to the
hourly channel-A series as a transparent proxy and reports:

  * which device files would be flagged,
  * the list implied by "flagged files use exchange, unflagged use labels",
  * how that implied list compares with the sharp count bounds.

Outputs are aggregate/per-file summaries only; no raw observations are written.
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
OUT = HERE

# Study window used in the manuscript: 1 August - 6 November 2020 (UTC).
START = pd.Timestamp("2020-08-01 00:00:00", tz="UTC")
END = pd.Timestamp("2020-11-07 00:00:00", tz="UTC")


def load_file(path: Path):
    d = pd.read_csv(
        path,
        usecols=[
            "date (UTC)",
            "PM2.5 (ATM)",
            "PM2.5 (CF=1)",
            "PM2.5_b (ATM)",
            "PM2.5_b (CF=1)",
        ],
    )
    d["t"] = pd.to_datetime(d["date (UTC)"], utc=True, errors="coerce")
    d = d[(d["t"] >= START) & (d["t"] < END)].copy()
    for c in ["PM2.5 (ATM)", "PM2.5 (CF=1)"]:
        d[c] = pd.to_numeric(d[c], errors="coerce")
    return d


def file_summary(path: Path):
    m = re.match(r"PurpleAir_(\d+)_", path.name)
    sid = int(m.group(1)) if m else -1
    d = load_file(path)
    atm = d["PM2.5 (ATM)"].to_numpy()
    cf1 = d["PM2.5 (CF=1)"].to_numpy()
    ok = np.isfinite(atm) & np.isfinite(cf1)
    n = int(ok.sum())
    if n == 0:
        return {
            "sid": sid,
            "file": path.name,
            "n_hours": 0,
            "max_cf1": np.nan,
            "max_atm": np.nan,
            "max_excess": np.nan,
            "trigger_hours_40": 0,
            "trigger_any_40": False,
            "trigger_any_30": False,
            "trigger_any_50": False,
            "trigger_any_60": False,
        }
    a = atm[ok]
    c = cf1[ok]
    trig = (c > 40.0) & (c > a)
    return {
        "sid": sid,
        "file": path.name,
        "n_hours": n,
        "max_cf1": round(float(np.nanmax(c)), 3),
        "max_atm": round(float(np.nanmax(a)), 3),
        "max_excess": round(float(np.nanmax(c - a)), 3),
        "trigger_hours_40": int(trig.sum()),
        "trigger_any_40": bool(trig.any()),
        "trigger_any_30": bool(((c > 30.0) & (c > a)).any()),
        "trigger_any_50": bool(((c > 50.0) & (c > a)).any()),
        "trigger_any_60": bool(((c > 60.0) & (c > a)).any()),
    }


def main():
    files = sorted(glob.glob(str(RAW / "PurpleAir_*.csv")))
    rows = [file_summary(Path(p)) for p in files]
    f = pd.DataFrame(rows).sort_values("sid").reset_index(drop=True)
    f.to_csv(OUT / "trigger_proxy_files.csv", index=False)

    d = pd.read_csv(DAILY)
    d["day"] = pd.to_datetime(d["day"])
    raw_both = (d["era_H1"] >= 3) & (d["era_H2"] >= 3)
    ex_both = (d["era_cf_H1"] >= 3) & (d["era_atm_H2"] >= 3)
    lb_both = (d["era_atm_H1"] >= 3) & (d["era_cf_H2"] >= 3)
    d = d.assign(raw_both=raw_both, ex_both=ex_both, lb_both=lb_both)

    flag_cols = {
        "threshold_30": "trigger_any_30",
        "threshold_40": "trigger_any_40",
        "threshold_50": "trigger_any_50",
        "threshold_60": "trigger_any_60",
    }
    summary = {
        "raw_files": int(len(f)),
        "daily_sids": int(d["sid"].nunique()),
        "daily_rows": int(len(d)),
        "initial_both": int(raw_both.sum()),
        "bound_low": int((raw_both & lb_both).sum()),
        "bound_high": int((raw_both & ex_both).sum()),
        "sensitivity": {},
    }

    for label, col in flag_cols.items():
        flag = f.set_index("sid")[col]
        d["flag"] = d["sid"].map(flag).fillna(False).astype(bool)
        # Only initially high days enter the list analysis.
        base = d[d["raw_both"]].copy()
        base["implied_both"] = np.where(base["flag"], base["ex_both"], base["lb_both"])
        implied_ret = int(base["implied_both"].sum())
        implied_lost = int(len(base) - implied_ret)
        flagged_files = int(base.loc[base["flag"], "sid"].nunique())
        unflagged_files = int(base.loc[~base["flag"], "sid"].nunique())
        summary["sensitivity"][label] = {
            "flagged_files_all": int(f[col].sum()),
            "flagged_files_with_initial_high": flagged_files,
            "unflagged_files_with_initial_high": unflagged_files,
            "initial_high_in_flagged_files": int(base["flag"].sum()),
            "initial_high_in_unflagged_files": int((~base["flag"]).sum()),
            "implied_retained": implied_ret,
            "implied_lost": implied_lost,
            "implied_retained_pct": round(100 * implied_ret / len(base), 2),
            "implied_lost_pct": round(100 * implied_lost / len(base), 2),
            "distance_to_low": int(implied_ret - (raw_both & lb_both).sum()),
            "distance_to_high": int((raw_both & ex_both).sum() - implied_ret),
        }

    # Primary proxy: 40 ug/m3, hourly.
    d["flag"] = d["sid"].map(f.set_index("sid")["trigger_any_40"]).fillna(False).astype(bool)
    base = d[d["raw_both"]].copy()
    base["implied_both"] = np.where(base["flag"], base["ex_both"], base["lb_both"])
    # Per-file contribution among the initially high files.
    per_file = (
        base.groupby("sid")
        .agg(
            initial_high=("raw_both", "size"),
            ex_both=("ex_both", "sum"),
            lb_both=("lb_both", "sum"),
            implied_both=("implied_both", "sum"),
            flag=("flag", "first"),
        )
        .reset_index()
    )
    per_file["ambiguous"] = per_file["ex_both"] - per_file["lb_both"]
    per_file.to_csv(OUT / "trigger_proxy_implied_files.csv", index=False)

    summary["primary"] = {
        "threshold": 40,
        "resolution": "hourly channel-A",
        "flagged_files_all": int(f["trigger_any_40"].sum()),
        "flagged_share_all_pct": round(100 * f["trigger_any_40"].mean(), 2),
        "flagged_files_with_initial_high": int(per_file.loc[per_file["flag"], "sid"].nunique()),
        "initial_high_files": int(len(per_file)),
        "initial_high_in_flagged_files": int(per_file.loc[per_file["flag"], "initial_high"].sum()),
        "initial_high_in_unflagged_files": int(per_file.loc[~per_file["flag"], "initial_high"].sum()),
        "implied_retained": int(per_file["implied_both"].sum()),
        "implied_lost": int(per_file["initial_high"].sum() - per_file["implied_both"].sum()),
        "ambiguous_days_total": int(per_file["ambiguous"].sum()),
        "ambiguous_days_in_flagged_files": int(per_file.loc[per_file["flag"], "ambiguous"].sum()),
        "ambiguous_days_in_unflagged_files": int(per_file.loc[~per_file["flag"], "ambiguous"].sum()),
        "bounds": [int((raw_both & lb_both).sum()), int((raw_both & ex_both).sum())],
        "note": "Flagged files use exchange; unflagged files use label-following. This is an hourly proxy, not the producer's exact subhourly trigger.",
    }
    (OUT / "trigger_proxy_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary["primary"], ensure_ascii=False, indent=2))
    print(json.dumps(summary["sensitivity"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
