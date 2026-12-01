# -*- coding: utf-8 -*-
"""R48.3 analysis: general K-scheme bounds, verification value, cluster bootstrap.

The empirical case is K=2.  The general result is checked on a synthetic
three-file, three-scheme example to show that the set bounds C and P are
conservative for K>2 while the per-file count bounds are sharp.
"""
from pathlib import Path
import os
from collections import Counter
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo
from functools import lru_cache
import hashlib, importlib.util, json
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
DATA = Path(os.environ.get("PURPLEAIR_DATA", HERE / "data"))
SONOMA = Path(os.environ.get("SONOMA_DAILY", DATA / "sonoma/network_daily.csv"))
CAMP = Path(os.environ.get("CAMP_ARCHIVE", DATA / "camp_fire/external_replication_2018"))
OUT = HERE / "k_scheme.json"
CURVE = HERE / "verification_curve.csv"
G = "Camp_CA"


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def sonoma_files():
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
    assert int(g.L.sum()) == 728 and int(g.E.sum()) == 1456 and int(g.amb.sum()) == 728
    return g


def campfire_files():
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
    assert int(g.L.sum()) == 195 and int(g.E.sum()) == 272 and int(g.amb.sum()) == 77
    return g


def topk(g, ks):
    s = g.amb.sort_values(ascending=False).to_numpy()
    total = int(s.sum())
    cum = np.cumsum(s)
    return [
        {"k": k, "removed": int(cum[k - 1]), "remaining_width": int(total - cum[k - 1]),
         "share_removed_pct": round(100 * cum[k - 1] / total, 2)}
        for k in ks
    ]


def bootstrap(g, reps=10000, seed=20261201):
    rng = np.random.default_rng(seed)
    lo = g.L.to_numpy(dtype=float)
    hi = g.E.to_numpy(dtype=float)
    n = len(g)
    idx = rng.integers(0, n, size=(reps, n))
    lows = lo[idx].sum(axis=1)
    highs = hi[idx].sum(axis=1)
    widths = highs - lows
    pct = lambda v: [round(float(x), 1) for x in np.percentile(v, [2.5, 97.5])]
    return {
        "files": int(n),
        "reps": int(reps),
        "lower": {"estimate": int(lo.sum()), "ci95": pct(lows),
                  "mean": round(float(lows.mean()), 1), "sd": round(float(lows.std(ddof=1)), 1)},
        "upper": {"estimate": int(hi.sum()), "ci95": pct(highs),
                  "mean": round(float(highs.mean()), 1), "sd": round(float(highs.std(ddof=1)), 1)},
        "width": {"estimate": int(hi.sum() - lo.sum()), "ci95": pct(widths),
                  "mean": round(float(widths.mean()), 1), "sd": round(float(widths.std(ddof=1)), 1)},
    }


def k3_check():
    """Synthetic check: C and P are conservative for K>2; per-file bounds are sharp."""
    files = [{"a", "b"}, {"c", "d"}]
    schemes = [{"a", "c"}, {"b", "d"}, {"a", "b", "c", "d"}]
    per_file = [[s & f for s in schemes] for f in files]
    lo = sum(min(len(x) for x in pf) for pf in per_file)
    hi = sum(max(len(x) for x in pf) for pf in per_file)
    C = set.intersection(*schemes)
    P = set.union(*schemes)
    return {"lower_sharp": lo, "upper_sharp": hi, "C_size": len(C), "P_size": len(P),
            "note": "sharp count interval is [2,4]; set bounds are [0,4]"}


def main():
    s = sonoma_files()
    c = campfire_files()
    out = {
        "definition": "For schemes k=1..K, L_k(f) is the set retained in file f; an assignment chooses one scheme per file.",
        "sharp_count_bounds": "sum_f min_k |L_k(f)| <= |L(s)| <= sum_f max_k |L_k(f)|",
        "source_sha256": sha(SONOMA),
        "sonoma": {
            "files": int(len(s)),
            "sum_min": int(s.L.sum()),
            "sum_max": int(s.E.sum()),
            "topk": topk(s, [10, 25, 50, 66]),
            "bootstrap": bootstrap(s),
        },
        "camp_fire": {
            "files": int(len(c)),
            "sum_min": int(c.L.sum()),
            "sum_max": int(c.E.sum()),
            "topk": topk(c, [5, 10, 12]),
            "bootstrap": bootstrap(c),
        },
        "k3_check": k3_check(),
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", "utf-8")

    rows = []
    for name, g, ks in [("sonoma", s, [10, 25, 50, 66]), ("camp_fire", c, [5, 10, 12])]:
        srt = g.amb.sort_values(ascending=False).to_numpy()
        cum = np.cumsum(srt)
        for k in range(1, len(srt) + 1):
            rows.append([name, k, int(cum[k - 1]), round(100 * cum[k - 1] / int(cum[-1]), 3)])
    pd.DataFrame(rows, columns=["archive", "k", "removed_days", "share_removed_pct"]).to_csv(CURVE, index=False)
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
