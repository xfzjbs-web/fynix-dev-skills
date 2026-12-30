"""Recount manually classified Fynix incidents without treating supplements as new cases."""
import csv
from collections import Counter, defaultdict

if __package__:
    from . import task_rules as tr
else:
    import task_rules as tr


def read_cases(root=tr.ROOT):
    keys = tr.catalog(root)["自动剪辑工具"]
    dated = {}
    for match in tr.CASE.finditer((root / tr.RULES).read_text(encoding="utf-8-sig")):
        key = match.group(1)
        if key in keys:
            if key in dated:
                raise ValueError("规则正文短号重复 " + key)
            dated[key] = match.group().split("-")[1]
    labels = {}
    with (root / "分析" / "案例分类.csv").open(encoding="utf-8-sig", newline="") as source:
        for row in csv.DictReader(source):
            key = row["案例短号"]
            if key in labels or key not in dated or not row["主类"] or not row["具体失误"]:
                raise ValueError("分类行重复、缺项或找不到原案例 " + str(key))
            labels[key] = row["主类"]
    if not labels:
        raise ValueError("没有可统计的分类")
    return [(key, dated[key], label) for key, label in labels.items()], sorted(set(dated) - set(labels))


def report(cases):
    dates = sorted({day for _, day, _ in cases})
    counts = defaultdict(Counter)
    for _, day, label in cases:
        counts[label][day] += 1
    print("| 主类 | " + " | ".join(dates) + " | 合计 |")
    print("| --- " + "| ---: " * (len(dates) + 1) + "|")
    for label, per_day in sorted(counts.items(), key=lambda item: -sum(item[1].values())):
        print("|", label, "|", " | ".join(str(per_day[d]) for d in dates), "|", sum(per_day.values()), "|")
    totals = Counter(day for _, day, _ in cases)
    print("| 合计 |", " | ".join(str(totals[d]) for d in dates), "|", len(cases), "|")


if __name__ == "__main__":
    rows, missing = read_cases()
    report(rows)
    if missing:
        print("以上仅含已分类案例，尚待分类", "、".join(missing))
        raise SystemExit(1)
