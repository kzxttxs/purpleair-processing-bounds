# -*- coding: utf-8 -*-
"""Sonoma processing-robust list: exact 2x2 among initially jointly high days.

Reads the frozen device-day table (SHA-256 pinned) and writes aggregate counts only.
"""
from pathlib import Path
import os
import hashlib, json
import pandas as pd

HERE = Path(__file__).resolve().parent
DATA = Path(os.environ.get("PURPLEAIR_DATA", HERE / "data"))
TABLE = Path(os.environ.get("SONOMA_DAILY", DATA / "sonoma/network_daily.csv"))
EXPECTED_SHA = "44dfcaf8f0b1d8c17b7c038580700463524727b5f9770de3c6ff6eaf89758c85"
OUT = HERE / "sonoma_robust.json"

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    assert sha(TABLE) == EXPECTED_SHA, "frozen day table changed"
    d = pd.read_csv(TABLE)
    assert len(d) == 17849 and d.sid.nunique() == 367 and d.day.nunique() == 97
    raw_both = (d.era_H1 >= 3) & (d.era_H2 >= 3)
    ex_both = (d.era_cf_H1 >= 3) & (d.era_atm_H2 >= 3)
    lb_both = (d.era_atm_H1 >= 3) & (d.era_cf_H2 >= 3)
    assert int(raw_both.sum()) == 1803
    assert int(ex_both.sum()) == 1456
    assert int(lb_both.sum()) == 728
    cells = {
        "ex_both_lb_both": int((raw_both & ex_both & lb_both).sum()),
        "ex_both_lb_not": int((raw_both & ex_both & ~lb_both).sum()),
        "ex_not_lb_both": int((raw_both & ~ex_both & lb_both).sum()),
        "ex_not_lb_not": int((raw_both & ~ex_both & ~lb_both).sum()),
    }
    assert cells == {"ex_both_lb_both": 728, "ex_both_lb_not": 728,
                     "ex_not_lb_both": 0, "ex_not_lb_not": 347}, cells
    certain_high = cells["ex_both_lb_both"]
    ambiguous = cells["ex_both_lb_not"]
    certain_lost = cells["ex_not_lb_not"]
    result = {
        "source": "network_daily.csv",
        "source_sha256": sha(TABLE),
        "n": int(len(d)), "devices": int(d.sid.nunique()), "dates": int(d.day.nunique()),
        "initial_both": int(raw_both.sum()),
        "exchange_both": int(ex_both.sum()),
        "label_both": int(lb_both.sum()),
        "cells": cells,
        "certain_high": certain_high,
        "processing_dependent": ambiguous,
        "certain_lost": certain_lost,
        "list_bounds": [certain_high, certain_high + ambiguous],
        "loss_bounds": [certain_lost, certain_lost + ambiguous],
        "shares_pct": {
            "certain_high": round(100 * certain_high / int(raw_both.sum()), 2),
            "processing_dependent": round(100 * ambiguous / int(raw_both.sum()), 2),
            "certain_lost": round(100 * certain_lost / int(raw_both.sum()), 2),
        },
        "check_sum": certain_high + ambiguous + certain_lost,
    }
    assert result["check_sum"] == 1803
    assert result["list_bounds"] == [728, 1456]
    assert result["loss_bounds"] == [347, 1075]
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
