"""Fynix Studio pilot. Synthetic hook events only. No production event counters."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from scripts import fynix_hooks as hooks, studio_verify as sv, task_rules as rules


TRIAL = (
    ("摄像在传输队列暂停指定文件", "7c4151fe", "queue"),
    ("摄像在传输队列取消指定文件", "460c67a0", "queue"),
    ("原片上传队列暂停指定文件", "7c4151fe", "queue"),
    ("原片设置重开两级分类", "490b1f80", "cascade"),
    ("参考片登记返回修改保留 SKU", "b31e40e6", "cascade"),
    ("混剪弹窗复用原批次设置", "d4dd31bd", "mix"),
    ("剪辑在手机看脚本列表的版本和工程列表的状态", "0f1e8ae0", "list"),
    ("预约日历切换到最后一周", "d1a2f247", "edge"),
    ("成片对比的前后镜头跳转", "29c7197a", "edge"),
)


def event(cmd, tool="Bash", phase=hooks.PRE, cwd=str(sv.STUDIO_ROOT)):
    return dict(tool_name=tool, hook_event_name=phase, session_id="fiction", turn_id="trial",
                cwd=cwd, tool_input={"command": cmd})


def edit(path, line):
    return event(f"*** Begin Patch\n*** Update File: {path}\n@@\n+{line}\n*** End Patch", "apply_patch")


class StudioPilot(unittest.TestCase):
    def start(self, query, project=hooks.STUDIO, mode="功能"):
        return subprocess.check_output([sys.executable, "-X", "utf8", "-B", str(rules.ROOT / "scripts/task_rules.py"),
                                        project, query, "--mode", mode, "--start", "--brief"], encoding="utf-8")

    def test_feature_tasks_find_one_reusable_check(self):
        for query, key, area in TRIAL:
            with self.subTest(query=query):
                reply = self.start(query)
                self.assertIn("[" + key + "]", reply)
                self.assertIn("plan " + area, reply)
                self.assertLess(len(reply), 600)
        self.assertEqual({case for _, case, _ in TRIAL}, {case for f in sv.FLOWS.values() for case in f.cases})

    def test_misses_and_non_development_never_launch(self):
        sample = "摄像在传输队列暂停指定文件"
        for project, mode in (("通用", "功能"), ("达人业务后台", "功能"), (hooks.STUDIO, "只读"), (hooks.STUDIO, "文案")):
            self.assertNotIn("studio_verify", self.start(sample, project, mode))
        other = self.start("传输队列跨页看未完成数量")
        self.assertIn("[7fc35934]", other)
        self.assertNotIn("studio_verify", other)
        self.assertIn("plan queue", self.start(sample, "剪辑工作台", "修复"))

    def test_plan_does_not_execute_any_tests(self):
        out = StringIO()
        with patch.object(sys, "argv", ["studio_verify.py", "plan", "all", "--json"]), redirect_stdout(out), \
                patch("subprocess.run", side_effect=AssertionError), patch.object(sv, "run_probe", side_effect=AssertionError):
            self.assertEqual(sv.main(), 0)
        items = json.loads(out.getvalue())
        self.assertEqual(len(items), len(sv.FLOWS))
        self.assertTrue(all(x["live"] == "未测" and x["outcome"] == "计划" for x in items))

    def test_counts_cannot_silently_pass(self):
        valid = "# tests 2\n# pass 1\n# fail 0\n# cancelled 0\n# skipped 1\n# todo 0\n"
        for bad in ("", valid * 2, valid.replace("tests 2", "tests 3"), valid.replace("2", "0").replace("1", "0")):
            with self.assertRaises(ValueError):
                sv.parse_tap(bad)
        with patch.object(sv, "run_node", return_value=(0, sv.parse_tap(valid), "")) as run:
            report = sv.run_suites(sv.FLOWS["edge"])
            self.assertEqual(run.call_count, 2)
            self.assertEqual(report["outcome"], "未完整执行")
            self.assertEqual(report["counts"]["skipped"], 2)

    def test_source_drift_or_a_crash_cannot_prove_a_regression(self):
        name = "queue"
        fault = sv.REGRESSIONS[name]
        with tempfile.TemporaryDirectory() as temp, patch.object(sv, "APP", Path(temp)), patch.object(sv, "BASE", Path(temp)):
            (sv.APP / "tests").mkdir()
            (sv.APP / "tests/test_upload_queue.cjs").touch()
            path = sv.APP / fault.sources[0]
            path.parent.mkdir(parents=True)
            path.write_text("different", encoding="utf8")
            with patch.object(sv, "run_node", side_effect=AssertionError), self.assertRaisesRegex(ValueError, "实现已变更"):
                sv.prove(name)
            path.write_text(fault.original, encoding="utf8")
            with patch.object(sv, "run_node", side_effect=[
                    (0, {"pass": 1, "tests": 1}, ""), (1, {"fail": 1, "tests": 1}, "TypeError")]), \
                    self.assertRaisesRegex(ValueError, "指定行为断言"):
                sv.prove(name)
            self.assertEqual(path.read_text(encoding="utf8"), fault.original)
            self.assertFalse(list(sv.APP.glob(".fynix-proof-*")))

    def test_hooks_only_advise_within_studio(self):
        for filename, line, key, area in (
                ("public/js/video_catalog.js", 'let parent=d.get_value("level_one")', "490b1f80", "cascade"),
                ("public/js/mobile_publish.js", 'if(!active(ctx)||d.is_visible)return;', "b31e40e6", "cascade"),
                ("public/js/batches.js", 'if(!d.is_visible || pending) return;', "d4dd31bd", "mix"),
                ("public/js/tri_compare.js", 'next.prop("disabled",busy);', "29c7197a", "edge"),
                ("public/js/bookings.js", "shifted(7)", "d1a2f247", "edge"),
                ("qa/check_queue.py", "传输队列 暂停指定文件", "7c4151fe", "queue"),
                ("qa/check_queue.py", "传输队列 取消指定文件", "460c67a0", "queue"),
                ("fynix_script_list.js", "get_mobile_amount_html(revision)", "0f1e8ae0", "list"),
                ("fynix_edit_list.js", "mobile(status)", "0f1e8ae0", "list")):
            with self.subTest(path=filename), tempfile.TemporaryDirectory() as folder, \
                    patch("subprocess.run", side_effect=AssertionError), patch.object(sv, "run_probe", side_effect=AssertionError):
                state = Path(folder)
                change = edit(filename, line)
                for request, marker in [(change, "plan " + area), (event("pytest"), "run " + area),
                                        (event("pytest", phase=hooks.POST), "岗位实测"), (event("git push"), "岗位实测")]:
                    output = hooks.handle(request, state)
                    self.assertEqual(set(output), {"hookSpecificOutput"})
                    body = output["hookSpecificOutput"]
                    self.assertEqual(set(body), {"additionalContext", "hookEventName"})
                    tip = body["additionalContext"]
                    self.assertIn(marker, tip)
                    self.assertIn(key, tip)
                    self.assertLess(len(tip), 410)
                    self.assertEqual(hooks.handle(request, state), {})
                for cwd in ("D:/自动剪辑/Other", "D:/Fynix达人业务后台", "D:/视频复刻提示词agent"):
                    self.assertNotIn("studio_verify", str(hooks.handle(dict(change, cwd=cwd), state)))

    def test_explicit_suite_overrides_previous_area(self):
        with tempfile.TemporaryDirectory() as folder:
            state = Path(folder)
            hooks.handle(edit("bookings.js", "shifted(7)"), state)
            cmd = "node --test app/fynix_studio/tests/test_upload_queue.cjs"
            for phase in (hooks.PRE, hooks.POST):
                tip = hooks.handle(event(cmd, phase=phase), state)["hookSpecificOutput"]["additionalContext"]
                self.assertIn("queue", tip)
                self.assertNotIn("d1a2f247", tip)
            self.assertIsNone(sv.route_for_files(["test_upload_queue.cjs", "test_booking_ui.cjs"]))
            self.assertNotIn("studio_verify", str(hooks.handle(edit("public/js/batches.js", "const name=row.name"), state)))

    def test_own_verifier_does_not_prompt_another_run(self):
        with tempfile.TemporaryDirectory() as folder:
            state = Path(folder)
            script = (rules.ROOT / "scripts/studio_verify.py").as_posix()
            cmd = f'python -X utf8 -B "{script}" run mix --json'
            self.assertEqual(hooks.handle(event(cmd.replace(" run ", " plan ")), state), {})
            self.assertEqual(hooks.handle(event(cmd, cwd="D:/other"), state), {})
            tip = hooks.handle(event(cmd), state)["hookSpecificOutput"]["additionalContext"]
            self.assertIn("mix 本次仅离线", tip)
            self.assertNotIn("studio_verify.py", tip)
            self.assertIn("岗位实测", str(hooks.handle(event(cmd, phase=hooks.POST), state)))
