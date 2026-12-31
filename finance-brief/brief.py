#!/usr/bin/env python3
"""Finance brief: FRED macro data + Finnhub quotes/news + AKShare A-shares.

Configuration is read from environment variables only:
    FRED_API_KEY     free key from https://fred.stlouisfed.org/docs/api/api_key.html
    FINNHUB_API_KEY  free key from https://finnhub.io/register
    BRIEF_TIMEZONE   optional, default "Asia/Shanghai"

AKShare is optional: if it is not installed, the A-share section is skipped.
Any section whose key is missing or whose request fails is skipped with a
note instead of aborting the whole brief.

Usage:
    FRED_API_KEY=... FINNHUB_API_KEY=... python3 brief.py [--out FILE]
"""
import argparse
import datetime
import json
import os
import sys
import urllib.parse
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

TZ = ZoneInfo(os.environ.get("BRIEF_TIMEZONE") or "Asia/Shanghai")

MACRO = [
    ("UNRATE", "美国失业率", "%"),
    ("CPIAUCSL", "美国 CPI 指数", ""),
    ("FEDFUNDS", "联邦基金有效利率", "%"),
    ("DGS10", "美国 10 年期国债收益率", "%"),
]
SYMBOLS = ["SPY", "QQQ", "AAPL", "NVDA"]
NEWS_SYMBOLS = ["AAPL", "NVDA"]


def get_json(url, params):
    full = url + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(full, headers={"User-Agent": "finance-brief/0.1"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def macro_lines(api_key):
    lines = []
    for series, label, unit in MACRO:
        data = get_json(
            "https://api.stlouisfed.org/fred/series/observations",
            {
                "series_id": series,
                "api_key": api_key,
                "file_type": "json",
                "sort_order": "desc",
                "limit": 2,
            },
        )
        obs = [o for o in data["observations"] if o["value"] != "."]
        latest, prev = obs[0], obs[1]
        lines.append(
            f"- {label}（{series}）：{latest['value']}{unit}"
            f"（{latest['date']}，前值 {prev['value']}{unit} / {prev['date']}）"
        )
    return lines


def quote_lines(api_key):
    lines = []
    stamp = None
    for sym in SYMBOLS:
        q = get_json(
            "https://finnhub.io/api/v1/quote",
            {"symbol": sym, "token": api_key},
        )
        stamp = q["t"]
        lines.append(
            f"- {sym}：{q['c']}（{q['d']:+.2f}，{q['dp']:+.2f}%），"
            f"区间 {q['l']}–{q['h']}"
        )
    if stamp:
        when = datetime.datetime.fromtimestamp(stamp, TZ)
        lines.append(
            f"- 行情时间戳：{when:%Y-%m-%d %H:%M}（{TZ}，"
            "周末为最近一个交易日收盘）"
        )
    return lines


def news_lines(api_key, per_symbol=2):
    """Latest company headlines via Finnhub; a failed symbol is skipped."""
    today = datetime.date.today()
    lines = []
    for sym in NEWS_SYMBOLS:
        try:
            items = sorted(
                get_json(
                    "https://finnhub.io/api/v1/company-news",
                    {
                        "symbol": sym,
                        "from": (today - datetime.timedelta(days=7)).isoformat(),
                        "to": today.isoformat(),
                        "token": api_key,
                    },
                ),
                key=lambda n: n["datetime"],
                reverse=True,
            )
        except Exception:
            continue
        seen = set()
        for item in items:
            if item["headline"] in seen:
                continue
            seen.add(item["headline"])
            when = datetime.datetime.fromtimestamp(item["datetime"], TZ)
            lines.append(
                f"- [{sym}] {item['headline']}"
                f"（{item['source']}，{when:%m-%d %H:%M}）"
            )
            if len(seen) >= per_symbol:
                break
    return lines or ["- 本期无公司新闻返回"]


def ashare_lines():
    import akshare as ak  # optional dependency

    df = ak.index_zh_daily_sina(symbol="sh000001")
    rows = df.tail(2).to_dict("records")
    prev, latest = rows[0], rows[1]
    close, prev_close = float(latest["close"]), float(prev["close"])
    pct = (close / prev_close - 1) * 100
    return [
        f"- 上证指数：{close:.2f}（{pct:+.2f}%），"
        f"{latest['date']}，区间 {float(latest['low']):.2f}–"
        f"{float(latest['high']):.2f}"
    ]


def section(title, fn):
    """Run one section; on failure, report the skip instead of crashing."""
    try:
        return [f"## {title}", *fn(), ""]
    except Exception as exc:  # noqa: BLE001 - brief must survive one bad source
        print(f"[{title} skipped: {exc}]", file=sys.stderr)
        return [f"## {title}", f"- 本节跳过（{type(exc).__name__}）", ""]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", help="write the brief to this file instead of stdout")
    args = ap.parse_args()

    fred_key = os.environ.get("FRED_API_KEY", "")
    finnhub_key = os.environ.get("FINNHUB_API_KEY", "")
    today = datetime.date.today().isoformat()

    parts = [
        f"# 财经简报（{today}）",
        "",
        "数据来源：FRED（美国宏观）+ Finnhub（美股报价与公司新闻）"
        "+ AKShare（A股）。",
        "",
    ]
    if fred_key:
        parts += section("美国宏观（FRED）", lambda: macro_lines(fred_key))
    else:
        parts += ["## 美国宏观（FRED）", "- 未设置 FRED_API_KEY，本节跳过", ""]
    if finnhub_key:
        parts += section("美股（Finnhub，最近交易日）", lambda: quote_lines(finnhub_key))
    else:
        parts += ["## 美股（Finnhub）", "- 未设置 FINNHUB_API_KEY，本节跳过", ""]
    parts += section("A股（AKShare）", ashare_lines)
    if finnhub_key:
        parts += section(
            "公司新闻（Finnhub，AAPL / NVDA 最新标题）",
            lambda: news_lines(finnhub_key),
        )
    parts.append("注：仅为数据汇总，不构成投资建议。周末/假日行情为最近交易日收盘价。")

    text = "\n".join(parts) + "\n"
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"written: {args.out}")
    else:
        print(text)


if __name__ == "__main__":
    main()
