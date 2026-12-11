import unittest
from datetime import datetime, timezone

from application.daily_report.email_layout import PORTFOLIO_PLACEHOLDER, render_email
from application.daily_report.portfolio_contract import clean_portfolio_status
from application.daily_report.report import build, render


def _report(**overrides):
    report = {
        "generated_at": "2026-12-02T06:00:00+00:00",
        "session": "2026-12-01",
        "dashboard_unreachable": False,
        "alerts_fired": 0,
        "monitor_available": True,
        "scorecard": [],
        "cards": [],
        "headlines": [],
        "headline_counts": {},
        "warnings": [],
        "source_states": {"watches": "AVAILABLE", "swing": "AVAILABLE"},
        "portfolio_status": None,
    }
    report.update(overrides)
    return report


class EmailLayoutTests(unittest.TestCase):
    def test_empty_report_has_all_sections_and_portfolio_placeholder(self):
        report = build(
            {"health": {"state": "UNAVAILABLE"}},
            datetime(2026, 12, 2, 6, tzinfo=timezone.utc),
        )
        subject, plain, html = render(report)
        for section in (
            "NEWS & HEADLINES", "TOP 5 SHARES", "BACKTEST CANDIDATES",
            "PROPOSED STRATEGY CHANGES", "PORTFOLIO STATUS",
        ):
            self.assertIn(section, plain)
            self.assertIn(section.replace("&", "&amp;"), html)
        self.assertIn(PORTFOLIO_PLACEHOLDER, plain)
        self.assertIn(PORTFOLIO_PLACEHOLDER.replace("&", "&amp;"), html)
        self.assertIn("No qualifying headlines", plain)
        self.assertIn("Research reference only, not advice.", plain)
        self.assertIn("Open the dashboard", html)
        self.assertNotIn("ALERT SCORECARD", plain + html)
        self.assertNotIn("DATA HEALTH", plain + html)
        self.assertNotIn("PASTEABLE MONDAY DIGEST", plain + html)
        self.assertNotIn("None", (plain + html).replace(
            "None of today's headlines name a watched share.", ""
        ).replace("None of today&#x27;s headlines name a watched share.", ""))
        self.assertNotIn("NaN", plain + html)
        self.assertNotIn("ema_uptrend", plain + html)
        self.assertIn("Morning brief", subject)

    def test_placeholder_for_missing_empty_and_unavailable_portfolio(self):
        for value in (None, {}, {"state": "UNAVAILABLE", "reason": "not wired"},
                      {"as_of": "2026-12-02T08:00:00+02:00", "verified": False}):
            self.assertIsNone(clean_portfolio_status(value))
            plain, html = render_email(_report(portfolio_status=value))[1:]
            self.assertIn(PORTFOLIO_PLACEHOLDER, plain)
            self.assertIn(PORTFOLIO_PLACEHOLDER.replace("&", "&amp;"), html)
            self.assertNotIn("R0.00", plain + html)

    def test_typed_sample_portfolio_renders_rows_and_verification_state(self):
        sample_portfolio_status = {
            "as_of": "2026-12-02T08:00:00+02:00",
            "source_label": "SAMPLE DATA FOR TESTS ONLY",
            "verified": False,
            "account_value": 12500,
            "cash": 8000,
            "open_risk_total": 150,
            "day_pnl": -25,
            "total_pnl": 75,
            "open_positions": [{
                "ticker": "TEST-FUT",
                "qty": 1,
                "entry": 100,
                "last": 95,
                "stop": 90,
                "target": 120,
                "pnl_zar": -5,
                "pnl_r": -0.5,
                "status": "OPEN",
                "account_id": "must be dropped",
            }],
            "closed_today": [{
                "ticker": "TEST-SHARE",
                "qty": 2,
                "entry": 10,
                "exit": 12,
                "pnl_zar": 4,
                "pnl_r": 1,
            }],
        }
        report = _report(portfolio_status=sample_portfolio_status)
        _, plain, html = render_email(report)
        for expected in (
            "Account value: R12,500.00", "Cash: R8,000.00", "Open risk: R150.00",
            "Day P&L: -R25.00", "TEST-FUT", "Closed today: TEST-SHARE",
            "SAMPLE DATA FOR TESTS ONLY", "Broker fills unverified",
            "Total P&L R75.00",
        ):
            self.assertIn(expected, plain)
        self.assertIn("-R5.00", plain)
        self.assertIn("+R4.00", plain)
        self.assertIn("#B3402F", html)
        self.assertNotIn("must be dropped", plain + html)
        self.assertNotIn("account_id", plain + html)
        self.assertNotIn(PORTFOLIO_PLACEHOLDER, plain + html)

    def test_broker_order_renders_quantity_and_separates_order_prices(self):
        portfolio = {
            "source_label": "SYNTHETIC FIXTURE ONLY",
            "verified": False,
            "broker_data": True,
            "account_currency": "ZAR",
            "retrieved_at": "2026-12-08T07:00:00+02:00",
            "freshness": "FRESH",
            "positions_state": "AVAILABLE",
            "working_orders_state": "AVAILABLE",
            "working_orders": [{
                "instrument_id": "ALSI",
                "order_type": "STOP",
                "direction": "SELL",
                "quantity": 1,
                "trigger_price": 101200,
                "limit_price": 101190,
                "status": "WORKING",
            }],
        }
        _, plain, html = render_email(_report(portfolio_status=portfolio))
        expected = "ALSI · STOP · SELL · qty 1 · WORKING · trigger ZAR 101,200.00 / limit ZAR 101,190.00"
        self.assertIn(expected, plain)
        self.assertIn(expected, html)

    def test_retained_portfolio_remains_visible_when_the_dashboard_is_unavailable(self):
        sources = {
            "health": {"state": "UNAVAILABLE"},
            "portfolio_status": {
                "state": "AVAILABLE",
                "reason": "PORTFOLIO_READ_FAILED",
                "data": {
                    "source_label": "Standard Bank ViewPoint", "broker_data": True,
                    "account_currency": "ZAR", "cash_balance": 18500,
                    "connection_state": "UNAVAILABLE", "freshness": "STALE",
                    "retrieved_at": "2026-12-02T07:50:00+02:00",
                    "positions_state": "UNAVAILABLE", "positions_freshness": "STALE",
                    "open_positions": [{"ticker": "ALSI", "qty": 2}],
                    "working_orders_state": "AVAILABLE", "working_orders_freshness": "STALE",
                    "working_orders": [],
                },
            },
        }
        report = build(sources, datetime(2026, 12, 2, 6, tzinfo=timezone.utc))
        for body in render_email(report)[1:]:
            self.assertIn("ZAR 18,500.00", body)
            self.assertIn("Last-known open positions", body)
            self.assertIn("The last ViewPoint Portfolio read failed.", body)
            self.assertIn("Working orders unavailable or not collected.", body)
            self.assertNotIn("No working orders (complete broker observation).", body)

    def test_news_conditions_and_candidates_use_existing_values_only(self):
        conditions = [
            {"id": "ema_uptrend", "state": "PASS"},
            {"id": "breakout20", "state": "FAIL"},
            {"id": "ema20_reclaim", "state": "UNKNOWN"},
            {"id": "rsi_50_70", "state": "PASS"},
            {"id": "volume_above_prior20", "state": "FAIL"},
            {"id": "outperforming_benchmark20", "state": "UNKNOWN"},
        ]
        cards = [
            {"instrument": f"TST{i}", "in_top5": True, "passed": 4 if i < 4 else 2,
             "applicable": 6, "rank": i + 1, "close": 10 + i,
             "conditions": conditions}
            for i in range(5)
        ]
        headlines = [
            {"headline": f"Story {i} &#038; update", "source": "Moneyweb",
             "kind": "SENS" if i == 0 else "NEWS", "sentiment": "bullish",
             "attention": {"score": 90 - i, "matched_watches": ["TST1"] if i == 0 else []}}
            for i in range(7)
        ]
        report = _report(
            cards=cards,
            headlines=headlines,
            headline_counts={"more_passing": 2, "not_shown": 1},
            warnings=["news: no data", "Second warning", "Third warning", "Fourth warning"],
        )
        _, plain, html = render_email(report)
        self.assertIn("SENS · Moneyweb", plain)
        self.assertIn("Story 0 & update", plain)
        self.assertIn("[TST1]", plain)
        self.assertIn("5 lower-ranked items hidden.", plain)
        self.assertIn('aria-label="EMA uptrend pass"', html)
        self.assertIn('aria-label="RSI 50-70 pass"', html)
        self.assertIn("Volume", plain)
        self.assertIn("Breakout unknown", plain)
        self.assertNotIn("ema20_reclaim", plain + html)
        self.assertNotIn("outperforming_benchmark20", plain + html)
        self.assertEqual(html.count('role="img"'), 30)
        self.assertIn("TST0 · 4 of 6 met · research rank 1", plain)
        self.assertNotIn("TST3 · 4 of 6 met", plain)
        self.assertIn("News: no data; Second warning; Third warning. Full list in the dashboard.", plain)
        self.assertNotIn("Fourth warning", plain)
        self.assertNotIn("ALERT SCORECARD", plain + html)

    def test_empty_or_partial_values_never_render_none_nan_or_raw_keys(self):
        _, plain, html = render_email(_report(
            cards=[{"instrument": "TST", "in_top5": True, "passed": None,
                    "applicable": None, "close": float("nan"),
                    "conditions": [{"id": "ema_uptrend", "state": "UNKNOWN"}]}],
            headlines=[{"headline": None, "source": None, "sentiment": None,
                        "attention": {"score": float("nan"), "matched_watches": []}}],
            warnings=["No data"],
        ))
        combined = plain + html
        self.assertNotIn("None", combined.replace(
            "None of today's headlines name a watched share.", ""
        ).replace("None of today&#x27;s headlines name a watched share.", ""))
        self.assertNotIn("NaN", combined)
        self.assertNotIn("ema_uptrend", combined)
        self.assertIn("No data", plain)
        self.assertIn("Headline unavailable", plain)


if __name__ == "__main__":
    unittest.main()
