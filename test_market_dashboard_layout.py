#!/usr/bin/env python3
"""Layout defaults for the main dashboard."""

from __future__ import annotations

import shutil
import subprocess

import pytest

from market_dashboard import JS, render_html


def minimal_snapshot() -> dict[str, object]:
    return {
        "countries": [],
        "daily_move_alert": {"items": [], "top_candidate": None, "window": "30D", "threshold_top_pct": 20.0},
        "volatility_rankings": {"bond": [], "equity": [], "fx": []},
        "fx_rank_details": {},
        "second_order_monitor": [],
        "fx_flows": [],
        "series_status": [],
        "notes": [],
        "generated_at": "2026-06-26T00:00:00",
    }


def test_flow_panel_precedes_collapsed_country_panel_and_defaults_expanded() -> None:
    html = render_html(minimal_snapshot())

    assert html.index("<h2>三币种资金流向</h2>") < html.index("<summary><span>国家面板</span>")
    assert '<button type="button" class="flow-panel-toggle" data-flow-panel-toggle aria-expanded="true">' in html
    assert '<span class="toggle-icon">▾</span><span>收起</span>' in html
    assert '<div class="flow-panel-body" data-flow-panel-body>' in html
    assert '<div class="flow-panel-body" data-flow-panel-body hidden>' not in html
    assert 'data-flow-view-tab="closed"' in html
    assert 'data-flow-view-panel="closed"' in html
    assert '<details class="panel country-panel">' in html
    assert '<details class="panel country-panel" open>' not in html
    assert "<summary><span>国家面板</span>" in html


def test_all_bond_panel_exposes_day_and_year_windows() -> None:
    html = render_html(minimal_snapshot())
    assert 'id="all-bond-coverage" role="status"' in html
    for days in (30, 90, 180, 360):
        assert f'data-all-bond-window="{days}"' in html
    for years in (2, 3, 4, 5):
        assert f'data-all-bond-window="{years}Y"' in html
    assert 'data-all-bond-window="90" aria-pressed="true"' in html


def test_triad_10y_panel_uses_completed_new_york_cutoff_and_default_30_days() -> None:
    snapshot = minimal_snapshot()
    snapshot["generated_at"] = "2026-12-04T06:37:40+08:00"
    html = render_html(snapshot)

    assert html.index('id="all-bond-panel"') < html.index('id="triad-10y"') < html.index('id="spread-panel"')
    for days in (1, 7, 30, 90):
        assert f'data-triad10y-window="{days}"' in html
    assert 'data-triad10y-window="30" aria-pressed="true"' in html
    assert 'id="triad-10y-chart" viewBox="0 0 980 260" data-cutoff="2026-12-03"' in html
    assert 'id="triad-10y-volatility"' in html


@pytest.mark.skipif(shutil.which("node") is None, reason="Node is required for JavaScript behavior checks")
def test_triad_10y_spreads_use_joint_quotes_and_actual_window_endpoints() -> None:
    setup = """
const assert = require("node:assert/strict");
const element = (dataset = {}) => ({
  dataset, attributes: {}, style: {}, classList: { remove() {}, toggle() {} },
  querySelectorAll() { return []; },
  addEventListener(event, callback) { this[event] = callback; },
  setAttribute(key, value) { this.attributes[key] = value; },
});
const dates = ["2026-09-04", "2026-11-03", "2026-11-25", "2026-11-26", "2026-12-02", "2026-12-03", "2026-12-04"];
const series = closes => ({ ohlc: dates.map((date, i) => ({date, close: closes[i], close_only: true})) });
const ids = {
  "ohlc-chart": element(),
  "ohlc-head": element(),
  "ohlc-tooltip": element(),
  "triad-10y-chart": element({ cutoff: "2026-12-03" }),
  "triad-10y-volatility": element(),
  "triad-10y-summary": element(),
  "triad-10y-range": element(),
  "ohlc-data": { textContent: JSON.stringify({
    CN_10Y: series([2, 1, 1, 1, 1.5, 1.6, 9]),
    JP_10Y: series([1, 1, 2, null, 2.5, 2.7, 9]),
    US_10Y: series([4, 4, 4, 4, 5, 5.1, 9]),
  }) },
};
const buttons = ["1", "7", "30", "90"].map(triad10yWindow => element({ triad10yWindow }));
globalThis.document = {
  getElementById(id) { return ids[id] || null; },
  querySelector() { return null; },
  querySelectorAll(s) { return s === ".triad-10y-window" ? buttons : []; },
};
globalThis.window = { addEventListener() {} };
"""
    checks = r"""
const summary = ids["triad-10y-summary"];
const range = ids["triad-10y-range"];
const chart = ids["triad-10y-chart"];
assert.match(range.textContent, /2026-11-03 至 2026-12-03 · 4 个共同报价日/);
assert.match(summary.innerHTML, /中−日<small>30D 变化<\/small><\/span><b>-110\.0bp<\/b><small>最新利差 -110\.0bp/);
assert.match(summary.innerHTML, /中−美<small>30D 变化<\/small><\/span><b>-50\.0bp<\/b><small>最新利差 -350\.0bp/);
assert.match(summary.innerHTML, /日−美<small>30D 变化<\/small><\/span><b>\+60\.0bp<\/b><small>最新利差 -240\.0bp/);
const own = ids["triad-10y-volatility"];
const volatility = () => [...own.innerHTML.matchAll(/<b>([\d.]+)bp<\/b>/g)].map(match => match[1]);
assert.deepEqual(volatility(), ["15.0", "56.7", "27.5"]);
assert.doesNotMatch(summary.innerHTML, /波动率/);
assert.equal((chart.innerHTML.match(/<polyline/g) || []).length, 3);
assert.doesNotMatch(chart.innerHTML, /data-hover-date="2026-11-26"|data-hover-date="2026-12-04"/);
buttons[0].click();
assert.match(range.textContent, /2026-12-02 至 2026-12-03 · 2 个共同报价日/);
assert.match(summary.innerHTML, /1D 变化<\/small><\/span><b>-10\.0bp<\/b><small>最新利差 -110\.0bp/);
assert.match(summary.innerHTML, /1D 变化<\/small><\/span><b>\+0\.0bp<\/b><small>最新利差 -350\.0bp/);
assert.deepEqual(volatility(), ["10.0", "20.0", "10.0"]);
assert.equal(buttons[0].attributes["aria-pressed"], "true");
assert.equal(buttons[2].attributes["aria-pressed"], "false");
buttons[1].click();
assert.match(range.textContent, /2026-11-25 至 2026-12-03 · 3 个共同报价日/);
assert.deepEqual(volatility(), ["30.0", "35.0", "55.0"]);
assert.match(own.innerHTML, /日本<small>7D<\/small><\/span><b>35\.0bp<\/b><small>2026-11-25 至 2026-12-03/);
assert.match(own.innerHTML, /美国<small>7D<\/small><\/span><b>55\.0bp<\/b><small>2026-11-26 至 2026-12-03/);
buttons[3].click();
assert.match(range.textContent, /2026-09-04 至 2026-12-03 · 5 个共同报价日/);
assert.equal(volatility()[0], "32.0");
"""
    result = subprocess.run(["node", "-"], input=setup + JS + checks, text=True, capture_output=True)
    assert result.returncode == 0, result.stderr


@pytest.mark.skipif(shutil.which("node") is None, reason="Node is required for JavaScript behavior checks")
def test_spread_year_buttons_use_calendar_years_and_keep_actual_quote_dates() -> None:
    setup = """
const assert = require("node:assert/strict");
const element = (dataset = {}) => ({
  dataset, style: {}, classList: { toggle() {} },
  querySelectorAll() { return []; },
  addEventListener(event, callback) { this[event] = callback; },
});
const dates = ["2021-02-26", "2021-03-01", "2022-11-09", "2023-02-27", "2023-02-28", "2024-02-29"];
const series = base => ({ ohlc: dates.map((date, i) => ({date, close: base + i/10})) });
const ids = {
  "ohlc-chart": element(),
  "spread-country-select": element(),
  "spread-long-select": element(),
  "spread-short-select": element(),
  "spread-result": element(),
  "spread-chart": element(),
  "spread-data": { textContent: JSON.stringify([{ code:"US", name:"美国", bonds:[
    { key:"fixture2Y", tenor:"2Y", tenorMonths:24 },
    { key:"fixture10Y", tenor:"10Y", tenorMonths:120 },
  ] }]) },
  "ohlc-data": { textContent: JSON.stringify({ fixture2Y:series(2), fixture10Y:series(4) }) },
};
const buttons = ["30", "1Y", "3Y"].map(spreadWindow => element({ spreadWindow }));
globalThis.document = {
  getElementById(id) { return ids[id] || null; },
  querySelector() { return null; },
  querySelectorAll(s) { return s === ".spread-window" ? buttons : []; },
};
globalThis.window = { addEventListener() {} };
"""
    checks = r"""
const summary = ids["spread-result"];
const chart = ids["spread-chart"];
assert.match(summary.textContent, /30D｜2021-02-26/);
buttons[1].click();
assert.match(summary.textContent, /1Y｜2023-02-28 \+200\.0bp -> 2024-02-29/);
assert.equal((chart.innerHTML.match(/data-hover-date=/g) || []).length, 2);
buttons[2].click();
assert.match(summary.textContent, /3Y｜2021-03-01 \+200\.0bp -> 2024-02-29/);
assert.equal((chart.innerHTML.match(/data-hover-date=/g) || []).length, 5);
buttons[0].click();
assert.match(summary.textContent, /30D｜2021-02-26/);
"""
    result = subprocess.run(["node", "-"], input=setup + JS + checks, text=True, capture_output=True)
    assert result.returncode == 0, result.stderr


@pytest.mark.skipif(shutil.which("node") is None, reason="Node is required for JavaScript behavior checks")
def test_all_bond_years_display_real_coverage_and_break_missing_lines() -> None:
    # Exercise the actual widget callbacks against a small, deliberately gapped country.
    setup = """
const assert = require("node:assert/strict");
const element = (dataset = {}) => ({
  dataset, attributes: {}, style: {}, classList: { toggle() {} },
  querySelectorAll() { return []; },
  addEventListener(event, callback) { this[event] = callback; },
  setAttribute(key, value) { this.attributes[key] = value; },
});
const rows = (values) => ({ ohlc: values.map(([date, close]) => ({ date, close })) });
const ids = {
  "ohlc-chart": element(),
  "all-bond-country-select": element(),
  "all-bond-coverage": element(),
  "all-bond-summary": element(),
  "all-bond-chart": element(),
  "all-bond-legend": element(),
  "spread-data": { textContent: JSON.stringify([{ code: "US", name: "美国", bonds: [
    { key: "fixture1", tenor: "1Y", tenorMonths: 12 },
    { key: "fixture5", tenor: "5Y", tenorMonths: 60 },
    { key: "fixture10", tenor: "10Y", tenorMonths: 120 },
  ] }]) },
  "ohlc-data": { textContent: JSON.stringify({
    fixture1: rows([["2020-02-29", 2], ["2022-02-27", 2], ["2022-02-28", 2], ["2024-02-26", 2], ["2024-02-27", 2], ["2024-02-29", 2.3]]),
    fixture5: rows([["2024-02-26", 3], ["2024-02-27", 3.2], ["2024-02-29", 3.4]]),
    fixture10: rows([["2024-02-26", 4], ["2024-02-27", null], ["2024-02-29", 4.5]]),
  }) },
};
const periods = ["2Y", "5Y"].map((allBondWindow) => element({ allBondWindow }));
const modes = ["grouped", "tenors"].map((allBondMode) => element({ allBondMode }));
globalThis.document = {
  getElementById(id) { return ids[id] || null; },
  querySelector() { return null; },
  querySelectorAll(selector) {
    if (selector === ".all-bond-window") return periods;
    if (selector === ".all-bond-mode") return modes;
    return [];
  },
};
globalThis.window = { addEventListener() {} };
"""
    checks = r"""
periods[0].click();
assert.match(ids["all-bond-coverage"].textContent, /所选 2Y｜2022-02-28 至 2024-02-29/);
assert.match(ids["all-bond-coverage"].textContent, /实际覆盖 2022-02-28 至 2024-02-29/);
assert.match(ids["all-bond-summary"].innerHTML, /2Y变化/);
assert.match(ids["all-bond-summary"].innerHTML, /2024-02-26 至 2024-02-29/);
assert.equal(periods[0].attributes["aria-pressed"], "true");
assert.equal(periods[1].attributes["aria-pressed"], "false");
const chart = ids["all-bond-chart"];
assert.match(chart.innerHTML, /d="M [\d.]+ [\d.]+ M [\d.]+ [\d.]+" fill="none" stroke="#2457a6"/);
assert.match(chart.innerHTML, /<title>2022-02-28 周一 · 09周<\/title>2022-02-28<tspan/);
assert.match(chart.innerHTML, /class="chart-week-grid"/);
assert.ok((chart.innerHTML.match(/class="chart-date-label"/g) || []).length <= 14);

periods[1].click();
modes[1].click();
assert.match(ids["all-bond-coverage"].textContent, /所选 5Y｜2019-02-28 至 2024-02-29/);
assert.match(ids["all-bond-coverage"].textContent, /实际覆盖 2020-02-29 至 2024-02-29/);
assert.match(ids["all-bond-summary"].textContent, /2024-02-29 期限范围差 10Y-1Y \+220.0bp/);
assert.match(ids["all-bond-legend"].innerHTML, /2024-02-26 至 2024-02-29 · 2 个数据日/);
"""
    result = subprocess.run(["node", "-"], input=setup + JS + checks, text=True, capture_output=True)
    assert result.returncode == 0, result.stderr
