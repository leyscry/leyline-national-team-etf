# LEYLINE · National-team ETF flow

Daily net subscription of the broad-base ETFs the Chinese "national team"
(Central Huijin) is associated with, computed from share outstanding.

This repo is the **data engine** for the `national-team ETF` panel in
`liquidity_radar.py` (see `leyscry/Forbidden-Scroll`). It is a rewrite of the
pipeline from `wwww1998/national-team-etf-flow` — the share-fetch logic,
two-market session sync and stale-snapshot guards are kept; the 1.5 MB
self-contained report, the broad-market extension and the image screenshot
step are dropped, because the radar only needs a small JSON feed.

## What comes out

| File | Contents |
|---|---|
| `radar_feed.json` | 8 KB: 260 sessions of daily net flow (亿元), cumulative series and a per-index breakdown. This is what the radar reads. |
| `_etf_shares_cache.json` | Share outstanding cache, ~5 years, so a fresh checkout starts with history instead of rebuilding it. |
| `_kline_cache.json` | Index kline cache. |
| `国家队ETF每日净买入卖出报表.html` | The full report. Built every run, **not committed** (see `.gitignore`). |

Net flow = (shares today − shares previous session) × unit NAV. Positive means
net creation, negative means net redemption. It is an estimate from share
counts, not an intraday money-flow tape.

## How the session date is chosen

`refresh.py` advances the data date only when **both** the Shanghai and
Shenzhen markets have shares for that day (`sync_day_of`). A half-populated
session is worse than a late one: it turns into a fake one-day flow for every
missing fund. Two extra guards:

- Shanghai shares are often rate-limited from cloud runners, so the latest
  session is topped up from the Eastmoney `f84` realtime snapshot — but only
  when the value differs from the previous session. An unchanged snapshot is a
  stale value, and injecting it would fabricate a session.
- Holidays are skipped via the Sina trading calendar, so no phantom rows land
  in the kline chart.

## Schedule

Four cron slots per day (Beijing): 07:45, 09:00, 16:00, 23:00. The exchange
publishes next-day shares in the morning window, which is why the two early
slots exist.

## Caveats

The basket is 35 broad-base ETFs (23 in the Huijin basket plus the rescue-era
names). **The basket is not Huijin's actual holding** — it can only show the
overall subscription direction of broad-base ETFs, not prove who bought.

Data is T+1: the panel inside the radar lags one session behind the US
liquidity layers, which is exactly why it is displayed as a separate panel and
never folded into the radar verdict.
