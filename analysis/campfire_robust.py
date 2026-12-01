# -*- coding: utf-8 -*-
"""Camp Fire complete-day processing-robust 2x2, rebuilt from the hashed raw archive.

Aggregate output only; no device identifiers, coordinates or row-level data.
"""
from pathlib import Path
import os
from collections import Counter
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo
from functools import lru_cache
import hashlib, importlib.util, json, sys
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
DATA = Path(os.environ.get("PURPLEAIR_DATA", HERE / "data"))
E = Path(os.environ.get("CAMP_ARCHIVE", DATA / "camp_fire/external_replication_2018"))
G = "Camp_CA"
OUT = HERE / "campfire_robust.json"

def h(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def load(name, f):
    spec = importlib.util.spec_from_file_location(name, f)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

x = load("s17_primary", E / "analyse.py")
zone, start, end = x.WINDOW[G]
cols = ["H1", "H2", "cf_H1", "atm_H2", "atm_H1", "cf_H2"]
cuts = [121, 355, 555, 1505, 2505]

@lru_cache(None)
def day_length(label):
    day = date.fromisoformat(label)
    civil = lambda d: datetime.combine(d, time.min, ZoneInfo(zone)).astimezone(timezone.utc)
    n = (civil(day + timedelta(days=1)) - civil(day)) // timedelta(hours=1)
    assert n == len(pd.date_range(pd.Timestamp(label), pd.Timestamp(label) + pd.DateOffset(days=1), tz=zone, freq="h", inclusive="left"))
    return n

def vector(items):
    ab = {v["channel"]: x.hour(v, v["channel"], Counter()) for v in items}
    if any(t is None for t in ab.values()):
        return {}
    m = x.day_table(ab["A"], ab["B"], zone, start, end, False, Counter())
    okhour = lambda a, c: a[(a[c + "n"] >= 27) & (a[c + "bins"] == 6)]
    z = okhour(ab["A"], "A").join(okhour(ab["B"], "B"), how="inner")
    assert z.index.is_unique
    z["day"] = z.index.tz_convert(zone).strftime("%Y-%m-%d")
    z = z[z.day.isin(m.index)].copy()
    for j in ("1", "2"):
        z["H" + j] = (z["A" + j] + z["B" + j]) / 2
    keep = z[["H1", "H2"]].max(axis=1).between(.3, 1500, inclusive="right")
    for j in ("1", "2"):
        keep &= (z["A" + j] - z["B" + j]).abs() <= np.maximum(5, .30 * z["H" + j])
    grp = z[keep].groupby("day")
    pd.testing.assert_frame_equal(grp[["H1", "H2"]].mean(), m[["H1", "H2"]], check_freq=False)
    lab = np.searchsorted(cuts, np.floor(np.round(10 * m[cols].to_numpy(), 9)), side="right")
    return {d: (int(n), *map(int, a)) for d, n, a in zip(m.index, grp.size().reindex(m.index), lab, strict=True)}

N = 0
B = 0
cells = {"ex_both_lb_both": 0, "ex_both_lb_not": 0, "ex_not_lb_both": 0, "ex_not_lb_not": 0}
joint_fall = 0
devices_B = set(); dates_B = set(); devices_F = set(); dates_F = set()
pairs = 0
for (region, unit), items in x.idx.items():
    if region != G or sorted(v["channel"] for v in items) != ["A", "B"]:
        continue
    a = vector(items)
    for d, v in a.items():
        n, aa, bb, ii, jj, ll, mm = v
        if n != day_length(d):
            continue
        N += 1
        if min(aa, bb) < 3:
            continue
        B += 1; devices_B.add(unit); dates_B.add(d)
        eb = (ii >= 3) and (jj >= 3)
        lb = (ll >= 3) and (mm >= 3)
        cells[("ex_both_" if eb else "ex_not_") + ("lb_both" if lb else "lb_not")] += 1
        if max(ii, jj) < 3:
            joint_fall += 1; devices_F.add(unit); dates_F.add(d)
    pairs += 1

assert pairs == 46, pairs
assert N == 708, N
assert B == 294, B
assert joint_fall == 17, joint_fall
assert cells["ex_not_lb_both"] == 0, cells
assert sum(cells.values()) == B
certain_high = cells["ex_both_lb_both"]
ambiguous = cells["ex_both_lb_not"]
certain_lost = cells["ex_not_lb_not"]
out = {
    "source": "external_replication_2018/inputs_private (hashed raw archive)",
    "region": G, "local_window": [start, end], "coverage": "complete local civil day",
    "pairs": pairs, "N": N, "initial_both": B,
    "cells": cells,
    "exchange_both": certain_high + ambiguous,
    "label_both": certain_high,
    "certain_high": certain_high,
    "processing_dependent": ambiguous,
    "certain_lost": certain_lost,
    "list_bounds": [certain_high, certain_high + ambiguous],
    "loss_bounds": [certain_lost, certain_lost + ambiguous],
    "joint_fall_exchange": joint_fall,
    "devices_initial_both": len(devices_B), "dates_initial_both": len(dates_B),
    "devices_joint_fall": len(devices_F), "dates_joint_fall": len(dates_F),
    "shares_pct": {
        "certain_high": round(100 * certain_high / B, 2),
        "processing_dependent": round(100 * ambiguous / B, 2),
        "certain_lost": round(100 * certain_lost / B, 2),
    },
    "software": {"python": sys.version.split()[0], "pandas": pd.__version__, "numpy": np.__version__},
}
assert certain_high + ambiguous + certain_lost == B
OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(out, ensure_ascii=False, indent=2))
