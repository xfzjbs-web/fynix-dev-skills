"""Replay sanitized feature requests against the live pre-edit command, without business actions."""
import csv
import re
import subprocess
import sys
from statistics import median

if __package__:
    from . import task_rules as tr
else:
    import task_rules as tr


def replay():
    with (tr.ROOT / "分析" / "开工需求回放.csv").open(encoding="utf-8-sig", newline="") as f:
        samples = list(csv.DictReader(f))
    if not samples or len({row["需求短句"] for row in samples}) != len(samples):
        raise ValueError("需求短句为空或重复")
    for row in samples:
        task = row["需求短句"]
        # Only the task is passed to the live command, never the expected ID or keywords.
        output = subprocess.check_output(
            [sys.executable, "-X", "utf8", "-B", str(tr.ROOT / "scripts" / "task_rules.py"),
             "自动剪辑工具", task, "--mode", "功能", "--start", "--brief"],
            text=True, encoding="utf-8",
        ).strip()
        ids = re.findall(r"^\[([a-f0-9]{8})\]", output, re.M)
        missing = [w for w in row["要点"].split("+") if w not in output]
        yield row, ids, missing, len(output)


if __name__ == "__main__":
    results = list(replay())
    before = after = failures = 0
    for row, ids, missing, length in results:
        target = row["目标短号"]
        before += row["原首条"] == target
        after += ids == [target]
        if ids != [target] or missing:
            failures += 1
            print(row["需求短句"], "预期", target, "实际", ids, "缺少要点", missing)
    print("回放", len(results), "条，原首条匹配", before, "当前首条匹配", after,
          "当前编号和要点同时匹配", len(results) - failures)
    for label, lengths in (
        ("原版", [int(r[0]["原输出字数"]) for r in results]),
        ("当前", [r[3] for r in results]),
    ):
        print(label, "输出字符数中位数", median(lengths), "最长", max(lengths))
    raise SystemExit(bool(failures))
