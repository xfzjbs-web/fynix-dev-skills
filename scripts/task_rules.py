"""Read project-scoped checks from the local Markdown sources. No writes."""
import argparse
import re
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RULES = "Vibe Coding 实操规则.md"
INDEX = "经验索引.md"
GUIDE = Path("项目提示词") / "编码前通用规则.md"
MODES = ("文案", "只读", "修复", "功能", "界面", "重构")
CASE = re.compile(r"VES-\d{8}-([a-f0-9]{8})(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}")
ALIASES = {"剪辑工作台": "自动剪辑工具", "fynix剪辑工作台": "自动剪辑工具",
           "fynix自动剪辑工具": "自动剪辑工具", "fynix达人业务后台": "达人业务后台",
           "达人后台": "达人业务后台", "复刻台": "Fynix复刻台", "fynix复刻台": "Fynix复刻台"}


@dataclass
class Entry:
    key: str
    title: str
    action: str
    checks: list
    source: str
    scope: str = ""


def normalize(text):
    return re.sub(r"\s+", "", text.casefold())


def catalog(root=ROOT):
    projects = {}
    section = None
    for line in (root / INDEX).read_text(encoding="utf-8-sig").splitlines():
        if line.startswith("## "):
            name = line[3:].strip()
            if not re.fullmatch(r"[\w-]+", name):
                raise ValueError("请核对项目名称")
            section = projects.setdefault(name, {})
        elif line.startswith("- "):
            _, key, words = line.split("`", 2)
            if section is None or key in section or not words.strip():
                raise ValueError("索引重复或缺少检索词 " + key)
            section[key] = words.casefold().split()
    return projects


def rules(root=ROOT):
    """Only extract approved actions and checks. The incident narrative is not a rule."""
    title = field = action = scope = ""
    start = 0
    checks = []
    for n, line in enumerate((root / RULES).read_text(encoding="utf-8-sig").splitlines(), 1):
        heading = re.match(r"^#{2,3} (.+)", line)
        label = re.match(r"^\*\*(.+?)\*\*(.*)", line)
        case = CASE.search(line)
        if heading:
            title, start = heading[1], n
            action, field, scope, checks = "", "", "", []
        elif case:
            yield Entry(case[1], title, action, checks, f"{RULES}:{start}", scope)
            checks, field = [], ""
        elif label:
            field, text = label[1], label[2].strip()
            if field == "适用条件":
                scope = text
            elif field == "AI 应做的事":
                action = text
            elif is_check(field) and text:
                checks.append(text)
        elif line.strip():
            step = re.sub(r"^\d+\.\s*", "", line.strip()).replace("**", "")
            if field == "AI 应做的事":
                action += step
            elif is_check(field):
                if not re.fullmatch(r"[| :\-]+", step):
                    checks.append(step)


def is_check(field):
    return field.endswith(("验收", "验收用例")) and "补充" not in field


def paths(project, root=ROOT):
    file = Path("项目提示词") / (project + ".md")
    for n, line in enumerate((root / file).read_text(encoding="utf-8-sig").splitlines(), 1):
        item = re.match(r"^(\d+)\. \*\*(.+?)\*\*(.*)", line)
        if item:
            yield Entry("P" + item[1], item[2].rstrip("。"), "", [item[3].strip()],
                        f"{file.as_posix()}:{n}")


def entries(project, root=ROOT):
    project = ALIASES.get(normalize(project), project)
    index = catalog(root)
    if project not in index:
        raise ValueError("项目未收录，未检索其他项目。可选项目为 " + "、".join(index))
    keys = index[project]
    items = []
    if any(not k.startswith("P") for k in keys):
        items.extend(rule for rule in rules(root) if rule.key in keys)
    if any(k.startswith("P") for k in keys):
        items.extend(row for row in paths(project, root) if row.key in keys)
    if len(items) != len(keys) or {row.key for row in items} != keys.keys():
        raise ValueError("案例短号或提示词条目有缺失或重复，请核对索引。")
    return [(row, keys[row.key]) for row in items]


def rank(project, task, limit=3, root=ROOT):
    query = normalize(task)
    hits = []
    for row, terms in entries(project, root):
        if query == row.key.casefold():
            return [row]
        found = set()
        for term in terms:
            words = term.split("+")
            if all(w in query for w in words):
                found.update(words)
        if found:
            score = sum(len(t) for t in found if not any(t != u and t in u for u in found))
            hits.append((score, row))
    hits.sort(key=lambda hit: -hit[0])
    if not hits:
        return []
    # Suppress weak matches when a longer, more precise phrase also matched.
    return [row for score, row in hits if score * 2 > hits[0][0]][:limit]


def render(row, task, full=False):
    parts = [f"[{row.key}] {row.title}（{row.source}）"]
    query = normalize(task)
    if full or query == row.key.casefold():
        if row.scope:
            parts.append("适用条件　" + row.scope)
        if row.action:
            parts.append("做法　" + row.action)
        parts.extend("- " + check for check in row.checks)
        return "\n".join(parts)
    if row.action:
        sentences = re.split(r"(?<=。)", row.action)
        excerpt = "".join(sentences[:2]) if row.checks else row.action
        parts.append("做法摘录　" + excerpt + ("…" if excerpt != row.action else ""))
    if row.checks:
        pairs = {query[i:i + 2] for i in range(len(query) - 1)}

        def relevance(check):
            text = normalize(check)
            return sum(pair in text for pair in pairs)

        best = max(row.checks, key=relevance)
        parts.append("验收摘录　" + best)
    return "\n".join(parts)


def guide_rows(section):
    for line in section.splitlines():
        if not line.startswith("|"):
            continue
        cells = [v.strip() for v in line.strip("|").split("|")]
        if len(cells) != 3 or cells[0] == "场景" or cells[0].startswith("-"):
            continue
        yield cells


def risk_check(section, task, choice=None):
    """Select one scenario from the shared guide. Specific phrases beat short ones."""
    query = normalize(task)
    candidates = []
    for name, terms, check in guide_rows(section):
        if choice == name:
            return name, check
        for term in normalize(terms).split("、"):
            if term and term in query:
                candidates.append((len(term), name, check))
    if choice:
        raise ValueError("请按开工反例表选择场景，或省略 --risk")
    if candidates:
        _, name, check = max(candidates, key=lambda c: c[0])
        return name, check


def brief_risk(sections, task, choice=None):
    """Prefer an intended operation over a symptom. Never consult project data here."""
    query = normalize(task)
    defaults = {}
    matches = []
    for name, terms, check in guide_rows(sections["开工短例"]):
        if terms == "*":
            defaults[name] = check
        elif not choice or choice == name:
            for term in normalize(terms).split("、"):
                parts = term.split("+")
                if all(word and word in query for word in parts):
                    matches.append((sum(map(len, parts)), name, check))
    if matches:
        _, name, check = max(matches, key=lambda item: item[0])
        return name, check
    selected = risk_check(sections["开工反例"], task, choice)
    name = selected[0] if selected else "通用"
    return name, defaults[name]


def studio_hint(project, case, stage, files=(), *, area="", running=False):
    """The optional Studio pilot only suggests checks. Never run a suite here."""
    if project != "自动剪辑工具":
        return ""
    try:
        if __package__:
            from . import studio_verify as sv
        else:
            import studio_verify as sv
    except ImportError:
        return ""
    if area:
        return sv.hint(area, stage, running=True) if area in sv.FLOWS else ""
    name = sv.route_for(case.split("·")[0]) if case else sv.route_for_files(files)
    return sv.hint(name, stage, running=running) if name else ""


def brief_start(project, task, mode, sections, risk=None):
    """Give one work sample before editing. Keep the detailed lookup available."""
    if mode in ("文案", "只读"):
        raise ValueError("轻量任务沿用文案或只读路径")
    project = ALIASES.get(normalize(project), project)
    known = project in catalog()
    rows = rank(project, task, limit=1) if known and not risk else []
    focus = {"功能": "以已有路径作对照，先定新行为与不变项。",
             "修复": "先复现原偏差，暂不能复现就注明缺口。",
             "界面": "先查实际角色、窗口和可见操作。",
             "重构": "先列调用方，保留改前输出和副作用基线。"}
    heading = f"【改前 · {mode}】定位本次入口、同类实现和旧测试。{focus[mode]}"
    if rows:
        row = rows[0]
        check = render(row, row.title if normalize(task) == row.key.casefold() else task)
    else:
        name, advice = brief_risk(sections, task, risk)
        check = f"【反例 · {name}】{advice}"
        if not known:
            heading += "仅用通用检查。"
    pilot = studio_hint(project, rows[0].key, "edit") if rows else ""
    action = "改后复跑反例和相邻入口，未测单列。" + pilot if pilot else "按当前约定选一项反例加入测试或验收步骤。改后复跑并查一处相邻路径，未测单列。"
    return heading + "\n" + check + "\n【落实】" + action


def daybreak_notice(task, mode, risk=None, *, security_change=False, milestone=False):
    """Suggest a user decision only. Never infer consent or contact a service."""
    reasons = []
    if mode not in ("文案", "只读"):
        words = (
            "安全功能", "身份认证", "登录鉴权", "登录验证", "登录逻辑", "密码重置", "会话隔离",
            "会话凭据", "鉴权", "访问控制", "权限", "角色授权", "授权范围", "撤权", "越权",
            "数据隔离", "租户隔离", "密钥", "令牌", "签名链接", "私有文件", "敏感数据",
            "日志脱敏", "文件上传", "文件下载", "外部接口", "支付", "扣费", "额度校验",
            "扣额度", "扣减额度", "额度扣减", "扣款",
            "oauth", "apikey", "webhook",
        )
        query = normalize(task)
        if security_change or risk == "权限" or any(w in query for w in words):
            reasons.append("安全相关改动")
    if milestone:
        reasons.append("大阶段已完成")
    if not reasons:
        return ""
    return ("【Daybreak 提醒候选 · " + "、".join(reasons) + "】未启动。按实际改动核实，"
            "同范围合并提醒，说明理由、版本范围、处理方式、数据与用量影响。"
            "仅经用户对本次范围明确确认后才可执行。未确认继续其他已授权工作。")


def main():
    p = argparse.ArgumentParser(description="按项目和脱敏业务词查验收经验。也可直接查询条目短号。")
    p.add_argument("project")
    p.add_argument("task")
    p.add_argument("--limit", type=int, choices=(1, 2, 3))
    p.add_argument("--mode", choices=MODES, help="按本轮实际范围选取开工提示。省略时仅查询经验。")
    p.add_argument("--start", action="store_true", help="开工前选一个通用反例和最相关的项目检查，需指定 --mode。")
    p.add_argument("--brief", action="store_true", help="与 --start 同用。只给一项改前检查，指定 --risk 时改用对应通用短例。")
    p.add_argument("--risk", help="与 --start 同用。按通用规则中开工反例表的场景名指定重点。")
    p.add_argument("--security-change", action="store_true", help="本轮涉及安全功能，仅给出确认提醒。")
    p.add_argument("--milestone-complete", action="store_true", help="大阶段实际完成时仅给出确认提醒。")
    args = p.parse_args()
    if args.start and not args.mode:
        p.error("--start 需明确 --mode，不能从业务词推断写入权限")
    if args.brief and (not args.start or (args.limit or 1) != 1):
        p.error("--brief 需与 --start 同用，只选择一项检查")
    if args.risk and not args.start:
        p.error("--risk 需与 --start 同用")
    if args.start or args.security_change or args.milestone_complete:
        notice = daybreak_notice(args.task if args.start else "", args.mode, args.risk,
                                 security_change=args.security_change, milestone=args.milestone_complete)
        if notice:
            print(notice)
        if not args.start:
            return
    try:
        if args.mode:
            chunks = re.split(r"(?m)^## (.+)$", (ROOT / GUIDE).read_text(encoding="utf-8-sig"))
            sections = dict(zip(chunks[1::2], chunks[2::2]))
            if not all(sections.get(k, "").strip() for k in ("通用", args.mode)):
                raise ValueError("开工规则缺少所选章节，请核对 " + GUIDE.as_posix())
            if args.brief and args.mode not in ("只读", "文案"):
                print(brief_start(args.project, args.task, args.mode, sections, args.risk))
                return
            if args.mode not in ("文案", "只读"):
                print(sections["通用"].strip())
            print(f"【{args.mode}】{sections[args.mode].strip()}")
            if args.mode == "文案":
                return
            if args.start and args.mode != "只读":
                selected = risk_check(sections.get("开工反例", ""), args.task, args.risk)
                if selected:
                    print(f"【反例 · {selected[0]}】{selected[1]}")
                else:
                    print("【反例 · 通用】用一个已知正常样本，只改变本次涉及的一个条件。先写清两者预期差别，再核对实际结果。")
            project = ALIASES.get(normalize(args.project), args.project)
            if project == "通用" or project not in catalog():
                print("项目未收录，仅提供通用开工指导。")
                return
        rows = rank(args.project, args.task, args.limit or (1 if args.start else 3))
    except (OSError, ValueError) as exc:
        p.error(str(exc))
    if not rows:
        print("本项目无直接匹配。可换业务词再查，按当前需求与项目证据推进。")
        return
    if args.mode == "只读":
        for row in rows:
            path, _, line = row.source.rpartition(":")
            print(f"[{row.key}] {row.title}（{ROOT / path}，第 {line} 行）")
            if row.scope:
                print("适用条件　" + row.scope)
        print("按出处核对已有记录，列出支持判断的证据与缺口。涉及写入的示例只作后续验证建议。")
        return
    if len(rows) > 1:
        print("仅供当前任务筛选。用方括号内的短号替换检索词可展开做法与验收项。")
    print("\n\n".join(render(row, args.task, full=len(rows) == 1 and not args.start) for row in rows))
    if args.start and not args.risk:
        pilot = studio_hint(project, rows[0].key, "edit")
        if pilot:
            print("【落实】" + pilot)


if __name__ == "__main__":
    main()
