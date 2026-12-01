# -*- coding: utf-8 -*-
"""File-level decomposition of processing ambiguity.

For each device file f, A_f = E_f symmetric-difference L_f.  Under a whole-file
assignment, the global processing-dependent set is the disjoint union of A_f,
so its size is the sum of |A_f|.  Outputs aggregate distributions and a
cumulative curve; no device identifiers are written.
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
SONOMA = Path(os.environ.get("SONOMA_DAILY", DATA / "sonoma/network_daily.csv"))
CAMP = Path(os.environ.get("CAMP_ARCHIVE", DATA / "camp_fire/external_replication_2018"))
OUT = HERE / "file_ambiguity.json"
CURVE = HERE / "file_ambiguity_curve.csv"
G = "Camp_CA"


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def summarize(name, counts, total_expected):
    s = pd.Series(counts, dtype=int).sort_values(ascending=False)
    assert int(s.sum()) == total_expected, (name, int(s.sum()), total_expected)
    cum = s.cumsum()
    total = int(s.sum())
    first50 = int((cum < total / 2).sum() + 1)
    bins = {
        "0": int((s == 0).sum()),
        "1": int((s == 1).sum()),
        "2": int((s == 2).sum()),
        "3-5": int(((s >= 3) & (s <= 5)).sum()),
        "6-10": int(((s >= 6) & (s <= 10)).sum()),
        "11+": int((s >= 11).sum()),
    }
    curve = [[int(i + 1), int(v), round(100 * v / total, 3)] for i, v in enumerate(cum)]
    return {
        "files_initial": int(len(s)),
        "files_ambiguous": int((s > 0).sum()),
        "ambiguous_days": total,
        "median": float(s.median()),
        "max": int(s.max()),
        "top10_days": int(s.head(10).sum()),
        "top10_share_pct": round(100 * s.head(10).sum() / total, 2),
        "files_for_50pct": first50,
        "bins": bins,
    }, curve


def sonoma():
    d = pd.read_csv(SONOMA, dtype={"sid": str})
    init = (d.era_H1 >= 3) & (d.era_H2 >= 3)
    e = (d.era_cf_H1 >= 3) & (d.era_atm_H2 >= 3)
    l = (d.era_atm_H1 >= 3) & (d.era_cf_H2 >= 3)
    x = d[init].copy()
    x["E"] = e[init].astype(int)
    x["L"] = l[init].astype(int)
    g = x.groupby("sid").agg(E=("E", "sum"), L=("L", "sum"))
    g["both"] = x[(x.E == 1) & (x.L == 1)].groupby("sid").size().reindex(g.index, fill_value=0)
    g["either"] = x[(x.E == 1) | (x.L == 1)].groupby("sid").size().reindex(g.index, fill_value=0)
    g["amb"] = g.either - g.both
    assert int(g.both.sum()) == 728 and int(g.either.sum()) == 1456 and int(g.amb.sum()) == 728
    stats, curve = summarize("sonoma", g.amb.tolist(), 728)
    return {"source": "network_daily.csv", "source_sha256": sha(SONOMA), **stats}, curve


def campfire():
    spec = importlib.util.spec_from_file_location("s17_primary", CAMP / "analyse.py")
    x = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(x)
    zone, start, end = x.WINDOW[G]
    cols = ["H1", "H2", "cf_H1", "atm_H2", "atm_H1", "cf_H2"]
    cuts = [121, 355, 555, 1505, 2505]

    @lru_cache(None)
    def day_length(label):
        day = date.fromisoformat(label)
        civil = lambda d: datetime.combine(d, time.min, ZoneInfo(zone)).astimezone(timezone.utc)
        return (civil(day + timedelta(days=1)) - civil(day)) // timedelta(hours=1)

    def vector(items):
        ab = {v["channel"]: x.hour(v, v["channel"], Counter()) for v in items}
        if any(t is None for t in ab.values()):
            return {}
        m = x.day_table(ab["A"], ab["B"], zone, start, end, False, Counter())
        ok = lambda a, c: a[(a[c + "n"] >= 27) & (a[c + "bins"] == 6)]
        z = ok(ab["A"], "A").join(ok(ab["B"], "B"), how="inner")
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

    rows = []
    for (region, unit), items in x.idx.items():
        if region != G or sorted(v["channel"] for v in items) != ["A", "B"]:
            continue
        for d, v in vector(items).items():
            n, aa, bb, ii, jj, ll, mm = v
            if n != day_length(d) or min(aa, bb) < 3:
                continue
            eb = (ii >= 3) and (jj >= 3)
            lb = (ll >= 3) and (mm >= 3)
            rows.append((unit, int(eb), int(lb)))
    df = pd.DataFrame(rows, columns=["unit", "E", "L"])
    g = df.groupby("unit").agg(E=("E", "sum"), L=("L", "sum"))
    g["both"] = df[(df.E == 1) & (df.L == 1)].groupby("unit").size().reindex(g.index, fill_value=0)
    g["either"] = df[(df.E == 1) | (df.L == 1)].groupby("unit").size().reindex(g.index, fill_value=0)
    g["amb"] = g.either - g.both
    assert int(g.both.sum()) == 195 and int(g.either.sum()) == 272 and int(g.amb.sum()) == 77
    stats, curve = summarize("camp_fire", g.amb.tolist(), 77)
    return {"source": "external_replication_2018 hashed raw archive", **stats}, curve


def main():
    s, sc = sonoma()
    c, cc = campfire()
    out = {
        "definition": "A_f = E_f symmetric difference L_f; D = disjoint union of A_f",
        "note": "Aggregate file-level distribution only; no device identifiers.",
        "sonoma": s,
        "camp_fire": c,
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", "utf-8")
    rows = []
    for name, curve, n in [("sonoma", sc, s["files_initial"]), ("camp_fire", cc, c["files_initial"])]:
        for rank, days, share in curve:
            rows.append([name, rank, days, share, n, round(rank / n, 6)])
    pd.DataFrame(rows, columns=["archive", "rank", "cum_days", "cum_share_pct", "files_total", "file_fraction"]).to_csv(
        CURVE, index=False
    )
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
