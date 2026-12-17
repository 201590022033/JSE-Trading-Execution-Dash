"""Isolated replay of the observed standalone OST frame and portfolio layout."""
from hashlib import sha256
from urllib.parse import urlsplit
import unittest
from unittest.mock import patch

from playwright.sync_api import Error, TimeoutError as PlaywrightTimeoutError, sync_playwright

from application.portfolio_snapshot import ost_account_key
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
            body = self.pages[target.path]
            if callable(body):
                body = body(route.request)
            route.fulfill(content_type="text/html; charset=utf-8", body=body)
        else:
            route.abort()

    def open(self, path):
        self.page.goto(f"https://{HOST}{path}")

    def recorded_shell(self, anchor):
        # The redacted trace reports the link at iframe 1.1, data at 1.1.2.
        self.pages[INNER] = f'<iframe src="{MENU}"></iframe>'
        self.pages[MENU] = (
            '<ul><li>Home</li><li><span>My account</span><ul hidden><li>'
            + anchor + '</li></ul></li></ul>'
            '<iframe name="sidebar" src="about:blank"></iframe>'
            f'<iframe name="data" src="{HOME}"></iframe>'
            '<div style="position:fixed;inset:0;z-index:5"></div>'
        )
        self.open(SHELL)

    def test_recorded_covered_menu_activates_only_the_nested_portfolio_frame(self):
        self.recorded_shell(f'<a href="{PORTFOLIO}" target="data">Portfolio</a>')
        data = self.page.frame(name="data")
        result = read_open_portfolio(self.context.pages, expected_portfolio="1234567.FUT-JACKSON")
        self.assertTrue(result["ok"], result)
        self.assertTrue(result["worksheet_restored"])
        self.assertEqual(data.url, f"https://{HOST}{HOME}")
        self.assertEqual(len(self.context.pages), 1)
        self.assertEqual(self.requests.count(("GET", HOST, PORTFOLIO)), 1)
        self.assertTrue(all(method == "GET" for method, _, _ in self.requests))

    def open_existing_portfolio(self, suffix=""):
        self.pages[INNER] = (
            f'<iframe src="{MENU}"></iframe><iframe name="data" src="{PORTFOLIO}{suffix}"></iframe>')
        self.open(SHELL)
        self.requests.clear()
        return self.page.frame(name="data")

    def test_open_frame_uses_one_bounded_get_only_on_requested_refresh(self):
        frame = self.open_existing_portfolio()
        original = [(item, item.url) for item in self.page.frames]
        self.pages[PORTFOLIO] = portfolio().replace("1,299.60", "1,444.80").replace(
            "11 Dec 2026 17:51", "15 Dec 2026 11:42")
        prior = read_open_portfolio(self.context.pages, expected_portfolio="1234567.FUT-JACKSON")
        self.assertEqual(prior["cash_available"], 1299.60)
        self.assertEqual(self.requests, [])
        with patch.object(frame, "goto", wraps=frame.goto) as navigate:
            result = read_open_portfolio(self.context.pages, expected_portfolio="1234567.FUT-JACKSON",
                                         refresh_open=True)
        self.assertTrue(result["ok"], result)
        self.assertTrue(result["worksheet_restored"])
        self.assertEqual(result["cash_available"], 1444.80)
        self.assertEqual(result["broker_valuation_at"], "2026-12-15T11:42:00+02:00")
        self.assertEqual(original, [(item, item.url) for item in self.page.frames])
        self.assertEqual(self.requests, [("GET", HOST, PORTFOLIO)])
        navigate.assert_called_once_with(f"https://{HOST}{PORTFOLIO}", timeout=5000,
                                         wait_until="domcontentloaded")

    def test_same_origin_wrapper_preserves_the_worksheet_and_rejects_duplicate_frames(self):
        data = f'<iframe name="data" src="{PORTFOLIO}"></iframe>'
        self.pages["/"] = data
        self.open("/")
        self.requests.clear()
        result = read_open_portfolio(self.context.pages, expected_portfolio="1234567.FUT-JACKSON",
                                     refresh_open=True)
        self.assertTrue(result["ok"], result)
        self.assertEqual(self.requests, [("GET", HOST, PORTFOLIO)])
        self.assertEqual(self.page.url, f"https://{HOST}/")
        self.pages["/"] = data + data.replace('name="data"', 'name="other"')
        self.open("/")
        self.requests.clear()
        result = read_open_portfolio(self.context.pages, expected_portfolio="1234567.FUT-JACKSON",
                                     refresh_open=True)
        self.assertEqual(result["reason"], "OST_PORTFOLIO_PAGE_AMBIGUOUS")
        self.assertEqual(self.requests, [])

    def test_unsafe_open_documents_and_uncommitted_account_are_never_refreshed(self):
        def refresh():
            return read_open_portfolio(self.context.pages, expected_portfolio="1234567.FUT-JACKSON",
                                       refresh_open=True)

        for suffix in ("?action=other", "#action"):
            self.open_existing_portfolio(suffix)
            self.assertEqual(refresh()["reason"], "OST_PORTFOLIO_REFRESH_UNSAFE")
            self.assertEqual(self.requests, [])
        self.open(PORTFOLIO)
        self.requests.clear()
        self.assertEqual(refresh()["reason"], "OST_PORTFOLIO_REFRESH_UNSAFE")
        self.assertEqual(self.requests, [])
        frame = self.open_existing_portfolio()
        frame.locator("select").select_option(index=1)
        self.assertEqual(refresh()["reason"], "OST_PORTFOLIO_ACCOUNT_UNVERIFIED")
        self.assertEqual(self.requests, [])

    def test_refresh_rejects_changed_selection_login_and_timeout_without_publishing(self):
        def refresh():
            return read_open_portfolio(self.context.pages, expected_portfolio="1234567.FUT-JACKSON",
                                       refresh_open=True)

        frame = self.open_existing_portfolio()
        with patch.object(frame, "goto", side_effect=PlaywrightTimeoutError("private")):
            self.assertEqual(refresh(), {"ok": False, "reason": "OST_PORTFOLIO_REFRESH_TIMEOUT"})
        with patch.object(frame, "goto", side_effect=Error("private")):
            self.assertEqual(refresh(), {"ok": False, "reason": "OST_PORTFOLIO_REFRESH_FAILED"})
        self.assertEqual(self.requests, [])
        self.pages[PORTFOLIO] = portfolio().replace("<option selected>", "<option>").replace(
            "<option>7654321", "<option selected>7654321")
        with patch("application.strategy_radar.ost_portfolio._portfolio_table") as table:
            self.assertEqual(refresh(), {"ok": False, "reason": "OST_PORTFOLIO_CHANGED_DURING_READ"})
            table.assert_not_called()
        self.assertEqual(self.requests, [("GET", HOST, PORTFOLIO)])
        self.pages[PORTFOLIO] = portfolio()
        self.open_existing_portfolio()
        self.pages[PORTFOLIO] = self.pages[LOGIN]
        self.assertEqual(refresh(), {"ok": False, "reason": "AUTHENTICATION_REQUIRED"})
        self.assertEqual(self.requests, [("GET", HOST, PORTFOLIO)])

    def test_recorded_collapsed_menu_rejects_other_targets_and_unsafe_links(self):
        valid = f'<a href="{PORTFOLIO}" target="data">Portfolio</a>'
        for link in (valid + valid, valid.replace("data", "_blank"),
                     valid.replace("data", "missing"), valid.replace(PORTFOLIO, "/order"),
                     valid.replace(PORTFOLIO, "#"), valid.replace(PORTFOLIO, "javascript:void(0)"),
                     valid.replace(PORTFOLIO, "https://wrong.example" + PORTFOLIO),
                     valid.replace("<a ", "<a onclick='window.open()' ")):
            with self.subTest(link=link):
                self.recorded_shell(link)
                result = read_open_portfolio(self.context.pages, expected_portfolio="FUT-JACKSON")
                self.assertEqual(result["reason"], "OST_PORTFOLIO_LINK_UNVERIFIED")
                self.assertEqual(len(self.context.pages), 1)
        self.assertFalse(any(path in {PORTFOLIO, "/order"} for _, _, path in self.requests))

    def test_browser_failures_are_classified_without_disclosing_browser_messages(self):
        self.open(SHELL)
        for error, reason in (
                (Error("Frame was detached private"), "OST_FRAME_CHANGED"),
                (Error("untrusted URL private"), "OST_PORTFOLIO_NAVIGATION_FAILED"),
                (PlaywrightTimeoutError("private"), "OST_PORTFOLIO_NAVIGATION_TIMEOUT")):
            with patch("application.strategy_radar.ost_portfolio._open_portfolio", side_effect=error):
                result = read_portfolio(self.page, expected_portfolio="FUT-JACKSON")
                self.assertEqual(result, {"ok": False, "reason": reason})
        self.page.close()
        self.assertEqual(read_portfolio(self.page, expected_portfolio="FUT-JACKSON")["reason"],
                         "OST_PAGE_CLOSED")

    def test_visible_fallback_classifies_a_blocked_hover(self):
        self.pages[MENU] += '<div style="position:fixed;inset:0;z-index:5"></div>'
        self.open(SHELL)
        result = read_portfolio(self.page, expected_portfolio="FUT-JACKSON")
        self.assertEqual(result, {"ok": False, "reason": "OST_MENU_TIMEOUT"})
        self.assertFalse(any(path == PORTFOLIO for _, _, path in self.requests))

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

    def test_currency_and_conflicting_balance_guards_restore_the_worksheet(self):
        for extra, reason in (
            (row(["Account currency:", "USD"]), "OST_PORTFOLIO_CURRENCY_UNVERIFIED"),
            (row(["Margin utilised:", "R 10"]) + row(["Margin used:", "R 15"]),
             "OST_PORTFOLIO_CONFLICTING_BALANCES"),
        ):
            with self.subTest(reason=reason):
                self.pages[PORTFOLIO] = portfolio().replace("</table>", extra + "</table>")
                self.open(SHELL)
                result = read_open_portfolio(self.context.pages, expected_portfolio="1234567.FUT-JACKSON")
                self.assertEqual(result, {"ok": False, "reason": reason})
                self.assertEqual(self.page.frame(name="data").url, f"https://{HOST}{HOME}")

    def test_composite_target_requires_number_and_label_before_any_table_read(self):
        self.open(SHELL)
        result = read_open_portfolio(self.context.pages, expected_portfolio="1234567.FUT-JACKSON")
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["account_key"], ost_account_key("1234567"))
        self.assertNotIn("1234567", str(result))
        self.assertTrue(result["worksheet_restored"])
        self.open(PORTFOLIO)
        with patch("application.strategy_radar.ost_portfolio._portfolio_table") as table:
            for target in ("1234568.FUT-JACKSON", "1234567.OTHER", "01234567.FUT-JACKSON"):
                result = read_portfolio(self.page, expected_portfolio=target)
                self.assertEqual(result["reason"], "OST_PORTFOLIO_ACCOUNT_UNVERIFIED")
            table.assert_not_called()

    def test_ambiguous_label_requires_a_specific_account_number(self):
        self.pages[PORTFOLIO] = portfolio().replace("ANOTHER ACCOUNT", "FUT-JACKSON")
        self.open(PORTFOLIO)
        self.assertFalse(read_portfolio(self.page, expected_portfolio="FUT-JACKSON")["ok"])
        self.assertTrue(read_portfolio(self.page, expected_portfolio="1234567.FUT-JACKSON")["ok"])
        self.page.locator("select").select_option(index=1)
        with patch("application.strategy_radar.ost_portfolio._portfolio_table") as table:
            result = read_portfolio(self.page, expected_portfolio="7654321.FUT-JACKSON")
            self.assertFalse(result["ok"])
            table.assert_not_called()

    def test_pinned_ost_display_label_is_bound_to_composite_and_kept_private(self):
        expected = "1234567.FUT-JACKSON"
        display = "T É SAMPLE"
        pin = sha256((expected + "\n" + display).encode("utf-8")).hexdigest()
        self.pages[PORTFOLIO] = portfolio(account=display)
        self.open(SHELL)
        result = read_open_portfolio(self.context.pages, expected_portfolio=expected,
                                     ost_label_sha256=pin)
        self.assertTrue(result["ok"], result)
        self.assertTrue(result["worksheet_restored"])
        self.assertEqual(result["account_label"], "FUT-JACKSON")
        self.assertEqual(result["account_key"], ost_account_key("1234567"))
        self.assertEqual(result["cash_available"], 1299.60)
        observed = snapshot_observation(result)
        self.assertEqual(observed["accounts"]["rows"][0]["account_label"], "FUT-JACKSON")
        for protected in (display, "1234567", pin):
            self.assertNotIn(protected, str(result))
            self.assertNotIn(protected, str(observed))
        self.open(PORTFOLIO)
        with patch("application.strategy_radar.ost_portfolio._portfolio_table") as table:
            for target, digest in (
                    (expected, None), (expected, "0" * 64), (expected, pin[:-1]),
                    (expected, sha256((expected + "\n" + display.lower()).encode()).hexdigest()),
                    ("1234567.OTHER", pin),
                    ("FUT-JACKSON", sha256(("FUT-JACKSON\n" + display).encode()).hexdigest()),
                    ("1234568.FUT-JACKSON",
                     sha256(("1234568.FUT-JACKSON\n" + display).encode()).hexdigest())):
                rejected = read_portfolio(self.page, expected_portfolio=target, ost_label_sha256=digest)
                self.assertEqual(rejected, {"ok": False, "reason": "OST_PORTFOLIO_ACCOUNT_UNVERIFIED"})
            table.assert_not_called()

    def test_pinned_identity_rejects_duplicate_number_pending_edit_and_label_changes(self):
        expected = "1234567.FUT-JACKSON"
        display = "T SAMPLE"
        pin = sha256((expected + "\n" + display).encode()).hexdigest()
        def capture():
            return read_open_portfolio(self.context.pages, expected_portfolio=expected, ost_label_sha256=pin)

        self.pages[PORTFOLIO] = portfolio(account=display).replace("7654321", "1234567")
        self.open(PORTFOLIO)
        with patch("application.strategy_radar.ost_portfolio._portfolio_table") as table:
            self.assertEqual(capture()["reason"], "OST_PORTFOLIO_ACCOUNT_UNVERIFIED")
            self.pages[PORTFOLIO] = portfolio(account=display)
            self.open(PORTFOLIO)
            self.page.locator("select").select_option(index=1)
            self.assertEqual(capture()["reason"], "OST_PORTFOLIO_ACCOUNT_UNVERIFIED")
            table.assert_not_called()
        self.open(PORTFOLIO)
        def change_label(frame):
            frame.locator("option").first.evaluate("option => option.label = '1234567 - FUT-JACKSON'")
            return []
        with patch("application.strategy_radar.ost_portfolio._portfolio_table", side_effect=change_label):
            self.assertEqual(capture(), {"ok": False, "reason": "OST_PORTFOLIO_CHANGED_DURING_READ"})
        self.assertTrue(capture()["ok"])  # Canonical labels also work with a configured display pin.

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

    def test_scoped_account_go_requires_server_selection_and_restores_prior_account(self):
        def account_form(request):
            body = portfolio().replace("<select ", '<select name="view" ').replace(
                "<option selected>", '<option value="target" selected>').replace(
                "<option>", '<option value="prior">')
            if request.post_data != "view=target":
                body = body.replace('value="target" selected', 'value="target"').replace(
                    'value="prior"', 'value="prior" selected').replace("1,299.60", "9,999.99")
            return (f'<form method="post" action="{PORTFOLIO}">{body}'
                    '<input id="ctl00_MainContent_ctlUAS_btnGo" type="submit" value="Go"></form>')

        self.pages[PORTFOLIO] = account_form
        self.open(PORTFOLIO)
        result = read_open_portfolio(self.context.pages, expected_portfolio="1234567.FUT-JACKSON")
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["cash_available"], 1299.60)
        self.assertEqual(self.page.locator("select").input_value(), "prior")
        self.assertEqual([path for method, _, path in self.requests if method == "POST"],
                         [PORTFOLIO, PORTFOLIO])
        frame = self.open_existing_portfolio()
        refreshed = read_open_portfolio(self.context.pages, expected_portfolio="1234567.FUT-JACKSON",
                                        refresh_open=True)
        self.assertTrue(refreshed["ok"], refreshed)
        self.assertEqual(frame.locator("select").input_value(), "prior")
        self.assertEqual(self.requests, [("POST", HOST, PORTFOLIO)] * 2)
        self.pages[PORTFOLIO] = lambda request: account_form(request).replace("FUT-JACKSON", "T SAMPLE")
        frame = self.open_existing_portfolio()
        pin = sha256(b"1234567.FUT-JACKSON\nT SAMPLE").hexdigest()
        pinned = read_open_portfolio(self.context.pages, expected_portfolio="1234567.FUT-JACKSON",
                                     refresh_open=True, ost_label_sha256=pin)
        self.assertTrue(pinned["ok"], pinned)
        self.assertEqual(pinned["account_label"], "FUT-JACKSON")
        self.assertNotIn("T SAMPLE", str(pinned))
        self.assertEqual(frame.locator("select").input_value(), "prior")
        self.assertEqual(self.requests, [("POST", HOST, PORTFOLIO)] * 2)

    def test_foreign_go_control_and_ambiguous_navigation_are_rejected(self):
        body = portfolio().replace("<option selected>", "<option>").replace(
            "<option>7654321", "<option selected>7654321")
        self.pages[PORTFOLIO] = (
            f'<form method="post" action="/order">{body}'
            '<button id="ctl00_MainContent_ctlUAS_btnGo">Go</button></form>')
        self.open(PORTFOLIO)
        with patch("application.strategy_radar.ost_portfolio._portfolio_table") as table:
            result = read_portfolio(self.page, expected_portfolio="1234567.FUT-JACKSON")
            self.assertFalse(result["ok"])
            table.assert_not_called()
        self.assertTrue(self.page.locator("select").input_value().startswith("7654321"))
        self.assertNotIn("/order", [path for _, _, path in self.requests])
        self.pages[MENU] = f'<a href="{PORTFOLIO}" target="_blank">Portfolio</a>'
        self.open(SHELL)
        self.assertFalse(read_portfolio(self.page, expected_portfolio="1234567.FUT-JACKSON")["ok"])
        self.assertEqual(len(self.context.pages), 1)

    def test_failed_capture_restores_the_original_worksheet(self):
        self.open(SHELL)

        def failed_after_navigation(page, *, expected_portfolio, refresh_open, ost_label_sha256):
            page.frame(name="data").goto(f"https://{HOST}{PORTFOLIO}")
            return {"ok": False, "reason": "OST_PORTFOLIO_TABLE_UNVERIFIED"}

        with patch("application.strategy_radar.ost_portfolio.read_portfolio",
                   side_effect=failed_after_navigation):
            result = read_open_portfolio(self.context.pages,
                                         expected_portfolio="FUT-JACKSON")
        self.assertEqual(result["reason"], "OST_PORTFOLIO_TABLE_UNVERIFIED")
        self.assertEqual(self.page.frame(name="data").url,
                         f"https://{HOST}{HOME}")

    def test_a_delayed_selector_is_verified_in_the_loaded_document(self):
        self.pages[PORTFOLIO] = (
            "<template>" + portfolio() + "</template>"
            "<script>setTimeout(() => document.body.append("
            "document.querySelector('template').content), 250)</script><body></body>")
        self.open(SHELL)
        result = read_open_portfolio(self.context.pages, expected_portfolio="1234567.FUT-JACKSON")
        self.assertTrue(result["ok"], result)
        self.assertTrue(result["worksheet_restored"])

    def test_missing_original_worksheet_prevents_publication(self):
        self.open(SHELL)

        def lost_after_navigation(page, *, expected_portfolio, refresh_open, ost_label_sha256):
            page.frame(name="data").frame_element().evaluate("frame => frame.remove()")
            return {"ok": True}

        with patch("application.strategy_radar.ost_portfolio.read_portfolio",
                   side_effect=lost_after_navigation):
            result = read_open_portfolio(self.context.pages, expected_portfolio="1234567.FUT-JACKSON")
        self.assertEqual(result, {"ok": False, "reason": "OST_WORKSHEET_RESTORE_FAILED"})

    def test_wrong_destination_or_sign_in_cannot_trigger_portfolio_read(self):
        self.pages[MENU] = '<a href="/order">Portfolio</a>'
        self.open(SHELL)
        self.assertEqual(read_portfolio(self.page, expected_portfolio="FUT-JACKSON")["reason"],
                         "OST_PORTFOLIO_LINK_UNVERIFIED")
        self.assertNotIn("/order", [path for _, _, path in self.requests])
        self.open(LOGIN)
        self.assertEqual(read_portfolio(self.page, expected_portfolio="FUT-JACKSON")["reason"],
                         "AUTHENTICATION_REQUIRED")
