# -*- coding: utf-8 -*-
"""Complete-day Camp Fire list consequences under the two assignments.

Rebuilds the 294 initially high complete days used in the manuscript and
records actual corrected concentrations for the certain-retained, label-error
and true-loss sets.  Aggregate output only.
"""
from pathlib import Path
import os
from collections import Counter
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo
from functools import lru_cache
import importlib.util
import json
import numpy as np
import pandas as pd

W = Path(os.environ.get("CAMP_ARCHIVE", DATA / "camp_fire/external_replication_2018"))
OUT = Path(__file__).resolve().parent / "campfire_list_concentrations.json"

spec = importlib.util.spec_from_file_location("a18", W / "analyse.py")
x = importlib.util.module_from_spec(spec)
spec.loader.exec_module(x)

G = "Camp_CA"
zone, start, end = x.WINDOW[G]
cols = ["H1", "H2", "cf_H1", "atm_H2", "atm_H1", "cf_H2"]
cuts = [121, 355, 555, 1505, 2505]


@lru_cache(None)
def day_length(label):
    day = date.fromisoformat(label)
    civil = lambda d: datetime.combine(d, time.min, ZoneInfo(zone)).astimezone(timezone.utc)
    n = (civil(day + timedelta(days=1)) - civil(day)) // timedelta(hours=1)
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
    lab = np.searchsorted(cuts, np.floor(np.round(10 * m[cols].to_numpy(), 9)), side="right")
    return {d: (int(n), m.loc[d, cols].to_dict(), tuple(map(int, a)))
            for d, n, a in zip(m.index, grp.size().reindex(m.index), lab, strict=True)}


rows = []
for (region, unit), items in x.idx.items():
    if region != G or sorted(v["channel"] for v in items) != ["A", "B"]:
        continue
    for d, v in vector(items).items():
        n, val, cats = v
        if n != day_length(d):
            continue
        h1c, h2c, cfh1, atmh2, atmh1, cfh2 = cats
        if min(h1c, h2c) < 3:
            continue
        rows.append({
            "day": d,
            "H1": val["H1"], "H2": val["H2"],
            "cf_H1": val["cf_H1"], "atm_H2": val["atm_H2"],
            "atm_H1": val["atm_H1"], "cf_H2": val["cf_H2"],
            "ex": (cfh1 >= 3) and (atmh2 >= 3),
            "lb": (atmh1 >= 3) and (cfh2 >= 3),
            "joint_exit_ex": (cfh1 < 3) and (atmh2 < 3),
            "one_ex": (cfh1 < 3) ^ (atmh2 < 3),
            "joint_exit_lb": (atmh1 < 3) and (cfh2 < 3),
            "one_lb": (atmh1 < 3) ^ (cfh2 < 3),
        })

d = pd.DataFrame(rows)
assert len(d) == 294, len(d)
assert (d.ex & d.lb).sum() == 195
assert (d.ex & ~d.lb).sum() == 77
assert (~d.ex).sum() == 22
assert d.joint_exit_ex.sum() == 17
assert (d.ex & ~d.lb & d.lb).sum() == 0


def desc(z, name):
    out = {"n": int(len(z))}
    z = z.copy()
    z["mincorr"] = z[["cf_H1", "atm_H2"]].min(axis=1)
    for c in ["mincorr", "cf_H1", "atm_H2", "atm_H1", "cf_H2", "H1", "H2"]:
        out[c] = {
            "min": round(float(z[c].min()), 3),
            "median": round(float(z[c].median()), 3),
            "max": round(float(z[c].max()), 3),
        }
    return {name: out}


res = {}
res.update(desc(d[d.ex & d.lb], "certain_retained"))
res.update(desc(d[d.ex & ~d.lb], "label_error"))
res.update(desc(d[~d.ex], "true_losses"))
res.update(desc(d[d.joint_exit_ex], "joint_exits"))
res["counts"] = {
    "initially_high": int(len(d)),
    "corrected_retained": int(d.ex.sum()),
    "label_retained": int(d.lb.sum()),
    "label_error": int((d.ex & ~d.lb).sum()),
    "true_losses": int((~d.ex).sum()),
    "joint_exits": int(d.joint_exit_ex.sum()),
    "one_sided_exits": int(d.one_ex.sum()),
    "joint_exits_labels": int(d.joint_exit_lb.sum()),
    "one_sided_exits_labels": int(d.one_lb.sum()),
}
res["hourly_sign"] = {"note": "see field_sign_2018.json"}
OUT.write_text(json.dumps(res, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(res, ensure_ascii=False, indent=2))
