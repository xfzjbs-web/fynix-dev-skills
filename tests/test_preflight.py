"""Exercise the actual skill command, including project isolation and the reminder boundary."""
import re
import subprocess
import sys
import tempfile
import unittest

from scripts import replay_starts, task_rules as tr


class PreflightTest(unittest.TestCase):
    def start(self, project, task, mode="功能", *args):
        with tempfile.TemporaryDirectory() as folder:
            return subprocess.check_output(
                [sys.executable, "-X", "utf8", "-B", str(tr.ROOT / "scripts" / "task_rules.py"),
                 project, task, "--mode", mode, "--start", "--brief", *args],
                text=True, encoding="utf-8", cwd=folder)

    def test_prospective_feature_replay(self):
        for row, ids, missing, length in replay_starts.replay():
            with self.subTest(task=row["需求短句"]):
                self.assertEqual(ids, [row["目标短号"]])
                self.assertEqual(missing, [])
                self.assertLess(length, 600)

    def test_rephrased_feature_requests_keep_the_decisive_check(self):
        # Separate from the 30 requests with a pre-change baseline.
        for phrase, target, first, second in (
            ("交付作品时支持搜名字勾选多条", "69a7f167", "回车", "交付请求"),
            ("管理员设置交付规则时按库搜索和多选", "a8ce3315", "显隐方法", "已选范围"),
            ("按账户分配衍生版本后进准备单", "1b839541", "账户名称", "视频版本"),
            ("分镜核对组件增加复制入口", "c631a535", "真实组件", "加载顺序"),
            ("编导脚本标色和调高 摄像分镜核对 表格交付", "ba85d9e3", "摄像任务", "仅样式"),
            ("摄像和剪辑找素材取片，查找合集时更换检索范围", "0976af99", "成员范围", "确认打开"),
            ("按角色验收工程素材，只统计当前样本和当前操作", "055c2cd3", "隔离批次", "重绘"),
            ("用已有测试账号在干净浏览器里核对本轮隔离样片", "b33d00ac", "账号保存", "等待列表"),
            ("跨岗位更换样本前核对账号保留的筛选条件", "b33d00ac", "每个入口", "指定旧测试名称"),
            ("当前版整批复验 编导复查原片 摄像组建合集 剪辑按规格选片", "b33d00ac", "第一步", "清空前后"),
            ("用隔离数据逐项验收脚本分发、按时查收和撤回", "f8774f5a", "创建测试稿前", "临时工作组"),
            ("独立确认第一条原片的留言只提醒所选成员，第二条不沿用收件人", "03447e5b", "目标响应", "空态"),
            ("编导和剪辑同时打开成片库核对状态并进入策略分析", "4f35d1f0", "排他读", "正式校验"),
            ("分镜格式 取消 还原和保存 独立核对打印交付", "c0f183f4", "两个原生字段", "隔离打印稿"),
            ("在评论规则里加选词行并保留试算", "8db1f2d8", "界面", "服务端"),
            ("本地引用分析增加同源时长", "071e39cb", "精简环境", "打包前"),
            ("直接衍生分析里加归因期和商品筛选", "ebe76810", "截图", "窗口状态检查"),
            ("标签分析按商品和规格筛选并导出", "1421ace0", "父产品", "可见选值"),
            ("管理员从账户目录或广告主明细跨页选择，切换平台", "628f18a5", "初始平台", "清空旧选择"),
            ("广告账户和平台报表支持按指标排序", "83ec3385", "指标目录", "创作分析"),
            ("账户指标列加入排序按钮 复验推广登记和恢复", "7616a9b4", "默认排序", "无障碍操作名"),
            ("创作分析两处对照沿用通用下载按钮", "c9b4cfc9", "真实下载", "既有交互"),
            ("给个人分组和临时组增加主对照与带教对照校验", "328b2ad9", "键视图", "合法"),
            ("核对两组对照的页面 CSV 和 Excel 原值并截图", "4dbdf8d1", "坐标", "截图标签"),
            ("预约页面新增身份和路由检查", "8db5b878", "当前人", "候选构建前"),
            ("按岗位实际权限和页面动作独立验收预约功能", "00cd5728", "应不可见", "周选择器"),
            ("按日预约支持切换周和日期，超出服务端范围不可操作", "d1a2f247", "成组", "下周"),
            ("业务报表按日期下钻明细", "8db5b878", "按钮角色", "明细请求"),
            ("管理员可以仅停用一场并恢复", "fae48fc8", "最上层", "相邻场次"),
            ("脚本手动保存后按三种模式连续创建新稿", "75bdc490", "同一对象", "分类读取"),
            ("主信息与关联信息匹配、重点可读，按岗位与实际窗口尺寸验收", "0f1e8ae0", "结果容器", "不同后缀"),
            ("脚本列表突出标题并展示关联的产品名称和目标规格", "0f1e8ae0", "表头", "总数"),
            ("脚本和工程列表在手机上展示版本与状态", "0f1e8ae0", "记录标识", "恰好一次"),
            ("在本批独立核对目录生成临时数据处理工具", "5bba9eea", "独立确认", "拒绝写入"),
            ("复用现有视觉模型核对试传批次", "774aa976", "当前站", "本批"),
            ("按岗位验收预设分享、使用、停止分享和删除", "220e8f13", "弹窗标题", "拍摄日期"),
            ("摄像沿用上传配置继续传下一批", "9e998d6e", "留在上传页", "提醒对象"),
            ("摄像在混合队列里暂停、续传和取消指定文件", "460c67a0", "业务标识", "完整文件名"),
            ("岗位分组对照表里加一列被指派数", "4b93e17a", "末列", "标题"),
            ("导入 Excel 时先让编导挑一张工作表", "383a3357", "选择", "导入"),
            ("直播回放支持选一段试听", "cda781e7", "最后一帧", "出点"),
            ("按原版时码在片段起点标记，首次打开就画在选中帧", "c6eb0729", "同一画笔请求", "备用解码"),
            ("用小屏工作台验收达人库的样品补寄流程", "a9ed3d51", "图标", "达人跟进"),
            ("审核历史页加个按日期选时段的下拉框", "044d53ca", "选项", "时段"),
            ("批量发单时能一次配好多个截止日期", "49514b8b", "站点", "时间"),
            ("网页上的文件可以交给桌面助手接着传", "8fd25b3c", "传输", "已完成"),
            ("演练结束后撤掉这次隔离测试建的临时工作组", "45d98302", "提交", "队列"),
            ("准备记录支持按账户搜索并下载", "32103b0c", "失焦", "结果"),
        ):
            with self.subTest(phrase=phrase):
                output = self.start("剪辑工作台", phrase)
                self.assertEqual(re.findall(r"^\[(\w+)\]", output, re.M), [target])
                self.assertIn(first, output)
                self.assertIn(second, output)

    def test_neighboring_actions_do_not_inherit_the_wrong_scenario(self):
        for phrase, target in (
            ("直播回放带入预约时间", "de295556"),
            ("直播回放添加收藏记录", None),
            ("给交付作品改名称", None),
            ("增加跨库搜索的组合筛选和分页计数", "495dc290"),
            ("个人标签批量操作支持权限过滤", "77ae25e5"),
            ("交付记录支持按作品搜索", None),
            ("从作品对照页看素材封面", None),
            ("桌面助手增加打开本地文件功能", None),
        ):
            with self.subTest(phrase=phrase):
                output = self.start("剪辑工作台", phrase)
                self.assertEqual(re.findall(r"^\[(\w+)\]", output, re.M), [target] if target else [])

    def test_unregistered_project_uses_only_one_generic_operation(self):
        for phrase, expected in (
            ("出入库对照表新增调整数量列 适配手机", "首行底边"),
            ("多级列表 关联字段", "结果容器"),
            ("主信息与关联信息匹配 重点可读", "不同后缀"),
            ("加能搜索的多选列表", "回车"),
            ("给发票增加关联字段", "同值"),
            ("分店新增岗位选择器", "首开"),
            ("给登记页增加弹窗", "Esc"),
            ("按日查看会议室排班", "跨午夜"),
            ("清理临时测试数据", "队列"),
            ("回归测试核对临时目录上限", "预计写入量"),
            ("多角色验收 个人清单 切回发起人", "响应状态"),
            ("分岗位验收 可见和不可见资源", "实际授权"),
            ("弹窗切换后验收 页面标志和控件", "当前弹窗"),
            ("只读镜像 离线测试 模块目录临时夹具", "写入位置"),
            ("拥挤工具栏 增加文字按钮", "按钮高度"),
            ("取消筛选 折叠菜单 移除确认回读", "数据回读"),
            ("跨模块证据 核对共同能力编号", "撤回错引"),
            ("报表 CSV Excel 导出金额", "十进制"),
            ("弹窗显隐方法 搜索多选", "调用对象"),
            ("交接字段 核对名称和编号", "可见"),
            ("旧窗口测试 手列脚本依赖", "加载顺序"),
            ("表格导出 仅样式 无扩展列", "基础字段"),
            ("清除格式 下拉异步写入 即时预览", "保存重开"),
            ("打印取证 临时文档 站点截图器", "截图范围"),
            ("挂起解码 回调次序 目标帧到达", "释放"),
            ("多入口选择器 上层条件 检索范围", "同一账号"),
            ("验收当前样本 重绘后按钮 延迟响应取证", "异步错误"),
            ("独立验收 换样 复用测试账号", "账号保存"),
            ("整批复验 复用验收入口 账号筛选", "每个入口"),
            ("跨岗位更换样本前核对账号保留的筛选条件", "精确匹配"),
            ("复用跨角色场景 临时工作组 样本版本", "成员"),
            ("异步筛选 固定等待后读取行数", "目标响应"),
            ("异步筛选 核对命中行和空态", "空态"),
            ("异步按钮 到达边界", "当前控件"),
            ("通用按钮 回调结束后解除禁用", "旧节点"),
            ("列表摘要与正式操作的加锁范围", "请求重叠"),
            ("批量展示 并发读取 排他读", "失效"),
            ("共享表头 新增排序箭头 复跑旧用例", "业务值"),
            ("列名完全匹配 排序箭头 断言中断", "箭头反向"),
            ("旧用例 整列表头文字多了排序图标", "控件名称"),
            ("测试控件缺方法 候选构建前 同跑界面和服务端", "测试控件"),
            ("共享模块 在精简环境按需导入", "调用方"),
            ("直接进入 筛选弹层 自动聚焦", "截图"),
            ("关联筛选 回填父项和子项", "可见选值"),
            ("双入口下拉 慢初始化", "空值请求"),
            ("通用回放 模块导入时读取目录", "调用方"),
            ("独立界面测试 替换共用组件", "真实方法"),
            ("允许字段 字典校验", "键视图"),
            ("回读工作表 中间空列 单元格坐标", "末尾"),
            ("离线对话框 当前人 路由", "前后端"),
            ("图表刻度 同名日期按钮", "操作区"),
            ("最上层确认框 页脚样式 定位确认按钮", "精确"),
            ("表单重命名 保存回调 路由延后", "未保存"),
            ("复用旧场景 必填与可选字段", "当前配置"),
            ("连续两批 沿用配置 一次性字段", "第二批"),
            ("逐行操作 业务标识 行内取消 可访问名", "目标行"),
            ("改动一个新的逻辑分支", "正常样本"),
        ):
            with self.subTest(phrase=phrase):
                result = self.start("库存工具", phrase)
                self.assertIn(expected, result)
                self.assertEqual(result.count("【反例"), 1)
                self.assertNotRegex(result, r"实操规则|剪辑|SKU|\[[0-9a-f]{8}\]")

    def test_mode_risk_and_project_boundaries(self):
        task = "任务交付增加作品搜索和多选"
        copy = self.start("自动剪辑工具", task, "文案")
        self.assertNotIn("[69a7f167]", copy)
        self.assertNotIn("【改前", copy)
        audit = self.start("自动剪辑工具", task, "只读")
        self.assertIn("[69a7f167]", audit)
        self.assertNotIn("验收摘录", audit)
        self.assertNotIn("【落实", audit)
        self.assertIn("[P2]", self.start("达人后台", "新建执行子单，多行规格"))
        self.assertIn("[P4]", self.start("复刻台", "批量规划 退出等待"))
        explicit = self.start("自动剪辑工具", task, "重构", "--risk", "权限")
        self.assertIn("【反例 · 权限】", explicit)
        self.assertNotIn("69a7f167", explicit)
        self.assertIn("先复现", self.start("自动剪辑工具", task, "修复"))
        self.assertIn("窗口", self.start("通用", "新增下拉", "界面"))

    def test_test_totals_keep_skips_and_reruns_separate(self):
        for project in ("自动剪辑工具", "通用"):
            output = self.start(project, "汇报后端测试结果 统计通过与跳过数量")
            for term in ("结束行", "通过", "跳过", "预期失败", "补跑", "环境"):
                self.assertIn(term, output)
            self.assertEqual("[ba2d8671]" in output, project == "自动剪辑工具")
        self.assertIn("[fd80b727]", self.start("自动剪辑工具", "桌面上传 独立脚本 测试收集"))
        self.assertNotIn("ba2d8671", self.start("自动剪辑工具", "测试摘要标题", "文案"))

    def test_every_long_scenario_has_a_short_fallback(self):
        chunks = re.split(r"(?m)^## (.+)$", (tr.ROOT / tr.GUIDE).read_text(encoding="utf-8-sig"))
        sections = dict(zip(chunks[1::2], chunks[2::2]))
        for name, _, _ in tr.guide_rows(sections["开工反例"]):
            self.assertEqual(tr.brief_risk(sections, "", name)[0], name)
        with self.assertRaises(ValueError):
            tr.brief_risk(sections, "", "无此场景")

    def test_security_and_milestone_remain_reminders_only(self):
        quota = self.start("通用", "报销审批增加第二个入口，避免重复扣额度。")
        self.assertIn("只扣一次", quota)
        self.assertIn("Daybreak", quota)
        self.assertNotIn("Daybreak", self.start("通用", "扣减额度改名", "文案"))
        result = self.start("通用", "文件访问权限", "功能", "--milestone-complete")
        self.assertEqual(result.count("Daybreak"), 1)
        for word in ("大阶段", "未启动", "明确确认"):
            self.assertIn(word, result)
        self.assertNotIn("Daybreak", self.start("通用", "登录功能标题", "文案"))
