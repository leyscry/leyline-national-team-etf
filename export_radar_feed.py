#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Extract a compact feed for LEYLINE's liquidity radar from the generated report.

The report is a ~1.5 MB self-contained page: ECharts plus every number inlined
as JS literals. The radar only needs the aggregate net-buy series and a per
index breakdown, so this pulls the literals out of the freshly built HTML and
writes a ~15 KB radar_feed.json. Standard library only, no network.

Run it right after refresh.py in the workflow; if the report is missing or the
literals change shape it exits non-zero so the step is visibly broken instead
of silently feeding stale numbers downstream.
"""

import json
import re
from pathlib import Path

SRC = Path("国家队ETF每日净买入卖出报表.html")
OUT = Path("radar_feed.json")
KEEP = 260          # trading days handed to the radar (~1 year)


def grab(html, name):
    """Read one `var NAME=[...];` literal out of the page."""
    m = re.search(name + r"\s*=\s*(\[[\s\S]*?\]);", html)
    if not m:
        raise SystemExit("export_radar_feed: missing JS literal %s" % name)
    return json.loads(m.group(1))


def windows(series, i):
    def s(n):
        return round(sum(series[max(0, i - n + 1):i + 1]), 2)
    return {"last": round(series[i], 2), "w5": s(5), "m21": s(21)}


def main():
    if not SRC.exists():
        raise SystemExit("export_radar_feed: %s not found" % SRC)

    html = SRC.read_text(encoding="utf-8", errors="replace")
    dates = grab(html, "DATA_D")
    rows = grab(html, "IDX_Q")
    names = grab(html, "IDX_NAMES")

    n = len(dates)
    if len(rows) != len(names) or any(len(r) != n for r in rows):
        raise SystemExit("export_radar_feed: series length mismatch")

    total = rows[0]                      # 中证全指行即 35 只合计
    i = n - 1

    by_index = {nm: windows(r, i) for nm, r in zip(names[1:], rows[1:])}
    by_index = dict(sorted(by_index.items(),
                           key=lambda kv: -abs(kv[1]["m21"])))

    keep = min(KEEP, n)
    run = float(sum(total[:n - keep]))
    cum = []
    for v in total[n - keep:]:
        run += v
        cum.append(round(run, 2))

    day = re.search(r"数据日\s*<b>(\d{8})</b>", html)
    upd = re.search(r"数据抓取时间[^<]*<b>([^<]+)</b>", html)
    basket = re.search(r"篮子\s*共\s*<b>(\d+)</b>", html)

    asof = (f"{day.group(1)[:4]}-{day.group(1)[4:6]}-{day.group(1)[6:]}"
            if day else dates[-1])

    feed = {
        "asof": asof,
        "updated": upd.group(1).strip() if upd else "",
        "unit": "亿元",
        "basket": int(basket.group(1)) if basket else None,
        "source": "leyscry/national-team-etf-flow (fork of wwww1998)",
        "n": n,
        "dates": dates[n - keep:],
        "total": total[n - keep:],
        "cum": cum,
        "tot": windows(total, i),
        "by_index": by_index,
    }

    OUT.write_text(json.dumps(feed, ensure_ascii=False,
                              separators=(",", ":")), encoding="utf-8")
    print("radar_feed asof=%s total=%s basket=%s bytes=%d"
          % (asof, feed["tot"], feed["basket"], OUT.stat().st_size))


if __name__ == "__main__":
    main()
