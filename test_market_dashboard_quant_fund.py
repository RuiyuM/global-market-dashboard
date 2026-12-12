#!/usr/bin/env python3
"""Tests for the quiet quant-fund section."""

from __future__ import annotations

import re
from xml.etree import ElementTree

import pytest

from market_dashboard import (
    public_market_snapshot,
    render_html,
    render_quant_curve,
    render_quant_fund_page,
)


def quant_snapshot() -> dict:
    return {
        "generated_at": "2026-06-26T00:00:00",
        "futures": {
            "label": "期货",
            "status": "ok",
            "base_configured": True,
            "points": [
                {"date": "2026-04-01", "pct": 0.0},
                {"date": "2026-04-02", "pct": 2.0},
                {"date": "2026-04-03", "pct": 1.0},
            ],
        },
        "options": {
            "label": "期权一",
            "status": "ok",
            "base_configured": True,
            "points": [
                {"date": "2026-04-01", "pct": 0.0},
                {"date": "2026-04-02", "pct": -1.0},
                {"date": "2026-04-03", "pct": 3.0},
            ],
        },
        "options_2": {
            "label": "期权二",
            "status": "ok",
            "points": [
                {"date": "2026-08-21", "pct": 12.2},
                {"date": "2026-08-22", "pct": 12.4},
                {"date": "2026-08-23", "pct": 12.8},
            ],
        },
        "equity": {"label": "股指", "status": "pending", "points": []},
    }


def test_public_market_snapshot_does_not_embed_separate_quant_data() -> None:
    snapshot = {"generated_at": "2026-06-27T00:00:00Z", "quant_fund": quant_snapshot()}
    public = public_market_snapshot(snapshot)

    assert public == {"generated_at": "2026-06-27T00:00:00Z"}
    assert "quant_fund" in snapshot


def test_quant_fund_link_is_plain_notes_link_to_separate_page() -> None:
    html = render_html(
        {
            "countries": [],
            "volatility_rankings": {"bond": [], "equity": [], "fx": []},
            "fx_rank_details": {},
            "second_order_monitor": [],
            "fx_flows": [],
            "series_status": [],
            "notes": ["政策新闻雷达只做加息、降息、维持利率相关文本筛选。"],
            "generated_at": "2026-06-26T00:00:00",
            "quant_fund": quant_snapshot(),
        }
    )

    assert '<a class="quiet-quant-link" href="quant_fund.html">量化基金</a>' in html
    assert html.index('<section class="notes">') < html.index('<a class="quiet-quant-link" href="quant_fund.html">量化基金</a>')
    assert '<section class="panel quant-fund-detail" id="quant-fund">' not in html
    assert '<section class="panel quant-fund-bottom" id="quant-fund">' not in html
    assert '<a class="quant-fund-dock" href="#quant-fund">' not in html
    assert '<section class="quant-fund-page" id="quant-fund">' not in html
    assert '<a class="quant-back" href="#">← 返回</a>' not in html
    assert '<details class="quant-fund-widget">' not in html
    assert ".quiet-quant-link {" in html
    assert ".quant-fund-bottom {" not in html
    assert ".quant-fund-dock {" not in html
    assert ".quant-fund-page { display: none;" not in html
    assert ".quant-fund-page:target" not in html
    assert "期货" not in html
    assert "期权" not in html
    assert "股指" in html
    assert "本金已配置" not in html
    assert "base_usd" not in html
    assert "等待本金" not in html
    assert "历史种子" not in html


def test_quant_fund_separate_page_contains_curves_and_back_link() -> None:
    html = render_quant_fund_page(quant_snapshot())

    assert '<a class="quant-back" href="index.html">返回</a>' in html
    assert '<section class="panel quant-fund-detail">' in html
    assert '<a class="quant-card" href="#quant-detail-futures">' in html
    assert '<a class="quant-card" href="#quant-detail-options">' in html
    assert '<a class="quant-card" href="#quant-detail-options_2">' in html
    assert '<a class="quant-card" href="#quant-detail-equity">' in html
    assert '<section class="panel quant-detail-panel" id="quant-detail-futures">' in html
    assert '<section class="panel quant-detail-panel" id="quant-detail-options">' in html
    assert '<section class="panel quant-detail-panel" id="quant-detail-options_2">' in html
    assert '<section class="panel quant-detail-panel quant-detail-empty" id="quant-detail-equity">' in html
    assert ".quant-detail-panel { display: none;" in html
    assert ".quant-detail-panel:target { display: block;" in html
    assert "期货" in html
    assert "期权一" in html
    assert "期权二" in html
    assert "股指" in html
    assert "待定" in html
    assert "coming soon in 2026 3季度末" in html
    assert "本金已配置" not in html
    assert "本金未配置" not in html
    assert "等待本金" not in html
    assert "历史种子" not in html
    assert "百分比曲线" not in html
    assert 'class="quant-curve-line"' in html
    assert 'class="quant-curve quant-curve-large"' in html
    assert '<div class="quant-detail-title"><h3>期货</h3><span class="quant-chart-kicker"><b>Curve</b><em>daily percentage points</em></span></div>' in html
    assert 'class="quant-chart-title"' not in html
    assert 'class="quant-chart-subtitle"' not in html
    assert '<text class="chart-date-label" ' in html
    assert '>04-01<tspan' in html
    assert '>04-02<tspan' in html
    assert '>04-03 +1.00%<tspan' in html
    assert '>周五 · 14周</tspan>' in html
    assert 'class="quant-peak-line"' in html
    assert 'class="quant-start-line"' in html
    assert "Max DD" in html
    assert " C " in html
    assert "<polyline" not in html
    assert "quant-drawdown-line" not in html
    assert "quant-drawdown-area" not in html
    assert "Curve and Drawdown" not in html
    assert "Entry Price" not in html
    assert "USD" not in html
    assert "base_configured" not in html
    assert "trade_count" not in html
    assert "BINANCE" not in html
    assert "API_KEY" not in html
    assert "SECRET" not in html
    assert "USDT" not in html
    assert "USDC" not in html


def test_quant_fund_large_curve_spaces_week_labels_inside_the_viewbox() -> None:
    points = [
        {"date": f"2026-04-{day:02d}", "pct": (day % 7) - 3}
        for day in range(1, 29)
    ]
    html = render_quant_curve(points, large=True)

    viewbox = re.search(r'viewBox="0 0 920 ([0-9.]+)"', html)
    assert viewbox
    height = float(viewbox.group(1))
    y_values = [float(value) for value in re.findall(r'class="chart-date-label" x="[^"]+" y="([0-9.]+)"', html)]
    assert 2 < len(y_values) < len(points)
    assert height - max(y_values) >= 23
    assert "2026-04-06 周一" in html
    assert "周一 · 15周" in html


@pytest.mark.parametrize(
    ("returns", "highest_index", "highest_text", "latest_text"),
    [
        ([0, 2, 1], 1, "+2.00%", "+1.00%"),
        ([-3, -1, -2], 1, "-1.00%", "-2.00%"),
        ([2, 2, 1, 2], 3, "+2.00%", "+2.00%"),
    ],
)
def test_quant_fund_large_curve_labels_the_highest_and_latest_points(
    returns: list[float], highest_index: int, highest_text: str, latest_text: str,
) -> None:
    points = [{"date": f"2026-04-{day:02d}", "pct": value} for day, value in enumerate(returns, 1)]
    chart = ElementTree.fromstring(render_quant_curve(points, large=True))
    labels = chart.findall("./div[@class='quant-return-labels']/div[time]")
    assert [label.findtext("span") for label in labels] == ["最高收益", "当前收益"]
    assert [label.findtext("strong") for label in labels] == [highest_text, latest_text]
    assert [label.find("time").get("datetime") for label in labels] == [
        points[highest_index]["date"], points[-1]["date"],
    ]

    curve = chart.find(".//svg")
    point_marks = curve.findall("circle[@class='quant-detail-dot']")
    for name, index in (("highest", highest_index), ("latest", -1)):
        marker = curve.find(f"circle[@class='quant-{name}-dot']")
        assert (marker.get("cx"), marker.get("cy")) == (point_marks[index].get("cx"), point_marks[index].get("cy"))

    assert "quant-return-labels" not in render_quant_curve(points)


@pytest.mark.parametrize(
    ("start_pct", "end_pct", "end_date", "expected", "days"),
    [
        (20, 32, "2026-06-01", "+59.84%", 61),
        (20, 8, "2026-06-01", "-59.84%", 61),
        (0, 0, "2026-06-01", "+0.00%", 61),
        (0, 10, "2026-04-01", "缺失", 0),
        (-100, -90, "2026-06-01", "缺失", 61),
    ],
)
def test_quant_fund_large_curve_shows_simple_annualization(
    start_pct: float, end_pct: float, end_date: str, expected: str, days: int,
) -> None:
    points = [
        {"date": "2026-04-01", "pct": start_pct},
        {"date": end_date, "pct": end_pct},
    ]
    chart = ElementTree.fromstring(render_quant_curve(points, large=True))
    annualized = chart.find(".//div[@class='quant-return-label quant-return-annualized']")
    assert annualized.findtext("span") == "估算年化（非复利）"
    assert annualized.findtext("strong") == expected
    assert annualized.findtext("small") == f"{days} 天"


def test_quant_hover_shows_record_dates_and_normalized_returns() -> None:
    points = [
        {"date": "2026-04-03", "pct": 20},
        {"date": "2026-04-06", "pct": 32},
        {"date": "2026-04-07", "pct": 26},
    ]
    chart = ElementTree.fromstring(render_quant_curve(points, large=True))
    svg = chart.find(".//svg")
    marks = svg.findall("circle[@class='quant-detail-dot']")
    assert [mark.get("data-date") for mark in marks] == [
        "2026-04-03 周五", "2026-04-06 周一", "2026-04-07 周二",
    ]
    assert [mark.get("data-return") for mark in marks] == ["+20.00%", "+32.00%", "+26.00%"]
    assert [mark.get("data-change") for mark in marks] == ["—", "+10.00%", "-4.55%"]
    assert svg.get("tabindex") == "0"
    assert chart.find(".//div[@role='status']").get("hidden") == "hidden"
    assert "quant-hover-tooltip" not in render_quant_curve(points)
