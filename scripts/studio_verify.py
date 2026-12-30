"""Fynix Studio pilot. Planning never executes code. Runs use named local suites only."""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
import unittest
from dataclasses import dataclass
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
STUDIO_ROOT = Path("D:/自动剪辑/FynixStudio")
APP = STUDIO_ROOT / "app/fynix_studio"
JS = "public/js/"
SCRIPT_LIST = "fynix_studio/doctype/fynix_script/fynix_script_list.js"
EDIT_LIST = "fynix_studio/doctype/fynix_edit/fynix_edit_list.js"


@dataclass(frozen=True)
class Flow:
    cases: tuple
    route: str
    fix: str
    evidence: str
    suites: tuple


# The first suite in each flow has a controlled regression below.
FLOWS = {
    "queue": Flow(("7c4151fe", "460c67a0"),
                  "摄像→传输队列→本批指定文件→暂停、继续、取消与重进",
                  "复用 queue_probe 按行和完整操作名定位，禁用短名兜底",
                  "同批已完成、传输中和等待项并存，核对目标回执、相邻行不变和清退结果",
                  ("upload_queue",)),
    "cascade": Flow(("490b1f80", "b31e40e6"),
                    "编导→登记返回修改，摄像或剪辑→原片设置重开两级分类",
                    "由父项的实际变化决定清空，复用同一联动逻辑",
                    "父项迟到、同值失焦及真换项，核对显示、二次预检、取消零写入和重开结果",
                    ("video_catalog", "mobile_publish")),
    "mix": Flow(("d4dd31bd",),
                "剪辑→混剪预检→复用原批全排列→改选与重试",
                "分开初始化与真改选，显式判定可见状态",
                "首开只查一次，保留逐镜限定与最低差异，迟到结果不改当前选片，不自动提交",
                ("mix_history",)),
    "list": Flow(("0f1e8ae0",),
                 "剪辑→脚本与工程列表→桌面和移动卡片，另查编导范围",
                 "复用 list_probe 先查必显字段，再量内层边界",
                 "按预期记录逐行核版本和状态，1366 查后缀、320 查内层、断点前后各一像素留图",
                 ("edit_list_labels",)),
    "edge": Flow(("d1a2f247", "29c7197a"),
                 "摄像→按日预约→末日，或编导和剪辑→成片对比→首尾镜",
                 "让业务状态统一决定禁用，忽略旧节点回调",
                 "末端等异步结束仍禁用且不多发请求，反向返回可用，再验失效和重试",
                 ("booking_ui", "review_timing")),
}


def route_for(case):
    return next((name for name, flow in FLOWS.items() if case in flow.cases), None)


def route_for_files(files):
    # Only a single unambiguous test target can override an earlier hint.
    targets = {Path(str(f).replace("\\", "/")).name.lower() for f in files}
    matches = {name for name, flow in FLOWS.items()
               for suite in flow.suites if f"test_{suite}.cjs" in targets}
    return next(iter(matches)) if len(matches) == 1 else None


def hint(name, stage, running=False):
    flow = FLOWS[name]
    cli = f'python -X utf8 -B "{Path(__file__).resolve().as_posix()}"'
    if stage in ("report", "deliver"):
        return f"{name} 分列反例、离线结果和岗位实测，缺证据的步骤标未测。"
    if stage == "verify":
        if running:
            return f"{name} 本次仅离线，岗位实测另核{flow.evidence}。"
        return f"另核{flow.evidence}。离线用 {cli} run {name}"
    return f"{flow.fix}。查验收路径用 {cli} plan {name}"


@dataclass(frozen=True)
class Regression:
    sources: tuple
    original: str
    broken: str
    test: str


# Only ever replace one exact fragment in a disposable copy, never in APP.
# These are reductions of historical symptoms, not archived product releases.
REGRESSIONS = {
    "queue": Regression((JS+"uploads.js",),
                        '!["completed","cancelling","draft"].includes(row.state)',
                        '!["cancelling","draft"].includes(row.state)',
                        "confirmed mixed cancellation does not cancel receipts or unrelated waiting files"),
    "cascade": Regression((JS+"video_catalog.js",),
                          'let parent=d.fields_dict.level_one.df.default||"";',
                          'let parent=d.get_value("level_one")||"";',
                          "reopening a two-level path preserves values when defaults are asynchronous"),
    "mix": Regression((JS+"batches.js", JS+"mix_grid.js"),
                      "d?.is_visible !== true || pending || (requested && same(requested))",
                      "!d?.is_visible || pending || (requested && same(requested))",
                      "opening and reusing a grid previews once with the original choices still applied"),
    "list": Regression((SCRIPT_LIST, EDIT_LIST, JS+"desk.js"),
                       "this.settings.formatters.revision(doc.revision)", '""',
                       "the script card uses the native number slot without replacing product or SKU"),
    "edge": Regression(tuple(JS+n+".js" for n in ("bookings", "creative", "archive", "canvas_tools", "work_ui")),
                       '.prop("disabled",!date);', '.prop("disabled",false);',
                       "calendar end suppresses invalid weekdays and week navigation"),
}


def parse_tap(output):
    """Require a complete accounting. Exit 0 by itself cannot establish a pass."""
    counts = {}
    for key in ("tests", "pass", "fail", "cancelled", "skipped", "todo"):
        values = re.findall(rf"^# {key} (\d+)\s*$", output, re.M)
        if len(values) != 1:
            raise ValueError("缺少唯一的 Node TAP 结尾统计")
        counts[key] = int(values[0])
    if not counts["tests"] or counts["tests"] != sum(v for k, v in counts.items() if k != "tests"):
        raise ValueError("未收集测试或统计不守恒")
    return counts


def run_node(root, suites, expected=None):
    names = [f"test_{key}.cjs" for key in suites]
    work = root / "tests"
    node = shutil.which("node")
    if not node or any(not (work / f).is_file() for f in names):
        raise ValueError("未找到 Node 或指定入口，未完成离线验证")
    cmd = [node, "--test", "--test-reporter=tap"]
    if expected:
        cmd.append("--test-name-pattern=^" + re.escape(expected) + "$")
    proc = subprocess.run([*cmd, *names], cwd=work, capture_output=True, timeout=60,
                          encoding="utf-8", errors="replace")
    counts = parse_tap(proc.stdout)
    return proc.returncode, counts, proc.stdout


def run_suites(flow):
    # Verify collection for each entry separately, including adjacent consumers.
    per_suite = {}
    failed = False
    for key in flow.suites:
        code, counts, _ = run_node(APP, (key,))
        per_suite[key] = counts
        failed |= bool(code or counts["fail"])
    total = {k: sum(c[k] for c in per_suite.values()) for k in counts}
    outcome = "失败" if failed else "通过" if total["pass"] == total["tests"] else "未完整执行"
    return dict(counts=total, per_suite=per_suite, outcome=outcome)


def run_probe(name):
    """Exercise a helper in local offline browser fixtures, never a signed-in page."""
    suite = unittest.TestLoader().discover(str(BASE / "tests"), pattern=f"test_{name}_probe.py")
    result = unittest.TestResult()
    suite.run(result)
    counts = dict(tests=result.testsRun, failures=len(result.failures), errors=len(result.errors),
                  skipped=len(result.skipped), expected_failures=len(result.expectedFailures),
                  unexpected_successes=len(result.unexpectedSuccesses))
    complete = counts["tests"] > 0 and not any(v for k, v in counts.items() if k != "tests")
    broken = [t.id() for t, _ in result.errors + result.failures]
    return dict(counts=counts, failed_tests=broken, outcome=(
        "失败" if not result.wasSuccessful() else "通过" if complete else "未完整执行"))


def prove(name):
    fixture = REGRESSIONS[name]
    suite = FLOWS[name].suites[:1]
    test_path = "tests/test_" + suite[0] + ".cjs"
    # Keep fixtures on the knowledge-base volume and outside the application.
    with tempfile.TemporaryDirectory(prefix=".fynix-proof-", dir=BASE) as folder:
        copy = Path(folder)
        for rel in (*fixture.sources, test_path):
            source = (APP / rel).resolve(strict=True)
            if not source.is_relative_to(APP.resolve()):
                raise ValueError("来源越出当前应用目录")
            (copy / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, copy / rel)
        target = copy / fixture.sources[0]
        content = target.read_bytes()
        if content.count(fixture.original.encode()) != 1:
            raise ValueError("实现已变更，先更新反例，未判通过")
        digest = hashlib.sha256(content).hexdigest()
        code, before, _ = run_node(copy, suite, fixture.test)
        if code or before["pass"] != 1 or before["tests"] != 1:
            raise ValueError("副本基线未通过或指定断言缺失")
        target.write_bytes(content.replace(fixture.original.encode(), fixture.broken.encode()))
        code, bad, tap = run_node(copy, suite, fixture.test)
        failed = re.search(r"^not ok \d+ - " + re.escape(fixture.test) + r"\s*$", tap, re.M)
        if code != 1 or bad["tests"] != 1 or bad["fail"] != 1 or not failed or "ERR_ASSERTION" not in tap:
            raise ValueError("没有在指定行为断言处复现，不能把环境异常算成检出")
        target.write_bytes(content)
        code, after, _ = run_node(copy, suite, fixture.test)
        if code or after != before or (APP / fixture.sources[0]).read_bytes() != content:
            raise ValueError("恢复后未通过或原实现已变化")
        return {"case": name, "test": fixture.test, "source": fixture.sources[0], "sha256": digest,
                "baseline": before, "injected": bad, "restored": after}


def main():
    p = argparse.ArgumentParser(description="【fynix】自动剪辑工具验收。plan 仅读计划，run 跑离线测试，prove 在副本复现，probe 检查离线浏览器夹具。")
    p.add_argument("action", choices=("plan", "run", "prove", "probe"))
    p.add_argument("area", choices=(*FLOWS, "all"))
    p.add_argument("--json", action="store_true")
    args = p.parse_args()
    names = list(FLOWS) if args.area == "all" else [args.area]
    if args.action == "probe":
        names = [n for n in names if n in ("queue", "list")]
        if not names:
            p.error("仅 queue、list 有离线浏览器夹具")
    results = []
    for name in names:
        flow = FLOWS[name]
        row = dict(area=name, cases=flow.cases, route=flow.route, fix=flow.fix,
                   evidence=flow.evidence, suites=flow.suites, live="未测")
        try:
            if args.action == "plan":
                row["outcome"] = "计划"
            elif args.action == "run":
                row.update(run_suites(flow))
            elif args.action == "probe":
                row.update(run_probe(name))
            else:
                row.update(proof=prove(name), outcome="反例检出")
        except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
            reason = f"文件或进程错误 errno={exc.errno}" if isinstance(exc, OSError) else (
                str(exc) if isinstance(exc, ValueError) else "本轮超时")
            row.update(outcome="未完成", reason=reason)
        results.append(row)
        if not args.json:
            print(name, "、".join(flow.cases), row["outcome"], flow.route)
            print(" ", flow.fix, "→", flow.evidence)
            target = f"test_{name}_probe.py" if args.action == "probe" else " ".join(f"test_{key}.cjs" for key in flow.suites)
            print(" ", target, row.get("counts", row.get("reason", "")), *row.get("failed_tests", []))
            if args.action == "plan":
                print(f"  按范围选 run {name}，在副本核对反例用 prove {name}。", end="")
                print(f"定位器与界面夹具用 py -3.14 执行 probe {name}。" if name in ("queue", "list") else "")
            if "proof" in row:
                print("  基线通过 → 注入后指定断言失败 → 还原通过", row["proof"]["test"])
    if args.json:
        print(json.dumps(results, ensure_ascii=False))
    else:
        print("仅本机源码与隔离副本。岗位实站、实际屏幕和业务写入均未测。")
    return int(any(r["outcome"] not in ("计划", "通过", "反例检出") for r in results))


if __name__ == "__main__":
    raise SystemExit(main())
