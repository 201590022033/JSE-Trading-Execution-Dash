"""Isolated replay of the observed standalone OST frame and portfolio layout."""
from urllib.parse import urlsplit
import unittest
from unittest.mock import patch

from playwright.sync_api import Error, sync_playwright

from application.strategy_radar.ost_portfolio import (
    HOST, MENU, PORTFOLIO, read_open_portfolio, read_portfolio, snapshot_observation,
)

SHELL = "/ost/sp/frontofficesecure/legacy/newframes.asp"
INNER = "/ost/sp/frontofficesecure/legacy/newframes2.asp"
HOME = "/ost/sp/frontofficesecure/Homepage/Default.aspx"
LOGIN = "/ost/login"

GROUPS = (
    "Instrument", "Cost [4]", "Prev close / MTM R", "Current / Bid",
    "Today's movement (11/12/2026)", "Total movement", "Initial margin R",
    "% Port", "On Expiry", "Tools",
)
HEADINGS = (
    "Code", "Name", "Quantity (Pending)", "Unit R", "Total R", "Price R[3]", "Total R",
    "Price Change R", "% Change", "Profit / Loss R", "Price Change R", "% Change", "Profit / loss R [5]",
)
POSITION = (
    '<a href="/ost/sp/FrontOfficeSecure/Product/Quote/D.aspx?productCode=DEMOcf">DEMOcf</a>',
    "Synthetic share", "41 (2)", "18.71", "767.11", "17.06", "[2]19.19", "786.79",
    "2.13", "5.1%", '<img alt="Up">', "87.33", "0.48", "2.5%",
    '<img alt="Up">', "19.68", "58.60", "8.25%", "N/A", '<a href="/order">Trade</a>',
)


def row(cells):
    return "<tr>" + "".join(f"<td>{cell}</td>" for cell in cells) + "</tr>"


def portfolio(headings=HEADINGS, account="FUT-JACKSON"):
    return (
        '<select id="ctl00_MainContent_ctlUAS_ddlUserAccount">'
        f'<option selected>1234567 - {account}</option>'
        '<option>7654321 - ANOTHER ACCOUNT</option></select>'
        "<table>" + row(["Portfolio as at : 11 Dec 2026 17:51"])
        + row(GROUPS) + row(headings) + row(POSITION)
        + row(["JSET Cash Balance:", "R 1,402.70"])
        + row(["Derivatives Initial Margin:", "R 58.60"])
        + row(["Today's Derivatives P&L:", "R -9.45"])
        + row(["Total Cash:", "R 1,500.10"])
        + row(["PORTFOLIO VALUE:", "R 2,286.89"])
        + row(["Available trading funds:", "R 1,299.60"])
        + row(["Value available before auto close out:", "R 1,412.90"])
        + "</table>"
    )


class OstPortfolioReplayTests(unittest.TestCase):
    def setUp(self):
        self.playwright = sync_playwright().start()
        self.addCleanup(self.playwright.stop)
        try:
            self.browser = self.playwright.chromium.launch(channel="msedge")
        except Error as error:
            if "not found" in str(error).lower():
                self.skipTest("Edge is unavailable")
            raise
        self.addCleanup(self.browser.close)
        self.context = self.browser.new_context()
        self.addCleanup(self.context.close)
        self.requests = []
        self.pages = {
            SHELL: f'<iframe src="{INNER}"></iframe>',
            INNER: f'<iframe src="{MENU}"></iframe><iframe name="data" src="{HOME}"></iframe>',
            MENU: (
                '<style>li ul {display:none} li:hover ul {display:block}</style>'
                '<ul><li><span>My account</span><ul>'
                f'<li><a href="{PORTFOLIO}" target="data">Portfolio</a></li></ul></li></ul>'
            ),
            HOME: '<a href="/order">Portfolio trade</a>',
            PORTFOLIO: portfolio(),
            LOGIN: '<input type="password">',
        }
        self.context.route("**/*", self.route)
        self.page = self.context.new_page()

    def route(self, route):
        target = urlsplit(route.request.url)
        self.requests.append((route.request.method, target.hostname, target.path))
        if target.hostname == HOST and target.path in self.pages:
            route.fulfill(content_type="text/html", body=self.pages[target.path])
        else:
            route.abort()

    def open(self, path):
        self.page.goto(f"https://{HOST}{path}")

    def test_existing_route_replays_nested_menu_and_reads_distinct_fields(self):
        self.open(SHELL)
        result = read_open_portfolio(self.context.pages, expected_portfolio="FUT-JACKSON")
        self.assertTrue(result["ok"], result)
        self.assertTrue(result["navigated_to_portfolio"])
        self.assertTrue(result["worksheet_restored"])
        self.assertEqual(self.page.frame(name="data").url,
                         f"https://{HOST}{HOME}")
        self.assertEqual(result["source"], "Standard Bank OST")
        self.assertEqual(result["broker_valuation_at"], "2026-12-11T17:51:00+02:00")
        self.assertEqual(result["cash_available"], 1299.60)
        self.assertEqual(result["summary"]["jset_cash_balance"], 1402.70)
        self.assertEqual(result["summary"]["total_cash"], 1500.10)
        self.assertEqual(result["summary"]["portfolio_value"], 2286.89)
        self.assertEqual(result["summary"]["derivatives_initial_margin"], 58.60)
        self.assertEqual(result["summary"]["daily_derivatives_pnl"], -9.45)
        self.assertEqual(result["summary"]["available_trading_funds"], 1299.60)
        self.assertEqual(result["summary"]["available_before_auto_close_out"], 1412.90)
        self.assertEqual(result["positions_state"], "AVAILABLE")
        self.assertEqual(result["working_orders_state"], "UNAVAILABLE")
        holding = result["holdings"][0]
        self.assertEqual(holding["pending_quantity"], 2.0)
        self.assertEqual(holding["unit_cost"], 18.71)
        self.assertEqual(holding["total_cost"], 767.11)
        self.assertEqual(holding["previous_close_or_mtm"], 17.06)
        self.assertEqual(holding["current_or_bid_price"], 19.19)
        self.assertEqual(holding["current_value"], 786.79)
        self.assertEqual(holding["current_price_basis"], "RULING_FALLBACK")
        self.assertEqual(holding["daily_pnl"], 87.33)
        self.assertEqual(holding["daily_change_percent"], 5.1)
        self.assertEqual(holding["total_change_percent"], 2.5)
        self.assertEqual(holding["initial_margin"], 58.60)
        self.assertEqual(holding["portfolio_weight_percent"], 8.25)
        self.assertEqual(holding["total_pnl"], 19.68)
        self.assertNotIn("1234567", str(result))
        self.assertNotIn("raw", holding)
        observation = snapshot_observation(result)
        self.assertEqual(observation["source"], "Standard Bank OST")
        self.assertEqual(observation["accounts"]["rows"][0]["account_label"], "FUT-JACKSON")
        self.assertEqual(observation["accounts"]["rows"][0]["jset_cash_balance"], 1402.70)
        self.assertEqual(observation["accounts"]["rows"][0]["available_funds"], 1299.60)
        self.assertEqual(observation["positions"]["rows"][0]["pending_quantity"], 2.0)
        self.assertEqual(observation["working_orders"]["state"], "UNAVAILABLE")
        self.assertNotIn("/order", [path for _, _, path in self.requests])
        self.assertTrue(all(method == "GET" and host == HOST for method, host, _ in self.requests))
        self.open(PORTFOLIO)
        self.assertFalse(read_open_portfolio(
            self.context.pages, expected_portfolio="FUT-JACKSON")["navigated_to_portfolio"])

    def test_unverified_account_and_unknown_columns_do_not_supply_positions(self):
        self.pages[PORTFOLIO] = portfolio((*HEADINGS[:-1], "Different P&L"))
        self.open(PORTFOLIO)
        result = read_portfolio(self.page, expected_portfolio="FUT-JACKSON")
        self.assertEqual(result["positions_state"], "PARTIAL")
        self.assertEqual(result["holdings"], [])
        self.assertEqual(read_portfolio(self.page, expected_portfolio="ANOTHER ACCOUNT")["reason"],
                         "OST_PORTFOLIO_ACCOUNT_UNVERIFIED")
        self.page.locator('select').select_option(index=1)
        self.assertEqual(read_portfolio(self.page, expected_portfolio="FUT-JACKSON")["reason"],
                         "OST_PORTFOLIO_ACCOUNT_UNVERIFIED")

    def test_non_designated_account_is_rejected_before_snapshot_mapping(self):
        self.pages[PORTFOLIO] = portfolio(account="ANOTHER ACCOUNT")
        self.open(SHELL)
        result = read_open_portfolio(self.context.pages,
                                     expected_portfolio="FUT-JACKSON")
        self.assertEqual(result["reason"], "OST_PORTFOLIO_ACCOUNT_UNVERIFIED")
        self.assertEqual(self.page.frame(name="data").url,
                         f"https://{HOST}{HOME}")
        with self.assertRaisesRegex(ValueError, "OST_PORTFOLIO_READ_UNAVAILABLE"):
            snapshot_observation(result)

    def test_failed_capture_restores_the_original_worksheet(self):
        self.open(SHELL)

        def failed_after_navigation(page, *, expected_portfolio):
            page.frame(name="data").goto(f"https://{HOST}{PORTFOLIO}")
            return {"ok": False, "reason": "OST_PORTFOLIO_TABLE_UNVERIFIED"}

        with patch("application.strategy_radar.ost_portfolio.read_portfolio",
                   side_effect=failed_after_navigation):
            result = read_open_portfolio(self.context.pages,
                                         expected_portfolio="FUT-JACKSON")
        self.assertEqual(result["reason"], "OST_PORTFOLIO_TABLE_UNVERIFIED")
        self.assertEqual(self.page.frame(name="data").url,
                         f"https://{HOST}{HOME}")

    def test_wrong_destination_or_sign_in_cannot_trigger_portfolio_read(self):
        self.pages[MENU] = '<a href="/order">Portfolio</a>'
        self.open(SHELL)
        self.assertEqual(read_portfolio(self.page, expected_portfolio="FUT-JACKSON")["reason"],
                         "OST_PORTFOLIO_LINK_UNVERIFIED")
        self.assertNotIn("/order", [path for _, _, path in self.requests])
        self.open(LOGIN)
        self.assertEqual(read_portfolio(self.page, expected_portfolio="FUT-JACKSON")["reason"],
                         "AUTHENTICATION_REQUIRED")
