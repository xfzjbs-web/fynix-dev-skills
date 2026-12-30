"""Offline, synthetic transfer rows. Use py -3.14 on the pilot machine for browser tests."""
import html
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import unittest


HELPER = Path(__file__).resolve().parents[1] / "skills/fynix-dev-start/scripts/queue_probe.py"
spec = importlib.util.spec_from_file_location("queue_probe", HELPER)
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)
FILE = '合成 第三条 [3] + 很长文件名' + '分镜' * 15 + '.mp4'
EDGE = Path("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe")
QUEUE_JS = Path("D:/自动剪辑/FynixStudio/app/fynix_studio/fynix_studio/page/"
                "fynix_transfer_queue/fynix_transfer_queue.js")


def row(name, action, label=None, attr="", copies=1):
    full = html.escape(name)
    label = html.escape(label if label is not None else f"{action} {name}")
    button = f'<button {attr} aria-label="{label}"><span>{action}</span></button>'
    return (f'<tr><td><span class="transfer-name" title="{full}">合成…mp4</span></td>'
            f'<td><div class="transfer-actions">{button * copies}</div></td></tr>')


def cases():
    for action in ("暂停", "继续", "重试", "取消"):
        yield "ok", action, row(FILE, action), ""
    yield "row", "暂停", "", ""
    yield "row", "暂停", row(FILE, "暂停") + row(FILE, "取消"), ""
    yield "action", "暂停", row(FILE, "暂停", "暂停"), ""
    yield "action", "暂停", row(FILE, "暂停", "暂停 另一条.mp4"), ""
    yield "action", "暂停", row(FILE, "暂停", copies=2), ""
    yield "hidden", "暂停", row(FILE, "暂停", attr="hidden"), ""
    yield "disabled", "暂停", row(FILE, "暂停", attr="disabled"), ""
    yield "obscured", "暂停", row(FILE, "暂停"), '<aside style="position:fixed;inset:0"></aside>'


def scenarios():
    for expected, action, target, cover in cases():
        # Short-name decoy, similar file, and a button with the correct label on the wrong row.
        others = row(FILE + ".bak", action) + row("另一条.mp4", action, f"{action} {FILE}")
        body = ('<div class="fynix-transfers"><button>暂停</button><table class="transfer-table">'
                f'<tbody>{others}{target}</tbody></table></div>{cover}'
                '<script>window.clicked=[]; document.onclick=e=>window.clicked.push('
                'e.target.closest("tr")?.querySelector(".transfer-name")?.title);</script>')
        yield expected, action, body


class QueueProbe(unittest.TestCase):
    @unittest.skipUnless(EDGE.is_file() and QUEUE_JS.is_file() and importlib.util.find_spec("playwright"),
                         "需要工作台队列源码及已安装的 Playwright 和 Edge")
    def test_current_queue_renderer_in_offline_edge(self):
        """Run the project's real actions, rowView and button labels, not a copied template."""
        from playwright.sync_api import sync_playwright
        source = QUEUE_JS.read_text(encoding="utf-8-sig")

        def fragment(start, stop):
            first = source.index(start)
            return source[first:source.index(stop, first)]

        renderer = "\n".join((
            fragment("const button =", "const pageSize"),
            fragment("const pending =", "function transferFocusIndex"),
            fragment("const canPause =", "const cancellable"),
            fragment("function actions(row)", "function render(options)"),
        ))
        # Supply the subset of jQuery used by rowView. Never connect the real transfer API.
        adapter = """
            const __ = (text, args=[]) => text.replace("{0}", args[0]);
            const fynix_studio = {rotationLabel: () => ""};
            const act = (action, rows) => window.clicked.push([action, rows.map(row => row.id)]);
            const $ = markup => {
                const t = document.createElement('template');
                t.innerHTML = markup;
                const el = t.content.firstElementChild;
                return Object.assign(el, {
                    appendTo(parent) { parent.append(el); return el; },
                    text(s) { el.textContent = s; return el; },
                    attr(k, v) {
                        const attrs = typeof k === 'string' ? {[k]: v} : k;
                        for (const [key, value] of Object.entries(attrs)) el.setAttribute(key, value);
                        return el;
                    },
                    on(events, fn) { events.split(' ').forEach(e => el.addEventListener(e, fn)); return el; },
                    addClass(names) { el.classList.add(...names.split(' ')); return el; },
                    toggleClass(name, on) { el.classList.toggle(name, on); return el; }
                });
            };
        """
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=str(EDGE), headless=True)
            page = browser.new_page(offline=True, viewport={"width": 1366, "height": 768})
            page.set_content('<div class="fynix-transfers"><table class="transfer-table"><tbody></tbody></table></div>')
            page.evaluate("rows => {\n" + adapter + renderer + """
                window.clicked = [];
                for (const row of rows) rowView(row).tr.appendTo(document.querySelector('tbody'));
            }""", [{"filename": f"{i} {FILE}", "state": state, "local": True, "id": i,
                    "brand": "合成", "product_name": "隔离样品", "label": "上传中"}
                   for i, state in enumerate(("completed", "uploading", "waiting", "paused", "failed"))])
            expected = []
            for i, action, callback in ((1, "暂停", "pause"), (2, "取消", "cancel"),
                                        (3, "继续", "resume"), (4, "重试", "resume")):
                self.assertEqual(page.get_by_role("button", name=action, exact=True).count(), 0)
                button = probe.queue_action(page, f"{i} {FILE}", action)
                self.assertEqual(page.evaluate("window.clicked"), expected)
                button.click(timeout=2000)
                expected.append([callback, [i]])
                self.assertEqual(page.evaluate("window.clicked"), expected)
            browser.close()

    def test_invalid_input_never_touches_page(self):
        for name, action in (("", "暂停"), ("  ", "继续"), (FILE, "全部暂停")):
            with self.assertRaisesRegex(probe.QueueProbeError, "^input$"):
                probe.queue_action(None, name, action)

    @unittest.skipUnless(EDGE.is_file() and importlib.util.find_spec("playwright"), "需要已安装的 Playwright 和 Edge")
    def test_python_in_offline_edge(self):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=str(EDGE), headless=True)
            page = browser.new_page(offline=True, viewport={"width": 390, "height": 844})
            for expected, action, body in scenarios():
                with self.subTest(expected=expected, action=action):
                    page.set_content(body)
                    if expected == "ok":
                        # Prior short-name lookup cannot identify a genuine row action.
                        self.assertEqual(page.locator(".transfer-actions").get_by_role(
                            "button", name=action, exact=True).count(), 0)
                        button = probe.queue_action(page, FILE, action)
                        self.assertEqual(page.evaluate("window.clicked"), [])
                        button.click(timeout=2000)
                        self.assertEqual(page.evaluate("window.clicked"), [FILE])
                    else:
                        with self.assertRaisesRegex(probe.QueueProbeError, f"^{expected}$"):
                            probe.queue_action(page, FILE, action)
                        self.assertEqual(page.evaluate("window.clicked"), [])
            browser.close()

    @unittest.skipUnless(EDGE.is_file() and shutil.which("node") and importlib.util.find_spec("playwright"),
                         "需要已安装的 Playwright、Edge 和 Node")
    def test_commonjs_in_offline_edge(self):
        import playwright
        runtime = Path(playwright.__file__).parent / "driver/package"
        script = """
            const {chromium} = require(process.argv[1]);
            const {queueAction, QueueProbeError} = require(process.argv[2]);
            const {file, rows} = JSON.parse(require("node:fs").readFileSync(0, "utf8"));
            const assert = require("node:assert/strict");
            (async () => {
                const browser = await chromium.launch({executablePath: process.argv[3], headless:true});
                try {
                    const page = await browser.newPage({offline:true, viewport:{width:1366,height:768}});
                    for (const [expected, action, body] of rows) {
                        await page.setContent(body);
                        if (expected === "ok") {
                            assert.equal(await page.locator(".transfer-actions")
                                .getByRole("button", {name: action, exact: true}).count(), 0);
                            const button = await queueAction(page, file, action);
                            assert.deepEqual(await page.evaluate(() => window.clicked), []);
                            await button.click({timeout:2000});
                            assert.deepEqual(await page.evaluate(() => window.clicked), [file]);
                        } else {
                            await assert.rejects(queueAction(page, file, action),
                                e => e instanceof QueueProbeError && e.message === expected);
                            assert.deepEqual(await page.evaluate(() => window.clicked), []);
                        }
                    }
                } finally { await browser.close(); }
            })().catch(e => {console.error(e);process.exitCode=1});
        """
        subprocess.run(["node", "-e", script, str(runtime), str(HELPER.with_suffix(".cjs")), str(EDGE)],
                       input=json.dumps({"file": FILE, "rows": list(scenarios())}).encode(), check=True, timeout=50)
