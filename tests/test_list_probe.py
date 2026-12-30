"""No site, credentials or real records. Run with a Python that has Playwright."""
import importlib.util
import unittest
from pathlib import Path


PROBE = Path(__file__).resolve().parents[1] / "skills/fynix-dev-start/scripts/list_probe.py"
SCRIPT_LIST = Path("D:/自动剪辑/FynixStudio/app/fynix_studio/fynix_studio/doctype/fynix_script/fynix_script_list.js")
spec = importlib.util.spec_from_file_location("list_probe", PROBE)
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


class ListProbeContract(unittest.TestCase):
    def test_empty_expectations_never_count_as_a_pass(self):
        for expected in (None, {}, []):
            with self.assertRaisesRegex(ValueError, "missing-expectations"):
                probe.check_list(None, expected)


@unittest.skipUnless(importlib.util.find_spec("playwright"), "requires local Playwright and Chromium")
class ListProbeBrowser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from playwright.sync_api import Error, sync_playwright

        cls.error = Error
        runtime = sync_playwright().start()
        cls.addClassCleanup(runtime.stop)
        try:
            cls.browser = runtime.chromium.launch(headless=True)
        except Error as exc:
            if "Executable doesn't exist" in str(exc):
                raise unittest.SkipTest("local Playwright Chromium is unavailable") from None
            raise
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        self.page = self.browser.new_page(offline=True, viewport={"width": 320, "height": 720})
        self.addCleanup(self.page.close)

    def show(self, body, css=""):
        self.page.set_content(f"""
          <base href="https://fixture.invalid/">
          <style>body {{margin:0}} .result-container {{overflow:auto}}
          .list-row {{display:flex; gap:5px; line-height:24px}}
          .list-row-amount {{display:none}}
          @media(max-width:767px) {{
            [data-fieldname=revision] {{display:none}} .list-row-amount {{display:block}}
          }} {css}</style>
          <div class="fx-studio-project-list"><div class="result-container">
          <div class="result">{body}</div></div></div>""")

    @staticmethod
    def row(name, cells):
        return f"""<div class="list-row"><div class="list-subject">
          <a href="/desk/fynix-script/{name}">稿</a></div>{cells}</div>"""

    @unittest.skipUnless(SCRIPT_LIST.is_file(), "Fynix Studio script list source is unavailable")
    def test_real_script_revision_slot_removed_and_restored_offline(self):
        self.show(self.row("S-1", '<span data-fieldname="fynix_product">产品甲</span>'
                                  '<span data-fieldname="item_code">单支</span>'))
        self.page.evaluate("""() => {
            window.frappe = {listview_settings: {}, get_route_str: () => "scripts"};
            window.fynix_studio = {};
            window.__ = value => value;
            window.$ = el => ({addClass: name => el.classList.add(name)});
        }""")
        self.page.add_script_tag(content=SCRIPT_LIST.read_text(encoding="utf-8-sig"))
        self.page.evaluate("""() => {
            const settings = frappe.listview_settings["Fynix Script"];
            const list = {
                settings, view_name: "List", page_name: "scripts",
                page: {main: document.querySelector(".fx-studio-project-list"),
                       set_title() {}, add_inner_button() {}},
                columns: ["revision", "fynix_product", "item_code"].map(
                    fieldname => ({type: "Field", df: {fieldname}})),
                get_mobile_columns() { return this.columns.slice(1); },
                get_mobile_amount_html() { return ""; }
            };
            settings.onload(list);
            window.renderSlot = () => document.querySelector(".list-row").insertAdjacentHTML(
                "beforeend", list.get_mobile_amount_html({name: "S-1", revision: 17}));
            window.renderSlot();
        }""")
        expected = {"S-1": {"revision": "V17", "fynix_product": "产品甲", "item_code": "单支"}}
        self.assertEqual(probe.check_list(self.page, expected)["fields"], 3)
        self.page.locator(".list-row-amount").evaluate("slot => slot.remove()")
        with self.assertRaisesRegex(self.error, "missing-field row=1 revision"):
            probe.check_list(self.page, expected)
        self.page.evaluate("() => window.renderSlot()")
        self.assertEqual(probe.check_list(self.page, expected)["fields"], 3)

    def test_mobile_missing_column_detected_even_without_overflow(self):
        row = self.row("A", '<span data-fieldname="revision">V3</span>')
        self.show(row)
        expected = {"A": {"revision": "V3"}}
        self.assertTrue(self.page.evaluate("document.documentElement.scrollWidth === innerWidth"))
        with self.assertRaisesRegex(self.error, "missing-field row=1 revision"):
            probe.check_list(self.page, expected)
        self.show(self.row("A", '<span data-fieldname="revision">V3</span>'
                                '<span class="list-row-amount">V3</span>'))
        for width in (320, 360, 390, 575, 576, 577, 767, 768, 769, 1366):
            self.page.set_viewport_size({"width": width, "height": 720})
            self.assertEqual(probe.check_list(self.page, expected),
                             {"width": width, "rows": 1, "fields": 1})

    def test_match_by_link_identity_and_visible_state_without_printing_values(self):
        first = self.row("A%20B", '<span class="indicator-pill">待确认</span>')
        other = self.row("C", '<span data-fieldname="status_field"><b class="es-badge">已完成</b></span>')
        expected = {"A B": {"status": "待确认"}, "C": {"status": "已完成"}}
        self.show(other + first)
        self.assertEqual(probe.check_list(self.page, expected)["fields"], 2)
        for body, reason in ((first + first, "duplicate-or-empty-id"),
                             (other, "missing-row"),
                             (first + other + self.row("D", ""), "unexpected-row"),
                             (first.replace("待确认", "private-value") + other, "wrong-value"),
                             (first.replace("待确认", '待确认<i class="es-badge">待确认</i>') + other,
                              "duplicate-field")):
            with self.subTest(reason=reason):
                self.show(body)
                with self.assertRaisesRegex(self.error, reason) as caught:
                    probe.check_list(self.page, expected)
                self.assertNotIn("private-value", str(caught.exception))

    def test_nested_clipping_and_result_overflow(self):
        body = self.row("A", '<div data-fieldname="fynix_product"><div class="ellipsis">'
                            '同一前缀产品甲</div></div><div data-fieldname="item_code">单支</div>')
        expected = {"A": {"fynix_product": "同一前缀产品甲", "item_code": "单支", "title": "稿"}}
        self.show(body)
        self.assertEqual(probe.check_list(self.page, expected)["fields"], 3)
        for css, reason in ((".ellipsis {width:20px;white-space:nowrap;overflow:hidden}", "field-clipped"),
                            (".result {width:360px}", "result-overflow"),
                            (".ellipsis {position:relative;top:-24px}", "text-outside")):
            with self.subTest(reason=reason):
                self.show(body, css)
                with self.assertRaisesRegex(self.error, reason):
                    probe.check_list(self.page, expected)
