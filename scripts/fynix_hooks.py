"""Local Codex advisory hooks. Tool input is data, never a command to run or log."""
import hashlib
import json
import ntpath
import re
import sqlite3
import sys
import time
from contextlib import closing
from pathlib import Path

HOME = Path.home()
STATE = HOME / ".codex" / "fynix-reminders"
HERE = Path(__file__).resolve().parent
STUDIO, OPS, REMIX, GENERAL = "自动剪辑工具", "达人业务后台", "Fynix复刻台", "通用"
ROOTS = {STUDIO: "d:/自动剪辑/fynixstudio", OPS: "d:/fynix达人业务后台",
         REMIX: "d:/视频复刻提示词agent"}
PRE, POST = "PreToolUse", "PostToolUse"
LIMIT = 2 * 1024 * 1024
CODE = re.compile(r"\.(?:[cm]?[jt]sx?|vue|svelte|pyi?|rb|go|rs|java|kt|dart|swift|php|c[sp]?|cpp|hpp|h|sql|html?|s?css|less|sh|ps1|bat|cmd|ya?ml|toml|graphql|proto|csproj|gradle)$", re.I)
TEST_PATH = re.compile(r"(?i)(?:^|[/\\._-])(?:tests?|specs?|e2e|playwright|qa|acceptance|验收)(?:[/\\._-]|$)")
PATCH = re.compile(r"(?m)^\*\*\* (?:Add File|Update File|Delete File|Move to): (.+?)\r?$")
WRITE = re.compile(r"""(?i)(?:^|[;\n|&]\s*)(?:set-content|add-content|out-file|new-item|copy-item|move-item|tee|sed\s+-\w*i|apply_patch)\b|(?:\.write_(?:text|bytes)|writeFile(?:Sync)?)\s*\(|\s>{1,2}\s*['"]?[\w./\\:-]+\.\w+""")
SHELL_FILE = re.compile(r"""(?i)(?:^|[\s('"=])([^\s'"<>|;()=]+\.\w{1,10})(?=$|[\s'";,)])""")
RUN = r"(?im)(?:^|[;\n|&])\s*(?:&\s*)?"
EXEC = r"""(?:["']?[^\s'"]*[/\\])?(?:python(?:\d+(?:\.\d+)?)?|py|node|npx|npm|pnpm|yarn|bun|deno|uv|poetry|pwsh|powershell|bash|sh|cargo|go|dotnet|mvn|gradlew?|make|cmake|tox|hatch)(?:\.exe|\.cmd)?["']?\s+"""
TEST = re.compile(RUN + r"(?:(?:pytest|jest|vitest|playwright|mocha|phpunit|ctest|tox)\b|" +
                  EXEC + r"(?!-(?:c|e)\s)[^\n;|&]{0,500}?(?:\b(?:pytest|unittest|vitest|jest|playwright|cypress|e2e|test|tests|ctest|check|verify|lint|typecheck|build)\b|(?:\b|_)(?:test_|qa[/\\_-]|tests[/\\]|acceptance|browser[_-]|smoke[_-]|build[_-]|验收|回归)|[_.-](?:test|spec|tests|browser|smoke)\.))")
DELIVER = re.compile(RUN + r"(?:(?:git(?:\s+-C\s+\S+)?\s+(?:push|commit))|gh\s+(?:pr\s+(?:create|merge)|release\s+create)|(?:npm|pnpm|yarn|cargo|dotnet)\s+publish|docker\s+(?:push|compose\s+up)|kubectl\s+(?:apply|rollout)|(?:npm|pnpm|yarn|make)\s+(?:run\s+)?(?:release|deploy)|(?:python|py|node|pwsh|bash)\s+[^;\n|&]{0,120}?\b(?:deploy|publish|release)(?:[_-]\w+)?\.\w+)\b")
BROWSER = re.compile(r"^(?:mcp__cua_repl__js|mcp__[^ ]*playwright__browser_\w+)$")
LABELS = {"edit": "修改", "fixture": "编写验收", "verify": "验收前",
          "report": "汇报前", "deliver": "交付前"}
PILOT_RUN = re.compile(
    r"""(?i)(?:python|py)(?:\.exe)?(?:\s+(?:-3\.14|-X\s+utf8|-B))*\s+['"]?"""
    + re.escape((HERE / "studio_verify.py").as_posix())
    + r"""['"]?\s+(run|probe|prove)\s+([a-z]+)(?:\s+--json)?""")


def norm(path):
    return ntpath.normpath(str(path)).replace("\\", "/").casefold()


def within(path, root):
    return path == root or path.startswith(root + "/")


def remix_worktree(path):
    # Only check a local Codex worktree's Git pointer. Never execute git or
    # follow an arbitrary path supplied by a repository.
    base = norm(HOME / ".codex" / "worktrees")
    if not within(path, base):
        return None
    expected = ROOTS[REMIX] + "/.git"
    here = Path(path)
    for directory in (here, *here.parents):
        if norm(directory) == base:
            break
        link = directory / ".git"
        if not link.is_file() or link.is_symlink():
            continue
        with link.open(encoding="utf-8-sig") as f:
            head, sep, value = f.read(2048).strip().partition(": ")
        gitdir = norm(ntpath.join(str(directory), value))
        if head != "gitdir" or not sep or ntpath.dirname(gitdir) != expected + "/worktrees":
            return None
        with (Path(gitdir) / "commondir").open(encoding="utf-8-sig") as f:
            common = norm(ntpath.join(gitdir, f.read(2048).strip()))
        return norm(directory) if common == expected else None


def project(cwd, files):
    base = norm(cwd)
    if not re.match(r"^[a-z]:/", base):
        return GENERAL
    roots = dict(ROOTS)
    try:
        worktree = remix_worktree(base)
    except (OSError, ValueError):
        return GENERAL
    if worktree:
        roots[REMIX] = worktree
    paths = [norm(ntpath.join(base, f)) for f in files] or [base]
    for name, root in roots.items():
        if not within(base, root) and not (name == STUDIO and base == "d:/自动剪辑"):
            continue
        if all(within(p, root) for p in paths):
            if name == REMIX and any("game" in p[len(root):].split("/") for p in [base, *paths]):
                return GENERAL
            return name
    return GENERAL


def is_code(path):
    return CODE.search(path) or ntpath.basename(path.lower()) in (
        "package.json", "tsconfig.json", "dockerfile", "makefile", "cargo.lock", "go.mod")


def directory_hints(command):
    # Explicit directory arguments matter when the session starts one level
    # above a project. Do not infer its identity from the preceding operation.
    return re.findall(r"""(?:^|\s)(?:-C|-s|--start-directory|--prefix|--dir|--cwd)\s+['"]?([^\s'";|&]+)""",
                      command)


def classify(event):
    phase = event.get("hook_event_name")
    tool = event.get("tool_name", "")
    if phase not in (PRE, POST):
        return None
    if BROWSER.fullmatch(tool):
        # Ignore browser arguments, content and screenshots entirely.
        return ("verify", [], "", True) if phase == PRE else None
    if tool not in ("Bash", "apply_patch"):
        return None
    command = event["tool_input"]["command"]
    if not isinstance(command, str):
        return None
    if tool == "apply_patch":
        if phase != PRE:
            return None
        files = [p for p in PATCH.findall(command) if is_code(p)]
        if not files:
            return None
        text = "\n".join([*files, *(x[1:] for x in command.splitlines() if x.startswith("+"))])
    else:
        lines = command.strip()[:24000]
        if not lines:
            return None
        if DELIVER.search(lines):
            return ("deliver", directory_hints(lines), "", False) if phase == PRE else None
        pilot = PILOT_RUN.fullmatch(lines.replace("\\", "/"))
        if pilot and project(event.get("cwd", ""), []) == STUDIO:
            return ("verify" if phase == PRE else "report", [], pilot[2].lower(), False)
        files = [p for p in SHELL_FILE.findall(lines) if is_code(p)]
        if TEST.search(lines):
            return ("verify" if phase == PRE else "report", files + directory_hints(lines), "", False)
        if phase == POST or not files or not WRITE.search(lines):
            return None
        text = " ".join(files)
    stage = "fixture" if all(TEST_PATH.search(p) for p in files) else "edit"
    return stage, files, text[:16000], False


# Translate only observed implementation vocabulary to the existing knowledge
# base. No tool text, path or command is interpolated into developer context.
SIGNALS = (
    (r"bookings?|预约", "预约"), (r"idempoten|并发重试|retry|重发|重试", "重试"),
    (r"request[_-]?id|请求标识", "请求标识"), (r"两天|multi[_-]?day", "两天"),
    (r"quota|daily_limit|每日上限", "每日上限"),
    (r"script_exchange|circulat|传阅", "脚本传阅"), (r"expir|到期|过期", "到期"),
    (r"open_at|开放时间|定时开放", "开放时间"), (r"deadline|截止时间", "截止时间"),
    (r"category_picker|video_category|视频分类", "视频分类"), (r"handoff|交付", "交付窗口"),
    (r"media_library|素材库", "素材库"), (r"mobile|窄屏|@media", "窄屏"),
    (r"script_exports|脚本导出", "脚本导出"), (r"format|格式", "格式框"),
    (r"review_frames|review_timing|逐帧", "逐帧定位"),
    (r"task_compare|任务对照", "任务对照"), (r"last-child|末列", "末列"),
    (r"account_daily|账户分析", "账户分析"), (r"subsidy|补贴", "补贴"),
    (r"ad_label_groups|标签组", "标签组"), (r"progress|进度", "进度"),
    (r"parent_category|sub_category|两级分类", "两级分类"),
    (r"prefill|set_value|回填", "回填"), (r"permission|权限", "权限"),
    (r"variable.frame.rate|变帧率|\bvfr\b", "变帧率"), (r"upload|上传", "上传"),
    (r"resume_upload|断点续传|续传", "续传"), (r"onblur|\.blur|失焦", "失焦"),
    (r"onchange|同值", "同值"), (r"select\b|下拉", "下拉"), (r"dialog|弹窗", "弹窗"),
    (r"filter|筛选", "筛选"), (r"creator_selection|达人库", "达人库"),
    (r"execution|执行子单", "执行子单"), (r"company.assets|公司资产", "公司资产"),
    (r"audio.plan|声音", "声音"), (r"prompt|提示词", "提示词"),
    (r"canvas|画布", "画布"), (r"preview|预览", "预览"),
)
SENSITIVE = re.compile(r"(?i)\b(?:oauth|webhook|auth|jwt|acl|payments?|secrets?)\b|check_permission|has_permission|verify_token|api_key|access_token|授权范围|登录鉴权|密钥|扣费")


def rules_module():
    if __package__:
        from . import task_rules as tr
    else:
        if sys.path[0] != str(HERE):
            sys.path.insert(0, str(HERE))
        import task_rules as tr
    return tr


def image_group_history(text):
    return bool(re.search(r"image_?groups?|图组", text, re.I) and re.search(
        r"category_?history|(?:change|update|set)_?categor(?:y|ies)|historical_?category"
        r"|改(?:图片)?分类|调整分类|分类调整|历史分类|分类不一致|旧图标记|回查原图", text, re.I))


def image_annotation_scope(text):
    if not re.search(r"image_?(?:group_?)?(?:annotations?|comments?)|(?:图片|图组|单图).{0,16}批注"
                     r"|批注.{0,12}(?:单图|当前图片)", text, re.I):
        return False
    return bool(re.search(r"all_?versions|current_?(?:image|version)|(?:comment|annotation)_?scope"
                          r"|批注范围|主批注|单图|按版本|当前图片|全部版本|当前版本|跨版", text, re.I))


def image_task_terms(text):
    """Share the same image-specific triggers for implementation and test edits."""
    if (re.search(r"image_?(?:library|batch|download)|batch_?download_?images?|图片", text, re.I)
            and re.search(r"(?:batch|bulk)_?(?:image_?)?download|can_?download|download_?allowed"
                          r"|批量(?:下载|保存|导出)|下载用途|导出资格|可下载标记|下载权限", text, re.I)):
        return "图片库 批量下载 导出资格 可下载标记 下载用途"
    if image_group_history(text):
        return "图组 改分类 历史分类 旧图标记"
    if image_annotation_scope(text):
        return "图组批注 按版本 单图 筛选 全部版本 当前图片 主批注计数"
    return ""


def qa_signout_check(text):
    """Only advise on test cleanup code, not ordinary UI close or logout actions."""
    if not re.search(r"browser[_-]?qa|验收脚本|浏览器验收|混测脚本|(?:^|[/\\])(?:qa|tests?|e2e)[/\\]", text, re.I):
        return False
    return bool(re.search(r"(?:verify|check|ensure|assert)[_-]?(?:logout|signout)"
                          r"|(?:logout|signout)[_-]?(?:fallback|after|result)|临时会话|提前关页|退出身份复查"
                          r"|主账号.{0,12}协同账号|退出.{0,12}GET.{0,4}兜底", text, re.I))


def studio_qa_terms(text):
    """Match scenarios shared by product changes and standalone QA scripts."""
    if (re.search(r"分类服务|原片|抽帧|媒体探测|ffprobe|extract[_-]?frames?|vision[_-]?(?:trial|worker|service)", text, re.I)
            and re.search(r"只读挂载|容器.{0,10}(?:权限|用户|特权|身份)|运行身份|进程身份|--user\b|--cap-drop\b|read_only\s*:", text, re.I)):
        return "临时分类服务 容器 只读挂载 运行身份 原片 媒体探测 抽帧"
    if (re.search(r"视觉模型|千问|qwen|vision[_-]?(?:model|provider)|试传.{0,10}模型", text, re.I)
            and re.search(r"试传|试用站|独立站|用量|模型回执|配置挂载|服务配置|回退"
                          r"|trial[_-]?batch|site[_-]?config|model[_-]?receipt|provider[_-]?fallback", text, re.I)):
        return "试传 视觉模型 试用站 配置挂载 回执 用量"
    targets = text.splitlines()[0] if text else ""
    if (re.search(r"(?:^|[\s/\\])undefined[/\\][^\n]*\.(?:py|ps1|[cm]?js)\b", targets, re.I)
            or (re.search(r"独立核对目录|独立验收目录", text) and re.search(r"临时(?:数据处理)?(?:工具|脚本)", text))
            or (re.search(r"(?:qa|trial|audit|acceptance)[_-]?dir\b", text, re.I)
                and re.search(r"(?:writeFile(?:Sync)?|write_text|write_bytes)\s*\(", text, re.I)
                and re.search(r"""\.(?:py|ps1|[cm]?js)['"]""", text, re.I))):
        return "独立核对目录 临时工具 异步 目录变量 路径 undefined"
    if qa_signout_check(text):
        return "浏览器验收 临时会话 主账号 协同账号 提前关页 退出 身份复查"
    # File plus changed behavior. A shared filename alone is insufficient.
    if re.search(r"\bvideo_catalog\.js\b", text, re.I) and re.search(r"\blevel_(?:one|two)\b", text):
        return "原片设置 两级分类 重开 回填"
    if re.search(r"\bmobile_publish\.js\b", text, re.I) and re.search(
            r"\|\|\s*d\.is_visible(?:\s*===\s*true)?\s*\)\s*return|back.{0,30}(?:sku|product)", text, re.I):
        return "参考片登记 返回修改 SKU is_visible"
    if re.search(r"\bbatches\.js\b", text, re.I) and re.search(r"\bis_visible\b", text):
        return "混剪弹窗 预检 复用全排列 最低差异 is_visible"
    if re.search(r"\btri_compare\.js\b", text, re.I) and re.search(
            r"""shotControls|(?:prev|next)\.prop\(\s*['"]disabled['"]""", text, re.I):
        return "成片对比 跳镜 上一镜 下一镜 首尾镜 播放时钟"
    if re.search(r"\bbookings\.js\b", text, re.I) and re.search(r"\bshifted\([+-]?7\)|weekPicker", text, re.I):
        return "预约日历 下周按钮 可用末日 切换周"
    if (re.search(r"窄屏|分屏|手机|移动|断点|@media|mobile|breakpoint", text, re.I)
            and ((re.search(r"脚本列表|script[_-]?list", text, re.I) and re.search(r"版本|version|revision", text, re.I))
                 or (re.search(r"工程列表|(?:project|fynix_edit)[_-]?list", text, re.I) and re.search(r"状态|status", text, re.I))
                 or ("脚本版本" in text and "工程状态" in text))):
        return "脚本列表 版本 工程列表 状态 移动 断点"
    if ((re.search(r"脚本列表|脚本库|script[_-]?(?:list|library)", text, re.I)
         and re.search(r"产品名|目标规格|关联信息|关联字段|结果区|列宽|表头|product[_-]?name|target[_-]?sku"
                       r"|scroll[_-]?width|client[_-]?width|text-overflow|column[_-]?width", text, re.I))
            or ("多级列表" in text and re.search(r"关联字段|关联信息|相邻字段|产品名", text))
            or ("主信息" in text and "关联信息" in text and re.search(r"可读|匹配", text))):
        return "脚本列表 多级列表 主信息 关联信息 匹配 关联字段 结果区 产品名 目标规格 总数"
    if TEST_PATH.search(text) and (
            (re.search(r"消息类别|消息筛选|消息列表|messages?[_-]?(?:categor(?:y|ies)|filter|list)", text, re.I)
             and re.search(r"行数|固定等待|固定时间|命中行|空态|查询返回|留言|原片提醒|列表.{0,6}详情"
                           r"|wait[_-]?for[_-]?(?:timeout|response)|expect[_-]?response|row[_-]?count", text, re.I))
            or ("原片" in text and "留言" in text and re.search(r"所选成员|收件人|第二条", text))):
        return "消息类别 消息筛选 原片 留言 所选成员 第二条 收件人 命中行 空态 行数"
    if TEST_PATH.search(text) and (
            (re.search(r"脚本分发|脚本传阅|script[_-]?(?:distribution|exchange)|circulation", text, re.I)
             and re.search(r"工作组|临时组|测试组|隔离账号|隔离数据|按时查收|(?:test|temporary|temp|work)[_-]?group", text, re.I))
            or (re.search(r"跨角色|测试稿|分发前", text) and re.search(r"临时工作组|临时组|测试工作组", text))):
        return "复用跨角色场景 脚本分发 临时工作组 测试稿 隔离账号 按时查收 撤回 成员 样本版本"
    if TEST_PATH.search(text) and (
            re.search(r"独立验收.{0,8}换样|验收换样|跨岗位更换样本|原片名称.{0,6}上批名称", text)
            or (re.search(r"整批复验|单独复验|复验入口|更换样本|batch[_-]?rerun|rerun[_-]?batch", text, re.I)
                and re.search(r"原片|验收入口|旧测试名称|账号保留|账号筛选|筛选条件|saved[_-]?filters?", text, re.I))
            or (re.search(r"干净浏览器|新浏览器|测试账号|test[_-]?account|fresh[_-]?browser", text, re.I)
                and re.search(r"原片名称|旧片名|样片|账号保存|同一批原片|saved[_-]?filters?", text, re.I))
            or (re.search(r"产品候选|product[_-]?candidate", text, re.I)
                and re.search(r"等待(?:素材)?卡片|样片列表|卡片列表|进度名|wait[_-]?for[_-]?cards", text, re.I))):
        return "独立验收 换样 整批复验 测试账号 原片名称 产品候选 等待素材卡片 进度名"
    if TEST_PATH.search(text) and (
            (re.search(r"工程素材|project[_-]?(?:materials?|assets?)", text, re.I)
             and re.search(r"隔离批次|当前样本|产品总数|追加样片|sample[_-]?batch|fixture[_-]?ids", text, re.I))
            or (re.search(r"区间批注|(?:interval|range)[_-]?annotation", text, re.I)
                and re.search(r"重绘|保存回执|处理响应|wait[_-]?for[_-]?response|redraw", text, re.I))
            or (re.search(r"合集|(?:clip|video|test)[_-]?collections?(?:\b|[_-])|collections?[_-]?(?:search|picker|dialog)", text, re.I)
                and re.search(r"延迟查询|延迟合集查询|延迟响应|暂存响应|测试路由|可选文本|optional[_-]?text"
                              r"|route\.fetch\s*\(|delay[_-]?response", text, re.I))):
        return "隔离批次 工程素材 当前样本 当前操作 区间批注 重绘 保存回执 合集 延迟查询 暂存响应 未处理事件"
    if (re.search(r"上传|upload", text, re.I)
            and (re.search(r"下一批|沿用(?:上传)?(?:配置|设置|复选框)|上传设置.{0,4}沿用"
                           r"|reuse[_-]?(?:upload[_-]?)?(?:settings|config)|keep[_-]?for[_-]?next[_-]?batch", text, re.I)
                 or ("提醒" in text and "留言" in text))):
        return "直接上传 沿用上传配置 下一批 上传设置 沿用复选框 留在上传页 提醒对象 留言"
    if (re.search(r"预设分享|分享预设|预设.{0,8}(?:定向分享|停止分享|分享给)|筛选预设.{0,4}分享"
                  r"|标签筛选.{0,4}误开视频分类|preset[_-]?shar(?:e|ing)|share[_-]?preset", text, re.I)
            or all(term in text for term in ("上传设置", "文件名匹配", "拍摄日期"))):
        return "预设分享 筛选预设 定向分享 停止分享 旧窗口 标签筛选 专有入口 视频分类 上传设置 文件名匹配 拍摄日期"
    if (("保存回调" in text and re.search(r"临时编号|路由", text))
            or (re.search(r"脚本|script[_-]?(?:form|editor)|video[_-]?script", text, re.I)
                and (re.search(r"连续创建|连续新建|续建|保存并新建|保存后继续新建|save[_-]?and[_-]?new"
                               r"|continue[_-]?after[_-]?save", text, re.I)
                     or (re.search(r"after[_-]?save", text, re.I)
                         and re.search(r"get[_-]?route|load[_-]?categor", text, re.I))))):
        return "脚本 手动保存后继续新建 连续创建 续建 保存回调 路由 临时编号 分类读取"
    if (re.search(r"停用一场|单场停用|停用场次|排期.{0,8}停用|页脚样式.{0,8}确认按钮", text)
            or (re.search(r"预约|排期|booking|reservation|schedule", text, re.I)
                and re.search(r"""(?:disable|restore)[_-]?(?:single[_-]?)?slot|locator\s*\(\s*['"][^'"]{0,80}\.(?:modal-footer|btn-primary)""", text, re.I))):
        return "管理员 仅停用一场 单场停用 恢复 相邻场次 排期 最上层确认框 确认按钮 页脚样式"
    if TEST_PATH.search(text) and (
            (re.search(r"预约|booking|reservation", text, re.I)
             and (re.search(r"实际权限|岗位.{0,12}独立验收|机位.{0,8}(?:可见|权限|授权|空列表)"
                            r"|resource[_-]?(?:visibility|permission)|role[_-]?access", text, re.I)
                  or (re.search(r"队列|queue", text, re.I)
                      and re.search(r"周选择器|按日|切换|返回|week[_-]?selector|daily[_-]?dialog", text, re.I))))
            or ("受限机位" in text and re.search(r"编导|获准场地", text))):
        return "预约 独立验收 岗位 实际权限 受限机位 获准场地 按日弹窗 预约队列 返回 周选择器"
    if (re.search(r"预约|booking|reservation", text, re.I)
            and re.search(r"切换?周|换周|周切换|切换日期|日期切换|上周按钮|下周按钮|日历.{0,6}(?:下周|下一周|末端)"
                          r"|可用末日|日期边界|旧按钮|日期目标|(?:prev(?:ious)?|next|change|switch)[_-]?week"
                          r"|week[_-]?(?:nav|switch|boundary)|last[_-]?available[_-]?(?:day|date)", text, re.I)):
        return "按日预约 预约日历 切换周和日期 可用末日 下周按钮 日期目标 旧按钮"
    if (re.search(r"预约|booking|reservation", text, re.I)
            and re.search(r"离线对话框|当前人|身份.{0,6}路由|路由.{0,6}身份|异步错序|同一?场.{0,6}重复点击"
                          r"|frappe\.(?:session\.user|get_route\s*\()|current[_-]?user", text, re.I)):
        return "预约页面 身份 路由 当前人 离线对话框 日期栏"
    if ((re.search(r"业务报表|业务页|业务日期|business[_-]?report", text, re.I)
         and re.search(r"日期.{0,5}(?:下钻|明细|按钮)|date[_-]?(?:drilldown|button)", text, re.I))
            or ("图表刻度" in text and "日期" in text)):
        return "业务报表 业务日期下钻 日期按钮 图表刻度 同名 明细请求"
    if ((re.search(r"两组对照|个人对照|临时组对照|comparison", text, re.I)
         and re.search(r"xlsx|excel|工作表原值|截图标签|screenshot[_-]?label", text, re.I))
            or (re.search(r"xlsx|excel|工作表", text, re.I)
                and re.search(r"""单元格坐标|空单元格|空列|物理顺序|cell\.attrib\[['"]r['"]\]|cell\.coordinate""", text, re.I))
            or ("截图标签" in text and "中文" in text)):
        return "两组对照 Excel XLSX CSV 工作表 单元格坐标 空单元格 截图标签 中文"
    if (re.search(r"创作分析|两组对照|creati(?:ve|on)[_-]?analysis", text, re.I)
            and re.search(r"下载|通用导出|导出组件|两组同出文件|download[_-]?(?:button|tool)|shared[_-]?export", text, re.I)):
        return "创作分析 两组对照 通用下载按钮 下载控件 导出组件 搜索组件 独立界面测试"
    if (re.search(r"主对照|带教对照|临时组对照|分组对照|创作分析|comparison|creati(?:ve|on)[_-]?analysis", text, re.I)
            and re.search(r"主对照.*带教对照|输入校验|允许字段|未知字段|对照字段校验|集合减字典|键视图"
                          r"|allowed[_-]?fields|mentor[_-]?comparison", text, re.I)):
        return "个人 分组 临时组对照 输入 主对照 带教对照 允许字段 键视图 校验 取数"
    if (re.search(r"账户目录|广告主明细|account[_-]?directory|advertiser[_-]?details?", text, re.I)
            and re.search(r"跨页|切换平台|空平台|只看已选|初始平台|下拉|platform[_-]?select|change[_-]?platform"
                          r"|selected[_-]?only|cross[_-]?page", text, re.I)):
        return "账户目录 广告主明细 跨页选择 切换平台 初始平台 空平台请求 只看已选"
    if (re.search(r"账户指标|账户报表|推广登记|表头|列名|account[_-]?(?:metrics?|report)|metric[_-]?header", text, re.I)
            and re.search(r"排序按钮|排序箭头|排序图标|常用列名|无障碍操作名|sort[_-]?(?:arrow|button|icon)", text, re.I)):
        return "账户指标列 排序按钮 推广登记 常用列名 默认排序 排序箭头 无障碍操作名 最右列"
    if ((re.search(r"通用回放|报表回放|回放模块|replay", text, re.I)
         and re.search(r"账户指标目录|账户排序|account[_-]?metrics?|metric[_-]?catalog", text, re.I))
            or (re.search(r"广告账户|账户报表|平台报表|平台日报|(?:account|platform)[_-]?report", text, re.I)
                and re.search(r"指标.{0,5}排序|排序.{0,5}指标|sort[_-]?(?:by[_-]?)?metric|metric[_-]?sort", text, re.I))):
        return "通用回放 账户指标目录 广告账户 账户报表 平台报表 指标排序 创作分析"
    if (re.search(r"标签分析|tag[_-]?analysis", text, re.I)
            and re.search(r"sku|规格|并行回填|可见选值|(?:商品|产品)(?:筛选|过滤|回填)|product[_-]?filter", text, re.I)):
        return "标签分析 商品 规格 SKU 并行回填 重绘 可见选值 查询 导出"
    if ((re.search(r"直接衍生|衍生分析|direct[_-]?(?:derivation|derived)|derived[_-]?analysis", text, re.I)
         and re.search(r"归因期|商品筛选|首屏|重试|自动聚焦|auto[_-]?focus|attribution|product[_-]?filter", text, re.I))
            or ("商品筛选" in text and re.search(r"重试|窗口状态检查", text))):
        return "直接衍生 衍生分析 归因期候选 汇总 商品筛选 失败重试 窗口状态检查 首屏"
    if (re.search(r"同源时长|same[_-]?source[_-]?duration", text, re.I)
            or (re.search(r"引用校验|引用分析|reference[_-]?(?:validat|analysis|check)|审片精简(?:运行)?环境", text, re.I)
                and re.search(r"时长模块|按需导入|无条件导入|关键帧定位|duration", text, re.I))):
        return "引用校验 引用分析 同源时长 时长模块 审片 精简环境 关键帧定位 按需导入"
    if (re.search(r"评论规则|comment[_-]?rules?", text, re.I)
            and re.search(r"选词|试算|登记时间|父级查找|扩展字段|word[_-]?row|selected[_-]?words?"
                          r"|preview[_-]?rule|registered[_-]?at|rule[_-]?preview", text, re.I)):
        return "评论规则 选词行 试算 取消 返回 测试控件 登记时间 来源"
    if ((re.search(r"分镜|脚本|storyboard|script[_-]?(?:editor|style|format)", text, re.I)
         and re.search(r"字色|底色|清除颜色|清除格式|分镜格式.{0,10}(?:取消|还原|保存|清除)"
                       r"|(?:text|font|background|bg)[_-]?color|clear[_-]?(?:format|style)", text, re.I))
            or re.search(r"脚本打印|分镜打印|(?:script|storyboard)[_-]?print(?:ing)?\b|打印.{0,10}(?:临时文档|站点截图器)", text, re.I)):
        return "分镜格式 清除 还原 取消 保存 字色 底色 即时预览 脚本打印 临时文档 站点截图器"
    if ((re.search(r"摄像任务|摄像分镜核对|camera[_-]?tasks?", text, re.I)
         and re.search(r"分镜组件|独立加载|storyboard[_-]?(?:review|check)", text, re.I))
            or (re.search(r"脚本|分镜|script[_-]?(?:editor|exports?|style)|storyboard", text, re.I)
                and re.search(r"标色|调行高|行高|仅样式|只有样式|仅含格式|row[_-]?(?:height|color)", text, re.I))
            or (re.search(r"脚本导出|script[_-]?exports?", text, re.I)
                and re.search(r"扩展列|空行数组|extra[_-]?columns?", text, re.I))):
        return "脚本标色 调行高 摄像任务 分镜组件 独立加载 仅样式 无扩展列 表格导出"
    if ((re.search(r"分镜核对|storyboard[_-]?(?:review|check)", text, re.I)
         and re.search(r"入口|文案复制|复制文案|组件依赖|copy[_-]?(?:text|copywriting)|load[_-]?scripts?", text, re.I))
            or (re.search(r"点位编辑|互动分析|point[_-]?editor|interaction[_-]?analysis", text, re.I)
                and re.search(r"文案复制|复制文案|copy[_-]?storyboard[_-]?text", text, re.I))):
        return "分镜核对组件 入口 文案复制 点位编辑 互动分析 旧窗口测试 依赖清单 加载顺序"
    if ((re.search(r"准备单|ad[_-]?preparation|preparation[_-]?order", text, re.I)
         and re.search(r"账[户号]名|双账[户号]|分配结果|按账[户号]分配|长编号|衍生版本|account[_-]?(?:name|label)", text, re.I))
            or (re.search(r"衍生版本|derived[_-]?version", text, re.I)
                and re.search(r"分配|allocat|assign", text, re.I)
                and re.search(r"账[户号]|account", text, re.I))):
        return "衍生版本 按账户分配 分配结果 准备单概览 双账户 账户名称 长编号 视频版本"
    if (re.search(r"(?:delivery|handoff)[_-]?(?:rules?|settings?)|交付规则|交付设置", text, re.I)
            and re.search(r"按库|库筛选|库搜索|搜索库|筛选库|单字搜索|已选范围|多选|显隐方法|表单显示方法"
                          r"|librar(?:y|ies)|toggle_display", text, re.I)):
        return "交付规则 按库搜索 多选 单字搜索 显隐方法 已选范围"
    if (re.search(r"删除测试清单|取消清单筛选|清单筛选.{0,24}(?:取消|清除|复查|折叠菜单|窄屏菜单|移除|控件隐藏)"
                  r"|(?:移除选片|取消筛选).{0,16}清单筛选|选片清单.{0,12}移除|清单.{0,10}移除选片", text)
            or re.search(r"(?:remove|clear|delete)[_-]?checklist[_-]?(?:item|filter)|checklist[_-]?remove[_-]?item", text, re.I)):
        return "清单筛选 移除选片 取消筛选 折叠菜单 删除测试清单 文件名 确认 回读"
    if (re.search(r"只保留清单|清单(?:选择器|快捷)?筛选|清单选择器.{0,12}(?:文字按钮|快捷筛选)", text)
            or (re.search(r"checklist[_-]?(?:toolbar|picker|filter)|清单选择器|清单标题行", text, re.I)
                and re.search(r"checklist[_-]?filter|brand|品牌|单行|按钮高度|一字一行|筛选按钮", text, re.I))):
        return "清单选择器 快捷筛选 品牌不相交 工具栏一字一行 只保留清单"
    if (re.search(r"内存盘.{0,10}源码副本|夹具写入位置", text)
            or (re.search(r"--read-only|read[_-]?only[_-]?(?:root|image)|只读(?:镜像|容器|根目录)|模块目录", text, re.I)
                and re.search(r"fixtures?|夹具|离线测试|源码副本", text, re.I))):
        return "只读镜像 离线测试 模块目录 夹具写入位置 只读根目录 内存盘 源码副本"
    if ((re.search(r"流程|S16|复测", text, re.I) and re.search(r"共同能力编号|跨模块证据", text))
            or (re.search(r"试单|复测|核对表|独立验收|S16", text, re.I)
                and re.search(r"清单核片|清单保存|清单转交", text))
            or (re.search(r"流程|process[_-]?rows?", text, re.I)
                and re.search(r"试单|trial[_-]?rows?", text, re.I)
                and re.search(r"能力交集|复测证据|capability[_-]?ids?", text, re.I))):
        return "流程表 试单表 跨模块证据 清单核片 复测 共同能力编号 能力交集"
    if (re.search(r"金额|amount|currency|money", text, re.I)
            and (re.search(r"工作表\s*XML|worksheet[_-]?xml|sheet\d+\.xml|金额导出|导出金额", text, re.I)
                 or (re.search(r"导出|export", text, re.I)
                     and re.search(r"excel|xlsx|worksheet|sheet\.cell|write[_-]?number|报表|csv", text, re.I)))):
        return "报表导出 Excel CSV 金额 工作表XML 十进制 浮点精度"
    if (re.search(r"岗位核对表|岗位试单表|开发复测表|独立验收表|(?:dev[_-]?retest|independent[_-]?acceptance)[_-]?rows?", text, re.I)
            and re.search(r"截图|相对路径|证据路径|screenshot[_-]?(?:name|path)", text, re.I)):
        return "岗位核对表 追加截图 开发复测表 截图名 独立验收表 相对路径 生成器 扩展名"
    if (re.search(r"(?:切换|切到|进出)全排列|全排列.{0,16}(?:进出自动预检|重新预检|手动重查|返回原选片)"
                  r"|扩大.{0,6}同规格.{0,12}返回原选片", text)
            or (re.search(r"mix(?:ed)?[_-]?(?:preflight|preview|batch|dialog)|混剪", text, re.I)
                and re.search(r"(?:toggle|switch)[_-]?permutations?", text, re.I)
                and re.search(r"count[_-]?preflights?|(?:auto|manual)[_-]?preflight|preflight[_-]?count", text, re.I))):
        return "混剪 切换全排列 自动预检 手动重查 返回原选片 预检次数 清单写入"
    if (re.search(r"换镜预检|换镜.{0,12}待核(?:列表|清单)|等量换片.{0,8}旧选择|临时预检.{0,12}跨角色读取", text)
            or (re.search(r"mix(?:ed)?[_-]?(?:preflight|preview|batch)|混剪|换镜", text, re.I)
                and re.search(r"pending[_-]?checklist|preflight[_-]?(?:owner|initiator)|待核清单|待核列表|预检发起人", text, re.I))):
        return "换镜预检 待核清单 编导核对分类 切回发起人 跨角色读取 预检已失效 总数"
    if (re.search(r"混剪取段|停帧.{0,8}中间起剪|取段.{0,12}(?:连续解码|跨帧率|非整秒入点|音频先起)", text)
            or (re.search(r"mix(?:ed)?[_-]?(?:engine|render)|混剪(?:引擎|渲染)", text, re.I)
                and re.search(r"seek[_-]?window|sequential[_-]?decode|decode[_-]?from[_-]?start"
                              r"|快进窗口|连续解码|提前跳帧|输出时间戳|视频源时间|混合帧率", text, re.I))):
        return "混剪取段 快进窗口 长停帧中间起剪 跨帧率 首个视频帧 连续解码"
    if (re.search(r"长停帧(?:样片|片源|原片)|停帧分布.{0,12}独立解码|独立解码.{0,12}停帧分布", text)
            or (re.search(r"audio[_-]?tracks?|mix(?:ed)?[_-]?(?:engine|audio|render)|音轨|混剪", text, re.I)
                and re.search(r"tmpfs|(?:tmp|temp)[_-]?dir[_-]?(?:size|limit)|reserved?[_-]?(?:disk|space|bytes)"
                              r"|long[_-]?(?:hold|freeze)|长停帧|提前跳帧|预留空间|临时目录(?:上限|余量|空间不足)"
                              r"|音轨回归.{0,12}(?:临时目录|测试容器)", text, re.I))):
        return "混剪交接 音轨回归 临时目录 预留空间 长停帧片源 独立解码 停帧分布"
    if (re.search(r"canvas|画布|mix(?:ed)?[_-]?(?:batch|preflight)|混剪", text, re.I)
            and re.search(r"sku|规格编号|自定义规格表", text, re.I)
            and re.search(r"sku[_-]?(?:doctype|table)|get_doc\s*\(\s*['\"]Item['\"]|选样|取样|商品表|规格表|对象常量|SKU\s*常量", text, re.I)):
        return "电商画布 混剪关联 SKU 取样 自定义规格表 对象常量"
    if (re.search(r"画布.{0,10}成片.{0,10}(?:版本关系|版本关联|验收|批次)|(?:自动分配|素材编号|原片编号).{0,12}时间线", text)
            or (re.search(r"实收包|实收文件", text) and re.search(r"工程|混剪|成片", text)
                and re.search(r"逐帧|切点|色块|重复解码", text))
            or (re.search(r"canvas[_-]?mix|mix(?:ed)?[_-]?batch|混剪", text, re.I)
                and re.search(r"expected[_-]?timeline|project[_-]?snapshot|package[_-]?frames|工程快照|时间线基准|重复解码"
                              r"|确认(?:框|按钮).{0,10}(?:样式类|定位超时)|locator\s*\(\s*['\"]\.btn-primary", text, re.I))):
        return "画布到成片 版本关系 混剪 工程快照 自动分配素材 时间线 锁镜"
    if (re.search(r"mix(?:ed)?[_-]?(?:batch|preflight|preview|dialog)|混剪", text, re.I)
            and re.search(r"is[_-]?visible|reuse[_-]?(?:batch|permutations?)|first[_-]?preflight[_-]?count"
                          r"|复用.{0,14}(?:全排列|原批|批次|逐镜限定|最低差异|指定原片|原片限定|组合范围|清空限定|历史设置|逐镜指定)"
                          r"|晚到请求|旧请求迟到|逐步计数|扩大范围.{0,8}请求次数"
                          r"|两次预检|重复预检|预检两次|预检.{0,10}两次请求|初始化.{0,8}(?:改选|重置)", text, re.I)):
        return "混剪弹窗 首开 复用全排列 逐镜限定 最低差异 重复预检"
    if (re.search(r"mix(?:ed)?[_-]?(?:batch|preflight|preview)|混剪", text, re.I)
            and re.search(r"shot[_-]?candidate[_-]?counts?|replaceable[_-]?frames?|difference[_-]?threshold"
                          r"|(?:逐镜|每镜|局部有)候选|候选数量|可替换帧数|差异(?:门槛|上限|阈值|率)"
                          r"|整组差异|时长权重|(?:预检为?|生成)\s*(?:0|零)\s*版"
                          r"|(?:已选|选中).{0,12}同规格|重开.{0,6}默认门槛", text, re.I)):
        return "混剪预检 逐镜候选数 可替换帧数 整组差异门槛"
    if (re.search(r"mix(?:ed)?[_-]?(?:batch|review)|混剪", text, re.I)
            and (re.search(r"submit[_-]?(?:selected[_-]?versions|(?:for[_-]?)?review)"
                           r"|批量送审|选版送审|只送所选(?:混剪)?版本|(?:所选|勾选|分批|选择).{0,14}送审"
                           r"|送审.{0,16}(?:批注|选择(?:已)?过期|零提交|重复提示|提示重复)", text, re.I)
                 or (re.search(r"review", text, re.I) and re.search(r"stale[_-]?selection", text, re.I)))):
        return "混剪选版送审 批量送审 所选版本 编导新增批注"
    if ((re.search(r"成片库|成片列表|(?:finished|final)[_-]?videos?[_-]?(?:list|library)", text, re.I)
         and re.search(r"审核摘要|状态摘要|策略分析|核对状态|适用关系|并发|同时打开|同时查看状态|排他读|死锁|1213"
                       r"|(?:review|status)[_-]?summary|sku[_-]?applicability|deadlock|concurrent", text, re.I))
            or (re.search(r"审核摘要|批量状态摘要", text) and re.search(r"适用关系|逐镜排他|排他读", text))):
        return "成片库 成片列表 审核摘要 状态摘要 适用关系 逐镜排他读 正式校验 请求重叠"
    if (re.search(r"(?:brows(?:e|ing)|view)[_-]?history|浏览记录|浏览历史", text, re.I)
            and re.search(r"for[_ ]?update|deadlock|first[_-]?write|(?:save|write|upsert)[_-]?(?:view|brows(?:e|ing))[_-]?history"
                          r"|首写|首次写入|并发写入|同时写|死锁|行锁|旧快照", text, re.I)):
        return "个人浏览记录 不同账号 并发 首次写入 已有记录 死锁"
    if (re.search(r"mixed[_-]?(?:load|concurrency)|混测|混合并发|多岗位并发", text, re.I)
            and re.search(r"overlap|ready|readiness|preview[_-]?requests?|重叠|就绪|分类版本凭证|本人预览|断点恢复", text, re.I)):
        return "二十人混合并发 验收 多岗位 就绪顺序 实际操作重叠"
    if (re.search(r"(?:clip|video|batch|create|add[_-]?to)[_-]?collection|collection[_-]?dialog|合集", text, re.I)
            and re.search(r"upload[_-]?batch|fixed[_-]?product|按批加入|上传批次|本批进度|本批原片|固定产品|标题缓存|三层弹窗", text, re.I)):
        return "上传批次 按批加入合集 新建合集 固定产品 标题缓存"
    if (re.search(r"查找合集|搜索合集|检索合集|合集检索|合集搜索", text)
            or (re.search(r"合集|(?:clip|video)[_-]?collections?|collection[_-]?(?:picker|dialog|search)", text, re.I)
                and re.search(r"检索范围|产品范围|成员范围|当前品牌|全部产品|跨品牌|另一品牌|上层品牌|成员全部|全部成员"
                              r"|(?:brand|product|member|search)[_-]?scope|all[_-]?products|current[_-]?brand", text, re.I))):
        return "素材库 个人中心 查找合集 检索范围 产品范围 成员范围 当前品牌 全部产品"
    if (re.search(r"processing[_-]?batch|batch[_-]?processing|原片处理|素材处理|批次视图.{0,8}处理记录", text, re.I)
            and re.search(r"pager|pagination|last[_-]?row|max[_-]?height|overflow|分页|翻页|末行|长列表|统一滚动", text, re.I)):
        return "原片处理 批次视图 长列表 末行 分页条 翻页"
    if (re.search(r"upload|transfer[_-]?queue|上传|传输队列|分块等待", text, re.I)
            and re.search(r"locate[_-]?across[_-]?pages|fail[_-]?receipt[_-]?refresh|跨页定位|回执刷新失败"
                          r"|分块.{0,12}请求处理|历史页.{0,8}快照", text, re.I)):
        return "上传队列 分块等待 跨页定位 回执刷新失败 成功分块数"
    queue = re.search(r"(?:upload|transfer)[_-]?queue|传输队列|上传队列|混合传输|混合队列", text, re.I)
    if ((queue and re.search(r"取消|续传|cancel|resume", text, re.I)
         and re.search(r"指定文件|行内取消|逐[行条]取消|单条取消|待传项|完整文件名|可访问名|无障碍名"
                       r"|row\s*\.\s*get_?by_?role|(?:cancel|resume)[_-]?row|file_?name", text, re.I))
            or ("上传" in text and "行内取消" in text)):
        return "混合队列 指定文件 上传队列 逐行取消 行内取消 完整文件名 待传项 已入库"
    if re.search(r"pause|暂停", text, re.I):
        if ((queue and re.search(r"get_?by_?role|aria[_-]?label|file_?name|文件名|指定文件|无障碍名称|可访问名称", text, re.I))
                or ((queue or "上传" in text) and re.search(r"行内暂停|单条暂停|逐[条个]暂停|暂停第三条", text))):
            return "传输队列 上传队列 逐条暂停 完整文件名 无障碍名称"
    comparing = re.search(r"(?:video|finished|player|film)[_-]?compar(?:e|ison)|compar(?:e|ison)[_-]?(?:player|video|film)"
                          r"|成片(?:对比|比较)|成片库.{0,8}对比|同屏对比|两支同屏", text, re.I)
    if (comparing and re.search(r"(?:prev(?:ious)?|next)[_-]?group|window[_-]?step|退一组|前一组|换组(?!名)"
                                r"|锁定首镜|首镜锁定|解锁首镜|不同入点|sku\s*候选.{0,12}悬停", text, re.I)):
        return "成片同屏对比 两支同屏 逐支换组 退一组 窗口步长"
    if ((comparing or re.search(r"混剪进度.{0,14}跳镜", text))
            and re.search(r"(?:prev(?:ious)?|next)[_-]?shot|shot[_-]?(?:navigation|jump)|[上下]一镜"
                          r"|首尾镜|跳镜|换镜|分镜跳转|切换分镜|片尾返回|切换基准|基准变更", text, re.I)):
        return "成片对比 跳镜 上一镜 下一镜 首尾镜 播放时钟"
    if (re.search(r"mix[_-]?(?:render[_-]?)?progress|混剪.{0,14}进度", text, re.I)
            and re.search(r"review[_-]?(?:button|action|status)|height|last[_-]?row|scroll|审片(?:操作|入口|按钮|状态)"
                          r"|退修|待处理计数|第五行|末行|高度|行高|表头", text, re.I)):
        return "混剪进度 五版 审片操作 首末行 表头"
    if (re.search(r"混剪批次.{0,20}成片.{0,16}第\s*\d+\s*帧", text)
            or (re.search(r"video|视频|成片|画面取样", text, re.I)
                and re.search(r"\.evaluate\s*\(|元素求值|回调首参", text, re.I)
                and re.search(r"sample_?pixel|getImageData|expected_?(?:color|rgb)|取色|色值|像素|画面取样", text, re.I))):
        return "混剪批次 成片 像素取样 视频元素 预期色值 元素求值 像素断言"
    multitrack = re.search(r"multi[_-]?track|多轨", text, re.I)
    if ((multitrack and re.search(r"lock[_-]?only|save[_-]?shot[_-]?lock|invalidate[_-]?rough[_-]?cut"
                                  r"|audio[_-]?config[_-]?revision|只改锁定|配置修订|保存.{0,12}(?:粗剪|当前成片)", text, re.I))
            or ((multitrack or re.search(r"主表|只改锁定", text))
                and re.search(r"解锁|锁定", text) and re.search(r"保存|静音|粗剪|配置修订|当前成片|音轨", text))):
        return "主表 多轨 只改锁定 粗剪 配置修订"
    if (re.search(r"timeline|时间线|镜头子表|锁定(?:首镜|镜头|的?分镜)|分镜锁定", text, re.I)
            and re.search(r"move[_-]?row[_-]?by[_-]?(?:number|index)|insert[_-]?(?:before|after)[_-]?locked[_-]?shot"
                          r"|(?:ctrl|control)\s*\+\s*shift\s*\+\s*(?:arrowup|上键|↑)"
                          r"|按行号|移到第一行|插入首行|快捷键插入|调整镜头顺序|混选删除|跨越锁定行", text, re.I)):
        return "时间线 锁定首镜 按行号移动 快捷键插入 插入首行"
    if ((re.search(r"锁定镜头|镜头锁定|锁定首镜|锁定行|新勾选锁定", text)
         and re.search(r"只读|仍可编辑|激活行|原片名|文件名|取消勾选|手动保存|入出点|出入点", text))
            or (re.search(r"timeline|时间线|镜头子表", text, re.I)
                and re.search(r"locked[_-]?(?:shot|row)|shot[_-]?lock|解除锁定|取消锁定|锁定镜头", text, re.I))):
        return "时间线 锁定镜头 原片 锁定行 激活 中文文件名 只读"
    if re.search(r"timeline|fill_?empty_?shot|时间线|填空镜|三镜脚本|三镜工程", text, re.I):
        if re.search(r"(?:保存后|重开后).{0,12}第四[行镜]|空行入库", text):
            return "时间线 出点 Tab 保存后仍有第四镜"
        if re.search(r"rows?_?before_?save|pre_?save_?rows?|press_?tab|保存前|行数断言|手动选片|手填原片", text, re.I):
            return "三镜脚本 手动选片 锁定首镜 时间线 填空镜 出点 Tab 保存前 行数断言"
    if (re.search(r"片段起点.{0,10}(?:标记|标注|画笔)|原版时码.{0,12}(?:标记|画笔)|首次落笔", text)
            or ("画笔" in text and re.search(r"首次打开|第一次打开|起点|首帧|首次失败|手动重试|画面不可用|原生目标帧"
                                         r"|备用解码|挂起解码|回调次序|跳转完成|辅助线|九宫格", text))
            or (re.search(r"review[_-]?(?:frames?|timing|pen|brush)", text, re.I)
                and re.search(r"fallback[_-]?decode|(?:brush|(?<!o)pen)[_-]?frame", text, re.I))
            or (re.search(r"review[_-]?(?:pen|brush)", text, re.I)
                and re.search(r"native[_-]?frame|video[_-]?frame[_-]?callback|seeked", text, re.I))):
        return "回传片 片段起点 标记 原版时码 画笔 原生目标帧 备用解码 首次落笔 手动重试"
    if (re.search(r"offline_?(?:review|handoff)|dual_?preview|离线交接|双画面|两版对照|同步预览", text, re.I)
            and re.search(r"video_?frame|presented_?frame|seek|scrub|返修点|冷加载|连续拖动|快速拖动|镜头边界|实际像素", text, re.I)):
        return "离线交接 回看 双画面 冷加载 连续拖动 返修点"
    if (re.search(r"project_?copy|工程副本|工程接收", text, re.I)
            and re.search(r"(?:source|raw|footage|media)_?(?:path|directory|dir\b)|原片(?:目录|路径)(?!清单)"
                          r"|长路径|盘符|末级目录|目录无效|多条路径|成对引号", text, re.I)):
        return "本机工程副本 原片路径 长路径 盘符 末级目录 交付范围"
    if (re.search(r"project_?(?:packages?|download)|storyboard_?(?:package|bundle)|工程取件|工程下载任务|分镜原片包", text, re.I)
            and re.search(r"select|poll|retry|勾选|表头|主按钮|改选|全选|半选|刷新|重试|轮询|排队|历史包", text, re.I)):
        return "工程取件 分镜原片包 表头 轮询 主按钮"
    if (re.search(r"(?:exit|leave)_?(?:clip_?)?collection|退出合集|合集退出", text, re.I)
            and re.search(r"sku|row_?count|file_?ids|条数|数量|部分覆盖|全覆盖|文件名单|文件标识|单支|组合", text, re.I)):
        return "退出合集 SKU 文件名单 部分覆盖 全覆盖 数量"
    if (re.search(r"export_?(?:history|records?|tasks?)|report_?exports?|导出记录|导出历史|导出任务|报表重取", text, re.I)
            and re.search(r"retry|redownload|refetch|重取|再次下载|重新下载|重新取回|失败重试", text, re.I)):
        return "导出记录 重取 同一行 失败重试"
    return image_task_terms(text)


def advice(scope, text):
    tr = rules_module()
    low = text.casefold()
    terms = [term for pattern, term in SIGNALS if re.search(pattern, low)]
    if scope == STUDIO:
        qa_terms = studio_qa_terms(low)
        if qa_terms:
            terms.append(qa_terms)
        if (re.search(r"task_?(?:publish|dispatch|type)|batch_?tasks?|发单|任务类型|批量复制|脚本派发", low)
                and re.search(r"assignee|指定成员|责任人|公开领取|明确指派", low)):
            terms.append("发单 任务类型 责任人 指定成员 公开领取 指派")
        if re.search(r"(?:home|workbench|global|cross_library)_?search|(?:首页|工作台).{0,8}(?:搜索|检索)|跨库(?:搜索|检索)", low) and re.search(
                r"retry|重试|首个命中库|最近搜索", low):
            terms.append("首页 跨库搜索 重试 首个命中库 最近搜索")
        if re.search(r"personal_filters?|upload_templates?|个人筛选|筛选预设|上传模板", low) and re.search(
                r"nam(?:e|ing)[_-]?dialog|is_visible|命名|取消后重开|再次保存|保存个人筛选", low):
            terms.append("个人筛选 取消命名 命名弹窗 迟到提交")
        elif re.search(r"personal_?filters?|filter_?presets?|个人筛选|筛选预设|个人预设|含产品.{0,8}预设", low) and re.search(
                r"route_?options|apply_?(?:filter_?)?preset|地址条件|路由参数|应用.{0,16}预设|预设.{0,8}刷新|跨产品复用", low):
            terms.append("筛选预设 地址条件 路由参数 旧片名 刷新")
        elif re.search(r"personal_?filters?|个人筛选", low) and re.search(
                r"product|产品|同值失焦|重复查库|按钮重建", low):
            terms.append("个人筛选 产品 直接 关键词 同值失焦")
        elif re.search(r"\bif\s*\(\s*(?:[\w$?.]+\s*&&\s*)?[\w$.]*(?:dialog|dlg|modal)\??\.is_visible"
                       r"\s*\)\s*\{?\s*return\b", low):
            # The same open guard recurs outside the named filter and template views.
            terms.append("弹窗 可见标记 关闭事件")
        if (re.search(r"file_?name_match_status|文件名匹配标签|文件名标签", low)
                or ("手选优先" in low and re.search(r"无命中|已补充|文件名|匹配状态", low))
                or ("文件名匹配" in low and re.search(r"队列|回执|已核对|人工锁", low))):
            terms.append("文件名匹配标签 上传回执 匹配状态")
        if re.search(r"workflow_templates?|template_gallery|模板广场|内置模板|工作流模板", low):
            if re.search(r"node_?name|search|filter|节点名|搜索|检索|筛选|收藏|大小写|去空格|小写词|复用起点", low):
                terms.append("内置模板 检索 收藏 节点名")
        elif "收藏页" in low and "节点名" in low and "模板" in low:
            terms.append("收藏页 模板 节点名")
        if re.search(r"canvas|vue[-_ ]?flow|画布", low) and re.search(
                r"selection[_-]?on[_-]?drag|selection[_-]?key[_-]?code|框选|拖框|逐个加选|逐个多选|选择区域|组合整体选中", low):
            terms.append("画布 框选 节点成组")
        if re.search(r"collaboration_messages|协作消息|单类消息|消息列表", low):
            if re.search(r"annotation_timecode|script_status|成片批注|时间码|脚本状态|类别筛选|空页", low):
                terms.append("协作消息 当前页 成片批注 时间码")
        if re.search(r"video_compare|compare_videos|同屏对比|同屏比较|作品比较|成片对比|多版本对比", low):
            if (re.search(r"interaction_curve|per_second_clicks|chart_zero_line|逐秒互动|互动曲线|逐秒点击|上报数|零线|共同纵轴", low)
                    or ("评论" in low and "声音" in low)
                    or ("图例" in low and "绘图区" in low)):
                terms.append("同屏对比 逐秒互动 曲线")
        if re.search(r"timed_review|temporary_review|限时复审|临时复审|复审时限|成片限时交接|限时转交|复审人候选", low):
            if re.search(r"expires_at|valid_until|timezone|format_datetime|时区|时间|时限|秒数|到期|成功提示", low):
                terms.append("限时复审 到期时间")
            elif re.search(r"任务入口|任务编号|任务查看权", low):
                terms.append("复审 任务入口")
        if re.search(r"clip_collections|原片合集|视频合集|合集内", low):
            terms.append("合集")
            if re.search(r"checkbox|checked|selected|勾选", low):
                terms.append("勾选")
            if re.search(r"tag[s_]?\b|标签", low):
                terms.append("标签")
            if re.search(r"date\b|日期", low):
                terms.append("原片日期")
            if re.search(r"joined_at|added_at|加入时间", low):
                terms.append("加入时间")
            if "768" in low and re.search(r"more_menu|更多菜单|按钮折叠", low):
                terms.append("768 更多")
        if re.search(r"mobile_reports|移动报表", low) and re.search(
                r"select_member|member_picker|选择成员|选成员", low):
            terms.append("移动报表 选择成员")
        if re.search(r"team_tag|团队标签", low):
            terms.append("团队标签")
    if "预约" in terms and "重试" in terms:
        terms.append("整批重发" if "两天" in terms else "并发重试")
    if "交付窗口" in terms and re.search(r"search|filter|搜索|筛选", low) and re.search(r"enter|回车", low):
        terms.append("交付搜索框 回车")
    phrase = " ".join(terms)
    if scope != GENERAL and phrase:
        hits = tr.rank(scope, phrase, limit=1)
        if hits:
            row = hits[0]
            tip = tr.render(row, phrase).splitlines()
            action = tip[1].split("　", 1)[-1] if len(tip) > 1 else row.title
            if len(tip) > 2 and len(action) < 90:
                action += " " + tip[2].split("　", 1)[-1]
            if len(action) > 180:
                end = action.rfind("。", 45, 180)
                action = action[:end + 1] if end > 0 else action[:177] + "…"
            return row.key, action
    guide = (tr.ROOT / tr.GUIDE).read_text(encoding="utf-8-sig")
    parts = re.split(r"(?m)^## (.+)$", guide)
    sections = dict(zip(parts[1::2], parts[2::2]))
    # A new dialog may not have a matching business case yet. Keep the
    # receiver check independent of the existing booking and pickup examples.
    if scope == STUDIO and re.search(r"(?:dialog|dlg|modal)\s*\??\.\s*toggle_display\s*\(", low):
        return tr.brief_risk(sections, "弹窗显隐方法", "控件")
    risk = next((kind for pattern, kind in (
        (r"permission|auth[_.]|access_token|权限", "权限"),
        (r"save|submit|retry|insert|commit|transaction|写入|提交", "写入"),
        (r"async|await|onchange|settimeout|debounce|回填", "同步"),
        (r"dialog|onblur|select|input|弹窗", "控件"),
        (r"\.s?css\b|grid|flex|@media|overflow|布局", "布局"),
        (r"api\b|schema|response|serializer|接口", "接口"),
        (r"export|render|download|导出", "产物"),
    ) if re.search(pattern, low)), None)
    return tr.brief_risk(sections, phrase, risk)


def bucket(event, scope):
    if not event.get("session_id") or not event.get("turn_id") or not event.get("cwd"):
        return None
    payload = json.dumps([event["session_id"], event["turn_id"], norm(event["cwd"]), scope])
    return hashlib.sha256(payload.encode()).hexdigest()[:24]


def record(db, key, stage, topic, browser):
    """One tip per stage and risk. No transcript, tool text, path or user id."""
    now = int(time.time())
    day = now // 86400
    db.execute("CREATE TABLE IF NOT EXISTS seen (turn TEXT, phase TEXT, topic TEXT, at INTEGER, PRIMARY KEY(turn, phase, topic))")
    db.execute("CREATE TABLE IF NOT EXISTS counts (day INTEGER, phase TEXT, shown INTEGER, n INTEGER, PRIMARY KEY(day,phase,shown))")
    db.execute("DELETE FROM seen WHERE at < ?", (now - 86400,))
    db.execute("DELETE FROM counts WHERE day < ?", (day - 6,))
    if browser and not db.execute("SELECT 1 FROM seen WHERE turn=? AND phase IN ('edit','fixture','verify')", (key,)).fetchone():
        return False
    if stage == "report" and not db.execute("SELECT 1 FROM seen WHERE turn=? AND phase='verify'", (key,)).fetchone():
        return False
    if stage in ("verify", "report") and db.execute(
            "SELECT 1 FROM seen WHERE turn=? AND phase IN ('edit','fixture')", (key,)).fetchone():
        topic = "after-edit"
    count = db.execute("SELECT count(*) FROM seen WHERE turn=? AND phase=?", (key, stage)).fetchone()[0]
    allowed = {"edit": 3, "verify": 2, "report": 2}.get(stage, 1)
    shown = count < allowed and bool(db.execute("INSERT OR IGNORE INTO seen VALUES (?,?,?,?)",
                                               (key, stage, topic, now)).rowcount)
    db.execute("INSERT INTO counts VALUES (?,?,?,1) ON CONFLICT(day,phase,shown) DO UPDATE SET n=n+1",
               (day, stage, int(shown)))
    return shown


def followup(scope, last, stage):
    """Carry one vetted case within a turn. Never print free text from state."""
    if scope == GENERAL or not last:
        return ""
    case = last[0].split("·")[0]
    if not re.fullmatch(r"[a-f0-9]{8}|P[1-9]\d?", case):
        return ""
    tr = rules_module()
    matches = tr.rank(scope, case, limit=1)
    if not matches or matches[0].key != case:
        return ""
    row = matches[0]
    if stage == "verify":
        check = tr.render(row, row.title).split("验收摘录　")[-1]
        if row.checks and len(check) <= 175:
            return f"复核 [{case}] {check} "
    return f"核对 [{case}] {row.title}。"


def handle(event, state=STATE):
    if (state / "disabled").exists():
        return {}
    result = classify(event)
    if not result:
        return {}
    stage, files, text, browser = result
    scope = project(event["cwd"], files)
    key = bucket(event, scope)
    if not key or (browser and not (state / "pilot.sqlite").exists()):
        return {}
    topic = stage
    if stage == "edit":
        topic, tip = advice(scope, text)
        security = bool(SENSITIVE.search(text)) and not all(
            f.lower().endswith((".css", ".less", ".scss")) for f in files)
        if security:
            topic += "·安全"
        tip = f"按本次范围核对 [{topic}] {tip} 改后复跑此反例和相邻入口，交付时列未验项。"
        if security:
            tip += "若确改安全边界，提醒用户考虑 Daybreak，说明范围、方式、数据和额度影响，未获本次确认不启动。"
    elif stage == "fixture":
        tip = "先用反例验证断言会按预期失败。核本批标识、真实入口、业务容器和实际收集的用例，检查写入后再重试。"
        if scope == STUDIO and (studio_qa_terms(text) or re.search(
                r"(?i)mobile_reports|移动报表|team_tag|团队标签|clip_collections|合集内", text)):
            case, advice_text = advice(scope, text)
            if case in ("9dd80a18", "76f22383", "cb366a7e", "ef644e99", "2228a852",
                        "570527a7", "224e6f8d", "c4e2ac9e", "5f49e54b", "e8577829", "f492a4ef",
                        "e8e84e91", "5b02b36f", "9dbb78c5", "711b5390", "7c4151fe", "b445abfc",
                        "c4e2a332", "dfe53c72", "8de5a0fd", "786dc882", "5403fa90", "29c7197a", "fd1def68",
                        "82143755", "8aa7aa2d", "220fe67c", "f57fac6e", "d4dd31bd", "0a8c1748", "5245087d",
                        "7fa78515", "432525da", "2c87a2a1", "b7892763", "2d739707", "4b66a6ad", "5c95ea9f",
                        "1e58c05f", "f7d3a3e0", "a18bccbe", "a8ce3315", "1b839541", "c631a535", "8db1f2d8",
                        "071e39cb", "ebe76810", "1421ace0", "628f18a5", "83ec3385", "c9b4cfc9", "328b2ad9",
                        "4dbdf8d1", "8db5b878", "fae48fc8", "75bdc490", "220e8f13", "9e998d6e",
                        "460c67a0", "ba85d9e3", "c0f183f4", "c6eb0729", "0976af99", "055c2cd3",
                        "b33d00ac", "f8774f5a", "7616a9b4", "03447e5b", "4f35d1f0", "d1a2f247", "00cd5728",
                        "0f1e8ae0", "5bba9eea", "774aa976", "490b1f80", "b31e40e6", "ad19d17e"):
                topic = case
                tip = f"[{case}] {advice_text} " + tip
    elif stage == "verify":
        tip = "复跑反例和相邻入口，核对版本、角色、本批样本与写入结果。浏览器按真实入口实点，检查首开、取消和重开。"
    else:
        tip = ("交付前核本轮版本、实际产物和未验项。核对总数、通过、失败、错误、跳过、预期失败，补跑分列，勿用退出码推算。"
               "若涉及安全功能或大阶段收尾，合并提醒 Daybreak，说明范围、方式及数据与额度影响，未经本次确认不启动。")
        if scope == STUDIO:
            tip += "附截图时 [a7e87605] 按本轮开发或独立验收回执取路径，打开链接核对图片文件和画面，避免误发目录。"
    state.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(state / "pilot.sqlite", timeout=.05)) as db, db:
        if not record(db, key, stage, topic, browser):
            return {}
        # A test-only change can carry a case. A generic fixture must not hide an earlier edit.
        last = db.execute("SELECT topic FROM seen WHERE turn=? AND "
                          "(phase='edit' OR (phase='fixture' AND topic!='fixture')) "
                          "ORDER BY rowid DESC LIMIT 1", (key,)).fetchone()
    lead = ""
    extra = ""
    if scope == STUDIO:
        tr = rules_module()
        if stage in ("edit", "fixture"):
            extra = tr.studio_hint(scope, topic, stage)
        else:
            direct = tr.studio_hint(scope, "", stage, files, area=text) if stage in ("verify", "report") else ""
            prior = tr.studio_hint(scope, last[0], stage, running=bool(text)) if last else ""
            # A specific suite wins over a stale edit from a different area.
            if direct and direct != prior:
                last = None
            extra = direct or prior
    if stage != "edit":
        lead = followup(scope, last, stage)
    label = f"【fynix · {LABELS[stage]}】"
    if extra:
        # For long fixture advice drop the repeated title, never the actionable
        # check. Keep the command intact, including the path and area.
        if stage == "fixture" and len(label + lead + tip + extra) >= 408:
            lead = ""
        tip += " " + extra
    return {"hookSpecificOutput": {"hookEventName": event["hook_event_name"],
                                   "additionalContext": label + lead + tip}}


def stats(state=STATE):
    print("本机开发提醒", "暂停" if (state / "disabled").exists() else "未暂停",
          "（是否受信任请另查 Codex）")
    print("最近七个 UTC 日期内返回的提醒和去重次数，不能据此推断采纳率或错误率。")
    file = state / "pilot.sqlite"
    if not file.exists():
        print("暂无记录")
        return
    with closing(sqlite3.connect(file.as_uri() + "?mode=ro", uri=True)) as db:
        for stage, shown, skipped in db.execute(
                "SELECT phase,sum(n*shown),sum(n*(1-shown)) FROM counts WHERE day>=? GROUP BY phase",
                (int(time.time()) // 86400 - 6,)):
            print(LABELS[stage], "提醒", shown, "去重", skipped)


def main():
    if sys.argv[1:] == ["--stats"]:
        stats()
        return
    # Fail open even if the guide, state or event is unavailable. Only emit
    # additionalContext. Never return a decision, replacement input or exit 2.
    try:
        data = sys.stdin.buffer.read(LIMIT + 1)
        answer = handle(json.loads(data)) if len(data) <= LIMIT else {}
        encoded = json.dumps(answer, ensure_ascii=True)
    except Exception:
        encoded = "{}"
    print(encoded)


if __name__ == "__main__":
    main()
