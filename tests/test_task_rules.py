"""Run from the knowledge base with python -X utf8 -B -m unittest discover -s tests."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts import task_rules as tr
from scripts import case_counts


class TaskRulesTest(unittest.TestCase):
    def test_classifier_probes_readonly_media_as_final_service_user(self):
        for task in ("在隔离容器用指定云模型重新分类一批授权原片", "临时分类服务 容器 只读挂载 抽帧",
                     "分类服务去掉特权后 原片权限拒绝 媒体探测失败", "换运行用户后核实挂载原片可读",
                     "临时分类服务 容器 只读挂载 运行身份 原片 媒体探测 抽帧"):
            with self.subTest(task=task):
                rows = tr.rank("自动剪辑工具", task, limit=1)
                self.assertEqual([row.key for row in rows], ["ad19d17e"])
                action = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("最终运行身份", "只读挂载", "阻断外发", "打开", "媒体探测", "抽帧",
                             "请求构建", "原片权限"):
                    self.assertIn(term, action)
                full = tr.render(rows[0], task, full=True)
                for term in ("服务就绪", "零外部请求", "用量", "授权范围", "失败记录"):
                    self.assertIn(term, full)
        for task, expected in (("独立试用站视觉模型配置挂载和用量回执", "774aa976"),
                               ("云端分类 全新安装 本地模型依赖", "1b8a4960"),
                               ("只读容器 离线测试 临时夹具", "5c95ea9f")):
            keys = [r.key for r in tr.rank("自动剪辑工具", task)]
            self.assertEqual(keys[:1], [expected])
            self.assertNotIn("ad19d17e", keys)
        self.assertNotIn("ad19d17e", [r.key for r in tr.rank("达人后台", "临时分类服务 只读挂载 抽帧")])

    def test_vision_trial_model_evidence_is_per_site_and_batch(self):
        for task in ("复用已接入的视觉模型验证独立试用站的试传批次", "核实试传批次为何使用本地模型 千问是否回退",
                     "试用站 视觉模型 试传批次 千问配置", "独立站试传用的哪个模型",
                     "视觉模型 服务配置 请求回执 用量", "同一批原片用千问复测"):
            with self.subTest(task=task):
                rows = tr.rank("自动剪辑工具", task, limit=1)
                self.assertEqual([r.key for r in rows], ["774aa976"])
                tip = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("已接入", "当前站", "本批", "回执", "用量", "回退", "授权"):
                    self.assertIn(term, tip)
                full = tr.render(rows[0], task, full=True)
                for term in ("原片哈希", "人工锁定", "商品关联", "默认服务", "未核实"):
                    self.assertIn(term, full)
        for task, expected in (("云端分类 本地模型依赖 全新安装", "1b8a4960"),
                               ("模型设置 节点额度", "2a8c189e"), ("本地模型 按镜写稿", "07b06a2b")):
            keys = [r.key for r in tr.rank("自动剪辑工具", task)]
            self.assertEqual(keys[:1], [expected])
            self.assertNotIn("774aa976", keys)
        self.assertNotIn("774aa976", [r.key for r in tr.rank("达人后台", "试传批次 千问模型")])

    def test_temporary_helper_path_in_current_context(self):
        for task in ("给本次独立核对目录写入临时数据处理脚本", "临时文件误写应用根目录 路径 undefined",
                     "独立验收目录 生成临时脚本 异步传递路径", "生成临时工具 独立验收目录 路径前缀",
                     "异步任务 目录变量 保存临时文件", "验收目录 临时 Python 文件"):
            with self.subTest(task=task):
                rows = tr.rank("自动剪辑工具", task, limit=1)
                self.assertEqual([row.key for row in rows], ["5bba9eea"])
                tip = tr.render(rows[0], task)
                for term in ("当前调用", "独立确认", "绝对根目录", "undefined", "拒绝写入", "回读"):
                    self.assertIn(term, tip)
        for task, expected in (("复用浏览器 验收目录", "8c495e48"), ("音轨回归 临时目录", "7fa78515"),
                               ("验收脚本 重名", "cb9f4761"), ("独立验收 换组名", "e79f0299"),
                               ("只读镜像 离线测试 模块目录 临时夹具", "5c95ea9f")):
            keys = [r.key for r in tr.rank("自动剪辑工具", task)]
            self.assertEqual(keys[:1], [expected])
            self.assertNotIn("5bba9eea", keys)
        self.assertNotIn("5bba9eea", [r.key for r in tr.rank("达人后台", "独立验收目录 临时工具")])

    def test_classification_covers_only_the_editor_incidents_once(self):
        rows, missing = case_counts.read_cases()
        self.assertEqual(missing, [])
        self.assertCountEqual([key for key, _, _ in rows], list(tr.catalog()["自动剪辑工具"]))
        self.assertTrue(all(day.isdigit() and len(day) == 8 for _, day, _ in rows))

    def test_preflight_phrases_and_near_misses(self):
        cases = [
            ("复用已有浏览器，新增文件只放验收目录", "8c495e48"),
            ("多文件上传，关掉弹窗继续传", "f71a2085"),
            ("按商品卖点生成脚本，编导确认后保存", "d4834202"),
            ("记住素材库筛选条件，下次登录能直接改", "2b50f22b"),
            ("给素材库加图片拖动排序", None),
            ("播放器暂停后拖动", "be45bd08"),
            ("单条批量取片 弹窗 显隐 清单", "32d5a306"),
            ("取片预检 弹窗隐藏勾选框 toggle_display", "32d5a306"),
            ("弹窗显隐 批量取片 清单零行", "32d5a306"),
            ("预约弹窗 toggle_display", "0e65c6ee"),
            ("首次预检 五版 零行", "3d1e0ca0"),
        ]
        for query, key in cases:
            with self.subTest(query=query):
                actual = tr.rank("Fynix 自动剪辑工具", query)
                self.assertEqual([r.key for r in actual], [key] if key else [])
        for task in ("在项目里按规格开执行单", "改工单子单里的 SKU 列标题并修复始终带第一行的规格"):
            self.assertEqual(tr.rank("Fynix 达人业务后台", task, limit=1)[0].key, "P2")
        self.assertEqual(tr.rank("复刻台", "生成一段后刷新，别重复扣费")[0].key, "P1")

    def test_processing_batch_pager_below_last_row(self):
        for task in ("原片处理弹窗 新批次视图 窄屏长列表和分页",
                     "给原片处理弹窗增加批次视图", "原片处理 批次列表 筛选 翻页",
                     "原片处理 批次视图 390 宽 分页栏压到第二项 末行位置错误",
                     "原片处理 批次视图 按角色核对筛选", "原片处理 长列表 统一滚动",
                     "素材处理 批次视图 翻页返回", "原片处理记录 第20项 末行操作",
                     "原片处理 分页条 覆盖按钮", "原片处理 末行被遮挡",
                     "批次视图 处理记录 翻页再返回", "素材处理记录 弹窗 批次分页"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["c4e2a332"])
                brief = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("窄屏", "弹窗统一滚动", "表格底边", "分页条顶边", "末行", "可见中心", "翻页"):
                    self.assertIn(term, brief)
                full = tr.render(rows[0], task, full=True)
                for term in ("390", "首屏", "第 20 项", "处理记录", "返回", "筛选", "外框"):
                    self.assertIn(term, full)
        for task, expected in (("素材处理历史 窄屏 最后一条", "7394e1e3"),
                               ("素材处理记录 重试后 恢复原筛选", "7394e1e3"),
                               ("混剪进度 第五行 审片按钮", "711b5390"),
                               ("上传队列 历史页 上一页 通知", "4fcb7b8d"),
                               ("传输队列 历史页 跨页定位 重试", "b445abfc")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [expected])
                self.assertNotIn("c4e2a332", keys)
        for project, task in (("达人后台", "原片处理 批次视图"), ("剪辑工作台", "只读查看原片处理记录")):
            self.assertNotIn("c4e2a332", [r.key for r in tr.rank(project, task)])

    def test_material_status_distinguishes_empty_list_missing_result_and_failure(self):
        for task, terms in (
            ("素材处理进度 空响应 加载中", ("390", "有效结果", "重新加载", "旧结果")),
            ("原片详情 进度查询 重新加载", ("首次", "空响应", "请求失败", "加载中")),
            ("记录弹窗 空数组 查询失败 重试", ("正常空数组", "无效响应", "原筛选", "零写入")),
            ("素材处理记录 重试后 恢复原筛选", ("记录弹窗", "记录标识", "原筛选", "历史选择")),
            ("素材处理历史 缺项 重新加载", ("历史缺项", "项结构不完整", "正常空数组", "文件名筛选")),
            ("处理记录 项结构不完整", ("无效响应", "合法空列表", "查询失败", "原筛选")),
            ("处理历史 不可用原片 文件名筛选", ("不可用原片", "文件名筛选", "最后一条真实记录", "实际点击")),
            ("素材处理历史 窄屏 最后一条", ("窄屏", "滚动", "最后一条真实记录")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["7394e1e3"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, key in (("成片历史 版本详情 加载失败 重试", "9f6447de"),
                          ("传输队列 首次打开超时", "7fc35934"),
                          ("操作记录 查询失败 重试", "b5454011"),
                          ("成片详情首次打开没有工程文件列表请求", "1f925d0e"),
                          ("空合集 追加 退出", "887d6da4")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("7394e1e3", keys)
        for project, task in (("达人后台", "素材处理进度 空响应"), ("剪辑工作台", "只读查看原片处理记录")):
            self.assertNotIn("7394e1e3", [r.key for r in tr.rank(project, task)])

    def test_archive_initial_load_and_stale_file_response_are_separate(self):
        cold = "成片详情首次打开没有工程文件列表请求"
        late = "工程归档 切换版本 迟到响应"
        progress = "工程文件 关窗后暂停进度"
        for task in (cold, late, progress, "工程文件弹窗 首次打开", "工程归档 弹窗未挂载 接口先返回",
                     "成片详情 文件区域空白", "工程归档 初始请求 isConnected",
                     "成片详情 弹窗首次打开 工程文件没有请求", "工程文件 切换版本 迟到响应"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["1f925d0e"])
        for task, expected in (("成片历史 版本详情 加载失败 重试", "9f6447de"),
                               ("弹窗首次打开 五版 零行", "3d1e0ca0"),
                               ("工程归档 写保护 子行写入", "a8fd8fdc"),
                               ("证据归档 构建指纹", "6789eba2")):
            self.assertEqual([r.key for r in tr.rank("剪辑工作台", task)], [expected])
        rule = tr.rank("剪辑工作台", "1f925d0e")[0]
        checks = [tr.render(rule, task).split("验收摘录")[-1] for task in (cold, late, progress)]
        self.assertIn("首笔文件列表请求", checks[0])
        self.assertIn("切换版本", checks[1])
        self.assertIn("旧响应", checks[1])
        self.assertIn("暂停", checks[2])
        self.assertIn("进度", checks[2])

    def test_raw_media_admin_keeps_fast_reply_and_product_categories(self):
        cold = "原片管理 首次打开没有新增 刷新后恢复"
        category = "原片管理 新增范围 两级品类平铺 显示内部代号"
        for query in (cold, category, "原片管理 首查 快速回包 被弹窗动画丢弃",
                      "原片管理 弹窗首次打开 空数据", "原片管理 成员和范围取消",
                      "原片管理 切换大类 子项未清空", "新增范围 沿用产品页两级品类"):
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("自动剪辑工具", query, limit=1)], ["6f5c06c1"])
        for query, expected in (("成片详情首次打开没有工程文件列表请求", "1f925d0e"),
                                ("弹窗首次打开 五版 零行", "3d1e0ca0"),
                                ("交互原型 多级品类 规格共用", "f83d8dec")):
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query)], [expected])
        rows = tr.rank("剪辑工作台", "6f5c06c1")
        self.assertEqual(len(rows), 1)
        for query, words in ((cold, ("快速回包", "空数据", "新增", "刷新", "截图")),
                             (category, ("产品页", "两级品类", "内部代号", "清空"))):
            excerpt = tr.render(rows[0], query).split("验收摘录")[-1]
            for word in words:
                self.assertIn(word, excerpt)

    def test_platform_report_real_options_default_and_dimension_round_trip(self):
        first = "平台分析 口径下拉框没有选项"
        switch = "投放日报 账户当前归属 视频作者 下单运营 切换口径"
        for query in (first, switch, "平台分析 口径首开零项", "动态下拉框 首次显示 选项为空",
                      "平台分析 默认口径", "视频作者和下单运营分别导出 切回账户"):
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query, limit=1)], ["ee422a92"])
        row, = tr.rank("自动剪辑工具", "ee422a92")
        for query, terms in ((first, ("真实下拉框", "选项数", "默认口径", "首个请求")),
                             (switch, ("视频作者", "下单运营", "导出", "切回账户", "总额"))):
            with self.subTest(query=query):
                excerpt = tr.render(row, query).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for query, key in (("统计维度切换 成片登记人 父分区隐藏", "38d03c89"),
                           ("平台核对 账户首行 末列看不全", "822d907e")):
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query)], [key])

    def test_member_comparison_uses_real_role_options_and_individual_results(self):
        for task, expected in (
            ("管理员 成员对照 岗位下拉空白", ("首次显示", "5 项", "占位", "实际选项")),
            ("权限核对 工作台岗位框 首次显示", ("配置", "实际选项", "空白")),
            ("工作台岗位 配置5项 实际0个选项", ("5 项", "实际选项", "占位")),
            ("成员对照 逐岗实选 单人结果", ("请求", "单人", "逐岗", "结果")),
            ("成员对照 换岗 重开", ("换岗", "失效", "重开", "切回")),
            ("岗位选择器 初始隐藏 切回来", ("切回", "重开", "实际选择")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["1c93cce6"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in expected:
                    self.assertIn(term, excerpt)
        for task, key in (("指定摄像 初始隐藏 动态选项", "ee422a92"),
                          ("平台分析 口径下拉框没有选项", "ee422a92"),
                          ("审核记录 历史 时段", "044d53ca"),
                          ("我的排班 无岗位 重开", "837c3a89"),
                          ("统计维度 成片登记人 父分区", "38d03c89"),
                          ("个人对照 日期必填", "822d907e")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("1c93cce6", keys)
        self.assertNotIn("1c93cce6", [r.key for r in tr.rank("达人后台", "管理员 成员对照 岗位下拉空白")])

    def test_history_period_switch_and_separate_resource_report_searches(self):
        initial = "个人登录记录 今日切历史 时段下拉为空"
        dates = "审核记录 时段 日期筛选 重置"
        video = "审核记录 审核前后状态 视频ID"
        report = "资源名称带到报表任务名称 首次切页空结果"
        for task in (initial, dates, video, report, "资源标题和报表名串值", "个人登录 历史选不到",
                     "登录记录 初始隐藏 下拉框没有选项", "审核记录 时段选项为0",
                     "审核记录 初始隐藏 动态选项", "资源标题 串到报表任务名称",
                     "资源标题 切换报表页 搜索条件", "报表任务名称 串用资源名称",
                     "摄像 登录记录 切换历史 重置", "编导 跨页检索 重取报表"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["044d53ca"])
        row, = tr.rank("自动剪辑工具", "044d53ca")
        for task, terms in ((initial, ("登录记录", "审核记录", "选项数", "今日", "历史")),
                            (dates, ("日期筛选", "重置", "查询", "结果")),
                            (video, ("审核前后", "视频 ID")),
                            (report, ("资源名称", "报表任务名称", "首次", "请求", "重取"))):
            with self.subTest(task=task):
                excerpt = tr.render(row, task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, key in (("原片核对拍摄人 指定摄像下拉为空", "ee422a92"),
                          ("平台分析 口径下拉框没有选项", "ee422a92"),
                          ("操作记录 对象条件 首屏全部", "4937cdd0"),
                          ("操作记录 查询失败 重试", "b5454011"),
                          ("团队模板 空列表 重置", "2d724fc7")):
            with self.subTest(task=task):
                matches = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(matches[:1], [key])
                self.assertNotIn("044d53ca", matches)

    def test_visible_camera_selector_has_selectable_options_and_persists_each_item(self):
        first = "管理员 批量原片 指定摄像下拉为空"
        permissions = "拍摄人 切换 不同权限 候选范围"
        saved = "作品引用 改核拍摄人 统计同步"
        for task in (first, permissions, saved, "原片核对拍摄人", "原片管理 首次打开 指定摄像 选不到人",
                     "单条和多条原片 选择摄像", "摄像字段 接口有候选 下拉零项",
                     "原片 摄像 选不到人", "下拉框 接口有数据 没有选项",
                     "联动字段显示后没有候选 动态选项", "初始隐藏 下拉框 动态选项"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["ee422a92"])
        for task, key in (("原片管理 首次打开 新增范围 两级品类", "6f5c06c1"),
                          ("取片预检 弹窗隐藏勾选框 toggle_display", "32d5a306"),
                          ("联动字段初始化 复制脚本 SKU", "581ee124")):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("自动剪辑工具", task)], [key])
        rows = tr.rank("剪辑工作台", "ee422a92")
        self.assertEqual(len(rows), 1)
        self.assertIn("输入框", rows[0].action)
        for task, terms in ((first, ("一条", "三条", "下拉", "选中")),
                            ("原片核对拍摄人", ("一条", "三条", "选中")),
                            ("联动字段显示后没有候选 动态选项", ("首次显示", "下拉框")),
                            (permissions, ("切换", "不同权限", "关闭重开")),
                            (saved, ("取消", "保存", "作品引用", "统计"))):
            with self.subTest(task=task):
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)

    def test_creative_tools_restore_saved_shots_after_history_and_discard(self):
        fresh = "图片创作 分镜视频 刚保存 往返 逐镜关联"
        history = "个人历史 继续创作 没改也提示未保存"
        discard = "切换工具 取消切换 确认放弃 返回恢复 运镜秒数"
        version = "分镜视频 返回 原拆解版本 授权变化"
        for query in (fresh, history, discard, version, "图片创作 分镜视频 往返 标题为空",
                      "从历史继续创作 取消逐镜弹框", "分镜视频 未编辑 却要确认放弃",
                      "图片创作 返回标题空白", "分镜视频 逐镜设置丢失", "切换工具 改标题后取消",
                      "分镜视频 切换回来标题空了", "图片创作 未保存修改"):
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query, limit=1)], ["8145e498"])
        for query, expected in (("分镜视频 脚本库 全画幅预览", "fef8094a"),
                                ("画布 拆解历史 采用旧版", "acfad795"),
                                ("原创分镜 拒绝放弃 继续存入", "b77776bf"),
                                ("两人改稿 未保存脚本", "0cc85901")):
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query, limit=1)], [expected])
        rows = tr.rank("自动剪辑工具", "8145e498")
        self.assertEqual(len(rows), 1)
        for query, terms in ((fresh, ("标题", "镜号", "运镜", "秒数")),
                             (history, ("个人历史", "逐镜弹框", "未保存")),
                             ("分镜视频 未编辑 却要确认放弃", ("未编辑", "不应提示")),
                             ("图片创作 未保存修改", ("取消切换", "保留手填标题")),
                             (discard, ("取消切换", "确认放弃", "原记录")),
                             (version, ("权限", "原拆解版本"))):
            excerpt = tr.render(rows[0], query).split("验收摘录")[-1]
            for word in terms:
                self.assertIn(word, excerpt)

    def test_image_annotation_group_return_explicit_target_and_version_rights(self):
        back = "图片批注 切换关联组 切回落在首张"
        fallback = "当前图 入口图 都不可见 首图"
        target = "批注消息 指定图片不可见"
        author = "旧版留言 编导可以回复 不能关闭"
        for task in (back, fallback, target, author, "第二张图 旧版批注 跨组返回",
                     "从第二张进入 跨组历史批注 切回", "切换关联组 入口图",
                     "图片批注 指定目标缺失", "消息 指定图片找不到", "旧版图片 批注 原作者权限",
                     "图片批注 版本权限 原作者重开", "旧版批注 编导关闭留言"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["e5e69349"])
        row, = tr.rank("自动剪辑工具", "e5e69349")
        for task, terms in ((back, ("第二张", "入口图", "切回")),
                            (fallback, ("当前图", "入口图", "首图", "可见")),
                            (target, ("指定", "不可见", "停止", "首图")),
                            (author, ("编导", "回复", "关闭", "原作者", "重开"))):
            with self.subTest(task=task):
                excerpt = tr.render(row, task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, key in (("图片创作 个人历史 继续创作 往返", "8145e498"),
                          ("资源预览 撤权 当前位置刷新", "7f5553a6"),
                          ("图片详情 标签按钮 间距", "1df7fca0"),
                          ("脚本表单 分镜授权 旧版回放", "e3ac5142")):
            with self.subTest(task=task):
                matches = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(matches[:1], [key])
                self.assertNotIn("e5e69349", matches)

    def test_storyboard_video_can_start_without_opening_canvas_first(self):
        direct = "脚本库直进 分镜视频预览失败 全画幅 裁剪模块"
        layers = "创作设置 分镜视频 多层弹窗 三层控件同时可见"
        files = "分镜视频 下载两版 逐帧复核尺寸 时长 帧序"
        for task in (direct, layers, files, "直接打开脚本库 分镜视频", "分镜视频 脚本库冷启动",
                     "直达脚本库 分镜视频 全画幅预览 三层弹窗", "直达脚本库 分镜视频",
                     "剪辑工程 多层弹窗 分镜视频", "画布编码器 全画幅 依赖裁剪包",
                     "按需加载 裁剪模块", "全画幅绘制 来源尺寸"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["fef8094a"])
        for task, expected in (("脚本库预填SKU 失焦重选", "b9c9ce37"),
                               ("多层弹窗 焦点", "a9ca4424"), ("创作设置 默认值", "2a8c189e"),
                               ("云端分类 本地模型依赖", "1b8a4960"),
                               ("直达素材库 冷启动", "54381aaa")):
            self.assertEqual([r.key for r in tr.rank("剪辑工作台", task)], [expected])
        rows = tr.rank("剪辑工作台", "fef8094a")
        self.assertEqual(len(rows), 1)
        first = tr.render(rows[0], direct)
        for term in ("全新", "脚本库", "来源自身尺寸", "裁剪模块"):
            self.assertIn(term, first)
        dialog = tr.render(rows[0], layers).split("验收摘录")[-1]
        self.assertIn("可交互", dialog)
        output = tr.render(rows[0], files).split("验收摘录")[-1]
        for term in ("尺寸", "时长", "帧序"):
            self.assertIn(term, output)

    def test_native_dialog_reopens_only_after_actual_close(self):
        reopen = "条件选片 右上角关闭后无法重开"
        pending = "关联资源选择 关闭期间响应到达"
        veto = "追评编辑 未保存 拒绝放弃"
        for task in (reopen, pending, veto, "分发核对 关闭再点同一按钮没有请求",
                     "负责人变更核对 取消后重开", "原生弹窗 返回修改 关闭 重开",
                     "原生弹层 点叉后打不开", "弹窗可见标记 关闭事件",
                     "原生弹窗 关闭重开", "原生弹层 关闭后再次打开",
                     "弹窗右上角关闭后再点没反应", "关闭后重开 没有请求",
                     "条件选片 弹窗", "分发核对 返回修改", "关联资源选择 关闭后重开"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["e3789805"])
        for task, key in (("原创分镜 拒绝放弃 继续存入", "b77776bf"),
                          ("多层弹窗 焦点", "a9ca4424"),
                          ("成片详情首次打开没有工程文件列表请求", "1f925d0e"),
                          ("使用人核对 取消后响应返回", "32103b0c")):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task)], [key])
        rows = tr.rank("自动剪辑工具", "e3789805")
        self.assertEqual(len(rows), 1)
        for task, terms in ((reopen, ("右上角关闭", "同一按钮", "请求次数", "未确认")),
                            ("关联资源选择 关闭后重开", ("同一按钮", "请求次数")),
                            (pending, ("旧响应", "新窗口")),
                            (veto, ("拒绝放弃", "继续编辑", "明确放弃"))):
            with self.subTest(task=task):
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)

    def test_shift_dialog_early_returns_and_cross_entry_reopen(self):
        first = "我的排班无岗位 换入口打不开"
        branches = "排班 无数据 无权限 有记录 请求次数"
        race = "弹窗提前返回 旧实例关闭 新窗口"
        for task in (first, branches, race, "我的排班无岗位弹窗跨入口重开时等待了已结束的隐藏事件",
                     "我的排班 关闭后再打开", "无岗位弹窗关闭后重开",
                     "原生弹窗 提前返回 关闭清理", "排班 无团队 弹窗关闭后第二次点没请求",
                     "排班弹窗 右上角关闭重开", "我的排班 右上角关闭 同一按钮重开 没有请求",
                     "我的排班 无岗位 跨入口连续打开", "原生弹窗 无数据 关闭后重开",
                     "无岗位跨入口重开", "排班 无权限 换入口", "排班 第二次查询未发出"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["837c3a89"])
        row, = tr.rank("自动剪辑工具", "837c3a89")
        old, = tr.rank("自动剪辑工具", "e3789805")
        self.assertEqual(row.source, old.source)
        self.assertIn("提前返回", old.action)
        self.assertNotIn("无岗位", "".join(old.checks))
        self.assertNotIn("追评编辑", "".join(row.checks))
        for task, terms in ((first, ("390", "无岗位", "换入口", "第二次", "查询")),
                            (branches, ("无数据", "无权限", "有记录", "请求次数", "通知", "写入")),
                            (race, ("旧实例", "新窗口", "关闭", "提前返回"))):
            with self.subTest(task=task):
                excerpt = tr.render(row, task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, key in (("条件选片 右上角关闭后无法重开", "e3789805"),
                          ("原生弹窗 关闭重开", "e3789805"),
                          ("追评编辑 拒绝放弃 继续保存", "5dc2bef3"),
                          ("直播号 排班和到岗 核实人员时段", "753c4c12"),
                          ("多层弹窗 焦点", "a9ca4424")):
            with self.subTest(task=task):
                matches = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(matches[:1], [key])
                self.assertNotIn("837c3a89", matches)

    def test_review_deadline_compares_instants_not_just_duration(self):
        for task in ("成片版本限时复审，交接给另一岗位，显示到期时间",
                     "成片限时复审 授权记录和提示跨时区 秒数",
                     "同一成片版本限时交接，接手人看截止时间",
                     "限时转交 复审人候选 已选人 播放栏 显示当前账号时间",
                     "指定版本 限时转交 授权记录 片名 版号",
                     "临时授权 成功提示与历史记录 时间差"):
            with self.subTest(task=task):
                row = tr.rank("剪辑工作台", task, limit=1)[0]
                self.assertEqual(row.key, "2ddb3ecc")
                excerpt = tr.render(row, task).split("验收摘录")[0]
                for term in ("同一版本", "不同时区", "授权记录", "提示", "接手人", "日期", "秒", "服务端",
                             "当前账号", "复审人候选", "已选人", "播放栏", "变更窗口"):
                    self.assertIn(term, excerpt)
                full = tr.render(row, task, full=True)
                for term in ("片名", "版号", "主动撤回", "自然到期"):
                    self.assertIn(term, full)
        for task, key in (("限时复审 任务编号 权限", "e6d85ca7"),
                          ("批量发单 首个截止时间 跨时区", "49514b8b"),
                          ("预约 站点时区 个人时区", "5fa0be36")):
            with self.subTest(task=task):
                self.assertEqual(tr.rank("剪辑工作台", task, limit=1)[0].key, key)

    def test_timed_review_filters_task_reference_on_every_branch(self):
        for query, terms in (
            ("成片限时复审在任务验收记录不一致时仍返回任务编号", ("验收数量", "任务状态", "修订", "任务编号")),
            ("复审 验收数量 任务状态 修订不一致", ("分别", "只读", "入口")),
            ("单版限时复审 无任务查看权 任务入口", ("有权", "无权", "独立打开")),
            ("跨角色 内部关联记录 可见引用 返回字段", ("返回字段", "动作")),
            ("临时复审 过期 撤回", ("过期", "撤回", "原任务")),
            ("限时审片 任务权限", ("原任务", "独立打开")),
        ):
            with self.subTest(query=query):
                rows = tr.rank("剪辑工作台", query, limit=1)
                self.assertEqual([r.key for r in rows], ["e6d85ca7"])
                excerpt = tr.render(rows[0], query).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for query, key in (("合并验收记录 证据关联 离线复核", "c83b2819"),
                           ("复审 取回重送 退修标记", "a1955c6b"),
                           ("脚本反查任务 权限", "50ca6f27"),
                           ("交接单 首开 内部审片", "6d8a12e0")):
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("自动剪辑工具", query, limit=1)], [key])

    def test_film_review_preserves_revision_flag_only_for_same_binding(self):
        resend = "同一版本退修取回后重送丢失退修标记"
        handoff = "成片送审 转交 撤回转交 个人待办"
        new = "首次送审 新建独立版本 绑定失效 退修标记"
        for task in (resend, handoff, new, "成片初审 复审 作者取回再送同版",
                     "内容主管 运营 退修重送筛选 个人待办", "成片退修 取回重送 初审复审",
                     "退修重送 绑定不变 待办", "作者取回成片后再次送审", "退修后待内容审核",
                     "同版取回再送 筛选漏掉", "普通送审和退修重送"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["a1955c6b"])
        row, = tr.rank("自动剪辑工具", "a1955c6b")
        for task, terms in ((resend, ("初审", "复审", "作者取回", "同一版本", "退修标记", "筛选")),
                            (handoff, ("撤回转交", "个人待办", "可执行动作", "取回")),
                            (new, ("首次送审", "独立版本", "绑定失效", "不继承"))):
            with self.subTest(task=task):
                excerpt = tr.render(row, task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, key in (("审核记录 历史 时段", "044d53ca"),
                          ("多创意准备单 退回重提", "fd3bc102"),
                          ("个人浏览记录 重开同版 导出", "25688880"),
                          ("取回的素材 补关联", "06e18270"),
                          ("帮助中心 初传默认状态 上传新版 待审核 是否强制送审", "0a0fcca7")):
            with self.subTest(task=task):
                matches = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(matches[:1], [key])
                self.assertNotIn("a1955c6b", matches)

    def test_pick_history_preview_early_escape_is_not_close_then_reopen(self):
        early = "取片记录打开成片时快速按 Esc 无法返回选片列表"
        phases = "成片预览 标题刚出现 正文加载中 正文加载完 关闭按钮"
        cancel = "取片记录 取消预检 签发 下载"
        for task in (early, phases, cancel, "取片记录 成片指定版本 键盘返回",
                     "成片预览 标题刚出现 按Esc 焦点", "嵌套弹窗 播放加载中 Esc 返回原列表",
                     "批注与对比 进场动画 焦点", "多层预览 Esc 焦点", "预览层 快速按 Esc",
                     "取片记录 延迟播放请求 第一次按Esc"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["ac6eac7e"])
        row, = tr.rank("自动剪辑工具", "ac6eac7e")
        for task, terms in ((early, ("焦点", "一次 Esc", "标题刚出现", "关闭按钮", "选片列表")),
                            (phases, ("标题刚出现", "正文加载中", "正文加载完", "关闭按钮", "剩余弹层")),
                            (cancel, ("取消", "预检", "签发", "下载"))):
            with self.subTest(task=task):
                excerpt = tr.render(row, task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, key in (("分镜互动筛选 Esc 关闭后重开", "7dc56c0b"),
                          ("嵌套弹窗 二次确认 焦点恢复", "a9ca4424"),
                          ("台词输入 快速输入 抢焦点", "7979ae83"),
                          ("成片历史 加载失败 详情重试", "9f6447de"),
                          ("撤销任务 Esc 关闭子窗 旧任务层", "1f0094a1")):
            with self.subTest(task=task):
                matches = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(matches[:1], [key])
                self.assertNotIn("ac6eac7e", matches)

    def test_native_child_dialog_escape_reopen_and_stale_submit(self):
        shots = "分镜互动 Esc 后第二次点筛选无反应"
        rounds = "管理员 预约规则 设置轮次 关闭后提交次数"
        pending = "子窗口 初始化未完成 关闭 原界面重入 过期回调"
        simulated = "弹窗防重复打开 模拟实例主动隐藏 内部标记"
        for task in (shots, rounds, pending, simulated, "分镜互动筛选与预约轮次在 Esc 关闭后无法重开",
                     "预约轮次弹窗 右上角关闭后重开", "预约规则 轮次 不能再次打开",
                     "分镜互动 弹窗关闭后无法重开", "子窗口按Esc打不开", "分镜互动 叉号关掉打不开",
                     "分镜互动筛选", "分镜互动筛选 右上角关闭后重开", "预约规则 设置轮次 按 Esc 关了打不开",
                     "预约轮次 叉号关闭 再次打开", "原生弹窗 按esc关闭 再次打开", "弹窗 Esc 关闭后重开",
                     "窗口变量 防重复打开 过期回调 不能提交", "已关闭的选项和轮次不能再提交"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["7dc56c0b"])
        row, = tr.rank("自动剪辑工具", "7dc56c0b")
        for key in ("e3789805", "837c3a89"):
            previous, = tr.rank("自动剪辑工具", key)
            self.assertEqual(previous.source, row.source)
            self.assertIn("Esc", previous.action)
            self.assertNotIn("预约轮次", "".join(previous.checks))
        for task, terms in ((shots, ("编导", "分镜互动", "筛选", "Esc", "第二次", "零写入")),
                            ("预约轮次", ("管理员", "提交次数", "旧窗口")),
                            (rounds, ("管理员", "设置轮次", "提交次数", "明确确认", "旧窗口")),
                            (pending, ("初始化未完成", "原界面重入", "过期回调", "不能提交")),
                            (simulated, ("主动隐藏", "内部标记", "关闭事件"))):
            with self.subTest(task=task):
                excerpt = tr.render(row, task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, key in (("条件选片 右上角关闭后无法重开", "e3789805"),
                          ("我的排班 无岗位 跨入口重开", "837c3a89"),
                          ("原创分镜 Esc 拒绝放弃 继续存入", "b77776bf"),
                          ("预约弹窗 自定义时间", "0e65c6ee"),
                          ("预约规则 站点日期 时区", "5fa0be36"),
                          ("预约冲突 同时提交", "8454e710"),
                          ("分发历史 轮次", "e7e0db27")):
            with self.subTest(task=task):
                matches = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(matches[:1], [key])
                self.assertNotIn("7dc56c0b", matches)

    def test_naming_child_reopens_without_losing_parent_or_accepting_old_submit(self):
        base, = tr.rank("剪辑工作台", "e3789805")
        for task in ("个人筛选取消后再保存，上传模板复用命名窗口",
                     "图片库 个人筛选 右上角关闭命名弹窗后无法重开 is_visible",
                     "素材库 保存个人筛选", "图片上传模板 命名窗口 Esc 关闭重开",
                     "筛选预设 取消命名 原窗口重试", "命名弹窗 已关闭表单迟到提交"):
            with self.subTest(task=task):
                row = tr.rank("剪辑工作台", task, limit=1)[0]
                self.assertEqual(row.key, "95af58c5")
                self.assertEqual(row.source, base.source)
                action = tr.render(row, task).split("验收摘录")[0]
                for term in ("实际关闭事件", "is_visible", "程序关闭", "右上角", "Esc", "原窗口",
                             "名称输入框", "搜索", "分类", "迟到提交"):
                    self.assertIn(term, action)
                full = tr.render(row, task, full=True)
                for term in ("编导", "剪辑", "素材库", "图片库", "已有记录", "满额", "改名", "删除", "上传模板"):
                    self.assertIn(term, full)
        self.assertNotIn("上传模板", "".join(base.checks))
        for task, expected in (("个人标签 筛选预设 标签名称", "ff3f7bd1"),
                               ("参考片登记 is_visible", "b31e40e6"),
                               ("预约轮次 Esc 关闭重开", "7dc56c0b"),
                               ("原生弹窗 右上角关闭 重开", "e3789805")):
            self.assertEqual(tr.rank("剪辑工作台", task, limit=1)[0].key, expected)

    def test_review_can_save_after_declining_discard_and_counts_after_prefill(self):
        pending = "追评编辑 关闭后继续 保存中"
        count = "旧追评 回填字数显示零"
        closing = "弹窗 程序化关闭 手动关闭 继续编辑保存"
        for query in (pending, count, closing, "追评配图 已落库 卡在保存中", "取消放弃 继续修改并保存 追评",
                      "追评编辑 拒绝放弃后继续保存", "追评 字数为0", "追评 撤下关联 版本回填",
                      "追评编辑 拒绝放弃 继续保存", "追评 配图 保存后卡住",
                      "追评配图 继续修改 保存返回", "放弃确认 保存后一直等待首次显示"):
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query, limit=1)], ["5dc2bef3"])
        row, = tr.rank("自动剪辑工具", "5dc2bef3")
        for query, terms in ((pending, ("继续", "保存中", "返回", "重开", "配图")),
                             (count, ("回填", "五字", "字数", "输入")),
                             (closing, ("程序化关闭", "手动关闭", "明确放弃", "写入"))):
            with self.subTest(query=query):
                excerpt = tr.render(row, query).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for query, key in (("追评编辑 右上角关闭 重开", "e3789805"),
                           ("追评编辑 未保存 拒绝放弃", "e3789805"),
                           ("原创分镜 拒绝放弃 继续存入", "b77776bf"),
                           ("个人标签 回车后自动保存", "188c2d0d")):
            with self.subTest(query=query):
                matches = [r.key for r in tr.rank("剪辑工作台", query)]
                self.assertEqual(matches[:1], [key])
                self.assertNotIn("5dc2bef3", matches)

    def test_single_shot_polish_matches_neighbor_preview_to_request(self):
        for task, expected in (
            ("润色弹窗 首开 参考前后镜头", ("未输入", "未切换", "勾选", "预览", "第二镜")),
            ("首次打开润色弹窗时勾选状态与相邻分镜预览不一致", ("第一镜", "第二镜", "末镜")),
            ("单镜润色 相邻分镜预览", ("第一镜", "第二镜", "上一镜", "下一镜")),
            ("原创分镜 参考前后镜头 勾选", ("未输入", "勾选", "相邻")),
            ("异步默认值 预览不一致", ("默认值", "未输入", "预览")),
            ("润色 关闭引用 重新勾选", ("清空", "恢复", "实际请求")),
            ("单镜润色 取消引用 提交内容", ("取消引用", "实际请求", "相邻")),
            ("相邻镜预览 首开第二镜 实际提交参数", ("未切换", "勾选", "预览", "实际提交参数")),
            ("首镜初开 下一镜 参考", ("第一镜", "下一镜", "未输入")),
            ("单镜润色 机位无候选", ("机位", "无候选", "模型质量", "请求")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["f165e547"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in expected:
                    self.assertIn(term, excerpt)
        for task, key in (
            ("原创分镜 拒绝放弃 继续存入", "b77776bf"),
            ("原创分镜表 窄屏预览 换镜按钮分行", "582cf056"),
            ("弹窗异步默认值 首次查询 重复请求", "c38f0ed8"),
            ("新建任务集 默认本人负责", "1b741b36"),
            ("分镜再创作 慢请求 换规格", "67aae2ab"),
            ("色块样例 选片准确率", "f3763f8a"),
        ):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("f165e547", keys)
        self.assertNotIn("f165e547", [r.key for r in tr.rank("达人后台", "润色弹窗 参考前后镜头")])

    def test_camera_suggestions_need_a_subject_and_requested_focus(self):
        for task, expected in (
            ("原创分镜 机位建议", ("方位", "主体", "标签")),
            ("机位生成 四字方位", ("四字", "长答", "标签")),
            ("原创分镜 机位建议 只有方位 缺少对焦主体", ("方位", "主体", "对焦", "瓶身")),
            ("只校验摄影方向的存在，漏掉可拍摄主体与明确对焦要求", ("主体", "对焦", "标签")),
            ("原创分镜 润色 生成机位 取景主体", ("主体", "对焦")),
            ("机位建议 标签对焦", ("瓶身", "标签", "对焦")),
            ("规则补机位 模型原生回复 空输出", ("空输出", "原生回复", "规则补全", "最终建议")),
            ("单镜方向与指定焦点复验", ("同一条", "当镜", "动作", "方向", "原稿")),
            ("单镜方向 指定焦点 邻镜干扰 空答", ("邻镜干扰", "无邻镜", "空答", "分母")),
            ("机位建议 指定平视 没有返回", ("指定平视", "空答", "分母", "至少一条")),
            ("平视动作 无返回", ("指定平视", "空答", "未通过")),
            ("机位建议 两个角色 同时请求 采纳撤销", ("两个角色", "同时请求", "计数", "采纳", "撤销", "模拟")),
            ("机位 目标不符 补焦点", ("目标不符", "焦点", "主体")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("自动剪辑工具", task, limit=1)
                self.assertEqual([row.key for row in rows], ["1b7a0df3"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in expected:
                    self.assertIn(term, excerpt)
        for task, key in (("单镜润色 机位无候选", "f165e547"),
                          ("弹窗 输入框指定焦点 自动聚焦", "7979ae83"),
                          ("双身份抢同机位", "5fa0be36"),
                          ("原创分镜 拒绝放弃 继续存入", "b77776bf"),
                          ("按镜写稿 重复整稿", "07b06a2b"),
                          ("自动选片 缺少匹配依据", "b59fcdaf")):
            with self.subTest(task=task):
                keys = [row.key for row in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("1b7a0df3", keys)
        self.assertNotIn("1b7a0df3", [row.key for row in tr.rank("达人后台", "机位建议 标签对焦")])

    def test_original_storyboard_discard_and_quantity_use_different_checks(self):
        discard = "原创分镜 返回 取消放弃后存入无响应"
        quantity = "商品事实 单支装 一支无赠品 数量校验"
        for task in (discard, quantity, "已选镜头 补充原创分镜 存入原生表单",
                     "分镜转稿 取消后继续保存", "弹窗栈 返回 拒绝放弃", "Esc 分镜 取消后存入",
                     "已选镜头 转稿 保存", "商品名称与组成明细 一支",
                     "原创分镜 手动保存 六列编辑表", "单支装 一支 组成明细",
                     "SKU 单件单位 数量冲突 买赠", "一支无赠品 被判未登记数量"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["b77776bf"])
        for task, key in (("多层弹窗 焦点", "a9ca4424"), ("商品脚本 编造功效", "d4834202"),
                          ("按镜写稿 单句数组", "07b06a2b"), ("选片 数量不匹配 动作匹配", "e81332f0"),
                          ("六列编辑表 行操作", "7a63c2ae")):
            self.assertEqual([r.key for r in tr.rank("剪辑工作台", task)], [key])
        rows = tr.rank("剪辑工作台", "b77776bf")
        self.assertEqual(len(rows), 1)
        dialog = tr.render(rows[0], discard).split("验收摘录")[-1]
        for word in ("返回", "关闭", "Esc", "取消", "存入", "刷新重开", "六列"):
            self.assertIn(word, dialog)
        amounts = tr.render(rows[0], quantity).split("验收摘录")[-1]
        for word in ("名称", "组成明细", "一支", "无赠品", "冲突", "买赠"):
            self.assertIn(word, amounts)
        for query in ("原创分镜 单支装", "原创分镜 买赠"):
            self.assertEqual(tr.render(rows[0], query).split("验收摘录")[-1], amounts)

    def test_promotion_review_uses_target_sku_and_current_draft(self):
        for task in ("买2送1", "单支装文案 促销承诺", "AI脚本 编辑后跳过核对",
                     "画布 修改待核对文案后采用", "画布 历史稿 改字后采用"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["74bbb2f3"])
        for task, terms in (
            ("单支装 买二送一 提示", ("买二送一", "买2送1", "整句", "同一商品描述")),
            ("同商品 不同SKU 买赠文案", ("单支装", "目标 SKU", "匹配")),
            ("AI脚本 中文买赠 规格数量冲突", ("中文", "数字", "整句")),
            ("画布 修改文案后采用 重新核对", ("当前文字", "拒绝", "保留输入", "取消")),
            ("历史稿 逐句改写 采用", ("起稿", "历史", "逐句改写", "画布")),
            ("画布 文案核对 延迟返回", ("旧请求", "改稿", "替换", "采用")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([row.key for row in rows], ["74bbb2f3"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, expected in (("商品脚本 编造功效", "d4834202"),
                               ("单支装 一支无赠品", "b77776bf"),
                               ("按镜写稿 单句数组", "07b06a2b")):
            with self.subTest(task=task):
                self.assertEqual([row.key for row in tr.rank("剪辑工作台", task)], [expected])

    def test_shot_draft_repeated_script_is_distinct_from_product_claims(self):
        repeated = "编导按镜写稿 本地模型每项重复整稿 生成草稿失败"
        mixed = "生成草稿 混合输出 无效行"
        versions = "按镜生成口播 失败不覆盖旧稿 保留独立版本"
        for query in (repeated, mixed, versions, "三镜口播 生成脚本 417 单句数组",
                      "分镜口播 单句数组", "生成文案 模型重复整稿", "按镜写稿",
                      "商品卖点生成脚本 按镜写稿 重复整稿", "模型输出 报文字长度错误"):
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query, limit=1)], ["07b06a2b"])
        for query, key in (("商品脚本 编造功效", "d4834202"),
                           ("批量生成脚本 模板插值", "b3c7710f"),
                           ("团队模板 草稿发布", "4e34b804")):
            self.assertEqual([r.key for r in tr.rank("剪辑工作台", query)], [key])
        self.assertEqual(tr.rank("剪辑工作台", "417"), [])
        rules = tr.rank("剪辑工作台", "07b06a2b")
        self.assertEqual(len(rules), 1)
        first = tr.render(rules[0], repeated)
        for word in ("逐行相同", "非空行数", "每句有效", "人工核对"):
            self.assertIn(word, first)
        self.assertIn("混合输出", tr.render(rules[0], mixed).split("验收摘录")[-1])
        self.assertIn("旧稿", tr.render(rules[0], versions).split("验收摘录")[-1])

    def test_tutorial_evidence_keeps_filter_and_new_version_separate(self):
        screen = "对照教程 演示画面 字幕 时间码 主管筛选成片"
        default = "帮助中心 初传默认状态 上传新版 待审核 是否强制送审"
        for query in (screen, default, "核对演示视频 岗位分工 逐项记录操作者和控件",
                      "教程开场字幕 上传完成", "教程对照 岗位安排",
                      "参考视频和帮助中心对照", "对照帮助中心 核对实际功能",
                      "字幕写着上传完成 主管在筛选",
                      "主管在库内按状态筛选", "上传新版 待审核 示例", "上传时设置状态 教程",
                      "对照帮助中心 核实演示功能", "演示对照记录 网页和表格"):
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query, limit=1)], ["0a0fcca7"])
        for query, expected in (("口播 字幕检测 缩小画面", "6a45310d"),
                                ("教程字幕检测 缩小画面", "6a45310d"),
                                ("批量上传 缺标签 手动发布", "9ea9e336"),
                                ("本地预演 轮播 提醒 暂停", "c74fbd1c"),
                                ("截图金额 核对分摊金额", "bc73d292")):
            self.assertEqual([r.key for r in tr.rank("剪辑工作台", query, limit=1)], [expected])
        rows = tr.rank("自动剪辑工具", "0a0fcca7")
        self.assertEqual(len(rows), 1)
        for term in ("时间码", "操作者", "控件", "字幕", "默认值", "权限"):
            self.assertIn(term, rows[0].scope)
        for query, terms in ((screen, ("00:07", "主管", "筛选", "上传表单")),
                             ("核对演示视频 岗位分工", ("操作者", "控件")),
                             ("演示对照记录 网页和表格", ("链接", "离线打开")),
                             (default, ("01:20", "上传新版", "待审核", "初传", "强制"))):
            excerpt = tr.render(rows[0], query).split("验收摘录")[-1]
            for term in terms:
                self.assertIn(term, excerpt)

    def test_independent_acceptance_uses_its_own_exact_group_before_launch(self):
        for task, expected in (
            ("独立验收 换组名 旧版断言", ("旧版断言", "确切组名", "同前缀", "停止")),
            ("独立验收 新组名", ("组名", "浏览器")),
            ("图片音频关联任务 全新隔离数据", ("开发交付单", "目标站", "角色", "独立标识", "浏览器")),
            ("重跑脚本 目标站 角色 预期组名 阶段", ("目标站", "角色", "预期组名", "阶段", "浏览器")),
            ("开发交付单 独立验收脚本 隔离标识", ("独立标识", "开发交付单", "全新隔离数据")),
            ("独立验收 组名 任意前缀", ("同前缀", "确切组名", "停止")),
            ("独立验收 隔离检查中断 重跑", ("未创建任务", "退出", "未执行", "分开记录")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([row.key for row in rows], ["e79f0299"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in expected:
                    self.assertIn(term, excerpt)
        for task, key in (("音频详情 取消交付后重选本人任务", "b79291ae"),
                          ("样品登记 工作组名称", "c5c150d1"),
                          ("复用旧浏览器用例 新标题 旧工程号", "76e2e16b"),
                          ("任务详情 交付数量 待验收", "f319b4bc"),
                          ("测试样品 镜头预设", "21aec1c2"),
                          ("验收脚本 文件名冲突", "cb9f4761")):
            with self.subTest(task=task):
                keys = [row.key for row in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("e79f0299", keys)
        self.assertNotIn("e79f0299", [r.key for r in tr.rank("达人后台", "独立验收 换组名 旧版断言")])

    def test_new_work_and_reference_reuse_have_distinct_counts(self):
        for task, terms in (
            ("参考片复用 两张任务 新作重复报产", ("甲单", "乙单", "两个资源版本", "两份来源", "三条任务明细")),
            ("同一参考片 多个任务 交付数量", ("甲单", "乙单", "选择次序")),
            ("岗位交接 作品去重 任务明细", ("作者", "岗位交接", "新作品", "商用")),
            ("新作品 其他任务已验收 再次交付", ("新作品", "重复报产", "库内选用")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["c6f3db63"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, key in (("任务集 本人负责 创建并选参考片", "1b741b36"),
                          ("任务详情 交付数量 待验收", "f319b4bc"),
                          ("参考片 撤销登记 同秒重新登记", "f6ca4017")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("c6f3db63", keys)
        self.assertFalse(tr.rank("达人后台", "参考片复用 两张任务 新作重复报产"))

    def test_runner_landing_page_is_checked_before_waiting_for_publish(self):
        for task, terms in (
            ("运行器默认打开素材库", ("默认地址", "素材库", "工作台", "页面标志")),
            ("工作台 发布视频 桌面 窄屏 入口", ("桌面", "窄屏", "操作区", "可见文案", "资源类型")),
            ("发布视频按钮超时", ("截图", "路由", "未测", "写入")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["284889c5"])
                check = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, check)
        for project, task in (("剪辑工作台", "只读核对工作台发布视频入口文案"),
                              ("达人后台", "发布视频按钮超时 运行器初始路由")):
            self.assertNotIn("284889c5", [r.key for r in tr.rank(project, task)])
        self.assertEqual(tr.rank("剪辑工作台", "关联工程 主按钮 样式类 定位失败")[0].key, "f0a68559")

    def test_mobile_navigation_and_direct_replay_have_separate_evidence(self):
        for task, terms in (
            ("移动工作台 来源入口 侧栏超时", ("移动工作台", "桌面侧栏", "截图", "未验证")),
            ("剪辑 来源管理 390 桌面侧栏", ("390", "桌面侧栏", "实际可见", "点击")),
            ("窄屏 回放 来源管理", ("剪辑", "来源管理", "回放", "直达", "首页快捷入口")),
            ("首页快捷入口 直达 回放", ("首页快捷入口", "单独记录", "直达", "回放")),
            ("窄屏验收达人库补寄", ("加号图标", "达人跟进", "公共准备步骤", "取消")),
            ("来源管理 窄屏 达人库 入口图标", ("首屏截图", "达人跟进", "关联回查")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["a9ed3d51"])
                check = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, check)
        for task, key in (("来源管理 工作组", "c5c150d1"),
                          ("发布视频按钮超时", "284889c5"),
                          ("角色导航 受限直链 地址栏", "7541a93f"),
                          ("移动工作台 个人作品 收藏", "33cb20c0")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("a9ed3d51", keys)
        for project, task in (("剪辑工作台", "只读查看来源管理首页文案"),
                              ("达人后台", "来源管理 回放 桌面侧栏"),
                              ("达人后台", "窄屏验收达人库补寄")):
            self.assertNotIn("a9ed3d51", [r.key for r in tr.rank(project, task)])

    def test_action_locator_failure_is_not_an_obstructed_button(self):
        for task, terms in (
            ("关联工程 主按钮 样式类 定位失败", ("当前可见", "底栏", "按钮角色", "可访问名称", "唯一", "未找到")),
            ("按钮定位 角色 名称 点击误报", ("样式类", "按钮角色", "可访问名称", "多处匹配")),
            ("附件底栏 按钮中心 命中内部文本", ("启用", "内部文本", "遮挡", "实际点击", "工程选择框")),
            ("设计附件 关联工程 点击后无反馈", ("关联工程", "禁用", "遮挡", "点击后无反馈", "未提交")),
            ("图片交接 底栏按钮 可访问名称 中心命中", ("唯一", "可访问名称", "启用", "中心命中", "工程选择框")),
            ("视频整理 清空 原生确认 按钮样式类", ("确认框", "可见名称", "“是”", "取消")),
            ("浮动菜单 我的收藏 定位超时", ("截图", "展开", "主页面", "条目名称")),
            ("收藏 重登 避免重复收藏", ("已写入", "查看结果", "未收藏", "独立批次")),
            ("独立批次 未收藏", ("初始状态", "一次收藏写入", "重开")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["f0a68559"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, key in (("设计附件 恢复关联 窄屏底栏遮挡", "7d4c12ac"),
                          ("素材库 工作台 发布视频超时", "284889c5"),
                          ("个人作品 搜索作品 收藏 首击", "33cb20c0"),
                          ("附件列表 末行 文件名末字", "7d4c12ac"),
                          ("手机 纯图标 返回按钮 可访问名称", "a9ca4424"),
                          ("受控成片 工程附件 版本", "b816aa5c")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("f0a68559", keys)
        for project, task in (("达人后台", "关联工程 主按钮 样式类 定位失败"), ("剪辑工作台", "只读查看关联工程按钮文案"),
                              ("剪辑工作台", "只读核对我的收藏菜单文案"), ("达人后台", "我的收藏 浮动菜单 定位超时")):
            self.assertNotIn("f0a68559", [r.key for r in tr.rank(project, task)])

    def test_design_attachments_check_overlay_hit_targets_and_nonzero_totals(self):
        for task, terms in (
            ("设计附件 恢复关联 窄屏底栏遮挡", ("390", "已关联", "提示仍在", "按钮中心", "实际点击")),
            ("图片附件 重新关联 浮动提示", ("恢复", "当条", "已关联", "同一版本")),
            ("附件列表 末行 文件名末字", ("末行", "长文件名", "纵向", "末字", "命中")),
            ("小文件 附件大小 0.00 MB", ("非零", "字节", "合计", "0.00 MB", "单位")),
            ("极小附件 单行 KB 汇总为零", ("KB", "计数", "非零", "合计")),
            ("设计附件 主图重载 末字挤出视区", ("保留", "切换预览", "图片加载", "布局稳定", "末字", "底栏")),
            ("切换预览 图片加载后 附件重新定位", ("行内提示", "重新定位", "末字", "实际点击")),
            ("长文件名末字 主图重载", ("主图", "布局稳定", "末字", "底栏")),
            ("图片附件 解除 关闭恢复选择", ("解除", "关闭", "恢复选择", "同一文件")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["7d4c12ac"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, key in (("受控成片 工程附件 版本", "b816aa5c"),
                          ("关联工程 主按钮 样式类 定位失败", "f0a68559"),
                          ("登记到交付 跨弹窗通知", "469691cc"),
                          ("上传 入库通知 翻页点不到", "4fcb7b8d"),
                          ("上传 进度环 提前100%", "f9a1b031")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("7d4c12ac", keys)
        for project, task in (("达人后台", "设计附件 恢复关联"), ("剪辑工作台", "只读查看同版附件下载记录")):
            self.assertNotIn("7d4c12ac", [r.key for r in tr.rank(project, task)])

    def test_registration_receipt_does_not_cover_next_dialog_actions(self):
        for task, terms in (
            ("登记回执 交付弹窗 成功通知盖住提交", ("390", "过渡刚结束", "按钮中心", "实际点击", "成功通知")),
            ("登记到交付 跨弹窗通知", ("回执", "计数", "过渡刚结束", "可见范围")),
            ("窄屏 动作列 选择竖排", ("选择", "单行", "字形", "行数")),
            ("共用动作 成员选择 链式样式", ("返回值", "样式表", "成员选择")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["469691cc"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, key in (("上传 入库通知 翻页点不到", "4fcb7b8d"),
                          ("清单侧栏 提示堆叠", "9980b3b7"),
                          ("任务对照 任务明细 两侧翻页", "4b93e17a")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("469691cc", keys)
        self.assertFalse(tr.rank("达人后台", "登记到交付 跨弹窗通知"))

    def test_receipt_only_lists_successful_registrations_from_that_batch(self):
        for task, terms in (
            ("登记回执 整理本批 单镜头素材", ("同名旧批", "暂停", "续传", "成功序号", "登记版本")),
            ("上传回执 同名旧批 部分成功", ("暂停", "一条", "两条", "旧批")),
            ("发布后 同名历史记录 个人标签", ("查询", "重置", "个人标签", "普通入口")),
            ("登记回执 查询重置 普通入口", ("重置", "本批", "普通入口")),
            ("登记版本 撤销后再登记 旧回执", ("撤销", "新登记", "旧回执", "替换版本")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["9c78b60c"])
                check = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, check)
        for task, key in (("登记回执 交付 成功通知", "469691cc"),
                          ("传输队列 历史页 桌面助手 仍暂停", "534ac2c4"),
                          ("参考片 撤销登记 同秒重新登记", "f6ca4017"),
                          ("星标 返回普通库", "4ebf7ac1")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("9c78b60c", keys)
        for project, task in (("剪辑工作台", "只读查看素材库搜索提示文案"),
                              ("达人后台", "登记回执 整理本批 单镜头素材")):
            self.assertNotIn("9c78b60c", [r.key for r in tr.rank(project, task)])

    def test_delivery_counts_only_include_works_in_the_target_round(self):
        for task, expected in (
            ("图组换序 交付数量 待验收", ("作品名", "顺序", "逐条", "待验收")),
            ("任务详情 交付轮次 操作历史 同状态", ("两条", "事件表", "一条", "待验收")),
            ("交付表和历史表都有待验收", ("作品表", "操作历史", "两条")),
            ("浏览器断言 选择器跨表 误计行数", ("选择器", "作品表", "事件表")),
            ("交付轮次 作品名 顺序和状态", ("作品名", "逐条", "顺序", "数量")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([row.key for row in rows], ["f319b4bc"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in expected:
                    self.assertIn(term, excerpt)
        for task, key in (("周期发单详情重复展示同一要求", "12b4f1bd"),
                          ("岗位试单 HTML 汇总全零", "084a13aa"),
                          ("上传后 从传输队列继续交付", "325cf947"),
                          ("复用旧用例 原始表头 导出列序号", "76e2e16b"),
                          ("任务对照 任务明细 两侧翻页", "4b93e17a")):
            with self.subTest(task=task):
                keys = [row.key for row in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("f319b4bc", keys)
        for project, task in (("达人后台", "图组换序 交付数量"), ("剪辑工作台", "只读查看任务详情的待验收操作历史")):
            self.assertNotIn("f319b4bc", [row.key for row in tr.rank(project, task)])

    def test_preflight_empty_result_excludes_checkbox_title(self):
        for task in ("混剪预检 本版已提交 空态断言", "锁定首镜 本版无历史 合格组数",
                     "复选框标题与结果标题同名 空态误判"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([row.key for row in rows], ["f319b4bc"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in ("复选框", "结果容器", "本版已提交", "历史 0 组", "合格 3 组", "历史 1 组", "合格 2 组"):
                    self.assertIn(term, excerpt)
        for project, task in (("剪辑工作台", "只读查看本版已提交的混剪记录"),
                              ("剪辑工作台", "批量混剪 历史过滤 组合编号"),
                              ("达人后台", "复选框标题与结果标题同名 空态误判")):
            self.assertNotIn("f319b4bc", [r.key for r in tr.rank(project, task)])

    def test_shot_reorder_checks_every_adjacent_group_by_original_id(self):
        for task, terms in (
            ("指定镜号合并 移动镜头 分组重排", ("原镜号", "2、3、4、1、5、6", "2–3", "5–6", "单镜")),
            ("分镜表 拖动后同组分成两段", ("A BB A BB", "2–3", "5–6")),
            ("分镜 分组 复制删除 合并区段", ("复制", "删除", "标识", "内容")),
            ("指定镜号合并 列转换测试 缺类型判断", ("列类型判断", "测试环境", "断言")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([row.key for row in rows], ["43245cc5"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, key in (("分镜表 扩展列 复制和移动按钮看不到", "7a63c2ae"),
                          ("合并镜头 低置信口播 策略命中", "4faacec0"),
                          ("脚本库 合并导出 默认格式", "718abd5a")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("43245cc5", keys)
        for project, task in (("剪辑工作台", "只读查看脚本的合并镜号"), ("达人后台", "指定镜号合并 移动镜头")):
            self.assertNotIn("43245cc5", [r.key for r in tr.rank(project, task)])

    def test_progress_categories_can_be_empty_without_disappearing(self):
        for task in ("给岗位试单进度表按后续行动汇总", "按后续行动汇总", "岗位试单进度表 待办分类清零 统计与筛选"):
            with self.subTest(task=task):
                row = tr.rank("剪辑工作台", task, limit=1)[0]
                self.assertEqual(row.key, "3c961b0f")
                output = tr.render(row, task)
                for word in ("最后一项", "非空", "底表", "恢复", "总行数"):
                    self.assertIn(word, output)
        self.assertEqual(tr.rank("剪辑工作台", "岗位试单 零记录状态")[0].key, "084a13aa")
        self.assertFalse(tr.rank("剪辑工作台", "只核对待办标题文案"))
        self.assertNotIn("3c961b0f", [r.key for r in tr.rank("达人后台", "岗位试单进度表")])

    def test_trial_html_summary_uses_each_tables_status_and_reconciles_filter_rows(self):
        for task, expected in (
            ("教程表 试单表 共用汇总组件", ("第五列", "第四列", "列名", "调换")),
            ("试单表 状态列 第四列", ("教程表", "试单表", "第四列", "第五列")),
            ("岗位试单 HTML 汇总全零", ("19、2、3、4", "28", "明细", "HTML")),
            ("试单明细 分类合计 筛选对账", ("数据源", "逐项点击", "编号", "合计")),
            ("岗位试单 零记录状态", ("零记录", "0", "筛选", "清除")),
            ("教程状态 试单边界链接 筛选为零", ("原始字段值", "试单边界", "可试单", "3 条", "编号")),
            ("岗位试单 状态筛选 原始字段值", ("链接", "原始字段值", "编号")),
            ("教程表 HTML 汇总 试单表 分类合计", ("3、19、3、3", "19、2、3、4", "28", "逐项点击")),
            ("部分覆盖手册 后续行动筛选", ("六种", "后续行动", "编号", "清除")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["084a13aa"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in expected:
                    self.assertIn(term, excerpt)
        for task, key in (
            ("岗位试单 证据链接 三种宽度", "eb9e87b6"),
            ("岗位试单 定时发布 历史实测", "703b7ed3"),
            ("导出 按标题取列", "76e2e16b"),
            ("截图金额 明细金额", "bc73d292"),
        ):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("084a13aa", keys)
        self.assertNotIn("084a13aa", [r.key for r in tr.rank("达人后台", "岗位试单 HTML 汇总全零")])

    def test_report_references_distinguish_capability_groups_from_sop_steps(self):
        for task, terms in (
            ("开发复测 引用列 能力组编号", ("表名", "引用列", "编号来源", "当前能力表", "写入前")),
            ("开发复测 能力组 流程编号 末列 上传素材", ("当前能力表", "全部引用", "缺列")),
            ("上传素材 SOP 环节编号", ("混入", "SOP", "拒绝", "正式文件")),
            ("视频整理 报告生成 校验失败", ("能力组", "拒绝", "正式文件")),
            ("流程行 反向关联证据", ("两套记录", "反向关联", "网页", "表格")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["5b27d4a2"])
                check = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, check)
        for task, key in (("岗位试单 证据链接 三种宽度", "eb9e87b6"),
                          ("岗位试单 证据引用", "eb9e87b6"),
                          ("验收表 能力交集 引用错行", "eb9e87b6"),
                          ("岗位试单 HTML 汇总全零", "084a13aa"),
                          ("合并验收记录 证据关联 离线复核", "c83b2819")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("5b27d4a2", keys)
        for project, task in (("剪辑工作台", "只读查看上传素材 SOP 文案"),
                              ("达人后台", "开发复测 引用列 能力组编号")):
            self.assertNotIn("5b27d4a2", [r.key for r in tr.rank(project, task)])

    def test_delivery_rule_library_filter_keeps_hidden_selections(self):
        for task in ("交付规则 按库搜索 多选", "管理员配置交付规则 按库检索 保留已选项",
                     "交付规则 弹窗 搜索库 选择范围", "交付设置 按库筛选",
                     "交付规则 弹窗 误用表单显示方法 搜索库 TypeError", "交付规则 单字搜索",
                     "交付规则 库多选", "交付规则 已选范围", "交付规则 筛选库"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["a8ce3315"])
                brief = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("弹窗", "控件", "显隐方法", "已选范围", "提交值"):
                    self.assertIn(term, brief)
                full = tr.render(rows[0], task, full=True)
                for term in ("单字", "无结果", "清空搜索", "清空选择", "重开", "页面异常",
                             "取消", "全站", "全选", "三项"):
                    self.assertIn(term, full)
        for task, key in (("任务交付增加作品搜索和多选", "69a7f167"), ("交付搜索框 按回车", "69a7f167"),
                          ("交付窗口 视频分类", "5533a6ae"), ("首页 跨库搜索 重试", "8ed60461"),
                          ("工作表 弹窗 显隐方法", "383a3357"), ("预约弹窗 toggle_display", "0e65c6ee"),
                          ("取片预检 弹窗隐藏勾选框", "32d5a306"), ("脚本传阅 分发历史", "e7e0db27")):
            hits = [r.key for r in tr.rank("剪辑工作台", task)]
            self.assertEqual(hits[:1], [key])
            self.assertNotIn("a8ce3315", hits)
        self.assertNotIn("a8ce3315", [r.key for r in tr.rank("达人后台", "交付规则 按库搜索 多选")])

    def test_report_amount_export_checks_decimal_cells_not_display_format(self):
        for task in ("报表 新增 Excel 导出 CSV 金额一致", "统计报表 导出金额和编号 Excel",
                     "相同筛选 CSV Excel 金额 逐格回读", "财务报表 导出金额",
                     "报表 XLSX 长编号 金额", "工作表 XML 金额", "统计导出 金额",
                     "Excel 金额 0.56 二进制浮点误差 CSV 工作表 XML", "金额导出 浮点精度",
                     "报表导出 CSV 与 Excel", "报表金额 十进制数"):
            with self.subTest(task=task):
                rows = tr.rank("自动剪辑工具", task, limit=1)
                self.assertEqual([r.key for r in rows], ["a18bccbe"])
                brief = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("原始字符串", "十进制", "浮点", "界面", "CSV", "工作表 XML", "同一筛选"):
                    self.assertIn(term, brief)
                full = tr.render(rows[0], task, full=True)
                for term in ("0.5600000000000001", "负值", "零", "缺报", "长编号", "日期", "容差", "实际下载"):
                    self.assertIn(term, full)
        for task, key in (("报表导入 选择文件 CSV", "e7479f9f"), ("截图金额 明细金额", "bc73d292"),
                          ("Excel 导入金额 选择文件", "e7479f9f"), ("Excel 金额导入 错误行号", "a17b1a3c"),
                          ("脚本库 批量导出 Excel", "718abd5a"), ("浮点帧率 投放交接", "56b6d3e0"),
                          ("报表重取 失败", "224e6f8d"), ("补贴排序 CSV正确 首屏看不到", "9dc9a730")):
            hits = [r.key for r in tr.rank("剪辑工作台", task)]
            self.assertEqual(hits[:1], [key])
            self.assertNotIn("a18bccbe", hits)
        self.assertNotIn("a18bccbe", [r.key for r in tr.rank("达人后台", "报表导出 CSV Excel 金额")])

    def test_cross_module_evidence_missing_in_both_tables(self):
        for task in ("混剪流程 清单转交 岗位试单表 追加复测证据", "流程表 试单表 同步新增跨模块证据",
                     "S16 清单保存 转交 试单", "复测 2469 与 S16 没有共同能力编号 试单表 漏清单转交",
                     "流程与试单 能力交集", "清单核片 复测", "流程和试单表 清单保存与转交",
                     "混剪流程 清单保存与转交 流程与试单 跨模块证据"):
            with self.subTest(task=task):
                rows = tr.rank("自动剪辑工具", task, limit=1)
                self.assertEqual([r.key for r in rows], ["f7d3a3e0"])
                brief = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("步骤", "通过状态", "流程表", "试单表", "能力交集", "原验收等级", "撤回错引"):
                    self.assertIn(term, brief)
                full = tr.render(rows[0], task, full=True)
                for term in ("S16", "2469", "单独下载", "清单保存与转交", "三种窗口", "旧工作簿", "链接", "筛选"):
                    self.assertIn(term, full)
        for task, key in (("验收表 能力交集 引用错行", "eb9e87b6"), ("复制剪映 试单证据", "eb9e87b6"),
                          ("开发复测 引用列 能力组编号", "5b27d4a2"), ("岗位核对表 追加截图", "2d739707")):
            hits = [r.key for r in tr.rank("剪辑工作台", task)]
            self.assertEqual(hits[:1], [key])
            self.assertNotIn("f7d3a3e0", hits)
        self.assertNotIn("f7d3a3e0", [r.key for r in tr.rank("达人后台", "流程 试单 跨模块证据")])

    def test_trial_evidence_must_reach_the_claimed_action(self):
        for task, terms in (
            ("复制剪映 试单证据", ("选片", "下载", "待现场")),
            ("合集下载 窄屏选片 复制剪映", ("预览", "单独下载", "追加", "待现场")),
            ("下载成功 未导入剪映", ("下载", "导入", "待现场")),
            ("单独下载 未导入剪辑软件", ("下载", "导入", "待现场")),
            ("验收表 能力交集 引用错行", ("编号", "能力交集", "拒绝", "正式交付")),
            ("岗位试单 证据链接 三种宽度", ("两份表", "网页", "三种宽度", "结果")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["eb9e87b6"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, key in (("浏览记录 复制到剪映", "96218523"),
                          ("岗位试单 网页和工作簿 第90–92项链接", "703b7ed3"),
                          ("合并验收记录 证据关联 离线复核", "c83b2819"),
                          ("浏览器逐条下载 网络监听为零", "db50247a"),
                          ("下载临时路径 下载流", "81a3c4b0"),
                          ("取片助手 校验后改选", "2dbe21e3"),
                          ("摄像 追加到合集 带入产品", "887d6da4")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("eb9e87b6", keys)

    def test_scheduled_publish_history_does_not_certify_the_current_version(self):
        negative = "上传教程 定时发布 只做过事务模拟"
        evidence = "S06 定时发布 v99 三份浏览器记录 晚51秒入库"
        scope = "定时发布 当前版本待验 跨天 持续负载"
        links = "岗位试单 网页和工作簿 第90–92项链接"
        for task in (negative, evidence, scope, links, "定时发布只做过模拟",
                     "更新岗位试单结论 漏掉旧版实站验收", "仅模拟 从未验收 查历史证据",
                     "上传教程的定时发布结论漏了旧版实站验收", "S06 定时发布 旧版实测",
                     "岗位结论 只有事务模拟吗", "核对定时发布历史排程", "岗位试单 从未验收"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["703b7ed3"])
        row, = tr.rank("自动剪辑工具", "703b7ed3")
        for task, terms in ((negative, ("仅模拟", "从未验收", "90", "91")),
                            ("S06 定时发布 旧版实测", ("v99", "51 秒", "一次")),
                            (evidence, ("v99", "摄像", "剪辑", "两条", "51 秒")),
                            (scope, ("当前版本", "跨天", "持续负载", "待验")),
                            (links, ("网页", "工作簿", "链接", "90–92", "离线"))):
            with self.subTest(task=task):
                excerpt = tr.render(row, task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, key in (("教程时间码 上传时设置状态", "0a0fcca7"),
                          ("演示对照记录 网页和表格", "0a0fcca7"),
                          ("合并验收记录 证据关联 离线复核", "c83b2819"),
                          ("证据归档 报告目录 构建指纹", "6789eba2"),
                          ("定时发布 任务调度 互斥锁", "07e10c7b"),
                          ("上传 必填标签 发布", "9ea9e336")):
            with self.subTest(task=task):
                matches = [r.key for r in tr.rank("自动剪辑工具", task)]
                self.assertEqual(matches[:1], [key])
                self.assertNotIn("703b7ed3", matches)
        self.assertEqual(tr.rank("剪辑工作台", "定时发布按钮改文案"), [])

    def test_browser_case_reuse_binds_current_receipt_versions_and_measurements(self):
        for task, terms in (
            ("复用旧浏览器用例时未同步更新关联条件和实测记录", ("建单回执", "旧工程号")),
            ("待我复审 新标题 旧工程号", ("新标题", "中止", "工程号")),
            ("复用浏览器路径 建单回执 关联标识", ("本轮", "建单回执")),
            ("衍生片 关联版本数 八版变九版", ("版本清单", "唯一性", "金额")),
            ("四路播放 本轮采样 最大差 报告初稿", ("采样", "最大差", "未执行")),
            ("本轮实测 历史证据 旧用例", ("来源", "时间", "未执行")),
            ("复用旧浏览器用例 复查日 旧批次", ("复查日", "文件", "规格", "停止写入")),
            ("批次 文件 日期 规格 唯一匹配 移除", ("零条", "多条", "停止写入")),
            ("隔离导出 旧列序号 按标题取列", ("表头", "按标题取列", "缺失", "重名")),
            ("导出表 表头 分摊合计 整片数据重复展示", ("三行", "分摊合计", "整片数据", "重复累加")),
        ):
            with self.subTest(task=task):
                hits = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in hits], ["76e2e16b"])
                check = tr.render(hits[0], task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, check)
        for task, key in (("复用已有浏览器，新增文件只放验收目录", "8c495e48"),
                          ("合并验收记录 证据关联 离线复核", "c83b2819"),
                          ("定时发布 仅模拟 历史实测", "703b7ed3"),
                          ("旧用例 同名 测试脚本覆盖", "cb9f4761"),
                          ("截图金额 分摊金额 逐笔", "bc73d292"),
                          ("任务报表 表头换行 末列", "8f023ccf"),
                          ("旧样本 跨账户 消耗汇总", "8f71c0ec")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("自动剪辑工具", task)]
                self.assertEqual(keys[0], key)
                self.assertNotIn("76e2e16b", keys)

    def test_evidence_table_screenshot_fields_are_resolved_per_table(self):
        for task in ("岗位核对表 追加开发复测与独立验收截图 离线阅读", "岗位核对表 追加截图",
                     "开发复测表 截图名", "独立验收表 相对路径",
                     "开发复测表 截图目录和扩展名重复 生成器文件不存在",
                     "生成器 截图 扩展名重复", "开发复测 截图字段 相对路径",
                     "岗位核对表 生成器 截图链接", "生成岗位试单表 截图路径"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["2d739707"])
                brief = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("已有行", "生成器", "开发复测", "截图名", "独立验收", "相对路径", "目录", "扩展名"):
                    self.assertIn(term, brief)
                full = tr.render(rows[0], task, full=True)
                for term in ("只拼一次", "可读", "旧交付文件", "切表", "筛选", "链接", "离线", "三种宽度"):
                    self.assertIn(term, full)
        for task, expected in (("进度消息 截图链接", "a7e87605"),
                               ("交付 独立验收 截图路径", "a7e87605"),
                               ("开发复测 引用列 能力组编号", "5b27d4a2"),
                               ("复制剪映 证据归属", "eb9e87b6"),
                               ("试单表 状态列", "084a13aa"),
                               ("截图标签 渲染已排队", "81a3c4b0")):
            keys = [r.key for r in tr.rank("剪辑工作台", task)]
            self.assertEqual(keys[:1], [expected])
            self.assertNotIn("2d739707", keys)
        self.assertNotIn("2d739707", [r.key for r in tr.rank("达人后台", "岗位核对表 追加截图")])

    def test_evidence_link_goes_to_image_from_the_reported_run(self):
        for task in ("进度消息提供开发复测截图和独立验收图片直达链接",
                     "截图链接点开是资料目录，无法直达实测图",
                     "给用户发本轮实测图链接", "交付 独立验收 截图路径",
                     "同名模板 复测截图 直达图片"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["a7e87605"])
                action = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("本轮", "回执", "开发复测", "独立验收", "图片文件", "目录", "打开", "画面"):
                    self.assertIn(term, action)
                full = tr.render(rows[0], task, full=True)
                for term in ("同名", "1366", "两行规格", "更正"):
                    self.assertIn(term, full)
        for task, expected in (("截图标签 渲染已排队", "81a3c4b0"),
                               ("岗位试单 证据链接 三种宽度", "eb9e87b6"),
                               ("开发复测 引用列 能力组编号", "5b27d4a2")):
            self.assertEqual(tr.rank("剪辑工作台", task, limit=1)[0].key, expected)

    def test_storyboard_revocation_evidence_separates_action_page_and_submission(self):
        reopened = "停止展示 摄像重新登录查询 重新进入任务 看不到分镜"
        opened = "已打开分镜页 撤销任务 旧画面延迟清除 任务冲突弹窗"
        submitted = "分镜撤权 提交后复核 旧授权 写入"
        report = "撤权验收 重新进入 已打开 提交后复核"
        for task in (reopened, opened, submitted, report, "把重新进入任务的结果说成了已打开分镜页的撤回验收",
                     "停止展示 摄像重登 看不到分镜", "分镜授权 撤权 已打开和重新进入",
                     "编导停止展示 摄像保持页面打开", "双窗口 分镜撤回 旧画面还在",
                     "撤销任务 摄像已打开分镜", "任务撤销后分镜没有立刻消失",
                     "停止展示和撤销任务 分开验收", "分镜授权 停止展示 摄像接单 拍摄要求"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["1f0094a1"])
        row, = tr.rank("自动剪辑工具", "1f0094a1")
        for task, terms in ((reopened, ("停止展示", "重新登录", "重新进入", "旧授权")),
                            (opened, ("两个账号", "停止展示", "撤销任务", "清除", "冲突弹窗")),
                            (submitted, ("提交后复核", "旧授权", "写入", "未测")),
                            (report, ("重新进入", "已打开", "提交后复核", "证据"))):
            with self.subTest(task=task):
                excerpt = tr.render(row, task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, key in (("分镜授权 摄像 看旧版", "e3ac5142"),
                          ("摄像接单 指派分镜 不可用媒体列 旧授权", "e3ac5142"),
                          ("预览期间撤权 原位置刷新", "7f5553a6"),
                          ("参考图预览后撤回 确认带入", "10b4c2d4"),
                          ("脚本分发 改稿后收权", "e7e0db27"),
                          ("任务上传 取消改派", "325cf947")):
            with self.subTest(task=task):
                matches = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(matches[:1], [key])
                self.assertNotIn("1f0094a1", matches)

    def test_storyboard_withdrawal_checks_notification_fallback_and_parent_task(self):
        cases = (
            ("分镜撤回 未收到通知 后台复查", ("未收到通知", "后台复查", "在线", "离线")),
            ("撤销任务 通知原接收人", ("事务提交后", "原接收人", "一次通知")),
            ("停止展示 返回任务 旧交付按钮", ("返回", "Esc", "交付按钮", "任务列表")),
            ("撤销任务 Esc 关闭子窗 旧任务层", ("原台词", "进行中", "交付按钮", "多余弹窗")),
            ("失效分镜 返回后仍能交付", ("任务列表", "过期任务层")),
        )
        for task, terms in cases:
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["1f0094a1"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, key in (("分镜互动筛选 Esc 关闭后重开", "7dc56c0b"),
                          ("开放原片 跨页签通知 本页刷新", "757c527c"),
                          ("原创分镜 Esc 拒绝放弃", "b77776bf")):
            with self.subTest(task=task):
                hits = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(hits[:1], [key])
                self.assertNotIn("1f0094a1", hits)

    def test_local_rehearsal_tracks_keep_separate_start_times_and_control_scopes(self):
        pause = "本地预演 轮播和提醒 能否分别暂停"
        offset = "预演 两条轨道 错开启动 计时差一秒"
        stop = "停止提醒 轮播继续 共用暂停"
        for query in (pause, offset, stop, "预演 提醒计数晚了一秒", "本地预演 后台行为",
                      "预演 两个停止按钮", "轮播 提醒 开始时点", "轨道 独立停止 分别暂停"):
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query, limit=1)], ["c74fbd1c"])
        for query, expected in (("本地预演 调度锁冲突 退出", "07e10c7b"),
                                ("双播放器 同步播放 拖到结尾", "8024a934"),
                                ("播放器 暂停后拖动 重新选段", "be45bd08")):
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query)], [expected])
        rows = tr.rank("自动剪辑工具", "c74fbd1c")
        self.assertEqual(len(rows), 1)
        for query, words in ((pause, ("共用暂停", "分别停止")),
                             (offset, ("10 秒", "9 秒", "计数")),
                             ("轮播 提醒 开始时点", ("10 秒", "9 秒")),
                             ("本地预演 后台行为", ("切到后台",)),
                             (stop, ("停止提醒", "轮播继续"))):
            excerpt = tr.render(rows[0], query).split("验收摘录")[-1]
            for word in words:
                self.assertIn(word, excerpt)

    def test_pickup_report_checks_original_row_before_quoting_position(self):
        report = "取片预览 误报不可取镜头行号 第2条写成第4条"
        order = "取片清单 混合素材 跳过中间受限项 保留原有顺序"
        for query, expected in ((report, "48583a21"), (order, "48583a21"),
                                ("取片交接 数量和序号", "48583a21"),
                                ("批量取片 只有一条不可取 明确同意跳过 取消后重开", "32d5a306"),
                                ("截图金额 核对行号及明细金额", "bc73d292")):
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query, limit=1)], [expected])
        rule = tr.rank("自动剪辑工具", "48583a21")[0]
        self.assertIn("只报数量", tr.render(rule, report))
        self.assertIn("第 1、3、4 条", tr.render(rule, order))

    def test_pickup_requires_initial_request_and_explicit_skip(self):
        cold = "取片弹窗 首次打开有默认值却没发请求"
        skip = "批量取片 明确同意跳过 取消后重开"
        for task in (cold, skip, "取片弹窗 首开没有预检请求", "取片弹窗 首次打开 预检",
                     "混合素材 取片 取消返回", "预览 详情 批选 取片 清单验签",
                     "初始隐藏勾选框 取片", "编导未绑定 取片"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("自动剪辑工具", task, limit=1)], ["32d5a306"])
        rule = tr.rank("剪辑工作台", "32d5a306")[0]
        first = tr.render(rule, cold)
        self.assertIn("赋值完成", first)
        self.assertIn("第一笔预检请求", first)
        self.assertIn("主按钮", first)
        mixed = tr.render(rule, skip)
        self.assertIn("明确同意", mixed)
        self.assertIn("未确认", mixed)
        self.assertEqual([r.key for r in tr.rank("剪辑工作台", "取片助手 签名错误")], ["c63794e4"])
        self.assertEqual([r.key for r in tr.rank("剪辑工作台", "桌面取片助手 签名预检")], ["c63794e4"])

    def test_workstation_pickup_rechecks_target_files_and_partial_consent(self):
        changed = "工作站取片 后台改选 设备绑定变化 缓存位置"
        replaced = "取片助手 文件校验后同名替换 下级目录句柄 整包异目录复核"
        partial = "命令行取片 部分失败 确认复制"
        decoded = "取片助手 200个文件 剪贴板中文顺序"
        for task in (changed, replaced, partial, decoded, "工作站文件校验后改选或文件替换仍沿用旧取片结果",
                     "取片助手 设备绑定变更", "工作站取片 优先内网", "Windows 中文文件列表 剪贴板 取片顺序",
                     "桌面取片助手 校验后改选", "取片助手 文件校验后改选", "工作站取片后台改选",
                     "取片清单 异步返回 改选", "取片助手 缓存目录变化", "取片 部分结果 明确接受",
                     "取片助手 200 个独立文件", "取片助手 部分失败 复制成功项"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["2dbe21e3"])
        row, = tr.rank("自动剪辑工具", "2dbe21e3")
        for task, terms in ((changed, ("清单", "设备绑定", "缓存位置", "改选", "旧结果")),
                            (replaced, ("同名替换", "下级目录", "句柄", "异目录")),
                            (partial, ("命令行", "明确接受", "不复制", "顺序")),
                            (decoded, ("Windows", "200", "中文", "数量", "顺序", "剪贴板"))):
            with self.subTest(task=task):
                excerpt = tr.render(row, task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, key in (("取片助手 签名错误", "c63794e4"),
                          ("工作站取片助手 签名错误", "c63794e4"),
                          ("取片预检 混合素材 跳过", "32d5a306"),
                          ("批量取片 部分成功 已取回素材 补充关联", "06e18270"),
                          ("取片交接 数量和序号", "48583a21"),
                          ("批量上传 三条文件 部分失败", "f71a2085"),
                          ("上传 同名不同内容 断点续传", "b4407f52"),
                          ("浏览记录 复制到剪映", "96218523")):
            with self.subTest(task=task):
                hits = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(hits[:1], [key])
                self.assertNotIn("2dbe21e3", hits)

    def test_storyboard_response_belongs_to_the_original_workspace_and_request(self):
        for task in ("分镜再创作 SKU切换 旧请求", "分镜历史 手动刷新", "分镜生成 换SKU",
                     "分镜 右上角关闭 旧响应", "分镜历史 同值校验 重复加载"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["67aae2ab"])
        for task, terms in (
            ("编导分镜 慢请求 换规格", ("组合装", "单支装", "最后返回")),
            ("分镜 切换SKU再切回 迟到响应", ("切回", "第一次", "工作区")),
            ("分镜 同值失焦 历史加载两次", ("一次", "手动刷新", "历史")),
            ("分镜再创作 关闭后又弹出旧窗口", ("右上角", "窗口数", "重开")),
            ("再创作 请求中关闭详情 重新打开", ("旧响应", "关闭", "重开")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([row.key for row in rows], ["67aae2ab"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, key in (("新建工程 脚本关联失焦 重复查询", "ea55a500"),
                          ("分镜互动 右上角关闭", "7dc56c0b"),
                          ("成片历史 详情重试 加载失败", "9f6447de"),
                          ("分镜失效 输出规格", "856dce06"),
                          ("画布 文案核对 延迟返回", "74bbb2f3")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("67aae2ab", keys)

    def test_windows_upload_checks_file_metadata_per_source(self):
        for task in ("Windows Python 上传 文件已变化", "桌面上传 刚写完 文件未改", "工程归档 误判文件已变化"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["86d98a52"])
        for task, terms in (
            ("Windows 桌面上传 原片已变化", ("实际启动", "刚写完", "间隔", "重复")),
            ("工程归档 文件未改 提示变化", ("路径", "句柄", "重复")),
            ("Python 3.14.3 ctime_ns 文件路径 句柄", ("设备", "文件标识", "创建时间", "内容校验")),
            ("桌面上传 同名同大小换片 目录移动", ("同名同大小", "目录移动", "中断")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([row.key for row in rows], ["86d98a52"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, key in (("工作站文件校验后改选", "2dbe21e3"),
                          ("上传 同名不同内容 断点续传", "b4407f52"),
                          ("工程归档 切换版本 迟到响应", "1f925d0e")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("86d98a52", keys)

    def test_start_limits_and_scopes_advice_without_touching_the_caller(self):
        def start(*args):
            with tempfile.TemporaryDirectory() as folder:
                result = subprocess.run(
                    [sys.executable, "-X", "utf8", "-B", str(Path(tr.__file__).resolve()), *args, "--start"],
                    check=True, cwd=folder, capture_output=True, encoding="utf-8",
                )
                self.assertEqual(list(Path(folder).iterdir()), [])
                return result.stdout

        dialog = start("剪辑工作台", "取片预检 弹窗隐藏勾选框", "--mode", "修复")
        self.assertIn("32d5a306", dialog)
        self.assertIn("同容器", dialog)
        self.assertIn("单条和批量", dialog)
        self.assertNotIn("预约场次", dialog)
        handoff = start("剪辑工作台", "工作站文件校验后改选或文件替换仍沿用旧取片结果", "--mode", "修复")
        for term in ("反例 · 写入", "[2dbe21e3]", "异步返回", "交接前", "清单", "设备绑定", "缓存位置", "明确接受"):
            self.assertIn(term, handoff)
        self.assertEqual(handoff.count("验收摘录"), 1)
        self.assertNotIn("2dbe21e3", start("通用", "文件校验后改选", "--mode", "修复"))
        cards = start("通用", "表头折叠 表格转卡片 末列缺标题", "--mode", "界面")
        for term in ("反例 · 布局", "共享样式", "纯操作", "明确无标题", "逐格"):
            self.assertIn(term, cards)
        self.assertNotIn("4b93e17a", cards)
        self.assertNotIn("被指派量", cards)
        copy = start("剪辑工作台", "任务对照 窄屏 末列标题改字", "--mode", "文案")
        self.assertNotIn("4b93e17a", copy)
        self.assertNotIn("反例 ·", copy)
        pending = start("剪辑工作台", "素材库待确认筛选遗漏人工锁定后的新建议，旧页面能覆盖新分类", "--mode", "修复")
        for term in ("反例 · 同步", "[9dda11f9]", "识别批次", "产品规则", "列表", "计数", "全选", "服务端", "版本"):
            self.assertIn(term, pending)
        self.assertEqual(pending.count("验收摘录"), 1)
        self.assertNotIn("9dda11f9", start("通用", "待确认筛选 人工锁定 新建议", "--mode", "修复"))
        conflict = start("剪辑工作台", "旧详情页 采用建议 417 冲突后重读分类", "--mode", "修复")
        for term in ("[9dda11f9]", "417", "冲突类型", "重读", "页面异常"):
            self.assertIn(term, conflict)
        review = start("剪辑工作台", "投放预检与确认弹窗首开漏查内部审片", "--mode", "修复")
        for term in ("反例 · 控件", "[6d8a12e0]", "原型", "布尔", "入文档", "一次", "版本", "刷新"):
            self.assertIn(term, review)
        self.assertEqual(review.count("验收摘录"), 1)
        self.assertNotIn("6d8a12e0", start("通用", "交接单 内部审片 首开", "--mode", "修复"))
        timed = start("剪辑工作台", "成片限时复审在任务验收记录不一致时仍返回任务编号", "--mode", "修复")
        for term in ("反例 · 权限", "[e6d85ca7]", "内部核对", "原任务", "查看权", "任务编号", "只读"):
            self.assertIn(term, timed)
        self.assertEqual(timed.count("验收摘录"), 1)
        self.assertNotIn("[c83b2819]", timed)
        self.assertNotIn("e6d85ca7", start("通用", "限时复审 任务编号", "--mode", "修复"))
        section = start("剪辑工作台", "统计维度切换 成片登记人选不到 双日期", "--mode", "修复")
        for term in ("反例 · 控件", "[38d03c89]", "父分区", "实际选择", "成片登记人"):
            self.assertIn(term, section)
        self.assertEqual(section.count("验收摘录"), 1)
        click = start("剪辑工作台", "账户多选 输入后直接点击第一条", "--mode", "修复")
        for term in ("反例 · 控件", "[4b1d8f00]", "规范化关键词", "不按 Tab", "首击即选中"):
            self.assertIn(term, click)
        self.assertEqual(click.count("验收摘录"), 1)
        debounce = start("剪辑工作台", "上传日期设置 输入后立刻选品类 产品勾选被清空", "--mode", "修复")
        for term in ("[53a0915f]", "请求序号", "防抖", "末级品类", "只查一次", "勾选", "选填"):
            self.assertIn(term, debounce)
        self.assertEqual(debounce.count("验收摘录"), 1)
        generic = start("通用", "搜索防抖 联动筛选", "--mode", "修复")
        self.assertIn("防抖", generic)
        self.assertNotIn("53a0915f", generic)
        self.assertNotIn("拍摄日期", generic)
        review = start("剪辑工作台", "单条卡审 直接点核对 预检为零", "--mode", "修复")
        for term in ("反例 · 控件", "[c4eb34f2]", "构造前", "分栏", "同值失焦", "最后一个字段",
                     "按下", "抬起", "一次预检", "零写入"):
            self.assertIn(term, review)
        self.assertEqual(review.count("验收摘录"), 1)
        queue = start("剪辑工作台", "队列弹窗 分栏 读取df失败", "--mode", "只读")
        self.assertIn("[b5454011]", queue)
        self.assertNotIn("c4eb34f2", queue)
        self.assertNotIn("验收摘录", queue)
        for task, expected in (
            ("目标导入 清退临时组", ("反例 · 环境", "[45d98302]", "可复用", "提交后", "全部队列", "未知")),
            ("月度目标导入 负数 小数 重复码 提示堆叠", ("反例 · 写入", "[a17b1a3c]", "行号", "原因", "旧提示")),
            ("提取共用指标定义 模块导入失败", ("反例 · 验收", "[8fbaad03]", "别名", "循环依赖", "旧接口")),
            ("混剪提交 衍生任务 按函数抽取测试", ("反例 · 验收", "[ed633518]", "函数名", "首轮", "取消、重试和预算")),
            ("桌面上传 独立脚本 只导入没执行", ("反例 · 验收", "[fd80b727]", "收集", "独立进程", "场景回执", "8 组")),
            ("批量混剪 历史过滤 组合编号", ("反例 · 同步", "[4b055de7]", "过滤前", "剩余位置", "分支序号", "中间缺号")),
            ("预约预检 每日上限 他人占用", ("反例 · 写入", "[a2291e15]", "临时名额", "单查", "混合查", "第二场")),
            ("时段预检 选择列 冲突原因", ("反例 · 布局", "[0dcef7eb]", "选择列", "内表", "状态文字", "冲突原因", "截图")),
            ("单支装 买二送一 提示", ("反例 · 产物", "[74bbb2f3]", "目标 SKU", "当前文字", "买2送1", "整句")),
            ("画布 点选节点 提示未保存", ("反例 · 控件", "[2aadc836]", "未对齐网格", "撤销栈", "已保存")),
            ("批量导回脚本 选择工作表", ("反例 · 控件", "[383a3357]", "Dialog", "set_df_property", "禁用", "核对勾选项")),
            ("脚本库 批量导出 默认格式", ("反例 · 产物", "[718abd5a]", "Excel", "直接导出", "手选", "回读")),
            ("编导分镜 慢请求 换规格", ("反例 · 同步", "[67aae2ab]", "工作区", "同值失焦", "切回")),
            ("资源详情 请求标记清空 按钮点不动", ("反例 · 同步", "[b79291ae]", "加载函数返回", "稳定显示", "选择器", "不重复上传")),
            ("音频详情 取消交付后重选本人任务", ("反例 · 同步", "[b79291ae]", "已入库", "取消交付", "重开", "任务选择器")),
            ("资源详情 关联任务 预检响应 关闭窗口 迟到", ("反例 · 同步", "[b79291ae]", "本次操作", "不再弹出", "不得自动提交")),
            ("音频发布一次 取消交付 详情交同一版本", ("[b79291ae]", "发布一次", "版本标识", "发布人", "一件")),
            ("Windows 桌面上传 ctime_ns", ("反例 · 接口", "[86d98a52]", "路径", "句柄", "创建时间", "内容校验")),
            ("桌面助手 大字体 操作栏", ("反例 · 布局", "[102cbef2]", "整行", "最小尺寸", "200%", "列表")),
            ("网页转桌面 混合批次 整批重选", ("反例 · 写入", "[8fd25b3c]", "已完成回执", "实际传输量", "0、1、5 字节", "累计登记 3 次")),
            ("上传预览 长文件名 失焦 点击取消", ("反例 · 布局", "[5cf21f5c]", "持续折行", "按下", "松开", "按钮坐标", "一次取消", "重开为空")),
            ("传输队列 历史页 桌面助手已完成 仍暂停", ("反例 · 同步", "[534ac2c4]", "未确认回执", "本账号", "本批", "SKU", "历史页", "离页保护")),
            ("上传进度环 末片提前100% 传输队列99%", ("反例 · 写入", "[f9a1b031]", "向下取整", "已确认偏移", "99%", "100%", "2,299")),
            ("上传 入库通知 翻页点不到", ("反例 · 布局", "[4fcb7b8d]", "通知仍可见", "上一页", "中心", "页码")),
            ("镜头证据 首次回看 停在入点", ("反例 · 产物", "[e4079f8e]", "弹窗显示", "节点连接", "播放事件", "出点暂停", "0.60 秒")),
            ("第三方视频 日报 窄屏 金额列名", ("反例 · 布局", "[d2856af3]", "首列", "末列", "伪元素", "单位", "截图")),
            ("日报 归因期 Tab 日历挡住金额", ("反例 · 布局", "[d2856af3]", "焦点", "排序", "直接点击", "明细")),
            ("投放标签组 增加补贴指标", ("反例 · 布局", "[9dc9a730]", "首列", "末列", "伪元素", "排序", "重绘", "视口")),
            ("标签分析 归因期 Tab 日历遮挡", ("反例 · 布局", "[9dc9a730]", "390", "焦点", "直接点击", "分析入口")),
            ("标签分析 优惠视图 下钻返回", ("反例 · 同步", "[9dc9a730]", "实际选择", "转化", "返回汇总", "优惠")),
            ("账户分析 切换优惠 窄屏末列字段", ("反例 · 布局", "[f1305f85]", "390", "优惠券", "平台补贴", "0.08", "字段名")),
            ("账户分析 隐藏列 重排 空值", ("反例 · 布局", "[f1305f85]", "隐藏列", "重排", "实际末列", "空值", "零值")),
            ("日结核对 状态挤压", ("反例 · 布局", "[f1305f85]", "状态标签", "文字", "高度", "内表")),
            ("任务对照 窄屏 表格转卡片 末列被指派量没有标题", ("反例 · 布局", "[4b93e17a]", "共享", "390", "第二组", "被指派量", "逐格", "截图")),
            ("任务对照 末列为操作 省略标题", ("反例 · 布局", "[4b93e17a]", "操作列", "无标题", "数据列", "可点击")),
            ("共享表格 翻译前 原始表头 末列数据", ("反例 · 布局", "[4b93e17a]", "翻译前", "原始表头", "选择按钮")),
            ("任务对照 成对数值 左右同排", ("反例 · 布局", "[4b93e17a]", "同一行", "左右", "组别")),
            ("平台核对 双层滚动", ("反例 · 布局", "[f1305f85]", "预检", "历史", "第二层纵向滚动")),
            ("平台日报 作者 转化 桌面末列", ("反例 · 布局", "[9fe8acdc]", "列数最多", "最深", "个人汇总", "点击数", "1920")),
            ("平台日报 桌面弹窗 横向滚动", ("反例 · 布局", "[9fe8acdc]", "scrollWidth", "clientWidth", "初始位置")),
            ("平台日报 转化日明细 表头对齐", ("反例 · 布局", "[9fe8acdc]", "两种归属", "同屏", "表头", "对齐")),
            ("原片反查表 日期换行", ("反例 · 布局", "[ac53e6f2]", "1366", "年月日", "短横线", "截图", "反查入口")),
            ("原片反查 年月日被拆开", ("反例 · 布局", "[ac53e6f2]", "日期与时间", "一行", "行数")),
            ("原片反查 操作列 按钮尺寸", ("反例 · 布局", "[ac53e6f2]", "1366", "1920", "按钮尺寸", "反查入口")),
            ("任务统计 数字按钮和静态零值右对齐", ("反例 · 布局", "[34907636]", "一正一零", "文字实际", "右内边界", "明细")),
            ("任务趋势 可点数字偏左", ("反例 · 布局", "两类文字到单元格内边界", "[34907636]", "静态零值", "右内边界")),
            ("广告明细 逐秒互动 日期范围", ("反例 · 同步", "[6e8d0d5f]", "最近一次", "账户", "归因期", "窗外", "统计数", "返回")),
            ("逐秒互动 分日下钻", ("反例 · 同步", "[6e8d0d5f]", "当天", "起日", "止日")),
            ("批量发单 首个截止时间 任务排期 跨时区", ("反例 · 接口", "[49514b8b]", "个人时区", "站点时区", "逐行预览", "15:30", "18:00")),
            ("任务排期 站点时区 跨日 逐行预览", ("反例 · 接口", "[49514b8b]", "跨日", "日期", "执行者", "重开")),
            ("原片定时 发布时间上限 二十小时 到点刷新", ("反例 · 接口", "[49514b8b]", "站点时钟", "刚过期", "20 小时", "超出一秒", "离线")),
            ("批量发单 跨年 改期 执行方读回", ("反例 · 接口", "[49514b8b]", "00:05", "保存值", "摄像", "剪辑")),
            ("原创分镜表 窄屏预览 换镜按钮分行", ("反例 · 布局", "[582cf056]", "390×844", "上一镜", "下一镜", "同排", "非连续")),
            ("逐秒时码 再次滚动", ("反例 · 布局", "[582cf056]", "首开", "换镜后", "交集", "底边", "再次滚动")),
            ("分镜预览 收起按钮 同排", ("反例 · 布局", "[582cf056]", "上一镜", "下一镜", "收起", "顶边差")),
            ("润色弹窗 首开 参考前后镜头", ("反例 · 控件", "[f165e547]", "默认值", "未输入", "勾选", "上一镜", "实际请求")),
            ("异步默认值 预览不一致", ("反例 · 控件", "[f165e547]", "未切换", "实际请求")),
            ("相邻镜预览 首开第二镜 实际提交参数", ("反例 · 控件", "[f165e547]", "未输入", "未切换", "实际提交参数")),
            ("原创分镜 机位建议 只有方位", ("反例 · 产物", "[1b7a0df3]", "四字", "主体", "对焦", "标签", "长答")),
            ("规则补机位 模型原生回复 空输出", ("反例 · 产物", "[1b7a0df3]", "原生回复", "规则补全", "最终建议")),
            ("单镜方向 指定焦点 邻镜干扰 空答", ("反例 · 产物", "[1b7a0df3]", "同一条", "主体", "动作", "分母", "原稿")),
            ("图片音频关联任务 全新隔离数据", ("反例 · 验收", "[e79f0299]", "目标站", "角色", "独立标识", "开发交付单")),
            ("独立验收 换组名 旧版断言", ("反例 · 验收", "[e79f0299]", "确切组名", "同前缀", "停止")),
            ("图组换序 交付数量 待验收", ("反例 · 验收", "[f319b4bc]", "交付轮次", "作品表", "作品名", "顺序")),
            ("浏览器断言 选择器跨表 误计行数", ("反例 · 验收", "[f319b4bc]", "事件表", "两条", "一条")),
            ("混剪预检 本版已提交 空态断言", ("反例 · 验收", "[f319b4bc]", "复选框", "结果容器", "合格 3 组", "合格 2 组")),
            ("指定镜号合并 移动镜头 分组重排", ("反例 · 验收", "[43245cc5]", "原镜号", "2–3", "5–6")),
            ("分镜区间 字段 起始镜 结束镜 排列顺序", ("反例 · 布局", "[f8e83fbf]", "按列填充", "横坐标", "纵坐标", "截图")),
            ("标题失焦 页头保存 首次点击", ("反例 · 控件", "[f8e83fbf]", "内部标签", "真实单击", "一次", "重开")),
            ("参考片复用 两张任务 新作重复报产", ("反例 · 验收", "[c6f3db63]", "两个资源版本", "两份来源", "三条任务明细")),
            ("登记到交付 跨弹窗通知", ("反例 · 布局", "[469691cc]", "过渡刚结束", "按钮中心", "实际点击")),
            ("登记回执 整理本批 单镜头素材", ("反例 · 入口", "[9c78b60c]", "当前账号", "成功序号", "登记版本", "同名旧批")),
            ("登记回执 成功序号 本批单镜头", ("反例 · 入口", "[9c78b60c]", "暂停", "续传", "旧批不变")),
            ("发布后 同名历史记录 个人标签", ("反例 · 入口", "[9c78b60c]", "查询", "重置", "普通入口")),
            ("设计附件 恢复关联 窄屏底栏遮挡", ("反例 · 布局", "[7d4c12ac]", "提示仍在", "按钮中心", "实际点击")),
            ("小文件 附件大小 0.00 MB", ("反例 · 布局", "[7d4c12ac]", "字节", "非零", "单位")),
            ("设计附件 主图重载 末字挤出视区", ("反例 · 布局", "[7d4c12ac]", "图片加载", "布局稳定", "末字", "实际点击")),
            ("关联工程 主按钮 样式类 定位失败", ("反例 · 验收", "[f0a68559]", "按钮角色", "可访问名称", "未找到")),
            ("视频整理 清空 原生确认 按钮样式类", ("反例 · 验收", "[f0a68559]", "静态检查", "可见名称", "“是”")),
            ("浮动菜单 我的收藏 定位超时", ("反例 · 验收", "[f0a68559]", "展开", "条目名称", "主页面")),
            ("发布视频入口超时 运行器初始路由", ("反例 · 验收", "[284889c5]", "工作台", "截图", "路由")),
            ("发布视频按钮超时", ("反例 · 验收", "[284889c5]", "运行器默认地址", "未测", "写入")),
            ("移动工作台 来源入口 侧栏超时", ("反例 · 入口", "[a9ed3d51]", "截图", "桌面侧栏", "未验证")),
            ("首页快捷入口 直达 回放", ("反例 · 入口", "[a9ed3d51]", "单独记录", "回放")),
            ("选段试播 出点 停帧", ("反例 · 产物", "[cda781e7]", "蓝色", "2999", "绿色", "3000")),
            ("原片预览 直播回放 出点前一毫秒", ("反例 · 产物", "[cda781e7]", "不早于入点", "呈现时间")),
            ("跨镜头 引用区间 暂停时间 最后一帧", ("反例 · 产物", "[cda781e7]", "引用区间", "暂停时间", "最后一帧")),
            ("开发复测 引用列 能力组编号", ("反例 · 验收", "[5b27d4a2]", "表名", "编号来源", "当前能力表")),
            ("上传素材 SOP 环节编号", ("反例 · 验收", "[5b27d4a2]", "混入", "拒绝", "正式文件")),
            ("参考片登记 返回修改 SKU 丢失", ("反例 · 控件", "[b31e40e6]", "原控件", "890 毫秒", "二次预检", "文件")),
            ("参考片登记 is_visible 首次进入", ("反例 · 控件", "[b31e40e6]", "继承方法", "布尔真", "关闭后重开")),
            ("参考片登记 清退前 延迟校验", ("反例 · 环境", "[b31e40e6]", "请求完成事件", "稳定期", "零登记", "零交付")),
            ("素材处理进度 空响应 加载中", ("反例 · 接口", "[7394e1e3]", "正常空数组", "重新加载", "旧结果")),
            ("处理记录 项结构不完整", ("反例 · 接口", "[7394e1e3]", "合法空列表", "无效响应", "文件名筛选")),
            ("岗位试单 HTML 汇总全零", ("反例 · 验收", "[084a13aa]", "列名", "19、2、3、4", "28", "逐项点击")),
            ("教程表 试单表 共用汇总组件", ("反例 · 验收", "[084a13aa]", "第五列", "第四列", "列名")),
            ("教程状态 试单边界链接 筛选为零", ("反例 · 验收", "[084a13aa]", "原始字段值", "试单边界", "3 条", "编号")),
            ("逐秒互动 返回 恢复分组", ("反例 · 同步", "[6e8d0d5f]", "查询", "分组", "前一天", "汇总")),
            ("共用图片登记 规格失焦 公开示例 勾选丢失", ("反例 · 控件", "[005f1a6a]", "同值", "一次", "确认框", "示例提示")),
            ("管理员 成员对照 岗位下拉空白", ("反例 · 控件", "[1c93cce6]", "原生控件", "5 项", "实际选项", "逐岗", "单人")),
            ("素材库 窄屏 复选框 看不到已选数量", ("反例 · 布局", "[bc1371d5]", "390", "标签", "批选栏", "已选数量")),
            ("空合集 追加 退出", ("反例 · 入口", "[887d6da4]", "独立新建", "0 条", "结果容器外", "祖先", "实点")),
            ("资源文案卡片 窄屏内层横向越界", ("反例 · 布局", "[54464acf]", "390", "卡片按钮", "结果区", "scrollWidth", "clientWidth")),
            ("文案悬停预览 Esc 关闭后自动打开", ("反例 · 控件", "[d43a656b]", "1366", "指针静止", "键盘聚焦", "读屏关联")),
            ("浮层 箭头 滚动宽度 正文越界", ("反例 · 布局", "[d43a656b]", "箭头", "正文", "9 像素", "窗口")),
            ("音频引用 进入历史工程 撤权粗剪", ("反例 · 权限", "[68d3bdcd]", "自动预览", "附件", "播放", "定位", "就地重查")),
            ("时间线 出点 Tab 保存第四镜", ("反例 · 控件", "[5b02b36f]", "身份", "版本", "末尾", "占位行", "首镜", "三镜")),
            ("工程接收 分块校验 摘要数量", ("反例 · 验收", "[180fc01c]", "文件数", "清单顺序", "块大小", "独立", "请求")),
            ("按分类补片 默认选中三行 表头未选", ("反例 · 同步", "[abd594be]", "当前页", "三行", "表头", "全选", "标题")),
            ("浏览器原生逐条下载 网络监听为零", ("反例 · 产物", "[db50247a]", "下载事件", "建议文件名", "字节数", "摘要")),
        ):
            with self.subTest(task=task):
                output = start("剪辑工作台", task, "--mode", "修复")
                for term in expected:
                    self.assertIn(term, output)
                self.assertEqual(output.count("验收摘录"), 1)
        favorite = start("剪辑工作台", "移动工作台 作品搜索后第一次点收藏没反应", "--mode", "修复")
        for term in ("反例 · 控件", "[33cb20c0]", "不按 Tab", "收藏写入", "重开"):
            self.assertIn(term, favorite)
        self.assertEqual(favorite.count("验收摘录"), 1)
        label = start("剪辑工作台", "作品页 窄屏上传按钮截字", "--mode", "修复")
        for term in ("反例 · 布局", "[33cb20c0]", "文字边界", "内容区"):
            self.assertIn(term, label)
        prior = start("剪辑工作台", "账户多选 输入后直接点击第一条", "--mode", "只读")
        self.assertIn("[4b1d8f00]", prior)
        self.assertNotIn("33cb20c0", prior)
        self.assertNotIn("验收摘录", prior)
        player = start("剪辑工作台", "成片播放请求正常 批注可见 但没有视频", "--mode", "修复")
        for term in ("反例 · 产物", "[497096ef]", "视频元素", "分辨率", "播放进度", "同名"):
            self.assertIn(term, player)
        self.assertEqual(player.count("验收摘录"), 1)
        listen = start("剪辑工作台", "弹窗播放器 逐句试听", "--mode", "只读")
        self.assertIn("[7651a704]", listen)
        self.assertNotIn("497096ef", listen)
        self.assertNotIn("验收摘录", listen)
        images = start("剪辑工作台", "画布 图片节点 缩略图不显示", "--mode", "修复")
        for term in ("[d2dbe58f]", "企业登记标识", "物理版本", "下游运镜", "解码", "同一版"):
            self.assertIn(term, images)
        self.assertNotIn("[a66e49c2]", images)
        self.assertEqual(images.count("验收摘录"), 1)
        media = start("通用", "跨节点传递媒体 图片解码", "--mode", "修复")
        for term in ("反例 · 接口", "业务标识", "文件版本", "实际解码"):
            self.assertIn(term, media)
        self.assertNotIn("d2dbe58f", media)
        self.assertNotIn("企业登记标识", media)
        rows = start("剪辑工作台", "版本列表 缩略图解码后 表格行高", "--mode", "只读")
        self.assertIn("[a66e49c2]", rows)
        self.assertNotIn("d2dbe58f", rows)
        self.assertNotIn("验收摘录", rows)
        mix = start("剪辑工作台", "口播偏移 固定字幕也被移动", "--mode", "修复")
        for term in ("反例 · 产物", "[d71e1f74]", "按条", "跟随口播", "固定时间", "旧工程", "200 毫秒"):
            self.assertIn(term, mix)
        self.assertNotIn("[ca5666b9]", mix)
        self.assertEqual(mix.count("验收摘录"), 1)
        speech = start("剪辑工作台", "低置信口播合并后可能未经核对进入策略和字幕", "--mode", "修复")
        for term in ("反例 · 产物", "[4faacec0]", "初版", "时码", "口播文本", "人工核对", "策略", "字幕"):
            self.assertIn(term, speech)
        self.assertEqual(speech.count("验收摘录"), 1)
        self.assertNotIn("4faacec0", start("通用", "低置信口播 合并后未核对", "--mode", "修复"))
        fps = start("剪辑工作台", "回传成片浮点帧率无法进入投放交接", "--mode", "修复")
        for term in ("反例 · 接口", "[56b6d3e0]", "有限正数", "25.0", "小数帧率", "投放交接"):
            self.assertIn(term, fps)
        self.assertEqual(fps.count("验收摘录"), 1)
        self.assertNotIn("56b6d3e0", start("通用", "浮点帧率 交接预检", "--mode", "修复"))
        vfr = start("剪辑工作台", "回传变帧率成片的逐帧定位偏移", "--mode", "修复")
        for term in ("反例 · 产物", "[7c45fd8b]", "逐帧显示时间", "平均帧率", "历史版本", "画面编号",
                     "暂停", "同一成片", "历史时钟"):
            self.assertIn(term, vfr)
        self.assertEqual(vfr.count("验收摘录"), 1)
        self.assertNotIn("7c45fd8b", start("通用", "回传变帧率成片 逐帧定位", "--mode", "修复"))
        mux = start("剪辑工作台", "多镜头分段封装保留了毫秒时间戳舍入偏差", "--mode", "修复")
        for term in ("反例 · 产物", "[9af67f10]", "无 B 帧", "包序号", "48 kHz", "逐包", "平均帧率"):
            self.assertIn(term, mux)
        overlay = start("剪辑工作台", "暂停核对多区域字幕时预览控件挡住下方台词", "--mode", "修复")
        for term in ("反例 · 布局", "[b6a82e17]", "画面外", "暂停", "下方台词", "截图"):
            self.assertIn(term, overlay)
        for output in (mux, overlay):
            self.assertEqual(output.count("验收摘录"), 1)
        srt = start("剪辑工作台", "窄屏字幕导入预览将人工换行显示成空格", "--mode", "修复")
        for term in ("反例 · 布局", "[cacb94d4]", "内部元素", "首末字", "纵坐标", "空格", "截图"):
            self.assertIn(term, srt)
        self.assertEqual(srt.count("验收摘录"), 1)
        self.assertNotIn("cacb94d4", start("通用", "导入预览 人工换行", "--mode", "修复"))
        common = start("通用", "分段封装 毫秒时间戳", "--mode", "修复")
        self.assertNotIn("9af67f10", common)
        self.assertNotIn("48 kHz", common)
        owner = start("剪辑工作台", "新建任务集默认本人负责时首次打开看不到选参考片动作", "--mode", "修复")
        for term in ("反例 · 控件", "[1b741b36]", "声明的默认值", "交互后", "本人校验", "不切换", "可见矩形", "实际点击"):
            self.assertIn(term, owner)
        self.assertEqual(owner.count("验收摘录"), 1)
        self.assertNotIn("1b741b36", start("通用", "新建任务集默认本人负责", "--mode", "修复"))
        brief = start("剪辑工作台", "周期发单详情重复展示同一要求", "--mode", "修复")
        for term in ("[12b4f1bd]", "显示层", "首尾空白", "换行", "一次", "分别保留", "原始数据", "出现次数"):
            self.assertIn(term, brief)
        self.assertEqual(brief.count("验收摘录"), 1)
        self.assertNotIn("12b4f1bd", start("通用", "任务集说明与任务说明重复", "--mode", "修复"))
        temporary = start("剪辑工作台", "从团队星标返回素材库仍继承入口筛选", "--mode", "修复")
        for term in ("[4ebf7ac1]", "来源标记", "自动保存", "默认条件", "实时查询", "链接", "手选", "重登"):
            self.assertIn(term, temporary)
        self.assertEqual(temporary.count("验收摘录"), 1)
        self.assertNotIn("4ebf7ac1", start("通用", "临时入口 筛选重登", "--mode", "修复"))
        archive = start("剪辑工作台", "盲标封存对照过度依赖素材当前分类", "--mode", "修复")
        for term in ("[41d439a0]", "封存", "历史", "当前权限", "报告摘要", "不计分"):
            self.assertIn(term, archive)
        self.assertEqual(archive.count("验收摘录"), 1)
        self.assertNotIn("41d439a0", start("通用", "盲标封存 纠正分类", "--mode", "只读"))
        cap = start("剪辑工作台", "单镜 150条 固定字幕 字幕上限", "--mode", "只读")
        self.assertIn("[ca5666b9]", cap)
        self.assertNotIn("d71e1f74", cap)
        self.assertNotIn("验收摘录", cap)
        reverse = start("剪辑工作台", "从脚本反查任务 漏掉交付和指定剪辑", "--mode", "修复")
        for term in ("反例 · 入口", "[50ca6f27]", "主参考", "追加参考", "脚本交付", "指定给剪辑", "去重", "权限", "版本"):
            self.assertIn(term, reverse)
        self.assertEqual(reverse.count("验收摘录"), 1)
        delivery = start("剪辑工作台", "任务集 脚本交付 原片交付", "--mode", "只读")
        self.assertIn("[325cf947]", delivery)
        self.assertNotIn("50ca6f27", delivery)
        self.assertNotIn("验收摘录", delivery)
        records = start("剪辑工作台", "准备记录 键入账户直接点筛选 首查零行", "--mode", "修复")
        for term in ("[32103b0c]", "完整筛选条件", "先失焦", "三行"):
            self.assertIn(term, records)
        ledger = start("剪辑工作台", "流水登记快速核对后，晚到的同值通知清除预览", "--mode", "修复")
        for term in ("反例 · 控件", "[708b51f1]", "同值通知", "一次成功", "预览", "Tab", "停顿"):
            self.assertIn(term, ledger)
        self.assertEqual(ledger.count("验收摘录"), 1)
        self.assertNotIn("708b51f1", start("通用", "同值通知 清空预览", "--mode", "修复"))
        dimension = start("剪辑工作台", "平台分析 口径下拉框没有选项", "--mode", "修复")
        for term in ("[ee422a92]", "选项数", "默认口径", "首个请求"):
            self.assertIn(term, dimension)
        period = start("剪辑工作台", "个人登录记录 今日切历史 时段下拉为空", "--mode", "修复")
        for term in ("反例 · 控件", "[044d53ca]", "选项数", "今日", "历史"):
            self.assertIn(term, period)
        cross_page = start("剪辑工作台", "资源标题和报表名串值", "--mode", "修复")
        for term in ("反例 · 同步", "[044d53ca]", "非空", "报表任务名称", "首次"):
            self.assertIn(term, cross_page)
        options = start("剪辑工作台", "平台分析 口径下拉框没有选项", "--mode", "只读")
        self.assertIn("[ee422a92]", options)
        self.assertNotIn("044d53ca", options)
        self.assertNotIn("验收摘录", options)
        enter = start("剪辑工作台", "个人标签 回车后自动保存", "--mode", "修复")
        for term in ("反例 · 控件", "[188c2d0d]", "弹窗仍在", "取消", "存储", "明确保存"):
            self.assertIn(term, enter)
        delivery = start("剪辑工作台", "选够作品后在交付搜索框回车会触发提交", "--mode", "修复")
        for term in ("反例 · 控件", "[69a7f167]", "独立筛选", "中文输入法", "正好达标", "交付请求", "零次"):
            self.assertIn(term, delivery)
        self.assertEqual(delivery.count("验收摘录"), 1)
        self.assertNotIn("[188c2d0d]", delivery)
        self.assertNotIn("[69a7f167]", start("通用", "交付搜索框回车", "--mode", "修复"))
        self.assertEqual(enter.count("验收摘录"), 1)
        preset = start("剪辑工作台", "个人标签 重登 预设显示名称", "--mode", "只读")
        self.assertIn("[ff3f7bd1]", preset)
        self.assertNotIn("188c2d0d", preset)
        self.assertNotIn("验收摘录", preset)
        first_tag = start("剪辑工作台", "个人标签为空 批量调整没法新建", "--mode", "修复")
        for term in ("反例 · 入口", "[d6a69d8a]", "空目录", "剪辑", "创建", "原片", "取消"):
            self.assertIn(term, first_tag)
        self.assertEqual(first_tag.count("验收摘录"), 1)
        capacity = start("剪辑工作台", "个人标签 101条 权限过滤", "--mode", "只读")
        self.assertIn("[77ae25e5]", capacity)
        self.assertNotIn("d6a69d8a", capacity)
        self.assertNotIn("验收摘录", capacity)
        menu = start("剪辑工作台", "素材库先打开更多时缺少分类盲标和回收站", "--mode", "修复")
        for term in ("反例 · 入口", "[ad90661a]", "同步注册", "1.7 秒", "分类盲标", "回收站", "各一项"):
            self.assertIn(term, menu)
        self.assertEqual(menu.count("验收摘录"), 1)
        restore = start("剪辑工作台", "回收站 筛选后勾选 还原按钮", "--mode", "只读")
        self.assertIn("[6cba8125]", restore)
        self.assertNotIn("ad90661a", restore)
        self.assertNotIn("验收摘录", restore)
        generic_menu = start("通用", "更多菜单首次展开 缺少命令", "--mode", "修复")
        for term in ("反例 · 入口", "保持展开", "重开"):
            self.assertIn(term, generic_menu)
        self.assertNotIn("分类盲标", generic_menu)
        cloud = start("剪辑工作台", "平台评论 词云 点击查看原文 超过500条", "--mode", "修复")
        for term in ("反例 · 同步", "[a5051403]", "500 条", "正文", "去重", "501", "逐层返回"):
            self.assertIn(term, cloud)
        self.assertEqual(cloud.count("验收摘录"), 1)
        panel = start("剪辑工作台", "平台评论 筛选占满首屏", "--mode", "只读")
        self.assertIn("[a253b2e9]", panel)
        self.assertNotIn("a5051403", panel)
        self.assertNotIn("验收摘录", panel)
        general = start("通用", "统计图下钻 明细取样范围不一致", "--mode", "修复")
        for term in ("反例 · 同步", "样本", "字段", "去重"):
            self.assertIn(term, general)
        self.assertNotIn("500 条", general)
        self.assertNotIn("a5051403", general)
        covered = start("剪辑工作台", "账户多选 候选层 遮挡预检按钮", "--mode", "只读")
        self.assertIn("[19af8fd7]", covered)
        self.assertNotIn("4b1d8f00", covered)
        self.assertNotIn("验收摘录", covered)
        duty = start("剪辑工作台", "直播场次 核实在岗 时间字段 父段隐藏", "--mode", "只读")
        self.assertIn("[753c4c12]", duty)
        self.assertNotIn("38d03c89", duty)
        self.assertNotIn("验收摘录", duty)
        self.assertNotIn("反例 ·", duty)
        layout = start("剪辑工作台", "手机 窄屏 保存按钮 表格 试听", "--mode", "界面")
        self.assertEqual(layout.count("验收摘录"), 1)
        self.assertIn("命中", layout)
        report = start("剪辑工作台", "广告主明细 新增指标 默认末列越界", "--mode", "修复")
        for term in ("反例 · 布局", "普通数据", "长值", "[8f023ccf]", "最窄弹层", "父容器"):
            self.assertIn(term, report)
        self.assertEqual(report.count("验收摘录"), 1)
        roles = start("剪辑工作台", "脚本统计 有投放权限 编导 更新时间看不全", "--mode", "修复")
        for term in ("反例 · 布局", "[8f023ccf]", "每个角色", "每个常用宽度", "更新时间"):
            self.assertIn(term, roles)
        self.assertEqual(roles.count("验收摘录"), 1)
        summary = start("剪辑工作台", "任务汇总 已回收 已失权 原生消息", "--mode", "只读")
        self.assertIn("[c0d39362]", summary)
        self.assertNotIn("8f023ccf", summary)
        footer = start("剪辑工作台", "账户作者 首行被底栏遮挡", "--mode", "修复")
        for term in ("反例 · 布局", "[8f023ccf]", "首行底边", "底栏上沿", "末列",
                     "首条结果完整可见", "短按钮文字不折行", "点击命中", "键盘焦点"):
            self.assertIn(term, footer)
        stale = start("剪辑工作台", "脚本库 改关键词 未点筛选 旧勾选仍能导出", "--mode", "修复")
        for term in ("反例 · 同步", "[bb09fafc]", "未点筛选", "清除勾选", "禁用"):
            self.assertIn(term, stale)
        keep = start("剪辑工作台", "跨筛选选片 保留目标SKU", "--mode", "只读")
        self.assertIn("[dbab3469]", keep)
        self.assertNotIn("bb09fafc", keep)
        self.assertNotIn("验收摘录", keep)
        history = start("剪辑工作台", "浏览记录 重开同版 脚本批量导出403", "--mode", "修复")
        for term in ("反例 · 同步", "[25688880]", "浏览顺序", "原列表", "导出确认", "取消"):
            self.assertIn(term, history)
        self.assertEqual(history.count("验收摘录"), 1)
        changed = start("剪辑工作台", "脚本库 改关键词 未点筛选 旧勾选仍能导出", "--mode", "只读")
        self.assertIn("[bb09fafc]", changed)
        self.assertNotIn("25688880", changed)
        self.assertNotIn("验收摘录", changed)
        card = start("剪辑工作台", "个人浏览记录 长文件名撑开卡片", "--mode", "修复")
        for term in ("反例 · 布局", "[96218523]", "父级", "最小宽度", "单元格", "行宽"):
            self.assertIn(term, card)
        handoff = start("剪辑工作台", "浏览记录 选三条 复制到剪映 取消返回", "--mode", "修复")
        for term in ("[96218523]", "取消选择", "操作区"):
            self.assertIn(term, handoff)
        saved = start("剪辑工作台", "本人浏览记录 重开同版 脚本批量导出", "--mode", "只读")
        self.assertIn("[25688880]", saved)
        self.assertNotIn("96218523", saved)
        registration = start("剪辑工作台", "参考片 同一秒撤销后重新登记 旧记录恢复", "--mode", "修复")
        for term in ("反例 · 权限", "[f6ca4017]", "递增版本", "固定时钟", "同一秒", "旧记录", "新记录"):
            self.assertIn(term, registration)
        self.assertEqual(registration.count("验收摘录"), 1)
        withdrawn = start("剪辑工作台", "参考图预览后撤回 确认带入 弹两次", "--mode", "修复")
        for term in ("反例 · 权限", "[10b4c2d4]", "资产或描述", "旧版本", "一次", "编辑窗口", "继续修改"):
            self.assertIn(term, withdrawn)
        self.assertEqual(withdrawn.count("验收摘录"), 1)
        polling = start("剪辑工作台", "预览中撤权 原位置刷新", "--mode", "只读")
        self.assertIn("[7f5553a6]", polling)
        self.assertNotIn("10b4c2d4", polling)
        self.assertNotIn("验收摘录", polling)
        history = start("剪辑工作台", "参考片 拆解历史 切换方法", "--mode", "只读")
        self.assertIn("[acfad795]", history)
        self.assertNotIn("f6ca4017", history)
        self.assertNotIn("验收摘录", history)
        target = start("剪辑工作台", "音轨测试通过 站点构建失败", "--mode", "修复")
        for term in ("反例 · 发布", "[3a0c4d07]", "实际构建目标", "组件测试", "原站"):
            self.assertIn(term, target)
        server = start("剪辑工作台", "分段读取 Range 响应上下文", "--mode", "只读")
        self.assertIn("[944c7ceb]", server)
        self.assertNotIn("3a0c4d07", server)
        self.assertNotIn("验收摘录", server)
        resume = start("剪辑工作台", "追评编辑 关闭后继续 保存中", "--mode", "修复")
        for term in ("反例 · 控件", "[5dc2bef3]", "关闭前", "保存中", "重开", "回读"):
            self.assertIn(term, resume)
        old = start("剪辑工作台", "追评编辑 右上角关闭 重开", "--mode", "只读")
        self.assertIn("[e3789805]", old)
        self.assertNotIn("5dc2bef3", old)
        self.assertNotIn("验收摘录", old)
        shift = start("剪辑工作台", "我的排班无岗位 换入口打不开", "--mode", "修复")
        for term in ("反例 · 控件", "[837c3a89]", "提前返回", "关闭清理", "实例", "第二次", "查询"):
            self.assertIn(term, shift)
        self.assertEqual(shift.count("验收摘录"), 1)
        attendance = start("剪辑工作台", "直播号 排班和到岗 核实人员时段", "--mode", "只读")
        self.assertIn("[753c4c12]", attendance)
        self.assertNotIn("837c3a89", attendance)
        self.assertNotIn("验收摘录", attendance)
        esc = start("剪辑工作台", "分镜互动 Esc 后第二次点筛选无反应", "--mode", "修复")
        for term in ("反例 · 控件", "[7dc56c0b]", "Esc", "取消", "叉号", "重开", "零写入"):
            self.assertIn(term, esc)
        self.assertEqual(esc.count("验收摘录"), 1)
        resend = start("剪辑工作台", "同一版本退修取回后重送丢失退修标记", "--mode", "修复")
        for term in ("反例 · 同步", "[a1955c6b]", "绑定不变", "初审", "复审", "退修标记", "个人待办"):
            self.assertIn(term, resend)
        self.assertEqual(resend.count("验收摘录"), 1)
        self.assertNotIn("a1955c6b", start("通用", "退修重送 个人待办", "--mode", "修复"))
        preview = start("剪辑工作台", "取片记录 成片预览 快速按 Esc 返回选片列表", "--mode", "修复")
        for term in ("反例 · 控件", "[ac6eac7e]", "焦点", "标题刚出现", "正文加载中", "正文加载完", "关闭按钮"):
            self.assertIn(term, preview)
        self.assertEqual(preview.count("验收摘录"), 1)
        self.assertNotIn("ac6eac7e", start("通用", "成片预览 快速按 Esc", "--mode", "修复"))
        draft = start("剪辑工作台", "原创分镜 Esc 拒绝放弃 继续存入", "--mode", "只读")
        self.assertIn("[b77776bf]", draft)
        self.assertNotIn("7dc56c0b", draft)
        self.assertNotIn("验收摘录", draft)
        unlock = start("剪辑工作台", "批量上传 预检失败 移除按钮点不动", "--mode", "修复")
        for term in ("反例 · 写入", "[99148772]", "布尔值", "实际点击", "移除", "六项"):
            self.assertIn(term, unlock)
        source = start("剪辑工作台", "消息汇总 新增来源 离线测试导入失败", "--mode", "修复")
        for term in ("反例 · 验收", "[99148772]", "替身", "隔离模块", "业务断言"):
            self.assertIn(term, source)
        queue = start("剪辑工作台", "批量上传 关掉弹窗 部分失败", "--mode", "只读")
        self.assertIn("[f71a2085]", queue)
        self.assertNotIn("99148772", queue)
        self.assertNotIn("验收摘录", queue)
        pause = start("剪辑工作台", "批量上传 暂停按钮点不动", "--mode", "修复")
        for term in ("反例 · 写入", "[6016f0b2]", "独立上传任务", "未完成", "实际点击", "服务端"):
            self.assertIn(term, pause)
        self.assertEqual(pause.count("验收摘录"), 1)
        failed = start("剪辑工作台", "批量上传 预检失败 移除按钮点不动", "--mode", "只读")
        self.assertIn("[99148772]", failed)
        self.assertNotIn("6016f0b2", failed)
        self.assertNotIn("验收摘录", failed)
        cancel = start("剪辑工作台", "批量上传 确认取消后仍显示待发布", "--mode", "修复")
        for term in ("反例 · 写入", "[a388673b]", "取消中", "待发布", "队列", "正式库"):
            self.assertIn(term, cancel)
        self.assertEqual(cancel.count("验收摘录"), 1)
        tags = start("剪辑工作台", "批量上传 缺必填标签 手动发布", "--mode", "只读")
        self.assertIn("[9ea9e336]", tags)
        self.assertNotIn("a388673b", tags)
        self.assertNotIn("验收摘录", tags)
        share = start("剪辑工作台", "清单分享链接 冷开只见普通素材库", "--mode", "修复")
        for term in ("反例 · 入口", "[a24f075f]", "目标路由", "当前账号", "核验一次", "普通素材库"):
            self.assertIn(term, share)
        self.assertEqual(share.count("验收摘录"), 1)
        menu = start("剪辑工作台", "选片交接 管理菜单 方向为空", "--mode", "只读")
        self.assertIn("[c38f0ed8]", menu)
        self.assertNotIn("a24f075f", menu)
        self.assertNotIn("验收摘录", menu)
        group = start("剪辑工作台", "图片批注 切换关联组 切回落在首张", "--mode", "修复")
        for term in ("反例 · 入口", "[e5e69349]", "当前图", "入口图", "首图", "第二张"):
            self.assertIn(term, group)
        target = start("剪辑工作台", "图片批注 指定目标缺失", "--mode", "修复")
        for term in ("[e5e69349]", "停止", "首图"):
            self.assertIn(term, target)
        near = start("剪辑工作台", "图片详情 标签按钮 间距", "--mode", "只读")
        self.assertIn("[1df7fca0]", near)
        self.assertNotIn("e5e69349", near)
        self.assertNotIn("验收摘录", near)
        self.assertNotIn("验收摘录", summary)
        detail = start("剪辑工作台", "脚本库 作品详情 首次打开 金额不一致 日期归因期", "--mode", "修复")
        for term in ("反例 · 控件", "[4937cdd0]", "非默认", "非零", "起日", "止日", "归因期", "手动查询"):
            self.assertIn(term, detail)
        self.assertEqual(detail.count("验收摘录"), 1)
        contrast = start("剪辑工作台", "作品对比 投放 非默认归因 切页", "--mode", "只读")
        self.assertIn("[0bb9b005]", contrast)
        self.assertNotIn("4937cdd0", contrast)
        self.assertNotIn("验收摘录", contrast)
        new_test = start("剪辑工作台", "生成验收脚本 用例重名 覆盖旧脚本", "--mode", "修复")
        for term in ("反例 · 验收", "[cb9f4761]", "写入前", "历史用例", "目标文件", "同名异内容"):
            self.assertIn(term, new_test)
        self.assertEqual(new_test.count("验收摘录"), 1)
        archive = start("剪辑工作台", "证据归档 报告目录 构建指纹", "--mode", "只读")
        self.assertIn("[6789eba2]", archive)
        self.assertNotIn("cb9f4761", archive)
        self.assertNotIn("验收摘录", archive)
        history = start("剪辑工作台", "上传教程 定时发布 只做过事务模拟", "--mode", "修复")
        for term in ("反例 · 验收", "[703b7ed3]", "仅模拟", "从未验收", "90", "91", "历史实测"):
            self.assertIn(term, history)
        self.assertEqual(history.count("验收摘录"), 1)
        audit = start("剪辑工作台", "岗位试单 定时发布 历史实测", "--mode", "只读")
        for term in ("[703b7ed3]", "历史实测", "事务模拟", "当前版本", "待验"):
            self.assertIn(term, audit)
        self.assertNotIn("验收摘录", audit)
        self.assertNotIn("703b7ed3", start("通用", "定时发布 仅模拟", "--mode", "只读"))
        self.assertNotIn("703b7ed3", start("剪辑工作台", "改定时发布按钮文案", "--mode", "文案"))
        proof = start("剪辑工作台", "复制剪映 试单证据", "--mode", "修复")
        for term in ("反例 · 验收", "[eb9e87b6]", "实际终点", "证据组", "单独下载", "待现场"):
            self.assertIn(term, proof)
        self.assertNotIn("eb9e87b6", start("通用", "复制剪映 试单证据", "--mode", "只读"))
        self.assertNotIn("eb9e87b6", start("剪辑工作台", "只改复制剪映试单证据文案", "--mode", "文案"))
        reuse = start("剪辑工作台", "复用旧浏览器用例时未同步更新关联条件和实测记录", "--mode", "修复")
        for term in ("反例 · 验收", "[76e2e16b]", "本轮", "建单回执", "版本清单", "实测记录", "旧工程号"):
            self.assertIn(term, reuse)
        self.assertEqual(reuse.count("验收摘录"), 1)
        self.assertNotIn("76e2e16b", start("通用", "复用旧浏览器用例", "--mode", "修复"))
        withdrawal = start("剪辑工作台", "分镜授权 撤权 已打开和重新进入", "--mode", "修复")
        for term in ("反例 · 权限", "[1f0094a1]", "停止展示", "撤销任务", "重新进入", "已打开", "提交后复核"):
            self.assertIn(term, withdrawal)
        self.assertEqual(withdrawal.count("验收摘录"), 1)
        audit = start("剪辑工作台", "已打开分镜页 撤销任务 旧画面延迟清除", "--mode", "只读")
        for term in ("[1f0094a1]", "停止展示", "撤销任务", "已打开", "重新进入", "提交后复核"):
            self.assertIn(term, audit)
        self.assertNotIn("验收摘录", audit)
        self.assertNotIn("1f0094a1", start("通用", "撤权验收 重新进入 已打开", "--mode", "只读"))
        nearby = start("剪辑工作台", "平台核对 账户首行 末列看不全", "--mode", "只读")
        self.assertIn("[822d907e]", nearby)
        self.assertNotIn("8f023ccf", nearby)
        self.assertNotIn("反例 ·", nearby)
        self.assertNotIn("验收摘录", nearby)
        copy = start("剪辑工作台", "只改广告主明细表头换行说明", "--mode", "文案")
        self.assertNotIn("8f023ccf", copy)
        self.assertNotIn("反例 ·", copy)
        title = start("达人后台", "改工单子单里的 SKU 列标题", "--mode", "文案")
        self.assertNotIn("P2", title)
        self.assertNotIn("反例", title)
        self.assertNotIn("派单", title)
        menu = start("剪辑工作台", "产品页商品卡入口只改菜单文案", "--mode", "文案")
        self.assertNotIn("c6f0abd4", menu)
        self.assertNotIn("刷新", menu)
        audit = start("剪辑工作台", "新增商品卡入口 发布检查", "--mode", "只读")
        self.assertIn("[c6f0abd4]", audit)
        self.assertNotIn("验收摘录", audit)
        self.assertNotIn("刷新", audit)
        hook = start("剪辑工作台", "SKU 表单 应用钩子注册 发布缓存", "--mode", "修复")
        for term in ("反例 · 发布", "[c6f0abd4]", "单据目录", "表单钩子", "列表钩子",
                     "站点缓存", "静态资源", "两个不同入口"):
            self.assertIn(term, hook)
        read_only = start("剪辑工作台", "应用钩子 SKU 表单脚本 缓存", "--mode", "只读")
        self.assertIn("[c6f0abd4]", read_only)
        self.assertNotIn("验收摘录", read_only)
        self.assertNotIn("刷新", read_only)
        self.assertNotIn("c6f0abd4", start("剪辑工作台", "SKU 表单钩子 只改提示文案", "--mode", "文案"))
        plan = start("复刻台", "只看批量规划的回执", "--mode", "只读", "--risk", "写入")
        self.assertIn("[P4]", plan)
        self.assertNotIn("模拟", plan)
        self.assertNotIn("验收摘录", plan)
        for project in ("其他项目", "通用"):
            result = start(project, "报销工单 生成一段后刷新 重复扣费", "--mode", "功能")
            self.assertIn("原标识", result)
            self.assertNotIn("[P", result)
            self.assertNotIn("SKU", result)
            self.assertNotIn("实操规则.md", result)
        other = start("通用", "修改分词边界", "--mode", "重构")
        self.assertIn("正常样本", other)
        override = start("通用", "复用弹窗", "--mode", "功能", "--risk", "权限")
        self.assertIn("权限拒绝", override)
        self.assertNotIn("失焦", override)

    def test_daybreak_reminds_without_running_or_writing(self):
        def run(project, task, *args):
            with tempfile.TemporaryDirectory() as folder:
                result = subprocess.run(
                    [sys.executable, "-X", "utf8", "-B", str(Path(tr.__file__).resolve()),
                     project, task, *args], cwd=folder, check=True, capture_output=True, encoding="utf-8",
                )
                self.assertEqual(list(Path(folder).iterdir()), [])
                return result.stdout

        for project, task, mode in [
            ("新应用", "登录鉴权与会话隔离", "功能"),
            ("剪辑工作台", "弹窗修改原片授权范围", "界面"),
            ("复刻台", "API 密钥与密钥轮换", "重构"),
            ("达人后台", "修改角色权限", "修复"),
            ("通用", "支付回调重复扣费", "修复"),
        ]:
            with self.subTest(task=task):
                output = run(project, task, "--mode", mode, "--start")
                self.assertEqual(output.count("Daybreak"), 1)
                self.assertIn("明确确认", output)
                self.assertIn("未启动", output)
        phase = run("通用", "第二期交付", "--milestone-complete")
        self.assertIn("大阶段", phase)
        self.assertIn("未启动", phase)
        self.assertNotIn("验收摘录", phase)
        both = run("通用", "角色权限", "--mode", "功能", "--start", "--milestone-complete")
        self.assertEqual(both.count("Daybreak"), 1)
        self.assertIn("Daybreak", run("通用", "导出规则变化", "--mode", "功能",
                                     "--start", "--security-change"))

    def test_daybreak_does_not_confuse_mentions_with_changes(self):
        for mode, task in [
            ("文案", "角色权限 登录鉴权 标题"),
            ("只读", "分析会话隔离历史记录"),
            ("界面", "登录按钮对齐"),
            ("修复", "重新登录后记住筛选条件"),
            ("功能", "规划二期 还未完成"),
            ("功能", "使用 Daybreak 的规则说明"),
        ]:
            with self.subTest(task=task):
                result = subprocess.run(
                    [sys.executable, "-X", "utf8", "-B", str(Path(tr.__file__).resolve()),
                     "通用", task, "--mode", mode, "--start"],
                    check=True, capture_output=True, encoding="utf-8",
                )
                self.assertNotIn("Daybreak", result.stdout)

    def test_common_counterexamples_for_similar_development_requests(self):
        text = (tr.ROOT / tr.GUIDE).read_text(encoding="utf-8-sig")
        section = text.split("## 开工反例\n", 1)[1].split("\n## ", 1)[0]
        for task, expected in [
            ("多文件上传 关掉弹窗继续传", "写入"),
            ("批量取片 预检清单 首次打开为空", "控件"),
            ("取片预检 冷开 第一笔请求 主按钮", "控件"),
            ("重新登录 筛选框", "同步"),
            ("共享组件 复制后第二个入口", "入口"),
            ("表格末列 遮挡保存按钮", "布局"),
            ("筛选区占满首屏", "布局"),
            ("筛选堆叠 挤占首屏", "布局"),
            ("九个筛选控件堆成九行", "布局"),
            ("复用筛选组件 首条结果可见性", "布局"),
            ("表单容器 样式父级", "布局"),
            ("筛选预设 旧条件叠加", "同步"),
            ("上游返回与字段类型", "接口"),
            ("加入浏览记录 同名变量遮住播放器函数", "接口"),
            ("播放请求成功 没有视频元素", "产物"),
            ("角色权限已撤回", "权限"),
            ("跨角色 内部关联记录 可见引用", "权限"),
            ("按卖点生成脚本", "产物"),
            ("检查部署备份", "发布"),
            ("新增测试脚本 复用已有浏览器", "验收"),
            ("跨模块选样 事务回滚测试", "验收"),
            ("电商画布混剪 SKU 取样 回滚验证", "验收"),
            ("部署新版本后执行发布回滚测试", "发布"),
            ("检查本地会话隔离", "环境"),
            ("回归测试 临时目录上限 测试写入量", "环境"),
            ("混剪测试 临时目录空间不足 长停帧原片", "环境"),
            ("多角色验收 个人清单 切回发起人", "验收"),
            ("拥挤工具栏 文字按钮一字一行", "布局"),
            ("筛选取消后控件隐藏 移除未确认", "验收"),
            ("追加跨模块证据 共同能力编号", "验收"),
            ("Excel 金额浮点误差 工作表 XML", "产物"),
            ("弹窗显隐方法 误用表单显示方法", "控件"),
            ("交接字段 只显示编号 缺少名称", "接口"),
            ("旧窗口测试 手列脚本依赖 加载顺序", "验收"),
            ("表格导出 仅样式 无扩展列", "产物"),
            ("清除格式 下拉异步写入 即时预览", "控件"),
            ("打印取证 临时文档 站点截图器", "产物"),
            ("挂起解码 回调次序 目标帧到达", "同步"),
            ("多入口选择器 上层条件 检索范围", "同步"),
            ("验收当前样本 重绘后按钮 延迟响应取证", "验收"),
            ("独立验收 换样 复用测试账号", "验收"),
            ("跨岗位更换样本前核对账号保留的筛选条件", "验收"),
            ("复用跨角色场景 临时工作组 样本版本", "验收"),
            ("异步筛选 固定等待后读取行数", "验收"),
            ("多级列表 主信息和关联信息 重点可读", "布局"),
            ("分岗位验收 可见和不可见资源", "验收"),
            ("异步按钮 到达边界", "同步"),
            ("列表摘要与正式操作的加锁范围", "写入"),
            ("共享表头 新增排序箭头 复跑旧用例", "验收"),
            ("测试控件缺少父级查找方法 候选构建前", "验收"),
            ("共享模块 按需导入 精简环境", "验收"),
            ("直接进入 筛选弹层 自动聚焦 候选遮住汇总", "控件"),
            ("关联筛选 并行回填 重绘后选值为空", "控件"),
            ("双入口下拉 慢初始化 空值请求", "控件"),
            ("通用回放 模块导入时读取目录", "验收"),
            ("独立界面测试 共用组件 方法未定义", "验收"),
            ("允许字段 集合减字典 键视图", "接口"),
            ("回读工作表 中间空列 单元格坐标", "验收"),
            ("离线对话框 当前人 路由", "验收"),
            ("图表刻度 同名日期按钮", "验收"),
            ("最上层确认框 页脚样式 定位确认按钮", "验收"),
            ("复用旧场景 核对必填与可选字段 首个弹窗标题", "验收"),
            ("预设分享 点到视频分类 缺少文件名匹配选项 拍摄日期必填", "验收"),
            ("保存回调 路由延后 表单重命名", "控件"),
            ("连续两批 沿用配置 一次性字段", "同步"),
            ("逐行操作 业务标识 行内取消 可访问名", "验收"),
            ("准备单概览 只有长编号 缺少账户名称 版本预填", "接口"),
            ("只读镜像 离线测试 模块目录临时夹具", "环境"),
            ("测试容器空间不足 业务预留空间", "环境"),
        ]:
            with self.subTest(task=task):
                name, advice = tr.risk_check(section, task)
                self.assertEqual(name, expected)
                self.assertEqual(tr.risk_check(section, "", choice=name), (name, advice))
        self.assertIsNone(tr.risk_check(section, "修订日期格式说明"))
        with self.assertRaises(ValueError):
            tr.risk_check(section, "预填", choice="未定义")

    def test_all_sources_are_reachable_and_scoped(self):
        # An unindexed case or a short ID collision must surface when the library changes.
        cases = tr.CASE.findall((tr.ROOT / tr.RULES).read_text(encoding="utf-8-sig"))
        linked = []
        for project, words in tr.catalog().items():
            rows = tr.entries(project)
            for row, _ in rows:
                self.assertTrue(row.title and (row.checks or row.action), row.key)
                if not row.key.startswith("P"):
                    linked.append(row.key)
                else:
                    self.assertIn(project + ".md", row.source)
                output = tr.render(row, row.key)
                self.assertNotIn("VES-", output)
                self.assertNotIn("来源方", output)
            if any(k.startswith("P") for k in words):
                self.assertEqual({r.key for r in tr.paths(project)},
                                 {k for k in words if k.startswith("P")})
        self.assertCountEqual(cases, linked)
        self.assertEqual(len(cases), len(set(cases)))

    def test_real_tasks(self):
        examples = [
            ("Fynix 剪辑工作台", "摄像 上传 刷新后重新选择 同名不同内容 进度不能丢", "b4407f52"),
            ("自动剪辑工具", "上传到八成选错原件", "b4407f52"),
            ("自动剪辑工具", "重新选择同名不同内容的文件", "b4407f52"),
            ("自动剪辑工具", "上传过程中切页", "f71a2085"),
            ("自动剪辑工具", "上传页的品牌选中后不能换", "94d9fa2d"),
            ("剪辑工作台", "画布缺一镜，保留其余补选", "8cf85acd"),
            ("剪辑工作台", "画布台词断句采用旧版", "acfad795"),
            ("剪辑工作台", "星标返回普通库仍空", "4ebf7ac1"),
            ("剪辑工作台", "手机390 表格最后一列看不全", "38923eec"),
            ("剪辑工作台", "分镜表 扩展列 末列 横向溢出", "7a63c2ae"),
            ("剪辑工作台", "分镜台词表 末列 横向溢出", "38923eec"),
            ("剪辑工作台", "渲染已经排队，截图出错", "81a3c4b0"),
            ("剪辑工作台", "核对每句选片候选的排序", "e81332f0"),
            ("剪辑工作台", "公共按钮 Node 测试失败", "799b36d9"),
            ("剪辑工作台", "管理员队列查不到数据", "b5454011"),
            ("剪辑工作台", "团队模板重置", "2d724fc7"),
            ("复刻台", "画布锁定旧版连线", "P5"),
            ("Fynix 复刻台", "批量规划缺回执", "P4"),
            ("达人后台", "从指定SKU新建子单", "P2"),
            ("达人业务后台", "达人库批量加入工单", "P1"),
        ]
        for name, query, expected in examples:
            with self.subTest(project=name, query=query):
                hits = tr.rank(name, query)
                self.assertEqual(hits[0].key, expected)
                self.assertLessEqual(len(hits), 3)

    def test_no_fallback_to_another_project(self):
        for name, query in [("复刻台", "断点续传"), ("达人后台", "画布补选"),
                            ("复刻台", "b4407f52"), ("自动剪辑工具", "调整仓库打印机纸张尺寸"),
                            ("自动剪辑工具", "完成了80%"), ("自动剪辑工具", "")]:
            self.assertEqual(tr.rank(name, query), [], query)
        with self.assertRaises(ValueError):
            tr.rank("未知项目", "画布")

    def test_frontend_audio_iterator_must_build_for_the_site_target(self):
        build = "音轨测试通过 站点构建失败"
        cleanup = "读取音频包 显式迭代器 退出关闭"
        playback = "音轨提取 两种容器 播放 无音轨拒绝"
        for task in (build, cleanup, playback, "前端异步循环 编译目标不支持",
                     "流式媒体 前端改动 验证实际构建目标", "for await of 站点构建失败",
                     "音频包 异步循环", "前端组件测试通过 候选构建失败"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["3a0c4d07"])
        row, = tr.rank("自动剪辑工具", "3a0c4d07")
        for task, terms in ((build, ("组件测试", "构建", "原站")),
                            (cleanup, ("迭代器", "提前退出", "异常", "关闭")),
                            (playback, ("无音轨", "两种容器", "播放"))):
            with self.subTest(task=task):
                excerpt = tr.render(row, task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, key in (("分段读取 Range 响应上下文", "944c7ceb"),
                          ("上传页 按钮组件 VM 测试依赖", "799b36d9"),
                          ("无音轨 来源标签", "38f5e4fe"),
                          ("证据归档 构建指纹", "6789eba2")):
            with self.subTest(task=task):
                matches = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(matches[:1], [key])
                self.assertNotIn("3a0c4d07", matches)

    def test_new_acceptance_scripts_preserve_previous_case_files(self):
        collision = "新增验收脚本 用例重名 覆盖旧脚本"
        versioned = "新用例 独立名称 按版本留存 汇总表"
        recovery = "验收脚本误覆盖 从备份恢复旧脚本"
        for task in (collision, versioned, recovery, "生成测试脚本 同名异内容 按版本留存",
                     "测试用例简称重复", "隔离用例 旧脚本被覆盖", "新验收脚本 查历史用例名",
                     "验收脚本文件名冲突", "新建验收脚本", "脚本重名 报告追加",
                     "批量生成脚本 测试脚本重名", "测试用例名称冲突", "验收脚本 按版本归档"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["cb9f4761"])
        for task, key in (("证据归档 报告目录 构建指纹", "6789eba2"),
                          ("中文源码 编码错误 文件截空", "dbbd7562"),
                          ("上传 同名不同内容 断点续传", "b4407f52"),
                          ("批量生成脚本 模板插值", "b3c7710f"),
                          ("新增数据库验收脚本 查询构造器", "8667df2f")):
            with self.subTest(task=task):
                matches = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(matches[:1], [key])
                self.assertNotIn("cb9f4761", matches)
        rows = tr.rank("自动剪辑工具", "cb9f4761")
        self.assertEqual(len(rows), 1)
        for task, terms in ((collision, ("同名异内容", "拒绝", "原文件")),
                            ("新建验收脚本", ("拒绝覆盖", "原文件未变")),
                            ("验收脚本 按版本归档", ("独立名称", "汇总表")),
                            (versioned, ("独立名称", "版本", "汇总表")),
                            (recovery, ("备份", "旧脚本", "新脚本", "核对"))):
            with self.subTest(task=task):
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)

    def test_filename_alone_does_not_imply_resume(self):
        self.assertEqual(tr.rank("剪辑工作台", "素材库 同名不同内容的文件 按创建日期排序"), [])

    def test_titles_do_not_imply_workflow_changes(self):
        for project, query in [("达人后台", "只改 SKU 列标题文字"), ("复刻台", "修复画布标题错别字")]:
            with self.subTest(query=query):
                self.assertEqual(tr.rank(project, query), [])
        self.assertEqual(tr.rank("达人后台", "改标题并修复选错 SKU 新建子单")[0].key, "P2")
        self.assertEqual(tr.rank("复刻台", "修复标题并保留画布连线")[0].key, "P5")

    def test_starting_guidance(self):
        def run(*args):
            cmd = [sys.executable, "-X", "utf8", "-B", str(Path(tr.__file__).resolve()), *args]
            return subprocess.run(cmd, check=True, capture_output=True, encoding="utf-8").stdout

        # Same wording can be a text edit, an investigation, or a behavior change.
        result = run("自动剪辑工具", "保存按钮", "--mode", "文案")
        self.assertNotIn("80035226", result)
        self.assertNotIn("1024", result)
        self.assertIn("文案", result)
        for mode in ("界面", "只读", "修复", "重构", "功能"):
            with self.subTest(mode=mode):
                result = run("自动剪辑工具", "保存按钮", "--mode", mode)
                self.assertIn("80035226", result)
                self.assertIn(mode, result)
                self.assertNotIn("https://github.com", result)
                if mode == "只读":
                    self.assertNotIn("Enter", result)
        self.assertIn("修复", run("达人后台", "一个未收录的任务", "--mode", "修复"))
        self.assertNotIn("P2", run("未知项目", "新建子单", "--mode", "功能"))
        self.assertIn("P2", run("达人后台", "改标题并修复选错 SKU 新建子单", "--mode", "修复"))
        evidence = run("剪辑工作台", "38923eec", "--mode", "只读")
        self.assertIn("适用条件", evidence)
        self.assertIn("预览弹窗", evidence)
        self.assertIn(str(tr.ROOT / tr.RULES), evidence)
        self.assertNotIn("按列名分行展示", evidence)
        self.assertIn(str(tr.ROOT / "项目提示词" / "Fynix复刻台.md"),
                      run("复刻台", "P4", "--mode", "只读"))

    def test_home_search_retry_preserves_submission_and_scope(self):
        for task in ("首页跨库搜索，全部资源自动进入首个有结果的库，限定单库保持选择",
                     "工作台 跨库搜索 失败后重试 丢失首个命中库与最近搜索记录",
                     "首页跨库搜索失败后重试", "首页跨库检索 全部资源 首个命中库",
                     "首页跨库检索失败后重试",
                     "首页搜索 只搜原片 重试", "改词或切库后旧重试失效",
                     "最近搜索 重试按钮 显式提交"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["8ed60461"])
                brief = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("点击事件", "显式提交", "跨库", "首个命中库", "限定单库",
                             "改词", "切库", "最近搜索"):
                    self.assertIn(term, brief)
                full = tr.render(rows[0], task, full=True)
                for term in ("无效响应", "原片", "空结果", "图片", "脚本", "音频", "实际请求"):
                    self.assertIn(term, full)
        self.assertNotIn("8ed60461", [r.key for r in tr.rank("达人后台", "首页跨库搜索失败后重试")])

    def test_home_search_defaults_and_destination(self):
        cases = [
            ("首页搜索 只有图片命中 跳转原片", "3a982682"),
            ("跨库搜索 默认全部 只搜一种资源", "3a982682"),
            ("首页跨资源搜索 资源类型为空", "3a982682"),
            ("首页搜图进了原片库", "3a982682"),
            ("首页跨库搜索 默认值", "3a982682"),
            ("首页跨库检索 默认选中全部", "3a982682"),
            ("首页搜索 默认选中全部 关键词", "3a982682"),
            ("跨库搜索 透明通道 分页计数", "495dc290"),
            ("清空产品 保留关键词", "7863a694"),
            ("首页缩略图 四个节点和连线", "baffcb4c"),
        ]
        for query, expected in cases:
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query)], [expected])

    def test_stats_dimension_switch_refreshes_the_parent_section(self):
        first = "统计维度切换 成片登记人选不到 双日期"
        hidden = "字段显隐 父分区仍隐藏 empty-section"
        dates = "统计维度 推广类型 独立日期条件 导出"
        reset = "切换统计维度 清空 重置 切回"
        for task in (first, hidden, dates, reset, "成片登记人选择超时", "切换维度 人员选择",
                     "统计报表 双日期联动", "控件可见 整行不可见", "原生表单 动态分区",
                     "移动控件后 刷新分区", "首开动态分区 字段不可见", "统计维度 成片登记人",
                     "推广类型 独立日期筛选", "联动字段 变更后整行看不见", "动态分区显隐 父级还是空分区"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["38d03c89"])
        for task, key in (("首次核实在岗 时间控件父段隐藏", "753c4c12"),
                          ("成片登记 关联框 首次勾选消失", "558aa130"),
                          ("原片核对拍摄人 指定摄像下拉为空", "ee422a92"),
                          ("直播团队 选择器 首次请求", "822d907e")):
            with self.subTest(task=task):
                matches = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(matches[:1], [key])
                self.assertNotIn("38d03c89", matches)
        rows = tr.rank("自动剪辑工具", "38d03c89")
        self.assertEqual(len(rows), 1)
        for task, terms in ((first, ("首开", "成片登记人", "实际选择", "父分区")),
                            (hidden, ("empty-section", "字段", "父分区")),
                            (dates, ("推广类型", "独立日期", "请求", "导出")),
                            ("统计报表 双日期联动", ("另一组", "独立日期", "导出")),
                            (reset, ("切回", "清空", "重置"))):
            with self.subTest(task=task):
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)

    def test_report_initial_focus_and_dates_before_user_action(self):
        screen = "平台核对 自动聚焦 候选遮挡 账户首行 末列看不全"
        dates = "创作洞察 个人对照 刚打开就提示必填日期为空"
        back = "切换对照对象 返回原筛选 按日导出"
        for query in (screen, dates, back, "报表弹窗 自动聚焦 候选盖住入口", "平台核对 候选遮挡",
                      "账户首行 末列宽度 候选遮挡", "个人对照 切换对象后返回", "个人对照 按日导出",
                      "平台核对 账户首行 末列", "创作洞察 首次查询 日期必填",
                      "个人对照 初始空选 选两人看图表", "报表首屏 筛选区过高"):
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query, limit=1)], ["822d907e"])
        for query, expected in (("平台核对 首次查询", "4f34cc16"), ("平台核对 日期 翻页参数", "4f34cc16"),
                                ("平台评论 趋势页 首条结果", "a253b2e9"), ("台词输入 抢焦点", "7979ae83"),
                                ("手机390 表格最后一列看不全", "38923eec")):
            self.assertEqual([r.key for r in tr.rank("剪辑工作台", query)], [expected])
        rows = tr.rank("剪辑工作台", "822d907e")
        self.assertEqual(len(rows), 1)
        for query, terms in ((screen, ("1366", "焦点", "候选", "首行", "末列")),
                             (dates, ("日期", "空选", "两人", "图表")),
                             (back, ("原筛选", "按日导出")),
                             ("创作洞察 按日导出", ("原筛选", "按日导出"))):
            check = tr.render(rows[0], query).split("验收摘录")[-1]
            for term in terms:
                self.assertIn(term, check)

    def test_ad_analysis_row_queries_on_open_and_distinguishes_missing_days(self):
        cold = "投放分析 日期控件显示正常 首次打开没有请求 手动查询才有结果"
        coverage = "投放分析 行内打开素材 已导入天数 缺报日期 无消耗"
        switch = "投放分析 快速关闭 切换素材 过期结果"
        for query in (cold, coverage, switch, "报表弹窗 切换素材 零消耗 缺报",
                      "投放分析 行内进入空结果", "投放分析 打开不点击 首次查询",
                      "素材缺报日期 已导入天数", "报表日期控件 首笔请求为零"):
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query, limit=1)], ["822d907e"])
        for query, expected in (("平台核对 首次查询", "4f34cc16"),
                                ("投放日账 无记录 真零值 权限", "0bb9b005"),
                                ("作品对比 投放 非默认归因 切页", "0bb9b005"),
                                ("跨账户 脚本消耗汇总", "8f71c0ec")):
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query)], [expected])
        rows = tr.rank("自动剪辑工具", "822d907e")
        self.assertEqual(len(rows), 1)
        for query, terms in ((cold, ("不点击", "首笔请求", "素材", "日期")),
                             ("投放分析 逐条打开素材", ("不点击", "首笔请求")),
                             ("投放分析 零消耗", ("已导入天数", "缺报日期")),
                             ("投放分析 缺报日期", ("已导入天数", "零消耗")),
                             (coverage, ("已导入天数", "零消耗", "缺报日期")),
                             (switch, ("快速关闭", "切换素材", "旧响应"))):
            self.assertEqual(tr.rank("剪辑工作台", query, limit=1), rows)
            check = tr.render(rows[0], query).split("验收摘录")[-1]
            for term in terms:
                self.assertIn(term, check)

    def test_live_team_first_query_uses_the_current_users_workgroup(self):
        cold = "直播团队 首次打开 工作组为空 HTTP 417"
        for query in (cold, "直播团队 筛选弹窗 工作组 第一次查询空 第二次有值",
                      "直播团队 按当前用户默认工作组加载", "直播团队 弹窗首次打开",
                      "直播团队 第一次打开", "直播团队 筛选 首屏数据加载",
                      "直播团队 只打开不点击", "工作组 首次打开",
                      "直播团队 首次查询", "工作组选择器 初始化 首次请求",
                      "默认工作组 空值 417", "工作组 首次查询 重复请求"):
            with self.subTest(query=query):
                hits = tr.rank("剪辑工作台", query, limit=1)
                self.assertEqual([r.key for r in hits], ["822d907e"])
                check = tr.render(hits[0], query).split("验收摘录")[-1]
                for word in ("当前用户", "工作组", "恰好一次", "417", "可见范围"):
                    self.assertIn(word, check)
        for query, expected in (("脚本分发历史 轮次值 417", "e7e0db27"),
                                ("选片交接 首次查询 方向为空", "c38f0ed8"),
                                ("预约带入 直播回放 时间精度", "de295556")):
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query)], [expected])

    def test_sample_group_name_and_query_identifier_are_distinct(self):
        fixed = "跟进达人 样品登记 工作组显示内部编号"
        select = "来源管理 切换工作组 按范围取商品"
        child = "店铺商品 选品框 工作组范围 子弹窗返回"
        for query in (fixed, select, child, "来源管理 固定工作组 只读选择框 名称",
                      "样品列表 64 位编号", "样品视图 工作组显示内部值", "样品视图 固定组名称",
                      "跟进达人选品 工作组选择器 只读", "店铺商品框 固定组名称",
                      "工作组名称 只读显示", "样品登记 批审 物流 明细"):
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query, limit=1)], ["c5c150d1"])
        for query, expected in (("直播团队 默认工作组 首次查询", "822d907e"),
                                ("原片管理 品类平铺 内部代号", "6f5c06c1"),
                                ("测试样品 镜头预设", "21aec1c2"),
                                ("个人标签 筛选预设 标签名称", "ff3f7bd1")):
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query, limit=1)], [expected])
        self.assertEqual(tr.rank("达人业务后台", fixed), [])
        rows = tr.rank("自动剪辑工具", "c5c150d1")
        self.assertEqual(len(rows), 1)
        for query, words in ((fixed, ("只读", "名称", "64 位", "标识")),
                             (select, ("切换工作组", "请求", "商品")),
                             (child, ("子弹窗", "返回", "范围"))):
            excerpt = tr.render(rows[0], query).split("验收摘录")[-1]
            for word in words:
                self.assertIn(word, excerpt)

    def test_tag_analysis_keeps_daily_rows_visible_and_exports_full_names(self):
        screen = "标签分析 环图其他项 日报明细 首屏"
        variants = "单标签 多个长标签 未打标签 关联数"
        expand = "标签分析 按键展开 收起 排序返回"
        export = "日报标签 导出全名与合计"
        for task in (screen, variants, expand, export, "标签分析 环图其他项 日报明细",
                     "多个长标签 行高 首屏看不全一条记录", "日报标签 展开收起 导出全名与合计",
                     "12 个标签 撑高日报", "标签分析 明细金额正确 看不全整行",
                     "环图 其他项 下钻", "日报明细 多标签默认收起", "多标签 明细行太高"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["545daa70"])
        for task, key in (("五版缩略图 行高", "a66e49c2"),
                          ("评论列表 首屏空白", "a253b2e9"),
                          ("资源卡片 授权行 到期日", "1df7fca0"),
                          ("个人标签 重登 标签预设", "ff3f7bd1")):
            with self.subTest(task=task):
                matches = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(matches[:1], [key])
                self.assertNotIn("545daa70", matches)
        rows = tr.rank("自动剪辑工具", "545daa70")
        self.assertEqual(len(rows), 1)
        for task, terms in ((screen, ("1366×768", "首屏", "三行", "金额")),
                            ("多个长标签 行高 首屏看不全一条记录", ("首屏", "可视区")),
                            ("标签分析 未打标签", ("未打标签", "零项")),
                            (variants, ("单标签", "多个长标签", "未打标签", "关联数")),
                            (expand, ("按键展开", "收起", "排序", "返回")),
                            (export, ("导出", "全名", "合计"))):
            with self.subTest(task=task):
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)

    def test_task_count_links_align_rendered_text_with_static_zeros(self):
        for task in ("任务集 可点数字偏左", "任务趋势 数量按钮对齐", "月度核对 静态零值",
                     "任务统计 数字按钮和静态零值右对齐", "统计表 可点击数字与零值不齐"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([row.key for row in rows], ["34907636"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in ("1366", "1920", "一正一零", "单位", "文字实际", "右内边界", "明细"):
                    self.assertIn(term, excerpt)
        for task in ("任务统计对象 搜索后首击", "任务报表 末列越界", "平台日报 转化日明细 表头对齐",
                     "只读核对任务统计数量和点击明细", "任务集 修改按钮文案"):
            with self.subTest(task=task):
                self.assertNotIn("34907636", [row.key for row in tr.rank("剪辑工作台", task)])
        self.assertNotIn("34907636", [row.key for row in tr.rank("达人后台", "任务趋势 数量按钮对齐")])

    def test_source_lookup_dates_break_only_between_date_and_time(self):
        for task, expected in (
            ("原片反查表 日期换行", ("1366", "年月日", "一行", "截图", "反查入口")),
            ("原片反查 年月日被拆开", ("行数", "短横线", "时间")),
            ("反查表 均衡换行 时间戳", ("表头", "年月日", "行数")),
            ("日期列 短横线断行", ("短横线", "行数", "截图")),
            ("原片反查 content-three", ("1366", "年月日", "行数")),
            ("原片反查 窄屏 日期标题和值", ("窄屏", "标题", "值", "反查入口")),
            ("原片反查 操作列 按钮尺寸", ("1366", "1920", "按钮尺寸", "行数")),
            ("原片反查 日期分行 CSV原值", ("日期分行", "CSV", "原值")),
            ("原片反查 390 指标列名和值", ("390", "指标列名", "值")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["ac53e6f2"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in expected:
                    self.assertIn(term, excerpt)
        for task, key in (
            ("脚本反查任务 权限", "50ca6f27"),
            ("双栏图例 金额小数点断行", "77ecf826"),
            ("分段封装 毫秒时间戳 舍入", "9af67f10"),
            ("平台报表 表头换行", "8f023ccf"),
            ("字幕校对 可见分行", "cacb94d4"),
        ):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("ac53e6f2", keys)
        self.assertNotIn("ac53e6f2", [r.key for r in tr.rank("达人后台", "原片反查表 日期换行")])
        self.assertNotIn("ac53e6f2", [r.key for r in tr.rank("剪辑工作台", "原片反查表 日期筛选")])

    def test_two_column_legend_wraps_names_and_keeps_each_number_readable(self):
        wrap = "标签分析 双栏图例 金额小数点断行"
        width = "图例 单栏改双栏 最长标题 实际可用宽度"
        drill = "图例 键盘进入明细 导出总额"
        for task in (wrap, width, drill, "图例长标签 金额和比例换行",
                     "单栏改双栏 百分比 数值行数", "分栏图例 金额 比例",
                     "标签分析 图例金额", "图例 百分比折行", "双栏 金额换行",
                     "金额在小数点处断行", "长标签 图例 数值行数"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["77ecf826"])
        for task, key in (("标签分析 环图其他项 日报明细", "545daa70"),
                          ("多个长标签 行高 首屏看不全一条记录", "545daa70"),
                          ("截图金额 明细金额", "bc73d292"),
                          ("店铺摘要 分栏 平台字段错行", "a55227b3")):
            with self.subTest(task=task):
                matches = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(matches[:1], [key])
                self.assertNotIn("77ecf826", matches)
        rows = tr.rank("自动剪辑工具", "77ecf826")
        self.assertEqual(len(rows), 1)
        for task, terms in ((width, ("1366", "实际可用宽度", "最长标题", "整页")),
                            (wrap, ("逐项", "小数点", "百分比", "一行", "裁切")),
                            ("图例长标签 金额和比例换行", ("小数点", "百分号", "一行")),
                            ("长标签 图例 数值行数", ("逐项", "数值行数", "一行")),
                            (drill, ("键盘", "明细", "导出总额"))):
            with self.subTest(task=task):
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)

    def test_comment_filters_leave_room_for_first_results(self):
        panel = "平台评论 九个筛选控件堆成九行 首屏看不到评论"
        trend = "评论趋势页 表单容器 样式父级 1366 首条结果被遮住"
        for query in (panel, trend, "评论面板 九行筛选", "筛选区占满首屏 看不见第一条评论",
                      "评论筛选 九行 首屏空白", "评论面板 筛选区遮挡首条结果", "评论趋势 样式作用域",
                      "评论列表 样式作用域", "复用筛选组件 首条结果可见性", "评论列表 首屏空白"):
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query, limit=1)], ["a253b2e9"])
        for query, expected in (("清单侧栏 遮挡按钮", "9980b3b7"),
                                ("五版缩略图 行高", "a66e49c2"),
                                ("重登 筛选预设", "2b50f22b"),
                                ("模板重置 筛选空列表", "2d724fc7")):
            self.assertEqual([r.key for r in tr.rank("剪辑工作台", query)], [expected])
        rows = tr.rank("剪辑工作台", "a253b2e9")
        self.assertEqual(len(rows), 1)
        for query in (panel, trend):
            notice = tr.render(rows[0], query)
            for word in ("父级", "1366×768", "评论列表", "趋势页", "首条", "按钮"):
                self.assertIn(word, notice)

    def test_cloud_drilldown_uses_the_same_sample_and_body_only(self):
        limit = "评论词云点进原文时检索了样本以外的内容"
        fields = "评论词云 编号或成片名同词 正文不含词"
        back = "评论分析 月份 成片 词云 原文交集 逐层返回"
        changed = "词云 样本变化 人员权限 数量相同"
        for task in (limit, fields, back, changed, "词云点进原文后条数对不上",
                     "平台评论 点词", "平台评论 词云", "词云下钻", "词云只匹配正文",
                     "词云点进去数量不对", "词云数字和明细不一致", "词云同词异字段",
                     "评论分析 原文 超出样本", "词云检索范围", "图表下钻 取样上限",
                     "平台评论 词云 点击查看原文 超过500条", "词云 500条 评论正文",
                     "评论分析 点词 连续查看 逐层返回", "词云重复词 按评论去重",
                     "点击词云看评论", "评论分析 sample 复用 keyword",
                     "统计图 下钻 明细 取样范围不一致", "评论正文 第501条 点词"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["a5051403"])
        row, = tr.rank("自动剪辑工具", "a5051403")
        for task, terms in ((limit, ("500", "501", "重复", "一次", "标识")),
                            ("平台评论 词云 点击查看原文 超过500条", ("500", "501")),
                            (fields, ("编号", "成片名", "正文", "不含词", "普通搜索")),
                            (back, ("月份", "成片", "交集", "逐层返回", "筛选")),
                            (changed, ("样本变化", "权限", "标识", "摄像", "剪辑"))):
            with self.subTest(task=task):
                excerpt = tr.render(row, task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, key in (("平台评论 筛选占满首屏", "a253b2e9"),
                          ("个人标签 500条 权限过滤", "77ae25e5"),
                          ("标签分析 环图其他项 日报明细", "545daa70"),
                          ("作品比较 非默认归因 金额", "0bb9b005"),
                          ("关键词 清除产品 搜索", "7863a694"),
                          ("图例 键盘进入明细 导出总额", "77ecf826")):
            with self.subTest(task=task):
                matches = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(matches[:1], [key])
                self.assertNotIn("a5051403", matches)
        self.assertEqual(tr.rank("剪辑工作台", "词云图 改标题"), [])

    def test_hover_preview_needs_pointer_motion_or_focus_after_escape(self):
        for task, expected in (
            ("文案悬停预览 Esc 关闭后自动打开", ("1366", "指针静止", "甲", "乙")),
            ("窄屏 文案卡片 悬停预览 Esc 关闭后再次打开", ("指针静止", "甲", "乙")),
            ("静止指针 触发下方卡片", ("指针静止", "下方卡片", "Esc")),
            ("指针不动 自动打开下一张", ("指针静止", "下方卡片", "Esc")),
            ("文案卡片 悬停预览 键盘聚焦", ("主动移动", "键盘聚焦", "读屏关联")),
            ("文案预览 追评 标签", ("追评", "标签", "读屏关联")),
            ("浮层 箭头 滚动宽度 正文越界", ("9 像素", "正文", "箭头", "窗口")),
            ("原生箭头出框9像素 正文越界", ("正文", "容器", "容差")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["d43a656b"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in expected:
                    self.assertIn(term, excerpt)
        for task, key in (("团队标签 卡片悬停 到期日 重置", "c6f0abd4"),
                          ("取片记录 成片预览 快速Esc", "ac6eac7e"),
                          ("分镜互动 Esc 关闭 重开", "7dc56c0b"),
                          ("上传预览 长文件名 失焦 点击取消", "5cf21f5c"),
                          ("文案卡片 最长标签 换行", "54464acf")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("d43a656b", keys)

    def test_script_list_related_fields_at_each_width(self):
        for task in ("脚本列表 主信息与关联信息匹配 重点可读", "脚本列表 标题和产品名 按岗位和窗口尺寸验收",
                     "多级列表 产品名 目标规格 总数", "脚本列表 关联字段", "脚本列表 窄屏 结果区",
                     "脚本库 列宽 长产品名", "多级列表 关联字段", "脚本列表 产品名末尾被省略 1366",
                     "320 脚本列表 页面无横滚 结果区内部横向溢出 目标规格和总数被裁",
                     "主信息与关联信息匹配、重点可读，按岗位与实际窗口尺寸验收"):
            with self.subTest(task=task):
                rows = tr.rank("自动剪辑工具", task, limit=1)
                self.assertEqual([r.key for r in rows], ["0f1e8ae0"])
                action = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("岗位", "每个适用宽度", "不同后缀", "页面", "结果容器", "表头", "行",
                             "关联字段", "产品名", "目标规格", "总数", "遮挡"):
                    self.assertIn(term, action)
                full = tr.render(rows[0], task, full=True)
                for term in ("1366", "320", "前 20 行", "scrollWidth", "clientWidth", "文本边界",
                             "相邻字段", "截图", "未通过", "独立复验"):
                    self.assertIn(term, full)
        for task, key in (("脚本表单 稿名", "e3ac5142"), ("脚本库 预填 SKU", "b9c9ce37"),
                          ("脚本库 批量导出 Excel", "718abd5a"), ("分镜表 末列", "7a63c2ae"),
                          ("资源文案卡片 窄屏内层横向越界", "54464acf"), ("合集 勾选 标签 日期", "76f22383"),
                          ("画布列表 窄屏 台词截断", "38923eec")):
            keys = [r.key for r in tr.rank("剪辑工作台", task)]
            self.assertEqual(keys[:1], [key])
            self.assertNotIn("0f1e8ae0", keys)
        self.assertNotIn("0f1e8ae0", [r.key for r in tr.rank("达人后台", "脚本列表 产品名")])

    def test_list_breakpoints_require_fields_even_when_a_whole_column_is_hidden(self):
        for task in ("窄屏脚本列表版本列消失 断点", "脚本与工程列表 移动端 显示版本和状态",
                     "手机工程列表展示状态", "分屏预检 脚本版本 工程状态", "脚本列表移动卡片显示版本"):
            with self.subTest(task=task):
                row, = tr.rank("自动剪辑工具", task, limit=1)
                self.assertEqual(row.key, "0f1e8ae0")
                action = tr.render(row, task).split("验收摘录")[0]
                for term in ("记录标识", "脚本版本", "工程状态", "恰好一次", "断点"):
                    self.assertIn(term, action)
                self.assertIn("整列", tr.render(row, task, full=True))
        for task in ("脚本列表按版本筛选", "工程列表轮询更新状态", "工程详情查看版本和状态"):
            self.assertNotIn("0f1e8ae0", [r.key for r in tr.rank("自动剪辑工具", task)])

    def test_copy_card_content_fits_nested_results_before_and_after_navigation(self):
        for task, expected in (
            ("资源文案卡片 窄屏内层横向越界", ("390", "卡片按钮", "结果区", "scrollWidth", "clientWidth")),
            ("资源卡片 滚动区 内容超宽", ("结果区", "子项", "可见宽")),
            ("资源搜索 分类标签作者 单行截断", ("分类", "标签", "作者", "换行")),
            ("文案卡片 长标签 换行", ("最长标签", "长单词", "换行")),
            ("文案卡片 长文件名", ("长文件名", "长单词")),
            ("文案卡片 没有个人标签", ("没有个人标签", "作者")),
            ("文案图库 点开详情再返回", ("详情", "返回", "三张卡片", "六行", "340")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["54464acf"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in expected:
                    self.assertIn(term, excerpt)
        for task, key in (("文案图库 卡片到期日被截断", "1df7fca0"),
                          ("资源卡片 授权行 到期日", "1df7fca0"),
                          ("个人浏览记录 长文件名 卡片操作区", "96218523"),
                          ("个人标签 空目录 取消创建", "d6a69d8a"),
                          ("画布列表 窄屏 台词截断", "38923eec"),
                          ("窄屏 字幕导入 人工换行", "cacb94d4")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("54464acf", keys)

    def test_resource_card_spacing_and_expiry_clipping(self):
        buttons = "图片详情 标签按钮挤在一起"
        card = "文案图库 卡片到期日被截断"
        for query in (buttons, card, "资源卡片 授权到期日期 1366 滚动区",
                      "标签操作 两个文字按钮连在一起", "文案图库 授权行只露一半",
                      "资源详情 共享按钮间距 父容器选择器", "窄屏 卡片元数据 到期日看不全"):
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query, limit=1)], ["1df7fca0"])
        for query, expected in (("团队标签 卡片悬停 到期日 重置", "c6f0abd4"),
                                ("平台评论 样式父级 首条结果", "a253b2e9"),
                                ("手机390 表格最后一列看不全", "38923eec")):
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query)], [expected])
        rows = tr.rank("自动剪辑工具", "1df7fca0")
        self.assertEqual(len(rows), 1)
        for query, words in ((buttons, ("父容器", "1920", "按钮矩形", "间距")),
                             (card, ("1366", "滚动区", "到期日", "授权范围"))):
            notice = tr.render(rows[0], query)
            for word in words:
                self.assertIn(word, notice)

    def test_interval_visual_order_and_first_header_save(self):
        for task, terms in (
            ("分镜区间 字段 起始镜 结束镜 排列顺序", ("1366", "从左到右", "横坐标", "等高", "预览", "取消")),
            ("原生表单 分栏 阅读顺序", ("按列填充", "三个列段", "截图")),
            ("添加分镜区间 窄屏堆叠", ("从上到下", "纵坐标", "起始镜", "结束镜")),
            ("标题失焦 页头保存 首次点击", ("焦点", "内部标签", "按钮本身", "一次", "重开")),
            ("页头按钮 重绘 首次保存", ("真实单击", "保存请求", "重开")),
            ("脚本标题失焦 页头保存按钮重绘 首次点击", ("按钮本身", "保存请求", "一次")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["f8e83fbf"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, key in (("指定镜号合并 移动镜头 分组重排", "43245cc5"),
                          ("分镜区间 列合并 移动镜头", "43245cc5"),
                          ("店铺摘要 分栏 平台字段错行", "a55227b3"),
                          ("作品页 标题失焦 首次点击丢失", "33cb20c0"),
                          ("登记表单 分栏补名 重绑核对按钮", "c4eb34f2")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("f8e83fbf", keys)
        for project, task in (("剪辑工作台", "只读核对分镜起止镜号"), ("达人后台", "原生表单 分栏 阅读顺序")):
            self.assertNotIn("f8e83fbf", [r.key for r in tr.rank(project, task)])

    def test_shop_authorization_columns_start_below_the_summary(self):
        layout = "站内店铺授权 平台与有效期三列错行"
        entry = "直播场次 直播团队 店铺授权 摘要 日期重叠"
        behavior = "店铺授权 取消不改值 解除本地登记 查看历史"
        for query in (layout, entry, behavior, "Frappe 表单 摘要后分栏 字段不对齐",
                      "直播团队打开店铺授权", "店铺摘要把平台挤到下一行",
                      "直播团队首次打开店铺授权", "店铺摘要导致字段错位", "平台和有效期对齐",
                      "平台和起止日期错行", "多行摘要 三列起点", "站内店铺 有效期"):
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query, limit=1)], ["a55227b3"])
        for query, expected in (("直播团队 首次打开 默认工作组", "822d907e"),
                                ("店铺商品框 固定工作组", "c5c150d1"),
                                ("平台核对 日期 翻页参数", "4f34cc16"),
                                ("文案图库 卡片到期日被截断", "1df7fca0")):
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query)], [expected])
        rows = tr.rank("自动剪辑工具", "a55227b3")
        self.assertEqual(len(rows), 1)
        for query in (layout, entry):
            excerpt = tr.render(rows[0], query).split("验收摘录")[-1]
            for term in ("站内店铺", "直播场次", "直播团队", "1366", "1920", "单行", "多行", "纵坐标", "重叠"):
                self.assertIn(term, excerpt)
        action = tr.render(rows[0], behavior).split("验收摘录")[-1]
        for term in ("取消", "解除本地登记", "历史"):
            self.assertIn(term, action)

    def test_naming_multiselect_leaves_preflight_clickable_after_wrapping(self):
        click = "已有计划 准备投放 连选命名字段后预检被挡"
        wrap = "原生多选 字段换行 缩小窗口 候选层边界"
        groups = "投放预检 两种分配 分组数量"
        for task in (click, wrap, groups, "多选候选层 遮住预检按钮",
                     "原生多选 字段换行 点击相邻按钮", "投放准备单 命名字段",
                     "已有计划 投放预检", "命名字段 连续选择三项", "候选层拦截预检",
                     "原生多选 向上展开", "连续多选 遮挡主按钮",
                     "多选下拉挡住预检", "原生多选 候选遮挡按钮", "预检按钮被候选挡住"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["19af8fd7"])
        for task, key in (("清单侧栏 提示堆叠 遮挡加入工程", "9980b3b7"),
                          ("平台核对 自动聚焦 候选遮挡", "822d907e"),
                          ("多创意准备单 退回后重开", "fd3bc102"),
                          ("首次预检 五版 零行", "3d1e0ca0")):
            with self.subTest(task=task):
                matches = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(matches[:1], [key])
                self.assertNotIn("19af8fd7", matches)
        rows = tr.rank("自动剪辑工具", "19af8fd7")
        self.assertEqual(len(rows), 1)
        for task, terms in ((click, ("三项", "直接点击", "预检", "空白处")),
                            (wrap, ("1366", "换行", "边界", "命中")),
                            (groups, ("两种分配", "10 组", "5 组"))):
            with self.subTest(task=task):
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)

    def test_task_comparison_visible_labels_follow_column_meaning_on_cards(self):
        for task, expected in (
            ("任务对照 窄屏 表格转卡片 末列被指派量没有标题", ("390", "第二组", "被指派量", "位置", "截图")),
            ("主管 两组发布和被指派数量", ("发布量", "被指派量", "逐格", "组别")),
            ("任务对照 一侧为空 两侧有值", ("一侧为空", "两侧有值", "零值", "组别")),
            ("任务对照 末列为操作 省略标题", ("操作列", "无标题", "数据列", "可点击")),
            ("窄屏 末列标题 共享表格", ("共享", "操作列", "数据列")),
            ("窄屏表格转卡片 最后一列没有标题", ("共享", "数据列", "操作列")),
            ("共享表格 翻译前 原始表头 末列数据", ("翻译前", "原始表头", "数据列", "选择按钮")),
            ("任务对照 原始表头", ("翻译前", "空表头", "数据列")),
            ("任务对照 换组", ("所有页", "换组", "文件", "页面")),
            ("窄屏表格 空表头 操作和选择按钮", ("空表头", "操作列", "选择按钮")),
            ("任务对照 成对数值 左右同排", ("同一行", "左右", "位置", "组别")),
            ("任务对照 成员选择 翻页 换组 导出", ("成员选择", "两侧", "所有页", "换组", "文件", "页面")),
            ("任务对照 任务明细 两侧翻页", ("任务明细", "所有页", "文件")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["4b93e17a"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in expected:
                    self.assertIn(term, excerpt)
        for task, key in (("第三方视频 日报 窄屏 金额列名", "d2856af3"),
                          ("复用旧用例 原始表头 导出列序号", "76e2e16b"),
                          ("成员对照 岗位框 换组", "1c93cce6"),
                          ("图片批注 换组", "e5e69349"),
                          ("投放标签组 补贴 窄屏末列无名称", "9dc9a730"),
                          ("账户分析 平台补贴 末列无名称", "f1305f85"),
                          ("任务统计 数字按钮和静态零值右对齐", "34907636"),
                          ("任务报表 末列越界", "8f023ccf"),
                          ("手机390 表格最后一列看不全", "38923eec")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("4b93e17a", keys)
        self.assertNotIn("4b93e17a", [r.key for r in tr.rank("达人后台", "任务对照 末列标题")])

    def test_account_discounts_and_settlement_check_rendered_fields_and_status_bounds(self):
        for task, expected in (
            ("账户分析 切换优惠 窄屏末列字段", ("390", "优惠券", "平台补贴", "字段名", "0.08")),
            ("账户分析 平台补贴 末列无名称", ("末列", "0.08", "截图")),
            ("账户分析 优惠券 平台补贴", ("优惠券", "平台补贴", "0.08")),
            ("账户优惠视图 补贴末列", ("优惠券", "平台补贴", "末列")),
            ("账户分析 隐藏列 重排 空值", ("隐藏", "重排", "空值", "末列")),
            ("日结核对 状态挤压", ("内表", "文字", "高度", "状态标签")),
            ("资金对账 状态标签高度 表内溢出", ("scrollWidth", "clientWidth", "高度")),
            ("资金日结 窄屏 预检 历史窗口", ("明细", "预检", "历史", "状态标签")),
            ("账户分析 末列操作按钮", ("操作按钮", "整行")),
            ("资金对账 正负差额 有差额", ("正负", "有差额", "状态标签")),
            ("资金对账 负差额 状态", ("有差额", "状态标签")),
            ("平台核对 窄屏 双层滚动", ("平台核对", "第二层纵向滚动", "末行")),
            ("日结预检 第二层纵向滚动", ("预检", "历史", "第二层纵向滚动")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["f1305f85"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in expected:
                    self.assertIn(term, excerpt)
        for task, key in (
            ("投放标签组 补贴 窄屏末列无名称", "9dc9a730"),
            ("第三方视频 日报 窄屏 金额列名", "d2856af3"),
            ("日结核对 投放日期 归因期", "4f34cc16"),
            ("资金日结核对 一分差额", "4f34cc16"),
            ("平台核对 日期 翻页参数", "4f34cc16"),
            ("平台核对 自动聚焦 候选遮挡", "822d907e"),
            ("账户报表 长账户 大额金额", "8f023ccf"),
            ("预约预检 状态文字 冲突原因", "0dcef7eb"),
        ):
            with self.subTest(task=task):
                keys = [row.key for row in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("f1305f85", keys)
        self.assertNotIn("f1305f85", [r.key for r in tr.rank("达人后台", "账户分析 切换优惠 窄屏末列字段")])
        self.assertNotIn("f1305f85", [r.key for r in tr.rank("剪辑工作台", "资金对账 没有差额")])

    def test_tag_group_subsidy_keeps_label_sort_column_and_entry_visible(self):
        for task, expected in (
            ("投放标签组 补贴 窄屏末列无名称", ("390", "末列", "伪元素", "名称", "截图")),
            ("标签组明细 增加补贴指标", ("首列", "末列", "伪元素")),
            ("公共标签组 末列伪元素", ("390", "补贴", "伪元素")),
            ("标签分析 按补贴排序 金额离开视口", ("1366", "重绘", "首屏", "排序列", "CSV")),
            ("补贴排序 CSV正确 首屏看不到", ("首屏", "视口", "CSV")),
            ("标签分析 归因期 Tab 日历遮挡", ("390", "焦点", "直接点击", "分析入口")),
            ("标签分析 优惠视图 下钻返回", ("实际选择", "明细", "转化", "返回汇总", "优惠视图")),
            ("标签组 汇总切换 下钻变常用项", ("汇总", "常用项", "实际选择", "下钻")),
            ("投放标签组 补贴排序 明细转化 返回汇总", ("排序", "转化", "返回汇总", "优惠视图")),
            ("日账平台补贴 0.08", ("日账平台补贴", "0.08", "可见")),
            ("标签分析 下钻 明细转化 返回汇总 恢复优惠", ("转化", "返回汇总", "优惠视图")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["9dc9a730"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in expected:
                    self.assertIn(term, excerpt)
        for task, key in (("第三方视频 日报 窄屏 金额列名", "d2856af3"),
                          ("日报 归因期 Tab 日历挡住金额", "d2856af3"),
                          ("标签分析 日报 多个长标签 行高", "545daa70"),
                          ("标签分析 环图 其他项 下钻", "545daa70"),
                          ("广告主明细 转化 返回汇总", "8f023ccf"),
                          ("评论词云 下钻 逐层返回", "a5051403"),
                          ("上传 标签组 聚焦", "9ea9e336"),
                          ("广告主明细 新增列 末列越界", "8f023ccf"),
                          ("双栏图例 金额小数点断行", "77ecf826")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("9dc9a730", keys)

    def test_daily_spend_labels_and_amount_link_after_keyboard_navigation(self):
        for task, expected in (
            ("第三方视频 日报 窄屏 金额列名", ("390", "两种表格", "伪元素", "单位", "截图")),
            ("响应式表格 末列缺单位", ("首列", "末列", "列名", "单位")),
            ("窄屏表格 金额单位", ("伪元素", "单位", "截图")),
            ("日报 表格 伪元素 列名", ("伪元素", "金额", "单位")),
            ("日报 归因期 Tab 日历挡住金额", ("Tab", "焦点", "排序", "直接点击", "明细")),
            ("键盘换焦 日历遮住明细入口", ("Tab", "首次点击", "明细")),
            ("消耗排序 金额明细 第一次点超时", ("消耗排序", "首次", "明细")),
            ("入库日期 消耗日期 归因期 排序", ("入库日期", "消耗日期", "归因期", "排序")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["d2856af3"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in expected:
                    self.assertIn(term, excerpt)
        for task, key in (("日报 标签 首屏", "545daa70"),
                          ("画布列表 末列 横向溢出", "38923eec"),
                          ("广告主明细 新增列 末列越界", "8f023ccf"),
                          ("双栏图例 金额小数点断行", "77ecf826"),
                          ("平台核对 自动聚焦 候选遮挡", "822d907e"),
                          ("脚本库 作品详情 归因期 首查", "4937cdd0")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("d2856af3", keys)
        self.assertNotIn("d2856af3", [r.key for r in tr.rank("达人后台", "日报 归因期 Tab 日历挡住金额")])

    def test_advertiser_report_default_columns_fit_and_long_values_scroll_locally(self):
        baseline = "广告主明细 新增转化展示点击指标 默认末列越界"
        extreme = "账户与平台报表 加列 表头换行 大额表内滚动"
        switch = "广告主明细 隐藏筛选 切回 导出 公式提示"
        for task in (baseline, extreme, switch, "广告主明细 加列", "广告主明细 1366 最右列",
                     "平台报表 新增指标 默认列宽", "账户报表 窄屏 表格最后一列超出父容器",
                     "广告主报表 转化 展示 点击", "报表加列 最窄弹层 末列边界",
                     "账户报表 长账户 大额金额", "广告主明细 表头不换行",
                     "报表 表头换行 金额不换行", "广告主明细 大额长值", "广告主明细 表格横向溢出"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["8f023ccf"])
        for task, key in (("分镜表 扩展列 末列 横向溢出", "7a63c2ae"),
                          ("手机390 表格最后一列看不全", "38923eec"),
                          ("平台核对 自动聚焦 候选遮挡 账户首行 末列", "822d907e"),
                          ("双栏图例 金额小数点断行", "77ecf826")):
            with self.subTest(task=task):
                matches = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(matches[:1], [key])
                self.assertNotIn("8f023ccf", matches)
        rows = tr.rank("自动剪辑工具", "8f023ccf")
        self.assertEqual(len(rows), 1)
        for task, terms in ((baseline, ("1366×768", "最窄弹层", "普通数据", "末列", "父容器")),
                            (extreme, ("长账户", "大额", "表内", "金额")),
                            ("广告主明细 大额长值", ("表内", "金额")),
                            (switch, ("隐藏筛选", "切回", "导出", "公式提示"))):
            with self.subTest(task=task):
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)

    def test_platform_daily_author_conversion_reaches_last_column_in_deepest_detail(self):
        for task, expected in (
            ("平台日报 作者 转化 桌面末列", ("个人汇总", "视频作者", "转化", "展示数", "点击数")),
            ("个人汇总 视频作者 转化 点击数", ("三行", "初始位置", "点击数")),
            ("平台报表 角色增列 最深明细", ("岗位", "两种归属口径", "1366", "1920", "最深明细")),
            ("平台日报 桌面弹窗 横向滚动", ("scrollWidth", "clientWidth", "末列", "截图")),
            ("平台日报 视频作者 390 分行名称 金额 导出", ("390", "名称", "金额", "导出")),
            ("平台日报 展示数 点击数 同屏", ("展示数", "点击数", "同屏", "对齐")),
            ("平台日报 转化日明细 表头对齐", ("两种归属", "表头", "对齐")),
            ("平台报表 转化日明细 标题与数据对齐", ("同屏", "末列", "对齐")),
            ("平台日报 切换归属 390 分行 导出", ("390", "分行名称", "导出", "汇总")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["9fe8acdc"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in expected:
                    self.assertIn(term, excerpt)
        for task, key in (
            ("平台报表 新增指标 默认列宽", "8f023ccf"),
            ("平台报表 表头换行 大额表内滚动", "8f023ccf"),
            ("账户作者视图 首行 底栏", "8f023ccf"),
            ("第三方视频 日报 窄屏 金额列名", "d2856af3"),
            ("账户分析 平台补贴 末列无名称", "f1305f85"),
            ("投放日报 账户当前归属 视频作者 下单运营 切换口径", "ee422a92"),
        ):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("9fe8acdc", keys)
        self.assertNotIn("9fe8acdc", [r.key for r in tr.rank("达人后台", "平台日报 作者 转化 桌面末列")])

    def test_report_column_visibility_across_role_and_width_combinations(self):
        script = "脚本统计 有投放权限 编导 更新时间看不全"
        tasks = "任务汇总 新增列 末列越界"
        long_values = "任务报表 极长数据 表内滚动"
        for task in (script, tasks, long_values, "脚本报表 常用列", "脚本统计 新增列",
                     "脚本统计 剪辑和编导 列宽", "任务报表 末列超出父容器",
                     "任务表 可见宽度不足", "任务汇总 最后一列 横向溢出",
                     "脚本报表 按权限增减列", "报表 按角色增减列 核对末列边界", "脚本报表 新增列"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["8f023ccf"])
        for task, expected in (("任务汇总 临时静默 保留旧会话其他告警", "c0d39362"),
                               ("脚本表单 窄屏 标题 入口", "e3ac5142"),
                               ("投放账户 跨账户 脚本消耗汇总", "8f71c0ec")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [expected])
                self.assertNotIn("8f023ccf", keys)
        rows = tr.rank("自动剪辑工具", "8f023ccf")
        self.assertEqual(len(rows), 1)
        for task, terms in ((script, ("剪辑", "编导", "投放权限", "更新时间")),
                            ("脚本报表 新增列", ("编导", "更新时间")),
                            ("报表按权限增减列", ("角色", "常用宽度", "末列边界")),
                            (tasks, ("任务汇总", "末列", "可见宽度", "摄像")),
                            (long_values, ("极长", "表内", "滚动"))):
            with self.subTest(task=task):
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)

    def test_table_first_row_footer_and_short_action_text(self):
        footer = "账户作者视图 首行被底栏遮挡"
        wrap = "衍生记录 详情按钮折行 短状态换行"
        for task in (footer, wrap, "衍生列表 短状态和详情按钮折行", "宽表 首行底边 短按钮文字行高",
                     "报表 首行底边", "衍生记录 长正文展开", "账户作者 首行看不全"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["8f023ccf"])
        row, = tr.rank("剪辑工作台", "8f023ccf")
        for task, terms in ((footer, ("首屏截图", "首行底边", "底栏上沿", "运营")),
                            (wrap, ("短状态", "详情按钮", "行高", "长正文", "展开"))):
            excerpt = tr.render(row, task).split("验收摘录")[-1]
            for term in terms:
                self.assertIn(term, excerpt)
        for query, expected in (("缩略图 解码 行高", "a66e49c2"),
                                ("平台分析 口径下拉框没有选项", "ee422a92"),
                                ("清单侧栏 提示堆叠 遮挡", "9980b3b7")):
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("自动剪辑工具", query, limit=1)], [expected])

    def test_script_library_selection_expires_while_editing_filters(self):
        edit = "脚本库 改关键词 未点筛选 旧勾选仍能导出"
        pending = "脚本库 提交查询 响应返回 旧选择"
        export = "脚本库 再次选择 批量导出 下载内容"
        for task in (edit, pending, export, "脚本库 旧选择 改词后导出", "修改筛选条件 清除勾选 批量导出",
                     "脚本库 查找作者 批选", "脚本筛选 未点击查询 保留勾选", "改词 旧勾选 导出"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["bb09fafc"])
        row, = tr.rank("自动剪辑工具", "bb09fafc")
        for task, terms in ((edit, ("两份", "未点筛选", "清除勾选", "禁用")),
                            (pending, ("提交查询", "响应返回", "空结果", "旧选择")),
                            (export, ("再次选择", "下载内容", "标识"))):
            excerpt = tr.render(row, task).split("验收摘录")[-1]
            for term in terms:
                self.assertIn(term, excerpt)
        for query, expected in (("脚本库 预填SKU 换选", "b9c9ce37"),
                                ("本批交付 筛选 清空搜索 保留选择", "325cf947"),
                                ("准备记录 筛选 首查零行 混选导出", "32103b0c"),
                                ("脚本库 作品详情 首次打开 金额 日期归因期", "4937cdd0"),
                                ("跨筛选选片 保留目标SKU", "dbab3469")):
            with self.subTest(query=query):
                matches = [r.key for r in tr.rank("剪辑工作台", query)]
                self.assertEqual(matches[:1], [expected])
                self.assertNotIn("bb09fafc", matches)

    def test_script_export_checks_untouched_default_and_manual_format_separately(self):
        for task in ("脚本库 批量导出 格式默认值", "脚本合并导出", "脚本库 批量导出 Excel",
                     "脚本批量导出 直接下载", "脚本库 合并导出 格式框初始空白"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["718abd5a"])
        for task, terms in (
            ("脚本库 批量导出 默认格式", ("首次打开", "Excel", "直接导出")),
            ("两稿 合并导出 格式框空白", ("格式框", "初始", "截图")),
            ("脚本批选 默认Excel 直接下载", ("Excel", "直接导出")),
            ("脚本导出 手选格式", ("重新打开", "手选", "单独")),
            ("脚本合并导出 逐表回读 行列 来源", ("工作表", "行列", "来源", "两稿")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["718abd5a"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, key in (("脚本库 改词后批量导出", "bb09fafc"),
                          ("浏览记录 重开同版 脚本批量导出", "25688880"),
                          ("批量导回脚本 选择工作表", "383a3357"),
                          ("隔离导出 旧列序号 按标题取列", "76e2e16b")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("718abd5a", keys)

    def test_web_upload_actions_work_with_candidates_or_notifications_still_visible(self):
        for task, expected in (
            ("成片回传 自动聚焦 取消被遮挡", ("宽屏", "候选", "焦点", "取消")),
            ("网页上传 工程候选挡住取消", ("工程", "展开", "直接", "取消")),
            ("上传 入库通知 翻页点不到", ("上一页", "中心", "页码", "通知仍可见")),
            ("网页上传 完成通知 分页", ("通知仍可见", "分页", "首条记录")),
            ("上传队列 历史页 上一页 通知", ("上一页", "通知仍可见", "触底")),
            ("批量文件表 390 横滑", ("390", "横滑", "换序", "文件")),
            ("网页上传 窄屏 文件换序", ("390", "换序", "失败项", "重试")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["4fcb7b8d"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in expected:
                    self.assertIn(term, excerpt)
        for task, key in (("上传预览 长文件名 失焦 点击取消", "5cf21f5c"),
                          ("传输队列 历史页 仍暂停", "534ac2c4"),
                          ("清单侧栏 提示堆叠", "9980b3b7"),
                          ("投放命名字段 候选层 预检", "19af8fd7"),
                          ("平台核对 自动聚焦 候选遮挡", "822d907e"),
                          ("移动工作台 上传按钮 截字", "33cb20c0")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("4fcb7b8d", keys)
        self.assertNotIn("4fcb7b8d", [r.key for r in tr.rank("达人后台", "入库通知 翻页点不到")])

    def test_upload_preview_keeps_button_in_place_through_blur_and_mouseup(self):
        for task, expected in (
            ("上传预览 长文件名 失焦 点击取消", ("键盘聚焦", "鼠标", "按下", "失焦", "松开", "按钮坐标", "重开为空")),
            ("摄像 上传预览 长文件名", ("1366", "390", "一次取消", "登记", "上传请求")),
            ("失焦 按钮上移 首次点击落空", ("按下", "失焦", "松开", "一次取消")),
            ("上传 取消要点两次", ("重开为空", "登记", "上传请求")),
            ("上传预览 聚焦后直接点击上传", ("三条", "点击一次", "重复登记")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["5cf21f5c"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in expected:
                    self.assertIn(term, excerpt)
        for task, key in (("个人浏览记录 长文件名撑开卡片", "96218523"),
                          ("登记表单 失焦重绑主按钮", "c4eb34f2"),
                          ("搜索后直接点选 失焦重绘", "4b1d8f00"),
                          ("上传暂停 按钮点不动", "6016f0b2")):
            with self.subTest(task=task):
                keys = [row.key for row in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("5cf21f5c", keys)
        self.assertNotIn("5cf21f5c", [r.key for r in tr.rank("达人后台", "上传预览 长文件名 失焦")])

    def test_history_card_long_filename_and_action_region_after_selection(self):
        card = "个人浏览记录 长文件名撑开卡片"
        select = "浏览记录 选三条 复制到剪映 取消返回"
        for task in (card, select, "浏览记录 选片 操作区宽度超限", "长文件名 单元格和行宽超出父级",
                     "卡片操作区 父级最小宽度 单元格和行宽超限", "长文件名 操作区撑开行",
                     "浏览记录选片 打开交接弹窗", "个人浏览记录 文件名溢出"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["96218523"])
        row, = tr.rank("自动剪辑工具", "96218523")
        for task, terms in ((card, ("1366", "1920", "父级", "最小宽度", "单元格", "行宽")),
                            (select, ("三条", "复制到剪映", "取消返回", "取消选择", "操作区"))):
            with self.subTest(task=task):
                excerpt = tr.render(row, task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, key in (("浏览记录 重开同版 脚本批量导出", "25688880"),
                          ("资源卡片 授权行 到期日看不全", "1df7fca0"),
                          ("清单侧栏 提示堆叠 遮挡", "9980b3b7"),
                          ("取片预检 复制到剪映 单条和批量", "32d5a306")):
            with self.subTest(task=task):
                matches = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(matches[:1], [key])
                self.assertNotIn("96218523", matches)

    def test_reference_registration_version_survives_moves_but_not_revocation(self):
        recreate = "参考片 同一秒撤销后重新登记 旧记录恢复"
        move = "参考片 同次登记 收录 移出"
        favorites = "参考片 跨人收藏 当前权限"
        for task in (recreate, move, favorites, "撤销登记 重新登记 收藏",
                     "参考片历史 登记版本", "登记时间 秒级 同秒重建",
                     "授权撤销后重新授权 旧记录复活", "参考片 同次登记 入库 移出",
                     "参考片 同秒撤销 重新登记 旧收藏恢复", "跨人收藏 重新登记",
                     "参考片历史 固定时钟 连续撤销重建"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["f6ca4017"])
        row, = tr.rank("自动剪辑工具", "f6ca4017")
        for task, terms in ((recreate, ("固定时钟", "同一秒", "新记录", "旧记录", "连续")),
                            (move, ("收录", "移出", "登记版本不变", "仍有效")),
                            (favorites, ("跨人收藏", "账号", "权限", "版本"))):
            with self.subTest(task=task):
                excerpt = tr.render(row, task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, key in (("浏览记录 重开同版 批量导出", "25688880"),
                          ("参考片 拆解历史 切换方法", "acfad795"),
                          ("预览中途撤权 原处刷新", "7f5553a6"),
                          ("店铺授权 有效期 错行", "a55227b3")):
            with self.subTest(task=task):
                matches = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(matches[:1], [key])
                self.assertNotIn("f6ca4017", matches)

    def test_history_reorder_keeps_script_identity_while_export_rechecks_version_and_access(self):
        reopen = "浏览记录 重开同版 脚本批量导出403"
        change = "浏览记录 文件或版本变更 旧选择导出"
        revoked = "本人浏览记录 撤权后导出"
        for task in (reopen, change, revoked, "本人浏览记录 脚本批量导出",
                     "脚本库 浏览记录 看过原版本再批量导出", "浏览顺序改变 选择编号失效",
                     "重开同版脚本 旧选择 导出", "同版脚本 重开后导出被拒",
                     "浏览记录 去重 列表重排", "脚本版本 重新打开 导出"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["25688880"])
        row, = tr.rank("自动剪辑工具", "25688880")
        for task, terms in ((reopen, ("原列表", "导出确认", "取消", "文件")),
                            (change, ("文件", "版本", "拒绝旧选择")),
                            (revoked, ("撤权", "拒绝", "文件"))):
            with self.subTest(task=task):
                excerpt = tr.render(row, task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, key in (("脚本库 改词后批量导出", "bb09fafc"),
                          ("成片历史 版本号 点击版本", "46c825dc"),
                          ("预览 403 原地刷新 撤权", "7f5553a6")):
            with self.subTest(task=task):
                matches = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(matches[:1], [key])
                self.assertNotIn("25688880", matches)

    def test_mix_combination_number_survives_history_filter_and_stale_preflight(self):
        for task, terms in (
            ("批量混剪 历史过滤 组合编号", ("第 2 组", "第 3 组", "跳转", "分支序号")),
            ("组合编号 缺号 跳转", ("中间缺号", "剩余位置")),
            ("混剪 旧预检 双窗口交错提交", ("清空", "重新预检", "重复渲染", "未处理")),
            ("旧计划过期 续交保护", ("旧窗口", "重新预检", "选择")),
            ("换镜 未分类 色块原片", ("正式分类", "缺镜", "回滚")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["4b055de7"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, key in (("浏览记录 重开同版 批量导出", "25688880"),
                          ("预约冲突 同时提交", "8454e710"),
                          ("混剪提交 增加历史校验", "ed633518"),
                          ("预检缓存 换片 批量变体", "b59fcdaf")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("4b055de7", keys)

    def test_desktop_helper_controls_fit_at_each_scale_and_window_size(self):
        for task, terms in (
            ("桌面助手 大字体 操作栏", ("100%", "125%", "150%", "175%", "200%", "常用尺寸")),
            ("取片助手 150% 缩放 准备拖出", ("重传回执", "准备拖出", "重叠")),
            ("取片助手 准备拖出 重传回执", ("重传回执", "准备拖出", "重叠")),
            ("上传窗口 重试失败项 裁切", ("重试失败项", "内容区", "坐标")),
            ("Windows 桌面上传 缩放 150% 按钮裁切", ("按钮", "内容区")),
            ("缓存窗口 操作栏 列表高度", ("行高", "可用高度", "操作栏")),
            ("缓存窗口 列表可用高度", ("行高", "可用高度", "操作栏")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("自动剪辑工具", task, limit=1)
                self.assertEqual([r.key for r in rows], ["102cbef2"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, key in (("工程窄窗口 保存按钮", "80035226"),
                          ("取片助手 异常容量", "c63794e4"),
                          ("取片助手 文件校验后改选", "2dbe21e3"),
                          ("桌面上传 原片已变化", "86d98a52")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("102cbef2", keys)
        self.assertNotIn("102cbef2", [r.key for r in tr.rank("复刻台", "桌面助手 大字体 操作栏")])

    def test_collection_cell_clipping_and_wrong_filter_are_distinct(self):
        cases = (
            ("合集内勾选原片并批量设置标签，支持窄屏", "76f22383"),
            ("合集弹窗 窄屏 原片日期只显示年月", "76f22383"),
            ("合集 768 更多菜单查看加入时间", "76f22383"),
            ("合集 768 按钮折叠 更多菜单", "76f22383"),
            ("移动报表选择成员，验收合集内团队标签和素材库筛选", "9dd80a18"),
            ("测试脚本要点团队标签却打开视频分类，旧下拉显示值", "9dd80a18"),
            ("播放数据 布尔断言", "9dd80a18"),
            ("原片反查表 日期换行", "ac53e6f2"),
            ("空合集 追加 退出", "887d6da4"),
            ("时段预检 选择列 冲突原因", "0dcef7eb"),
            ("关联工程 主按钮 样式类 定位失败", "f0a68559"),
        )
        checks = {
            "76f22383": ("外框", "内层滚动容器", "每列实际文本", "操作按钮", "首行", "末行", "勾选前后", "日期完整",
                         "320", "390", "768", "更多", "截图"),
            "9dd80a18": ("完整可访问名称", "显示值", "提交值", "弹窗标题", "选中范围", "播放进度", "布尔"),
        }
        for task, expected in cases:
            with self.subTest(task=task):
                row = tr.rank("剪辑工作台", task, limit=1)[0]
                self.assertEqual(row.key, expected)
                for term in checks.get(expected, ()):
                    self.assertIn(term, tr.render(row, task))

    def test_collection_exit_compares_membership_for_current_sku(self):
        for task in ("退出合集后保留商品和 SKU 选片，核对文件名单",
                     "退出合集后条数没增加，全部五条原片仍在",
                     "同一商品 合集退出 SKU 选片", "退出合集 全覆盖 数量不变",
                     "退出合集 部分覆盖 文件标识", "退出合集 数量必须增加",
                     "退出合集后保留产品和 SKU", "合集外还有原片 退出后核对"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["c4e2ac9e"])
                brief = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("合集条件", "商品", "SKU", "文件标识", "部分覆盖",
                             "全覆盖", "合集外", "数量增加"):
                    self.assertIn(term, brief)
                full = tr.render(rows[0], task, full=True)
                for term in ("单支", "组合", "4 条", "5 条", "实际查询", "清除筛选",
                             "可见", "同数"):
                    self.assertIn(term, full)
        for task, expected in (("空合集 追加 退出", "887d6da4"),
                               ("退出合集 清除筛选 产品", "887d6da4"),
                               ("合集内勾选原片并批量设置标签，支持窄屏", "76f22383"),
                               ("产品筛选 清空产品", "7863a694")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [expected])
                self.assertNotIn("c4e2ac9e", keys)

    def test_finished_video_summary_lock_scope(self):
        for task in ("编导和剪辑同时打开成片库核对状态 进入策略分析", "成片库 历史版只读 适用关系失效",
                     "成片列表 审核摘要 SKU 适用关系", "成片库 状态摘要 SKU 适用关系",
                     "成片库 审核摘要", "成片列表 状态摘要", "成片库 并发读取", "成片库 同时查看状态",
                     "成片列表 并发死锁 1213 逐镜头排他读", "成片库并发打开 核对状态",
                     "批量状态摘要 正式操作 逐镜头排他读取", "审核摘要 适用关系撤回", "成片库进入策略分析"):
            with self.subTest(task=task):
                rows = tr.rank("自动剪辑工具", task, limit=1)
                self.assertEqual([r.key for r in rows], ["4f35d1f0"])
                action = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("当前事务视图", "独立已提交视图", "逐条", "访问权", "正式校验", "排他读", "请求重叠"):
                    self.assertIn(term, action)
                full = tr.render(rows[0], task, full=True)
                for term in ("编导", "剪辑", "SKU", "适用关系", "为零", "历史版", "只读", "撤回",
                             "仅查看", "回滚", "策略分析", "死锁", "另一事务"):
                    self.assertIn(term, full)
        for task, key in (("浏览记录并发首次写入 死锁", "8de5a0fd"), ("预约 同一申请 并发重试", "620747e5"),
                          ("多人编辑 适用关系", "79aba32d"), ("批量设置素材适用SKU 跨品牌", "de3dbc77"),
                          ("编导 摄像 剪辑 二十人混合并发 操作重叠", "786dc882"),
                          ("成片库 成片对比 下一镜", "29c7197a")):
            keys = [r.key for r in tr.rank("剪辑工作台", task)]
            self.assertEqual(keys[:1], [key])
            self.assertNotIn("4f35d1f0", keys)
        self.assertNotIn("4f35d1f0", [r.key for r in tr.rank("达人后台", "成片列表 死锁")])

    def test_browse_history_first_write_is_distinct_from_mixed_overlap(self):
        for task in ("素材浏览预览 二十人同时写个人浏览记录 账号隔离",
                     "不同账号并发首次写入浏览记录 行锁冲突 数据库死锁 500",
                     "多人同时浏览素材 保存个人浏览历史", "多人首次写入浏览记录",
                     "素材浏览与预览 个人记录隔离 并发写入", "浏览记录 首写和已有记录对照",
                     "20人同时浏览素材预览，写个人记录", "首写死锁，已有记录正常",
                     "浏览记录 同账号旧快照", "个人浏览记录 账号行锁",
                     "素材浏览记录 写入返回500", "二十账号混测 浏览记录写入死锁"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["8de5a0fd"])
                intro = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("单账号", "固定主键", "当前值", "归属", "不同账号", "首次写入", "已有记录", "死锁"):
                    self.assertIn(term, intro)
                full = tr.render(rows[0], task, full=True)
                for term in ("同账号", "旧快照", "只读", "历史内容", "提交前后", "回滚", "HTTP", "长期"):
                    self.assertIn(term, full)
        for task, expected in (("只读核对浏览记录长文件名卡片", "96218523"),
                               ("浏览记录 播放器未挂载", "497096ef"),
                               ("浏览记录 重开同版 脚本批量导出", "25688880"),
                               ("预约 同一申请 并发重试", "620747e5"),
                               ("调度 锁冲突", "07e10c7b"),
                               ("编导 摄像 剪辑 二十人混合并发 操作重叠", "786dc882")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [expected])
                self.assertNotIn("8de5a0fd", keys)
        self.assertNotIn("8de5a0fd", [r.key for r in tr.rank("达人后台", "浏览记录 并发写入")])

    def test_mixed_load_counts_only_overlapping_business_actions(self):
        for task in ("编导 摄像 剪辑 二十人混合并发 实际操作重叠",
                     "复用混测程序 20人并发只有18人重叠 正常预览被拦截 就绪次序",
                     "二十人混测 编导筛选 摄像断点恢复 剪辑预览", "混测 分类版本凭证",
                     "混合并发验收 本人预览", "多人负载 并发验收 就绪顺序",
                     "二十人并发验收 筛选 预览 排队", "20 人跨岗混合并发",
                     "混测程序 预览请求范围", "20人同时有动作 重叠时间",
                     "多岗位 并发验收", "混测 排队 空闲 重叠"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["786dc882"])
                intro = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("分类版本凭证", "本人预览", "断点恢复", "就绪", "不同账号", "重叠", "排队", "空闲"):
                    self.assertIn(term, intro)
                full = tr.render(rows[0], task, full=True)
                for term in ("延迟", "筛选", "18 人", "20 人", "请求", "短测", "持续", "失败"):
                    self.assertIn(term, full)
        for task, expected in (("多人负载 并发采集 首帧时间", "1671be99"),
                               ("混测脚本 退出", "570527a7"),
                               ("混测 浏览记录 并发首次写入", "8de5a0fd"),
                               ("并发预约", "8454e710"),
                               ("多人编辑 旧表覆盖", "79aba32d")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [expected])
                self.assertNotIn("786dc882", keys)
        self.assertNotIn("786dc882", [r.key for r in tr.rank("达人后台", "二十人混合并发")])

    def test_collection_search_separates_product_and_member_scope(self):
        for task in ("摄像和剪辑 找素材取片 查找合集 更换检索范围",
                     "素材库 查找合集 切换产品范围和成员范围", "查找合集 更换品牌和成员范围",
                     "合集选择器 当前产品 当前品牌 全部产品", "合集检索 同账号跨品牌",
                     "素材库 搜索另一品牌合集 个人中心能找到 成员全部",
                     "合集选择器 上层品牌限制 找不到合集", "素材库 合集 全部成员 另一品牌查不到",
                     "个人中心和素材库 搜索合集", "切换合集检索范围"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["0976af99"])
                action = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("产品范围", "成员范围", "关闭", "外层", "确认打开", "上传", "加入合集", "固定当前产品"):
                    self.assertIn(term, action)
                full = tr.render(rows[0], task, full=True)
                for term in ("同一账号", "同一关键词", "个人中心", "素材库", "上次", "当前品牌", "全部产品",
                             "请求", "无权", "原片", "取消"):
                    self.assertIn(term, full)
        for task, key in (("上传批次 加入合集 固定产品", "dfe53c72"), ("新建合集 品牌和产品名称", "dfe53c72"),
                          ("退出合集 SKU 文件名单", "c4e2ac9e"), ("空合集 追加", "887d6da4"),
                          ("合集 勾选 日期 窄屏", "76f22383"), ("品牌重选", "94d9fa2d")):
            keys = [r.key for r in tr.rank("自动剪辑工具", task)]
            self.assertEqual(keys[:1], [key])
            self.assertNotIn("0976af99", keys)
        self.assertNotIn("0976af99", [r.key for r in tr.rank("达人后台", "查找合集 更换检索范围")])

    def test_upload_batch_collection_keeps_product_identity_and_dialog_scope(self):
        for task in ("摄像 上传批次 按批加入合集 新建合集 取消返回",
                     "上传批次 加入合集 固定产品 首次打开显示内部编号 三层弹窗重叠",
                     "摄像 本批进度 新建合集", "上传设置 按批加入合集",
                     "上传批次的原片追加合集", "摄像 将本批原片加入合集",
                     "从本批原片创建合集 识别品牌和产品", "上传批次 追加到合集",
                     "新建合集 品牌和产品名称", "合集 固定产品 标题缓存",
                     "加入合集 三层弹窗 取消恢复上一级", "摄像 按批加入合集 重复追加"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["dfe53c72"])
                brief = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("品牌", "产品名称", "原关联", "标题缓存", "当前弹窗", "取消", "上一级", "焦点"):
                    self.assertIn(term, brief)
                full = tr.render(rows[0], task, full=True)
                for term in ("新登录", "已加载", "本批进度", "上传设置", "列表", "详情", "内部编号",
                             "重复追加", "编导", "剪辑", "链接"):
                    self.assertIn(term, full)
        for task, expected in (("摄像 追加到合集 带入产品", "887d6da4"),
                               ("退出合集 全覆盖 SKU", "c4e2ac9e"),
                               ("样品登记 工作组显示内部编号", "c5c150d1"),
                               ("上传批次 确认取消 待发布", "a388673b"),
                               ("多层弹窗 取消 焦点", "a9ca4424"),
                               ("合集 勾选 日期 窄屏", "76f22383")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [expected])
                self.assertNotIn("dfe53c72", keys)
        self.assertNotIn("dfe53c72", [r.key for r in tr.rank("达人后台", "上传批次 加入合集")])

    def test_empty_collection_keeps_actions_outside_hidden_results(self):
        for task, expected in (
            ("新建空合集 归档", ("编导", "0 条", "重新进入", "归档")),
            ("素材库 合集工具条 父层隐藏", ("祖先", "宽高", "实点")),
            ("视频合集 空列表 追加原片", ("摄像", "追加原片", "带入", "产品")),
            ("合集 空列表", ("空列表", "追加原片")),
            ("摄像 追加到合集 带入产品", ("摄像", "带入", "产品", "合集")),
            ("退出合集 清除筛选 产品", ("剪辑", "退出合集", "保留产品", "清除筛选", "查询")),
            ("素材库 退出合集 保留产品筛选", ("退出合集", "保留产品", "清除筛选")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["887d6da4"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in expected:
                    self.assertIn(term, excerpt)
        for task, key in (("团队模板 重置 空列表", "2d724fc7"),
                          ("团队星标 返回素材库", "4ebf7ac1"),
                          ("产品筛选 清空产品", "7863a694"),
                          ("个人标签 空目录 取消创建", "d6a69d8a"),
                          ("素材库 更多 分类盲标", "ad90661a"),
                          ("统计维度 成片登记人 父分区", "38d03c89")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("887d6da4", keys)
        self.assertNotIn("887d6da4", [r.key for r in tr.rank("达人后台", "空合集 追加 退出")])

    def test_delivery_category_filter_keeps_toolbar_and_selection_in_sync(self):
        for task in ("在交付窗口增加视频分类筛选，保留已选作品",
                     "交付窗口 视频分类 生效后按钮仍是默认文字",
                     "交付弹窗 二级分类 无结果 重置"):
            with self.subTest(task=task):
                row = tr.rank("剪辑工作台", task, limit=1)[0]
                self.assertEqual(row.key, "5533a6ae")
                output = tr.render(row, task)
                for term in ("工具栏", "成片库", "可见文字", "标题", "候选", "已选"):
                    self.assertIn(term, output)
                if "无结果" in task:
                    for term in ("无结果", "重置", "原勾选保持", "悬停标题", "取消后回查交付明细"):
                        self.assertIn(term, output.split("验收摘录")[-1])
        for task, expected in (("素材库 视频分类 窄屏", "f050e31b"),
                               ("作品编辑 两级分类 回填", "490b1f80"),
                               ("交付搜索框 回车", "69a7f167"),
                               ("个人标签 筛选预设 标签名称", "ff3f7bd1")):
            with self.subTest(task=task):
                self.assertEqual(tr.rank("剪辑工作台", task, limit=1)[0].key, expected)

    def test_video_category_filter_must_be_reachable_before_selecting_media(self):
        for task in ("给素材库增加视频分类筛选，手机也能回看和清除",
                     "素材库 窄屏 视频分类 筛选入口不可见", "素材库 更多筛选 视频分类",
                     "素材库 两级分类 窄屏 入口"):
            with self.subTest(task=task):
                row = tr.rank("剪辑工作台", task, limit=1)[0]
                self.assertEqual(row.key, "f050e31b")
                output = tr.render(row, task)
                for term in ("空列表", "未勾选", "两级", "应用", "回看", "清空", "查询", "更多筛选", "选中操作"):
                    self.assertIn(term, output)
        for task, terms in (
            ("素材库 更多筛选 摄像 320", ("同时可见", "一级", "二级")),
            ("视频分类 390 剪辑 勾选后 重置", ("选中操作", "取消全部勾选", "入口恢复")),
            ("素材库 视频分类 桌面两种视图 星标往返", ("列表", "图像", "星标", "手机实机")),
        ):
            with self.subTest(task=task):
                row = tr.rank("剪辑工作台", task, limit=1)[0]
                self.assertEqual(row.key, "f050e31b")
                check = tr.render(row, task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, check)
        for task, target in (("素材库 窄屏 复选框 已选数量", "bc1371d5"),
                             ("作品编辑 两级分类 回填", "490b1f80"),
                             ("空合集 追加 退出", "887d6da4")):
            self.assertEqual(tr.rank("剪辑工作台", task)[0].key, target)
        self.assertNotIn("f050e31b", [r.key for r in tr.rank("达人后台", "素材库 视频分类 窄屏")])

    def test_material_library_checkbox_hit_area_and_visible_selection_count(self):
        for task, expected in (
            ("素材库 窄屏 复选框 看不到已选数量", ("390", "标签", "批选栏", "已选数量")),
            ("隐藏复选框 点击区 摄像", ("摄像", "标签", "原位置", "选中")),
            ("素材库 勾选框 标签点击区", ("标签", "点击", "选中")),
            ("批选栏 全选 半选 预览返回", ("全选", "半选", "取消", "预览返回", "数量")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["bc1371d5"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in expected:
                    self.assertIn(term, excerpt)
        for task, key in (("素材库 更多 分类盲标", "ad90661a"),
                          ("时段预检 选择列 只露色点", "0dcef7eb"),
                          ("共用图片登记 规格失焦 公开示例 勾选丢失", "005f1a6a"),
                          ("网页上传 窄屏表格", "4fcb7b8d")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("bc1371d5", keys)

    def test_project_delivery_counts_files_blocks_and_packages_separately(self):
        for task, terms in (
            ("工程接收 分块校验 摘要数量", ("清单顺序", "块大小", "独立", "请求字段")),
            ("工程文件 目录清单 分块摘要", ("清单顺序", "块大小", "请求次数")),
            ("六份文件 一个摘要", ("六份文件", "一块", "一个摘要", "跨多块")),
            ("文件数 推断分块数 进度汇报", ("接口约定", "待核", "更正")),
            ("工程接收 下载包 撤回共享", ("版本", "解压", "撤回共享", "重链")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["180fc01c"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, key in (("浏览器原生逐条下载 网络监听为零", "db50247a"),
                          ("成片详情首次打开没有工程文件列表请求", "1f925d0e"),
                          ("复用旧浏览器用例 工程号", "76e2e16b"),
                          ("取片交接 不可取行号", "48583a21"),
                          ("续传 选错原件 分块请求", "b4407f52")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("180fc01c", keys)
        self.assertNotIn("180fc01c", [r.key for r in tr.rank("剪辑工作台", "只读核对下载包文件数")])

    def test_category_fill_header_tracks_current_page_and_submit_uses_all_pages(self):
        for task, terms in (
            ("按分类补片 默认选中三行 表头未选", ("三行", "表头", "全选", "标题")),
            ("分类补片 半选 零选择 禁用提交", ("半选", "未选", "零选择", "禁用")),
            ("批量预选 当前页表头 跨页总数", ("当前页", "跨页", "总数", "提交对象")),
            ("补镜 全选 当前页 跨页提交", ("当前页", "跨页", "总数", "提交对象")),
            ("分类补片 提交两镜 保留锁定", ("撤销", "提交两镜", "锁定", "余镜")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["abd594be"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, key in (("批选栏 全选 半选 预览返回", "bc1371d5"),
                          ("画布 缺镜 补选", "8cf85acd"),
                          ("时间线 清空第三镜 补片 首镜锁定", "5b02b36f"),
                          ("待确认筛选 人工锁定 全选", "9dda11f9"),
                          ("脚本库 改关键词 旧选择", "bb09fafc")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("abd594be", keys)

    def test_local_project_copy_path_and_feedback(self):
        for task in ("本机工程副本 原片长路径 异盘目录 收件人粘贴",
                     "工程取件 生成本机工程副本 粘贴原片目录",
                     "生成本机工程副本 长路径看不到盘符 改正目录仍提示无效",
                     "工程接收 粘贴原片目录", "工程副本 原片路径 带空格和成对引号",
                     "本地工程副本 末级目录", "收件人 原片盘符和末级目录",
                     "工程副本 多条路径", "工程副本 目录无效 改正后旧提示仍在",
                     "原片路径 交付范围失效"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["f492a4ef"])
                brief = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("多行", "盘符", "末级目录", "成对引号", "多条路径", "旧提示", "交付范围"):
                    self.assertIn(term, brief)
                full = tr.render(rows[0], task, full=True)
                for term in ("滚动", "截图", "取消", "撤回", "重新核对", "清单", "帧位置"):
                    self.assertIn(term, full)
        for task, expected in (("工程取件 全选后刷新", "5f49e54b"),
                               ("只读核对工程接收 分块摘要和原片目录清单", "180fc01c"),
                               ("工程接收 分块校验 摘要数量", "180fc01c"),
                               ("上传预览 长文件名 失焦", "5cf21f5c"),
                               ("导入错误 选正确文件仍有旧提示", "a17b1a3c"),
                               ("Windows 桌面上传 路径 句柄 ctime_ns", "86d98a52")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [expected])
                self.assertNotIn("f492a4ef", keys)
        self.assertNotIn("f492a4ef", [r.key for r in tr.rank("达人后台", "工程副本 原片路径")])

    def test_message_category_waits_for_response_and_current_results(self):
        for task in ("切换消息类别 核对原片留言和提醒对象", "原片上传 留言 只提醒所选成员 第二条不沿用",
                     "消息筛选 等待命中行和空态", "切换消息类别后核对列表和详情",
                     "消息类别 固定等待 行数断言中断", "原片留言 第二条不得沿用收件人",
                     "切换消息类别 按固定时间读取行数", "异步筛选 消息列表 等待查询返回"):
            with self.subTest(task=task):
                rows = tr.rank("自动剪辑工具", task, limit=1)
                self.assertEqual([r.key for r in rows], ["03447e5b"])
                action = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("切换前", "目标响应", "命中行", "空态", "固定时间", "详情"):
                    self.assertIn(term, action)
                full = tr.render(rows[0], task, full=True)
                for term in ("旧类别", "延迟", "未返回", "第一条", "第二条", "收件人", "留言",
                             "中断", "截图", "漏发", "重复", "时间"):
                    self.assertIn(term, full)
        for task, key in (("上传沿用配置 提醒对象 留言", "9e998d6e"), ("协作消息 按类别筛选", "f4c63ac3"),
                          ("协作消息 当前页 成片批注 时间码", "f4c63ac3"), ("批次取消 固定等待", "a388673b"),
                          ("消息汇总 新增来源 离线测试", "99148772")):
            keys = [r.key for r in tr.rank("剪辑工作台", task)]
            self.assertEqual(keys[:1], [key])
            self.assertNotIn("03447e5b", keys)
        self.assertNotIn("03447e5b", [r.key for r in tr.rank("达人后台", "切换消息类别 行数")])

    def test_group_preflight_precedes_draft_creation(self):
        for task in ("隔离账号复用脚本分发场景 按时查收和撤回", "脚本分发 临时工作组 验收",
                     "跨角色验收复用临时工作组 成员 样本版本", "复用跨角色场景 临时组 成员",
                     "脚本分发 测试稿已创建 旧临时工作组不存在", "跨角色旧场景 工作组精确匹配失败 正式分发前中止",
                     "脚本传阅 复用测试组", "分发前 测试工作组 成员校验", "验收脚本分发 隔离数据"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["f8774f5a"])
                action = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("创建测试稿前", "临时工作组", "成员", "样本版本", "归属", "清理"):
                    self.assertIn(term, action)
                full = tr.render(rows[0], task, full=True)
                for term in ("不存在", "未发布", "分发", "查收", "截止", "撤回", "创建时间",
                             "本轮创建", "回查", "首轮", "只读"):
                    self.assertIn(term, full)
        for task, key in (("独立验收 新组名", "e79f0299"), ("临时工作组 清退 默认队列", "45d98302"),
                          ("脚本传阅 到期 收件列表", "75ea3d98"), ("脚本分发 定时开放", "6a5a05f3"),
                          ("脚本分发 空收件箱", "e7e0db27"), ("临时组对照 输入", "328b2ad9")):
            keys = [r.key for r in tr.rank("自动剪辑工具", task)]
            self.assertEqual(keys[:1], [key])
            self.assertNotIn("f8774f5a", keys)
        self.assertNotIn("f8774f5a", [r.key for r in tr.rank("达人后台", "脚本分发 临时工作组")])

    def test_sample_switch_checks_saved_filters_before_waiting_for_cards(self):
        for task in ("独立验收 换样 新浏览器 复用测试账号 逐条核对样片",
                     "编导剪辑用已有测试账号核对同一批原片", "按岗位核对产品候选与样片列表",
                     "换样 原片名称条件 候选一条 列表为零 等待卡片超时",
                     "干净浏览器 旧片名条件 导致样片为零", "产品候选有一条 等待素材卡片超时 进度名没变",
                     "验收换样 服务器保存的片名条件", "独立验收 换样 账号保存的条件",
                     "跨岗位更换样本前核对账号保留的筛选条件", "整批复验 复用验收入口 原片名称",
                     "复用旧验收入口 整批复验 编导摄像剪辑查原片", "整批复验 上批原片名称 空列表 当成加载",
                     "复验入口 旧测试名称 产品保留 空列表", "原片名称仍是上批名称 换样",
                     "单独复验 指定旧测试名称 清空前后 保留产品"):
            with self.subTest(task=task):
                rows = tr.rank("自动剪辑工具", task, limit=1)
                self.assertEqual([r.key for r in rows], ["b33d00ac"])
                action = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("浏览器", "账号保存", "原片名称", "打开候选", "选中产品", "等待列表",
                             "每个入口", "第一步", "精确匹配", "指定旧测试名称", "清空前后", "产品仍保留"):
                    self.assertIn(term, action)
                full = tr.render(rows[0], task, full=True)
                for term in ("隔离账号", "界面", "请求", "标识", "候选数", "列表数", "中断",
                             "整批复验", "单独复验", "空值", "不匹配", "零条", "加载"):
                    self.assertIn(term, full)
        for task, key in (("旧片名 重登 片名筛选", "2b50f22b"), ("验收工程素材 隔离批次", "055c2cd3"),
                          ("独立验收 新组名", "e79f0299"), ("清单筛选 移除 复查", "1e58c05f"),
                          ("整批复验 脚本分发 临时工作组", "f8774f5a"),
                          ("筛选预设 刷新 旧片名", "65d88e06"), ("样片 选片准确率", "f3763f8a")):
            keys = [r.key for r in tr.rank("剪辑工作台", task)]
            self.assertEqual(keys[:1], [key])
            self.assertNotIn("b33d00ac", keys)
        self.assertNotIn("b33d00ac", [r.key for r in tr.rank("达人后台", "独立验收 换样")])

    def test_current_sample_and_redrawn_control_use_response_evidence(self):
        for task in ("按隔离批次验收工程素材 区间批注处理 合集延迟查询",
                     "按角色验收工程素材 只统计当前样本和当前操作", "工程素材 固定五条 追加样片后断言失败",
                     "验收处理区间批注 核对保存回执和按钮", "区间批注 已返回 控件重绘 定位失效",
                     "合集查询 延迟响应 取消验收", "延迟合集查询 测试路由转交 未处理事件",
                     "查找合集 延迟查询 暂存响应", "合集后端 可选文本替身 缺省值"):
            with self.subTest(task=task):
                rows = tr.rank("自动剪辑工具", task, limit=1)
                self.assertEqual([r.key for r in rows], ["055c2cd3"])
                action = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("隔离批次", "回执", "重绘", "本机只读", "暂存响应", "异步错误"):
                    self.assertIn(term, action)
                full = tr.render(rows[0], task, full=True)
                for term in ("追加", "原按钮", "区间批注", "取消", "未处理事件", "可选文本", "缺省"):
                    self.assertIn(term, full)
        for task, key in (("上传分块 回执刷新失败 跨页定位", "b445abfc"),
                          ("素材库 查找合集 切换产品范围", "0976af99"), ("退出合集 SKU 文件名单", "c4e2ac9e"),
                          ("任务详情 交付数量 待验收", "f319b4bc"), ("复用旧用例 工程号", "76e2e16b")):
            keys = [r.key for r in tr.rank("剪辑工作台", task)]
            self.assertEqual(keys[:1], [key])
            self.assertNotIn("055c2cd3", keys)
        self.assertNotIn("055c2cd3", [r.key for r in tr.rank("达人后台", "合集延迟查询")])

    def test_upload_receipt_retry_requires_a_stable_file_and_chunk_count(self):
        for task in ("上传队列 跨页定位 同一文件等待分块 回执刷新失败后重试",
                     "验收脚本 上传继续 历史页旧快照比对失败 成功分块数变化",
                     "传输队列 历史页 跨页定位 重试", "上传 回执刷新失败 重新定位",
                     "跨页定位 分块等待 模拟回执刷新失败", "上传分块 等待时切换请求处理",
                     "回执刷新 成功分块数", "上传 历史页 动态快照",
                     "传输队列 同一文件 重试定位", "上传 跨页定位 第55条"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["b445abfc"])
                brief = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("上传前", "独立", "分块等待", "回执刷新", "前后", "文件标识", "成功分块数", "旧快照"):
                    self.assertIn(term, brief)
                full = tr.render(rows[0], task, full=True)
                for term in ("第 55 条", "历史页", "重试", "末条", "未处理事件", "保留"):
                    self.assertIn(term, full)
        for task, expected in (("上传队列 跨页回执 离开网页", "534ac2c4"),
                               ("传输队列 历史页 桌面助手 仍暂停", "534ac2c4"),
                               ("传输队列 逐条暂停 完整文件名", "7c4151fe"),
                               ("上传 末段 回执未到 99%", "f9a1b031"),
                               ("工程接收 分块校验 摘要数量", "180fc01c"),
                               ("传输队列 未完成数量", "7fc35934")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [expected])
                self.assertNotIn("b445abfc", keys)
        for project, task in (("达人后台", "上传 跨页定位"), ("剪辑工作台", "只读核对版本批注跨页定位")):
            self.assertNotIn("b445abfc", [r.key for r in tr.rank(project, task)])

    def test_queue_pause_targets_the_file_in_the_accessible_name(self):
        for task in ("摄像 混合传输队列 逐条暂停和恢复 收起后站内换页",
                     "上传队列 暂停按钮可见 定位超时 无障碍名称带文件名",
                     "传输队列 单条暂停 继续", "混合传输状态 逐条暂停",
                     "传输队列 暂停第三条 然后继续", "混合传输 原片逐个暂停", "单条暂停 无障碍名称",
                     "摄像 上传中 暂停第三条 收起后换页", "上传 行内暂停 可访问名称",
                     "传输队列 暂停按钮 完整文件名", "原片上传 单条暂停 文件名",
                     "摄像 原批次 倒序重选 续传", "混合批次 暂停 倒序重选 续传"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["7c4151fe"])
                brief = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("无障碍名称", "目标行", "动作", "完整文件名", "原批次", "独立"):
                    self.assertIn(term, brief)
                full = tr.render(rows[0], task, full=True)
                for term in ("已入库", "上传中", "等待", "第三条", "站内换页", "回执",
                             "倒序重选", "分块", "放行", "终态", "退出"):
                    self.assertIn(term, full)
        for task, expected in (("三图慢速上传 暂停按钮点不动", "6016f0b2"),
                               ("传输队列 未完成数量", "7fc35934"),
                               ("网页转桌面 混合批次 整批重选", "8fd25b3c"),
                               ("传输队列 历史页 仍暂停", "534ac2c4"),
                               ("移动报表 选择成员 按钮短名", "9dd80a18")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [expected])
                self.assertNotIn("7c4151fe", keys)
        self.assertNotIn("7c4151fe", [r.key for r in tr.rank("达人后台", "上传队列 单条暂停")])

    def test_checklist_removal_requires_confirmation_and_readback(self):
        for task in ("清单筛选 移除选片 取消筛选 窄屏菜单", "清单筛选 移除选片 未确认 取消后控件隐藏 窄屏菜单",
                     "清单筛选 取消 复查", "清单筛选 折叠菜单", "选片清单 移除 确认",
                     "删除测试清单 换回另一份", "取消清单筛选 查原片", "清单筛选 验收 有交集 无交集"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["1e58c05f"])
                action = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("有交集", "无交集", "查询", "可见", "文件名", "确认", "回读"):
                    self.assertIn(term, action)
                full = tr.render(rows[0], task, full=True)
                for term in ("折叠菜单", "三条", "两条", "不可用", "恢复", "取消", "原片标识"):
                    self.assertIn(term, full)
        for task, key in (("清单筛选 品牌条件 工具栏文字按钮", "4b66a6ad"),
                          ("原生确认 样式类", "f0a68559"), ("窄屏导航 回放", "a9ed3d51"),
                          ("选片清单 200 条上限", "06e18270"), ("换镜预检 待核清单", "2c87a2a1")):
            self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], [key])
        self.assertNotIn("1e58c05f", [r.key for r in tr.rank("达人后台", "清单筛选 移除选片")])

    def test_checklist_filter_toolbar_and_read_only_fixture_setup(self):
        for key, tasks, actions, checks in (
            ("4b66a6ad", ("清单选择器 快捷筛选 品牌条件 工具栏文字按钮",
                          "清单筛选 按钮一字一行 品牌不相交 只保留清单", "清单快捷筛选",
                          "清单标题行 筛选按钮", "清单筛选 品牌冲突", "工具栏 一字一行",
                          "只保留清单", "清单选择器 文字按钮"),
             ("按钮高度", "点击", "截图", "交集", "只保留清单"),
             ("1366", "768", "单行", "不相交", "原片标识", "刷新", "窄屏")),
            ("5c95ea9f", ("只读镜像 离线测试 模块目录 临时夹具", "只读根目录 离线测试 夹具创建失败 内存盘源码副本",
                          "模块目录 夹具写入", "只读镜像 跑离线测试", "内存盘 源码副本",
                          "只读容器 测试夹具", "夹具 相对模块路径"),
             ("夹具", "模块目录", "只读根目录", "无网络", "限额", "内存盘", "源码副本"),
             ("未测", "同一批", "跳过", "业务数据", "写入位置")),
        ):
            for task in tasks:
                with self.subTest(task=task):
                    rows = tr.rank("剪辑工作台", task, limit=1)
                    self.assertEqual([r.key for r in rows], [key])
                    brief = tr.render(rows[0], task).split("验收摘录")[0]
                    for term in actions:
                        self.assertIn(term, brief)
                    full = tr.render(rows[0], task, full=True)
                    for term in checks:
                        self.assertIn(term, full)
            self.assertNotIn(key, [r.key for r in tr.rank("达人后台", tasks[0])])
        for task, expected in (("品牌重选", "94d9fa2d"), ("退出合集 SKU", "c4e2ac9e"),
                               ("动作列 选择竖排", "469691cc"), ("原创分镜 预览 换镜", "582cf056"),
                               ("素材库 视频分类 更多筛选", "f050e31b"),
                               ("音轨回归 临时目录", "7fa78515"), ("测试模块 加载 缩进", "7cc6f9e5"),
                               ("离线测试 缺少按钮封装", "799b36d9"), ("桌面上传 续传夹具", "fd80b727")):
            keys = [r.key for r in tr.rank("剪辑工作台", task)]
            self.assertEqual(keys[:1], [expected])
            self.assertFalse({"4b66a6ad", "5c95ea9f"}.intersection(keys))

    def test_permutation_auto_preflight_vs_manual_refresh(self):
        for task in ("切换全排列 扩大到同规格 返回原选片 预检次数",
                     "混剪全排列 自动预检 手动重新预检 多点一次 计数错误",
                     "全排列 进出自动预检", "切到全排列 再点重新预检",
                     "混剪 全排列 返回原选片 待核列表读取次数",
                     "混剪扩大同规格范围 返回原选片 旧选择", "全排列 预检次数 清单写入"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["b7892763"])
                brief = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("进出全排列", "自动预检", "手动", "前后", "待核列表", "清单写入"):
                    self.assertIn(term, brief)
                full = tr.render(rows[0], task, full=True)
                for term in ("1 次增至 2 次", "同规格", "原选片", "旧选择", "4 次预检",
                             "3 次读取待核列表", "0 次清单写入"):
                    self.assertIn(term, full)
        for task, expected in (("混剪 复用全排列 最低差异", "d4dd31bd"),
                               ("混剪首开 复用全排列 自动预检", "d4dd31bd"),
                               ("混剪预检 旧请求迟到 逐步计数", "d4dd31bd"),
                               ("混剪批次 全排列 逐镜候选数", "f57fac6e"),
                               ("混剪预检 已选原片 扩大到同规格 重开默认门槛", "f57fac6e"),
                               ("混剪 换镜 待核列表 切回发起人", "2c87a2a1")):
            keys = [r.key for r in tr.rank("剪辑工作台", task)]
            self.assertEqual(keys[:1], [expected])
            self.assertNotIn("b7892763", keys)
        self.assertNotIn("b7892763", [r.key for r in tr.rank("达人后台", "切换全排列 预检次数")])

    def test_shot_preflight_identity_before_reading_totals(self):
        for task in ("换镜预检", "待核清单", "换镜预检 待核清单 编导核对分类 剪辑读取",
                     "换镜预检 跨角色读取 预检已失效 总数字段缺失",
                     "混剪预检 发起人", "待核列表 切回发起人", "等量换片 旧选择",
                     "临时预检 跨角色读取", "混剪 换镜 待核清单 正式分类"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["2c87a2a1"])
                brief = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("当前账号", "角色", "预检发起人", "预检已失效", "总数", "明细"):
                    self.assertIn(term, brief)
                full = tr.render(rows[0], task, full=True)
                for term in ("编导", "剪辑", "6 条去重原片", "2 条独立清单", "等量换片",
                             "原片标识", "旧选择", "回滚", "原分类"):
                    self.assertIn(term, full)
        for task, expected in (("换镜 未分类 色块原片", "4b055de7"),
                               ("混剪 旧预检 双窗口", "4b055de7"),
                               ("混剪预检 逐镜候选 整组差异", "f57fac6e"),
                               ("混剪 复用全排列 最低差异", "d4dd31bd"),
                               ("原创分镜 预览 换镜", "582cf056"),
                               ("取片预检 清单 弹窗", "32d5a306")):
            keys = [r.key for r in tr.rank("剪辑工作台", task)]
            self.assertEqual(keys[:1], [expected])
            self.assertNotIn("2c87a2a1", keys)
        self.assertNotIn("2c87a2a1", [r.key for r in tr.rank("达人后台", "换镜预检 待核清单")])

    def test_mix_seek_compares_source_frames_with_sequential_decode(self):
        for task in ("混剪取段", "混剪取段 跨帧率 锁定首镜 声音位置", "混剪取段 非整秒入点 音频先起",
                     "混剪引擎 提前跳帧", "混剪引擎 长停帧 提前跳帧",
                     "混剪取段 长停帧中间起剪 快进提前跳帧", "混剪 快进窗口 帧数不足",
                     "混合帧率 音视频起点不同", "长停帧中间起剪", "跨版本复用 变帧率取段",
                     "混剪 视频源时间 输出时间戳", "取段 首帧连续解码", "混剪 低帧率 非整秒入点"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["432525da"])
                brief = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("首个视频帧", "连续解码", "帧号", "视频源时间", "输出时间戳", "快进窗口", "从头"):
                    self.assertIn(term, brief)
                full = tr.render(rows[0], task, full=True)
                for term in ("非整秒入点", "音频先起", "低帧率", "长停帧", "锁定首镜",
                             "音频位置", "实收版本", "帧数", "跨版本"):
                    self.assertIn(term, full)
        for task, expected in (("音轨回归 临时目录 长停帧样片", "7fa78515"),
                               ("长停帧片源 核对原片编号", "7fa78515"),
                               ("选段试播 出点停帧", "cda781e7"),
                               ("变帧率成片 逐帧定位 画笔停帧", "7c45fd8b"),
                               ("暂停后拖动 重新选段", "be45bd08"),
                               ("分段封装 逐包时长", "9af67f10"),
                               ("画布到成片 实收包 逐帧核对", "5245087d")):
            keys = [r.key for r in tr.rank("剪辑工作台", task)]
            self.assertEqual(keys[:1], [expected])
            self.assertNotIn("432525da", keys)
        self.assertNotIn("432525da", [r.key for r in tr.rank("达人后台", "混剪取段")])

    def test_mix_audio_capacity_and_long_hold_inputs(self):
        for task in ("音轨回归", "长停帧样片", "混剪交接 音轨回归 临时目录 长停帧样片",
                     "混剪测试 临时目录空间不足 长停帧原片 连续帧号提前跳帧",
                     "混剪交接 长停帧", "音轨回归 测试容器", "音轨测试 临时目录上限",
                     "混剪 预留空间 测试写入量", "长停帧片源 原片编号",
                     "混剪引擎 长停帧片源 核对原片编号", "独立解码 停帧分布"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["7fa78515"])
                brief = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("应用预留", "写入量", "独立解码", "原片编号", "时间戳", "停帧分布", "未测"):
                    self.assertIn(term, brief)
                full = tr.render(rows[0], task, full=True)
                for term in ("320 MiB", "384 MiB", "640 MiB", "应用保护", "连续帧号", "提前跳帧",
                             "新增回归", "终版镜像"):
                    self.assertIn(term, full)
        for task, expected in (("音轨测试 前端构建 编译目标", "3a0c4d07"),
                               ("音轨回归 前端构建", "3a0c4d07"),
                               ("音轨回归 站点构建", "3a0c4d07"),
                               ("选段试播 出点停帧", "cda781e7"),
                               ("变帧率成片 画笔停帧", "7c45fd8b"),
                               ("混剪实收包 逐帧反查工程 来源和切点", "5245087d"),
                               ("分段封装 帧间隔", "9af67f10")):
            keys = [r.key for r in tr.rank("剪辑工作台", task)]
            self.assertEqual(keys[:1], [expected])
            self.assertNotIn("7fa78515", keys)
        for project, task in (("达人后台", "混剪交接 音轨回归 临时目录"),
                              ("剪辑工作台", "手机表格 空间不足"),
                              ("剪辑工作台", "临时目录 清理测试文件")):
            self.assertNotIn("7fa78515", [r.key for r in tr.rank(project, task)])

    def test_canvas_cut_timeline_baseline_per_project(self):
        for task in ("从画布到成片的版本关系", "画布到成片 版本关联 自动分配素材 三镜工程 独立验收",
                     "按工程核对实收包 成片逐帧 来源和切点", "混剪实收包 逐帧反查工程 来源与切点不一致",
                     "实收文件 成片切点 工程记录", "混剪成片 重复解码 逐帧核对",
                     "混剪验收 素材编号顺序 时间线写死 确认按钮样式定位超时",
                     "混剪 工程快照 锁镜", "画布 自动分配原片 工程时间线",
                     "混剪批次 确认按钮 样式类", "自动分配素材 时间线", "画布到成片 独立验收"):
            with self.subTest(task=task):
                top = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in top], ["5245087d"])
                action = tr.render(top[0], task).split("验收摘录")[0]
                for term in ("每个工程", "时间线", "锁镜", "素材编号", "按钮角色", "可见名称", "批次", "送审"):
                    self.assertIn(term, action)
                full = tr.render(top[0], task, full=True)
                for term in ("1、10、7", "1、14、7", "取消", "一批", "第 1、3 版", "第 3 版送审",
                             "实收文件", "逐帧", "实收包", "色块", "切点", "重复解码", "主观剪辑质量"):
                    self.assertIn(term, full)
        for task, expected in (("核对电商画布与混剪的关联", "0a8c1748"),
                               ("自动拆镜 闪白 逐帧比对切点", "2ba44279"),
                               ("原生确认 样式类 定位超时", "f0a68559"),
                               ("混剪批次 进入成片 第51帧", "9dbb78c5"),
                               ("三镜工程 保存前第四行", "e8e84e91"),
                               ("时间线 锁定镜头 原片只读", "82143755")):
            keys = [r.key for r in tr.rank("剪辑工作台", task)]
            self.assertEqual(keys[:1], [expected])
            self.assertNotIn("5245087d", keys)
        self.assertNotIn("5245087d", [r.key for r in tr.rank("达人后台", "画布到成片 版本关系")])

    def test_canvas_mix_sku_fixture_uses_project_object_before_business_assertions(self):
        for task in ("电商画布 混剪关联 SKU 取样 回滚验证", "画布混剪 回滚测试 SKU查错商品表",
                     "核对电商画布与混剪的关联", "验证画布关联混剪", "电商画布 混剪关联 SKU",
                     "画布关联混剪 规格 SKU 回滚验证", "画布混剪关联 事务回滚测试",
                     "电商画布 混剪 原片匹配 SKU", "自定义规格表 SKU 常量",
                     "混剪预检 SKU 选样", "画布 规格编号 对象常量", "选样失败 SKU 通用商品表"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["0a8c1748"])
                brief = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("原生查询", "SKU 常量", "规格编号", "读回", "未测"):
                    self.assertIn(term, brief)
                full = tr.render(rows[0], task, full=True)
                for term in ("通用商品表", "自定义规格表", "三镜", "13 条", "锁定首镜",
                             "3 版", "移动节点", "混剪参数", "旧入口", "回滚"):
                    self.assertIn(term, full)
        for task, expected in (("新增数据库验收脚本 查询构造器", "8667df2f"),
                               ("混剪预检 逐镜候选数 整组差异门槛", "f57fac6e"),
                               ("新建画布 补齐流程 单商品节点", "baffcb4c"),
                               ("画布 网格吸附 点选节点", "2aadc836"),
                               ("SKU 买赠 促销承诺", "74bbb2f3"),
                               ("发布回滚 列表和表单脚本", "c6f0abd4")):
            keys = [r.key for r in tr.rank("剪辑工作台", task)]
            self.assertEqual(keys[:1], [expected])
            self.assertNotIn("0a8c1748", keys)
        self.assertNotIn("0a8c1748", [r.key for r in tr.rank("达人后台", "电商画布 混剪 SKU 取样")])

    def test_mix_recheck_widening_scope_vs_late_preflight(self):
        for task, expected, terms in (
            ("混剪预检 已选原片 扩大到同规格 重开默认门槛", "f57fac6e",
             ("7 条", "39 条", "45%", "44%", "重开", "60%")),
            ("混剪 已选7条 同规格39条", "f57fac6e", ("逐镜", "100", "225")),
            ("混剪复用历史设置 逐镜指定和差异要求 逐步核对请求次数", "d4dd31bd",
             ("首笔", "40%", "12 组", "10 组")),
            ("混剪预检 晚到请求 计数漏记最后一次扩大范围", "d4dd31bd",
             ("1、2、3、4", "扩大范围", "晚到", "重试")),
            ("混剪预检 旧请求迟到 逐步计数", "d4dd31bd", ("1、2、3、4", "候选")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task)
                self.assertEqual([r.key for r in rows[:1]], [expected])
                other = "f57fac6e" if expected == "d4dd31bd" else "d4dd31bd"
                self.assertNotIn(other, [r.key for r in rows])
                tip = tr.render(rows[0], task)
                for term in terms:
                    self.assertIn(term, tip)

    def test_mix_dialog_reuse_preserves_first_request_scope(self):
        for task in ("混剪弹窗 复用全排列 逐镜限定原片 最低差异",
                     "混剪预检 首次两次请求 复用清空限定 is_visible",
                     "混剪 普通打开 两次预检", "混剪 首开 重复预检",
                     "批量混剪 复用原批 组合范围", "混剪预检 复用批次 原片限定",
                     "混剪 首次预检 可见性函数", "混剪预检 初始化误当改选",
                     "混剪 复用全排列 差异门槛", "混剪复用 最低差异 40% 理论组合"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["d4dd31bd"])
                brief = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("is_visible === true", "初始化", "一次", "逐镜限定", "最低差异", "主动"):
                    self.assertIn(term, brief)
                full = tr.render(rows[0], task, full=True)
                for term in ("首开", "复用", "继承方法", "回调", "首笔", "40%", "12 组", "36 组",
                             "界面", "候选", "清除", "渲染"):
                    self.assertIn(term, full)
        for task, expected in (("混剪 首次预检 五版 零行", "3d1e0ca0"),
                               ("投放预检 内部审片 首开 原型方法", "6d8a12e0"),
                               ("混剪批次 全排列 逐镜候选数", "f57fac6e"),
                               ("参考片登记 is_visible 首次进入", "b31e40e6"),
                               ("个人筛选 is_visible 取消后重开", "95af58c5"),
                               ("混剪预检 逐镜候选数 整组差异门槛", "f57fac6e"),
                               ("混剪 旧预检 历史过滤 组合编号", "4b055de7")):
            keys = [r.key for r in tr.rank("剪辑工作台", task)]
            self.assertEqual(keys[:1], [expected])
            self.assertNotIn("d4dd31bd", keys)
        self.assertNotIn("d4dd31bd", [r.key for r in tr.rank("剪辑工作台", "混剪预检 只改全排列提示文案")])
        self.assertNotIn("d4dd31bd", [r.key for r in tr.rank("达人后台", "混剪弹窗 复用全排列")])

    def test_mix_preflight_candidates_and_weighted_threshold(self):
        for task in ("混剪预检 逐镜候选数 整组差异门槛", "混剪预检 同规格生成0版 第三镜仍有候选",
                     "混剪预检 0版", "混剪预检为0版", "混剪预检 锁定首镜 可替换帧数", "批量混剪 差异率 逐镜核对",
                     "混剪 生成零版 时长权重", "同规格原片 混剪 逐镜候选",
                     "混剪预检 44% 45% 差异上限", "混剪预检 候选数量 历史去重",
                     "混剪 两个可替换镜头 差异阈值", "混剪预检 局部有候选 整组不达标"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["f57fac6e"])
                brief = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("逐镜", "候选", "帧数", "整组", "历史去重", "确认"):
                    self.assertIn(term, brief)
                full = tr.render(rows[0], task, full=True)
                for term in ("锁定", "第 2 镜 0 条", "第 3 镜 1 条", "100", "225", "60%",
                             "45%", "44%", "0 版", "1 版", "渲染"):
                    self.assertIn(term, full)
        for task, expected in (("混剪 首次预检 五版 零行", "3d1e0ca0"),
                               ("混剪预检 本版已提交 空态断言", "f319b4bc"),
                               ("锁定首镜 本版无历史 合格组数", "f319b4bc"),
                               ("混剪 历史过滤 组合编号", "4b055de7"),
                               ("混剪批量送审 编导新增批注", "5403fa90"),
                               ("混剪提交 历史校验 衍生任务", "ed633518")):
            keys = [r.key for r in tr.rank("剪辑工作台", task)]
            self.assertEqual(keys[:1], [expected])
            self.assertNotIn("f57fac6e", keys)
        self.assertNotIn("f57fac6e", [r.key for r in tr.rank("剪辑工作台", "混剪预检 10版 只读核对")])
        self.assertNotIn("f57fac6e", [r.key for r in tr.rank("达人后台", "混剪预检 逐镜候选")])

    def test_mixed_review_submission_stale_selection(self):
        for task in ("剪辑勾选混剪版本批量送审 编导同时补批注",
                     "混剪批次 按所选版本批量送审", "混剪批次 只送所选版本",
                     "混剪送审 选择过期 417 弹窗和橙色提醒重复",
                     "混剪第二版第五版 送审 新增批注", "批量送审 最后一版 批注",
                     "混剪选版送审", "混剪 送审 提示重复", "剪辑只送所选混剪版本"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["5403fa90"])
                brief = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("写入前", "零提交", "选择已过期", "一次", "重读", "真正异常"):
                    self.assertIn(term, brief)
                full = tr.render(rows[0], task, full=True)
                for term in ("第二版", "第五版", "均未送审", "一条待处理", "重新选择", "遮挡"):
                    self.assertIn(term, full)
        for task, expected in (("混剪 旧预检 冲突 双窗口", "4b055de7"),
                               ("参考示例 撤回 417 重复提示", "10b4c2d4"),
                               ("混剪进度 五版 审片按钮", "711b5390"),
                               ("混剪批次 进入成片 核对第51帧", "9dbb78c5"),
                               ("退修 取回 再送同版", "a1955c6b")):
            keys = [r.key for r in tr.rank("剪辑工作台", task)]
            self.assertEqual(keys[:1], [expected])
            self.assertNotIn("5403fa90", keys)
        self.assertNotIn("5403fa90", [r.key for r in tr.rank("剪辑工作台", "只读核对混剪批次第四版送审状态")])
        self.assertNotIn("5403fa90", [r.key for r in tr.rank("达人后台", "混剪批量送审 新增批注")])

    def test_mix_progress_review_rows_fit_the_actual_scroll_area(self):
        for task in ("混剪试做五版 进度弹窗增加审片按钮",
                     "混剪进度 1366 第五行被截断 审片操作看不全",
                     "混剪试做 5 版 核对每版渲染和审片进度",
                     "混剪进度 高度上限", "混剪 渲染进度 增加审片入口",
                     "混剪批次 退修 待处理计数 审片操作", "五版 审片进度 最后一行",
                     "混剪进度 行高和表头重叠", "混剪进度 小屏滚动"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["711b5390"])
                brief = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("可用高度", "原生按钮", "小屏", "滚动", "最长状态", "表头", "首末行"):
                    self.assertIn(term, brief)
                full = tr.render(rows[0], task, full=True)
                for term in ("1366×768", "第五行", "未送审", "待审", "退修", "待处理计数", "截图"):
                    self.assertIn(term, full)
        for task, expected in (("混剪 五版缩略图解码后检查行高", "a66e49c2"),
                               ("混剪 审片进度同帧重复保存", "640cfff8"),
                               ("混剪 首次预检 五版 零行", "3d1e0ca0"),
                               ("审片进度 保存按钮", "640cfff8"),
                               ("混剪批次 进入成片 核对第51帧", "9dbb78c5"),
                               ("报表 首行底边", "8f023ccf")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [expected])
                self.assertNotIn("711b5390", keys)
        for project, task in (("达人后台", "混剪进度 审片按钮"), ("剪辑工作台", "只读核对五版缩略图行高")):
            self.assertNotIn("711b5390", [r.key for r in tr.rank(project, task)])

    def test_video_sampling_callback_failure_is_not_a_pixel_mismatch(self):
        for task in ("混剪批次 进入成片 核对第51帧 版号和审片状态",
                     "混剪批次 成片 第 51 帧", "混剪批次 成片 目标帧取样",
                     "混剪批次 进入对应成片 核对版本和状态",
                     "浏览器验收 视频取色 元素求值回调参数次序错误 像素断言中断",
                     "视频元素 预期色值 读取画面", "混剪成片 第 51 帧 像素断言",
                     "浏览器取样 视频帧 外层定位器", "画面取样 回调首参",
                     "locator.evaluate 视频取色", "成片验收 读取画面异常 像素断言未执行"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["9dbb78c5"])
                brief = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("独立短片", "首参", "视频元素", "预期色值", "定位器", "已解码",
                             "画面读取", "像素断言", "未执行"):
                    self.assertIn(term, brief)
                full = tr.render(rows[0], task, full=True)
                for term in ("第四版", "第 51 帧", "取消", "待审", "中止", "重跑", "退出"):
                    self.assertIn(term, full)
        for task, expected in (("离线双画面显示第51帧 冷加载或连续拖动后残留上一个镜头", "e8577829"),
                               ("混剪批次 变帧率成片 定位偏差", "7c45fd8b"),
                               ("混剪成片 色差 缩放 色彩矩阵", "91056bd1"),
                               ("回传变帧率成片 逐帧定位", "7c45fd8b"),
                               ("播放数据 布尔断言", "9dd80a18"),
                               ("混剪 旧预检 双窗口", "4b055de7")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [expected])
                self.assertNotIn("9dbb78c5", keys)
        for project, task in (("达人后台", "视频元素 预期色值"), ("剪辑工作台", "只读核对第51帧的说明文案"),
                              ("剪辑工作台", "混剪批次 成片 帧率数值"), ("剪辑工作台", "只读核对混剪批次第四版送审状态")):
            self.assertNotIn("9dbb78c5", [r.key for r in tr.rank(project, task)])

    def test_compare_versions_sliding_window_and_fixture_preconditions(self):
        for task in ("成片同屏对比 两支换组 制作不同入点的样片",
                     "同屏对比 退一组 预期不符 锁定首镜 SKU候选挡住悬停",
                     "成片对比 两支同屏 逐支换组", "成片对比 退一组 焦点保留",
                     "两支同屏 前一组 步长", "同屏对比 首镜锁定 改入点",
                     "成片对比 SKU 候选 悬停卡片", "对照样片 解锁首镜 不同入点"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["fd1def68"])
                brief = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("逐支", "焦点", "解锁", "单独保存", "重新锁定", "SKU", "悬停"):
                    self.assertIn(term, brief)
                full = tr.render(rows[0], task, full=True)
                for term in ("第 3、4 版", "第 2、3 版", "第 1、2 版", "入点", "中断", "产品"):
                    self.assertIn(term, full)
        for task, expected in (("成片对比 上一镜 下一镜", "29c7197a"),
                               ("同屏对比 逐秒互动曲线", "a575403d"),
                               ("任务对照 换组", "4b93e17a"),
                               ("图片批注 换组", "e5e69349"),
                               ("填空镜 锁定首镜", "e8e84e91"),
                               ("独立验收 换组名 旧版断言", "e79f0299")):
            keys = [r.key for r in tr.rank("剪辑工作台", task)]
            self.assertEqual(keys[:1], [expected])
            self.assertNotIn("fd1def68", keys)
        self.assertNotIn("fd1def68", [r.key for r in tr.rank("达人后台", "成片对比 退一组")])

    def test_compare_shot_navigation_keeps_boundary_after_completion(self):
        for task in ("成片对比 上一镜 下一镜 切换基准", "成片对比 按分镜跳转",
                     "混剪进度 成片对比 前后跳镜", "成片库 对比 首尾镜 按钮状态",
                     "成片对比 到末镜后下一镜按钮仍可点 异步结束",
                     "成片比较 切换基准 片尾返回", "成片对比 到第一镜 上一镜",
                     "跳镜按钮 请求结束 恢复可点", "成片对比 播放时钟 切换分镜"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["29c7197a"])
                brief = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("播放时钟", "当前成片", "镜位", "进行中", "请求结束", "禁用"):
                    self.assertIn(term, brief)
                full = tr.render(rows[0], task, full=True)
                for term in ("第一镜", "第三镜", "上一镜", "下一镜", "实际画面", "切换基准",
                             "片尾返回", "失败", "混剪进度", "成片库"):
                    self.assertIn(term, full)
        for task, expected in (("原创分镜 窄屏预览 上一镜 下一镜 同排", "582cf056"),
                               ("审片进度 同帧重复保存", "640cfff8"),
                               ("双播放器 同步播放 拖到结尾", "8024a934"),
                               ("混剪进度 五版 审片按钮", "711b5390"),
                               ("离线交接 双画面 冷加载 连续拖动", "e8577829"),
                               ("成片对比 逐秒互动曲线", "a575403d"),
                               ("成片对比 投放 金额", "0bb9b005")):
            keys = [r.key for r in tr.rank("剪辑工作台", task)]
            self.assertEqual(keys[:1], [expected])
            self.assertNotIn("29c7197a", keys)
        self.assertNotIn("29c7197a", [r.key for r in tr.rank("达人后台", "成片对比 下一镜")])

    def test_segment_start_first_pen_request_survives_native_frame_arrival(self):
        for task in ("回传成片 片段起点 画笔标记 原版时码", "暂停后打开画笔在首帧落笔",
                     "片段起点标记", "成片逐帧定位 首次落笔", "回传片 第一次打开画笔",
                     "起点画笔 首次画面不可用 重试成功 原生目标帧到达",
                     "画笔 挂起解码 媒体跳转完成后才回调 时间戳", "原生目标帧 备用解码",
                     "画笔 片段起点 首次失败 重新打开", "画笔 原生回调次序 手动重试",
                     "成片画笔 九宫格辅助线 底图取样"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["c6eb0729"])
                action = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("同一画笔请求", "再释放备用解码", "隐藏", "首次落笔", "手动重试"):
                    self.assertIn(term, action)
                full = tr.render(rows[0], task, full=True)
                for term in ("版本", "用户", "播放器", "位置", "可见", "跳转完成", "时间戳",
                             "实际显示", "画笔底图", "挂起", "释放", "超时", "九宫格辅助线", "底图取样"):
                    self.assertIn(term, full)
        for task, key in (("变帧率成片 画笔停帧", "7c45fd8b"), ("审片 画笔底图 可见像素", "7c45fd8b"),
                          ("离线交接 双画面 冷加载 连续拖动", "e8577829"),
                          ("混剪批次 成片 目标帧取样", "9dbb78c5"), ("九宫格 选镜 色块", "38f5e4fe"),
                          ("选段试播 出点 停帧", "cda781e7"), ("清空笔迹 异步按钮", "640cfff8")):
            keys = [r.key for r in tr.rank("自动剪辑工具", task)]
            self.assertEqual(keys[:1], [key])
            self.assertNotIn("c6eb0729", keys)
        self.assertNotIn("c6eb0729", [r.key for r in tr.rank("达人后台", "片段起点标记")])

    def test_offline_dual_preview_checks_presented_frames(self):
        for task in ("离线交接回看 两版同步预览返修点 两边指向同一帧",
                     "离线双画面显示第51帧 冷加载或连续拖动后残留上一个镜头",
                     "离线交接回看 首版和返修版", "双画面 冷加载 实际像素",
                     "离线交接 两版成片 修订前后同步回看", "离线回看 两版成片 快速拖动 画面不同步",
                     "两版对照 快速拖动 切页返回", "同步预览 镜头边界 真实画面",
                     "双播放器 同步播放 连续拖动 返修点"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["e8577829"])
                brief = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("可解码", "连续拖动", "最后一次", "两侧", "目标时间", "实际呈现", "像素"):
                    self.assertIn(term, brief)
                full = tr.render(rows[0], task, full=True)
                for term in ("冷加载", "第 51 帧", "橙色", "蓝色", "玫红", "帧号",
                             "切页返回", "重播", "不同视口"):
                    self.assertIn(term, full)
        for task, expected in (("审片 删镜 同步比较 末帧", "8024a934"),
                               ("双播放器 同步播放", "8024a934"),
                               ("回传变帧率成片 平均帧率 定位偏移", "7c45fd8b"),
                               ("选段试播 出点 停帧", "cda781e7"),
                               ("双播放器 加载失败", "497096ef")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [expected])
                self.assertNotIn("e8577829", keys)

    def test_project_package_actions_follow_selected_task(self):
        for task in ("剪辑工程按选定范围下载分镜原片包，后台刷新后保留勾选和操作",
                     "工程取件 已完成任务主按钮仍是重试，轮询后表头全选丢失",
                     "工程下载任务 刷新后全选半选", "分镜原片包 表头半选 重试",
                     "工程取件 全选后刷新", "分镜原片包 新旧任务并存",
                     "工程下载包 表头半选 取消勾选", "原片包 历史包已失效 新任务排队",
                     "工程取件 等待时改选", "剪辑工程 选择可下载任务"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["5f49e54b"])
                brief = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("任务标识", "选择数量", "下载", "重试", "表头", "页脚", "历史"):
                    self.assertIn(term, brief)
                full = tr.render(rows[0], task, full=True)
                for term in ("半选", "全选", "取消勾选", "轮询", "改选", "重复提交",
                             "排队", "已失效", "解压", "接收人", "文件清单"):
                    self.assertIn(term, full)
        for task, expected in (("按分类补片 默认选中三行 表头未选", "abd594be"),
                               ("工程接收 下载包 分块校验 摘要", "180fc01c"),
                               ("导出记录 同一行重取", "224e6f8d"),
                               ("批选栏 全选 半选 预览返回", "bc1371d5"),
                               ("浏览器原生逐条下载 网络监听为零", "db50247a")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [expected])
                self.assertNotIn("5f49e54b", keys)

    def test_browser_download_evidence_depends_on_delivery_mode(self):
        for task, expected in (
            ("浏览器原生逐条下载 网络监听为零", ("下载事件", "来源", "建议文件名", "传输结果", "字节数", "摘要")),
            ("浏览器下载管理器 文件摘要", ("下载事件", "网络监听", "摘要")),
            ("文件夹写入 下载响应", ("脚本", "响应", "隔离目录", "实写")),
            ("逐条下载 取消重试 下载次数", ("取消", "重试", "一次", "已请求")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["db50247a"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in expected:
                    self.assertIn(term, excerpt)
        for task, key in (("下载临时路径 下载流", "81a3c4b0"),
                          ("脚本库 批量导出 默认格式", "718abd5a"),
                          ("桌面取片助手 文件校验后改选", "2dbe21e3")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("db50247a", keys)

    def test_storyboard_preview_keeps_navigation_and_timecodes_in_vertical_view(self):
        for task, expected in (
            ("原创分镜表 窄屏预览 换镜按钮分行", ("390×844", "上一镜", "下一镜", "同排", "非连续")),
            ("上一镜 下一镜 不同排", ("按钮", "顶边", "同排", "镜号")),
            ("分镜预览 自动定位 隐藏表头", ("隐藏表头", "内层滚动区", "交集")),
            ("逐秒时码 再次滚动", ("首开", "换镜后", "底边", "再次滚动")),
            ("帧按钮 内层滚动区 纵向边界", ("弹窗正文", "底部操作区", "交集", "时码")),
            ("分镜预览 收起按钮 同排", ("上一镜", "下一镜", "收起", "顶边差")),
            ("原创分镜 第一镜 切到第三镜", ("第一镜", "第三镜", "同排", "镜号")),
            ("换镜控件 顶边差", ("三个", "顶边差", "同排")),
            ("逐秒图 时间按钮 底边", ("两张", "底边", "视口", "交集")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["582cf056"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in expected:
                    self.assertIn(term, excerpt)
        for task, key in (
            ("原创分镜 拒绝放弃 继续存入", "b77776bf"),
            ("分镜表 扩展列 末列 横向溢出", "7a63c2ae"),
            ("画布列表 窄屏 台词截断", "38923eec"),
            ("多区域字幕 暂停 控制条遮挡", "b6a82e17"),
        ):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("582cf056", keys)
        self.assertNotIn("582cf056", [r.key for r in tr.rank("达人后台", "原创分镜表 换镜按钮分行")])

    def test_storyboard_columns_and_row_actions_in_narrow_containers(self):
        cases = [
            ("分镜表 扩展列 复制和移动按钮看不到", "7a63c2ae"),
            ("1366 桌面 分镜编辑表 详情页 水平滚动", "7a63c2ae"),
            ("六列编辑表 五列只读表 行操作", "7a63c2ae"),
            ("分镜合并 窄容器 扩展字段", "7a63c2ae"),
            ("手机390 表格最后一列看不全", "38923eec"),
            ("画布列表 窄屏 台词截断", "38923eec"),
            ("五版缩略图解码后检查行高", "a66e49c2"),
            ("工程窄窗口 保存按钮", "80035226"),
            ("分镜失效 输出规格", "856dce06"),
        ]
        for query, expected in cases:
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query)], [expected])

    def test_handoff_internal_review_loads_once_without_refresh(self):
        first = "交接单 首次打开 内部审片状态 只有刷新按钮"
        visible = "内部审片 原型方法 可见性函数 布尔值"
        cancel = "投放预检 内部审片 嵌套打开 异步重排 取消回退"
        for task in (first, visible, cancel, "投放预检与确认弹窗首开漏查内部审片",
                     "编导投放预检 管理员核对 版本审片", "投放确认弹窗 可见性是函数",
                     "交接单 首开内部审片时只有刷新按钮", "投放交接单 内部审片没有请求"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["6d8a12e0"])
        row, = tr.rank("自动剪辑工具", "6d8a12e0")
        for task, terms in ((first, ("编导", "管理员", "所选版本", "一次", "刷新")),
                            (visible, ("原型", "函数", "入文档", "布尔值", "无动画")),
                            (cancel, ("嵌套打开", "异步重排", "取消回退", "旧响应", "投放"))):
            with self.subTest(task=task):
                excerpt = tr.render(row, task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, key in (("五版预检 弹窗 首次零行", "3d1e0ca0"),
                          ("投放预检 命名字段 连选", "19af8fd7"),
                          ("工程归档 首次打开 文件列表", "1f925d0e"),
                          ("原片管理 首开 快速回包", "6f5c06c1"),
                          ("回传成片 投放交接 帧率", "56b6d3e0")):
            with self.subTest(task=task):
                ids = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(ids[:1], [key])
                self.assertNotIn("6d8a12e0", ids)

    def test_returned_film_handoff_uses_parser_fps_not_only_integer_fixtures(self):
        integer = "回传 MP4 25.0 帧率 交接预检被拒"
        fractional = "小数帧率 30000/1001 12.012 秒"
        invalid = "回传帧率 非法值 零 负数 非有限值"
        export = "投放准备 回传成片 版本 交接单导出"
        for task in (integer, fractional, invalid, export, "回传成片浮点帧率无法进入投放交接",
                     "成片回传 帧率 校验 有限正数", "投放准备 交接单导出 25.0",
                     "回传成片 浮点帧率 预检", "回传 MP4 投放交接", "投放交接 非整数帧率"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["56b6d3e0"])
        row, = tr.rank("自动剪辑工具", "56b6d3e0")
        reservation, = tr.rank("自动剪辑工具", "de295556")
        self.assertEqual(row.source, reservation.source)
        self.assertNotIn("帧率", "".join(reservation.checks))
        self.assertNotIn("预约", "".join(row.checks))
        for task, terms in ((integer, ("MP4", "解析", "25.0", "72 秒", "预检")),
                            (fractional, ("30000/1001", "12.012 秒", "保留", "取整")),
                            (invalid, ("零", "负数", "非有限值", "拒绝")),
                            (export, ("版本", "内部核对", "交接单导出", "不外发"))):
            with self.subTest(task=task):
                excerpt = tr.render(row, task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, key in (("成片回传 失焦 勾选", "558aa130"),
                          ("工程导出 帧误差 字幕漂移", "5bbb5a22"),
                          ("多创意准备单 退回重提 内部导出", "fd3bc102"),
                          ("预约带入 直播回放 分钟格式", "de295556"),
                          ("台词转字幕 末句超出 累计帧", "74fe11e2")):
            with self.subTest(task=task):
                ids = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(ids[:1], [key])
                self.assertNotIn("56b6d3e0", ids)

    def test_queue_cancel_targets_only_verified_pending_rows(self):
        for task in ("摄像 混合队列 指定文件 暂停续传和取消 返回检查", "混合上传队列 逐行取消指定文件",
                     "混合队列 行内取消按钮 短文字定位超时 可访问名含文件名", "上传队列 单条取消",
                     "传输队列 逐条取消", "上传 行内取消 文件名", "混合队列 指定文件 续传",
                     "传输队列 指定文件 暂停 续传 取消", "混合队列 收回待传项 保留已入库"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["460c67a0"])
                brief = tr.render(rows[0], task).split("验收摘录")[0]
                for word in ("业务标识", "目标行", "完整文件名", "可访问名称", "待传项", "已入库", "新批次"):
                    self.assertIn(word, brief)
                full = tr.render(rows[0], task, full=True)
                for word in ("暂停", "续传", "取消", "错文件", "行数", "重进", "其他行"):
                    self.assertIn(word, full)
        for task, key in (("传输队列 逐条暂停 完整文件名", "7c4151fe"), ("上传批次 取消", "a388673b"),
                          ("上传队列 跨页定位 回执刷新失败", "b445abfc"),
                          ("多文件上传 关掉弹窗继续传", "f71a2085"), ("传输队列 未完成数量", "7fc35934")):
            rows = tr.rank("剪辑工作台", task)
            self.assertEqual([r.key for r in rows[:1]], [key])
            self.assertNotIn("460c67a0", [r.key for r in rows])
        self.assertNotIn("460c67a0", [r.key for r in tr.rank("达人后台", "上传队列 单条取消")])

    def test_next_upload_batch_reuse_settings(self):
        for task in ("摄像 沿用上传配置 继续传下一批", "上传设置沿用 提醒与留言只用于本次",
                     "勾选沿用后直接上传成功仍跳到素材库 下一批设置超时", "上传 沿用设置",
                     "前台直接上传 沿用复选框", "上传第一批 留在上传页", "上传 提醒对象 留言",
                     "下一批上传 文案 说明", "连续上传 沿用配置", "直接上传 沿用后回素材库"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["9e998d6e"])
                brief = tr.render(rows[0], task).split("验收摘录")[0]
                for word in ("明确勾选", "可沿用字段", "留在上传页", "素材库", "文案", "说明", "提醒对象", "留言"):
                    self.assertIn(word, brief)
                full = tr.render(rows[0], task, full=True)
                for word in ("复选框", "第一批", "第二批", "未勾选", "两位查看者", "任务", "无可沿用字段"):
                    self.assertIn(word, full)
        for task, key in (("多文件上传，关掉弹窗继续传", "f71a2085"),
                          ("桌面助手 续传 混合批次", "8fd25b3c"), ("上传模板 取消 重开", "95af58c5"),
                          ("原片设置 两级分类", "490b1f80"), ("上传设置 文件名匹配 拍摄日期", "220e8f13"),
                          ("脚本 手动保存 连续创建新稿", "75bdc490")):
            rows = tr.rank("剪辑工作台", task)
            self.assertEqual([r.key for r in rows[:1]], [key])
            self.assertNotIn("9e998d6e", [r.key for r in rows])
        self.assertNotIn("9e998d6e", [r.key for r in tr.rank("达人后台", "上传 沿用配置 下一批")])

    def test_shared_preset_entry_and_site_settings(self):
        for task in ("三岗位 验收预设分享 使用 停止分享 删除 恢复隔离配置", "标签筛选 预设定向分享与应用",
                     "预设分享 点到视频分类 缺少文件名匹配选项 拍摄日期必填", "分享预设 排除后停止分享",
                     "上传设置 文件名匹配 拍摄日期", "标签筛选误开视频分类", "筛选预设 分享给剪辑",
                     "停止分享预设 旧窗口失效", "预设 停止分享 删除"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["220e8f13"])
                brief = tr.render(rows[0], task).split("验收摘录")[0]
                for word in ("标签筛选", "专有入口", "弹窗标题", "文件名匹配", "拍摄日期", "当前站点", "可选", "必填"):
                    self.assertIn(word, brief)
                full = tr.render(rows[0], task, full=True)
                for word in ("视频分类", "定向", "应用", "排除", "停止分享", "旧窗口", "删除", "恢复"):
                    self.assertIn(word, full)
        for task, key in (("团队标签 视频分类", "9dd80a18"), ("文件名匹配 回执", "7d82afae"),
                          ("拍摄日期 批量设置", "53a0915f"), ("个人标签 筛选预设 标签名称", "ff3f7bd1"),
                          ("筛选预设 地址条件 路由参数", "65d88e06"), ("分享清单链接", "a24f075f")):
            rows = tr.rank("剪辑工作台", task)
            self.assertEqual([r.key for r in rows[:1]], [key])
            self.assertNotIn("220e8f13", [r.key for r in rows])
        self.assertNotIn("220e8f13", [r.key for r in tr.rank("达人后台", "预设分享 使用 停止分享 删除")])

    def test_script_continue_after_saved_route(self):
        for task in ("脚本手动保存后按三种模式连续创建新稿", "保存脚本后继续新建 未保存脚本",
                     "脚本保存成功 续建零次 回调时路由仍是临时编号", "脚本 保存并新建", "脚本 续建",
                     "保存回调 路由未匹配", "保存后续建 分类读取", "脚本 保存后继续新建 配置 正文 全部"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["75bdc490"])
                brief = tr.render(rows[0], task).split("验收摘录")[0]
                for word in ("保存成功", "编号", "同一对象", "分类读取", "身份", "路由", "修改状态", "未保存"):
                    self.assertIn(word, brief)
                full = tr.render(rows[0], task, full=True)
                for word in ("配置", "正文", "全部", "临时编号", "先回调", "取消", "校验失败", "离开页面", "原稿"):
                    self.assertIn(word, full)
        for task, key in (("继续新建 配置 正文 全部", "581ee124"), ("脚本复制 保留产品和 SKU", "581ee124"),
                          ("清单分享链接 目标路由就绪", "a24f075f"), ("窄窗口 手动保存 按钮裁切", "80035226"),
                          ("脚本库 预填 SKU 失焦后换选再复制脚本", "b9c9ce37")):
            rows = tr.rank("剪辑工作台", task)
            self.assertEqual([r.key for r in rows[:1]], [key])
            self.assertNotIn("75bdc490", [r.key for r in rows])
        self.assertNotIn("75bdc490", [r.key for r in tr.rank("达人后台", "脚本 保存并新建")])

    def test_single_slot_confirmation_in_top_dialog(self):
        for task in ("管理员 仅停用一场 取消 确认 恢复", "预约排期 单场停用和恢复",
                     "停用场次 页脚样式 定位确认按钮 是 超时", "排期 停用 确认", "单场禁用 确认按钮 恢复",
                     "最上层弹框 确认按钮", "停用一场", "ERPNext 多层弹窗 页脚样式 确认按钮"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["fae48fc8"])
                brief = tr.render(rows[0], task).split("验收摘录")[0]
                for word in ("最上层", "按钮角色", "精确", "可访问名称", "“是”", "“否”", "清理", "回读"):
                    self.assertIn(word, brief)
                full = tr.render(rows[0], task, full=True)
                for word in ("相邻场次", "其他日期", "零写入", "各写一次", "页脚样式", "超时"):
                    self.assertIn(word, full)
        for task, key in (("单场禁用 恢复", "5fa0be36"), ("多层弹窗 焦点", "a9ca4424"),
                          ("视频整理 清空 原生确认 按钮样式类", "f0a68559"),
                          ("预约 身份 路由", "8db5b878"), ("预约 同一请求 并发重试", "620747e5"),
                          ("混剪验收 素材编号顺序 时间线写死 确认按钮样式定位超时", "5245087d")):
            rows = tr.rank("剪辑工作台", task)
            self.assertEqual([r.key for r in rows[:1]], [key])
            self.assertNotIn("fae48fc8", [r.key for r in rows])
        self.assertNotIn("fae48fc8", [r.key for r in tr.rank("达人后台", "管理员 仅停用一场")])

    def test_booking_role_and_dialog_preconditions(self):
        for task in ("按岗位实际权限和页面动作独立验收预约功能", "预约 编导 摄像 剪辑 机位可见范围",
                     "预约 编导 查机位空列表 断言中断", "预约 机位授权范围 受限机位 获准场地",
                     "按日预约进入当天队列 切换和返回", "预约队列 周选择器",
                     "转入预约队列 仍检查按日弹窗的周选择器", "预约队列 返回按日预约 切换周和日期",
                     "编导受限机位不可见 摄像和剪辑可查指定机位"):
            with self.subTest(task=task):
                rows = tr.rank("自动剪辑工具", task, limit=1)
                self.assertEqual([r.key for r in rows], ["00cd5728"])
                action = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("实际授权", "应可见", "应不可见", "按日弹窗", "预约队列", "周选择器"):
                    self.assertIn(term, action)
                full = tr.render(rows[0], task, full=True)
                for term in ("编导", "摄像", "剪辑", "受限机位", "获准场地", "当前弹窗", "返回",
                             "中断", "截图", "权限", "退出"):
                    self.assertIn(term, full)
        for task, key in (("编导 摄像 双身份抢同机位", "5fa0be36"), ("按日预约 切换周和日期", "d1a2f247"),
                          ("预约页面 身份 路由", "8db5b878"), ("原创分镜 机位建议 主体", "1b7a0df3"),
                          ("预约冲突", "8454e710"), ("预约 同一请求 并发重试", "620747e5")):
            keys = [r.key for r in tr.rank("剪辑工作台", task)]
            self.assertEqual(keys[:1], [key])
            self.assertNotIn("00cd5728", keys)
        self.assertNotIn("00cd5728", [r.key for r in tr.rank("达人后台", "预约队列 周选择器")])

    def test_booking_calendar_week_button_boundary(self):
        for task in ("按日预约 切换周和日期", "预约日历 上周和下周 日期范围",
                     "预约日历 跳到可用末日", "按日预约 切周 旧按钮迟到",
                     "预约日历 末端 下周按钮回调后重新启用", "预约 下周按钮 异步错序 重试",
                     "预约 切换日期 旧结果", "预约日历 日期切换", "预约 日历末端 禁用断言失败",
                     "预约 切周 旧按钮 异步按钮 finally", "预约日历 下一周 重试"):
            with self.subTest(task=task):
                rows = tr.rank("自动剪辑工具", task, limit=1)
                self.assertEqual([r.key for r in rows], ["d1a2f247"])
                action = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("成组", "日期目标", "旧按钮", "离开文档", "回调结束", "下周", "禁用"):
                    self.assertIn(term, action)
                full = tr.render(rows[0], task, full=True)
                for term in ("服务端", "末日", "上周", "当前按钮", "迟到", "重试", "顺序", "越界", "写入"):
                    self.assertIn(term, full)
        for task, key in (("成片对比 上一镜 下一镜", "29c7197a"), ("异步按钮 历史栈", "640cfff8"),
                          ("预约 异步错序", "8db5b878"), ("按日预约 站点日期 跨日", "5fa0be36"),
                          ("预约 同一请求 并发重试", "620747e5"), ("单场停用 恢复 确认", "fae48fc8")):
            keys = [r.key for r in tr.rank("剪辑工作台", task)]
            self.assertEqual(keys[:1], [key])
            self.assertNotIn("d1a2f247", keys)
        self.assertNotIn("d1a2f247", [r.key for r in tr.rank("达人后台", "预约日历 下周按钮")])

    def test_booking_dialog_dependencies_and_date_drilldown(self):
        for task in ("预约页面 新增身份与路由检查", "预约前端 读取当前人中止 离线对话框缺身份和路由",
                     "预约控制器 当前人", "预约页面 路径 日期栏", "预约 同一场 重复点击",
                     "业务日期下钻 同名文字 点到图表刻度 没有明细请求", "业务报表 按日期下钻明细",
                     "日期按钮 图表刻度", "表格和图表 同名日期 明细请求", "业务页 日期下钻"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["8db5b878"])
                brief = tr.render(rows[0], task).split("验收摘录")[0]
                for word in ("候选构建前", "当前人", "路由", "日期栏", "前后端", "操作区", "按钮角色", "明细请求", "返回数据"):
                    self.assertIn(word, brief)
                full = tr.render(rows[0], task, full=True)
                for word in ("真实控制器", "异步错序", "同一场", "重复点击", "图表刻度", "同名"):
                    self.assertIn(word, full)
        for task, key in (("按日预约 站点时区", "5fa0be36"), ("预约 同一请求 并发重试", "620747e5"),
                          ("预约轮次 Esc 重开", "7dc56c0b"), ("预约详情 预约列表 未声明变量", "4e504fe0"),
                          ("创作分析 通用下载按钮", "c9b4cfc9"), ("评论规则 选词行", "8db1f2d8")):
            rows = tr.rank("剪辑工作台", task)
            self.assertEqual([r.key for r in rows[:1]], [key])
            self.assertNotIn("8db5b878", [r.key for r in rows])
        self.assertNotIn("8db5b878", [r.key for r in tr.rank("达人后台", "业务日期下钻 图表刻度")])

    def test_comparison_xlsx_sparse_columns_and_capture_names(self):
        for task in ("两组对照 核对页面 CSV Excel 原值 截图", "两组对照 XLSX 空单元格 读取错列 截图标签被拒",
                     "个人和临时组对照 CSV Excel 回读", "工作表 中间空列 末尾空列", "XLSX 单元格坐标",
                     "两组对照 截图标签", "中文标题 截图标签被拒", "Excel 空单元格 数值前移",
                     "两组对照 页面和工作表原值", "XLSX 物理顺序"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["4dbdf8d1"])
                brief = tr.render(rows[0], task).split("验收摘录")[0]
                for word in ("坐标", "中间", "末尾", "空值", "零", "负数", "截图标签", "取证器"):
                    self.assertIn(word, brief)
                full = tr.render(rows[0], task, full=True)
                for word in ("CSV", "页面", "物理顺序", "英文", "原始", "解析"):
                    self.assertIn(word, full)
        for task, key in (("创作分析 两组对照 通用下载按钮", "c9b4cfc9"),
                          ("截图标签 渲染已排队", "81a3c4b0"), ("工作表 XML 金额", "a18bccbe"),
                          ("岗位核对表 追加截图", "2d739707"), ("脚本库 批量导出 Excel", "718abd5a"),
                          ("报表导入 选择文件 CSV", "e7479f9f")):
            rows = tr.rank("剪辑工作台", task)
            self.assertEqual([r.key for r in rows[:1]], [key])
            self.assertNotIn("4dbdf8d1", [r.key for r in rows])
        self.assertNotIn("4dbdf8d1", [r.key for r in tr.rank("达人后台", "两组对照 XLSX 空单元格")])

    def test_creative_analysis_download_fixture(self):
        for task in ("创作分析 两组对照 沿用通用下载按钮", "创作分析 通用导出组件",
                     "创作分析 独立界面测试 下载控件方法未定义 只保留搜索组件",
                     "两组对照 下载按钮", "创作分析 两组同出文件", "下载控件 方法未定义",
                     "创作分析 改选丢弃 导出恢复"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["c9b4cfc9"])
                brief = tr.render(rows[0], task).split("验收摘录")[0]
                for word in ("替换", "真实下载", "模拟按钮", "候选", "既有交互"):
                    self.assertIn(word, brief)
                full = tr.render(rows[0], task, full=True)
                for word in ("两处", "搜索", "改选", "丢弃", "恢复", "同一文件"):
                    self.assertIn(word, full)
        for task, key in (("分镜核对 复制文案 入口", "c631a535"), ("通用回放 创作分析 账户指标目录", "83ec3385"),
                          ("个人对照 按日导出", "822d907e"), ("上传页 公共按钮", "799b36d9")):
            rows = tr.rank("剪辑工作台", task)
            self.assertEqual([r.key for r in rows[:1]], [key])
            self.assertNotIn("c9b4cfc9", [r.key for r in rows])

    def test_comparison_allowed_field_keys(self):
        for task in ("个人 分组 临时组 主对照和带教对照 输入校验", "带教对照 允许字段 集合减字典 键视图 类型错误",
                     "临时组对照 输入", "创作分析 对照字段校验", "主对照 允许字段",
                     "分组对照 未知字段", "主对照 带教对照", "集合减字典"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["328b2ad9"])
                brief = tr.render(rows[0], task).split("验收摘录")[0]
                for word in ("键视图", "合法", "取数", "未知字段", "空值", "不完整组合"):
                    self.assertIn(word, brief)
                full = tr.render(rows[0], task, full=True)
                for word in ("个人", "分组", "临时组", "主对照", "带教对照", "类型错误"):
                    self.assertIn(word, full)
        for task, key in (("个人对照 日期 空选", "822d907e"), ("成员对照 岗位", "1c93cce6"),
                          ("团队模板 返回对象", "4e34b804"), ("创作分析 两组对照 下载", "c9b4cfc9")):
            rows = tr.rank("剪辑工作台", task)
            self.assertEqual([r.key for r in rows[:1]], [key])
            self.assertNotIn("328b2ad9", [r.key for r in rows])

    def test_advertiser_directory_initial_platform(self):
        for task in ("账户目录 广告主明细 跨页选择 切换平台", "账户目录 首开 下拉未就绪 空平台请求",
                     "广告主明细 切换平台", "账户目录 只看已选", "账户目录 跨页勾选", "广告主明细 跨页选择",
                     "账户多选 空平台请求", "广告账户目录 下拉初始化", "账户目录和广告主明细用同一弹窗"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["628f18a5"])
                brief = tr.render(rows[0], task).split("验收摘录")[0]
                for word in ("账户目录", "广告主明细", "初始平台", "空平台", "清空旧选择"):
                    self.assertIn(word, brief)
                full = tr.render(rows[0], task, full=True)
                for word in ("慢初始化", "一次", "快速切换", "两页", "只看已选", "关闭返回", "搜索词"):
                    self.assertIn(word, full)
        for task, key in (("广告主明细 新增转化末列", "8f023ccf"), ("账户多选 输入后首击", "4b1d8f00"),
                          ("站内选片交接 管理菜单 空方向", "c38f0ed8"), ("平台核对 自动聚焦", "822d907e")):
            rows = tr.rank("剪辑工作台", task)
            self.assertEqual([r.key for r in rows[:1]], [key])
            self.assertNotIn("628f18a5", [r.key for r in rows])

    def test_sortable_metric_headers_keep_business_labels_separate(self):
        for task in ("账户指标列加入排序按钮 复验推广登记和恢复", "广告账户指标排序 按钮列名 无障碍操作名",
                     "账户报表 常用列名 默认排序 无障碍操作名", "给共享表头加排序箭头 回归旧用例",
                     "推广登记 账户指标 列名完全匹配 排序箭头 断言中断", "旧用例 整列表头文字多了排序图标",
                     "账户指标列 排序箭头 常用列名断言失败", "推广登记和恢复 常用列名"):
            with self.subTest(task=task):
                rows = tr.rank("自动剪辑工具", task, limit=1)
                self.assertEqual([r.key for r in rows], ["7616a9b4"])
                action = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("旧用例", "列名", "默认排序", "箭头", "无障碍操作名", "最右列", "业务值"):
                    self.assertIn(term, action)
                full = tr.render(rows[0], task, full=True)
                for term in ("推广登记", "恢复", "筛选", "导出", "清除", "临时设置", "写入", "中断"):
                    self.assertIn(term, full)
        for task, key in (("广告账户和平台报表按指标排序", "83ec3385"), ("账户报表 排序", "83ec3385"),
                          ("通用回放 创作分析 账户指标目录", "83ec3385"), ("广告主明细 最右列", "8f023ccf"),
                          ("标签组 补贴排序", "9dc9a730"), ("账户分析 优惠视图 末列", "f1305f85")):
            keys = [r.key for r in tr.rank("剪辑工作台", task)]
            self.assertEqual(keys[:1], [key])
            self.assertNotIn("7616a9b4", keys)
        self.assertNotIn("7616a9b4", [r.key for r in tr.rank("达人后台", "推广登记 常用列名")])

    def test_account_report_metric_dependencies(self):
        for task in ("广告账户和平台报表按指标排序", "账户报表 排序", "平台报表 指标排序",
                     "通用回放 模块导入 账户指标目录 创作分析 隔离测试失败", "回放模块 指标目录",
                     "创作对象 回放 账户排序", "广告账户 指标排序", "平台日报 按指标排序"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["83ec3385"])
                brief = tr.render(rows[0], task).split("验收摘录")[0]
                for word in ("导入", "账户报表排序", "指标目录", "精简环境", "创作分析", "其他报表导出"):
                    self.assertIn(word, brief)
                full = tr.render(rows[0], task, full=True)
                for word in ("独立进程", "平台报表", "调用次数", "跳过"):
                    self.assertIn(word, full)
        for task, key in (("引用校验 按需导入 同源时长", "071e39cb"),
                          ("标签组 补贴 排序", "9dc9a730"), ("平台日报 作者 转化", "9fe8acdc")):
            rows = tr.rank("剪辑工作台", task)
            self.assertEqual([r.key for r in rows[:1]], [key])
            self.assertNotIn("83ec3385", [r.key for r in rows])

    def test_tag_analysis_product_sku_restore(self):
        for task in ("标签分析 按商品和规格筛选并导出", "标签分析 按产品过滤 SKU",
                     "标签分析 SKU 并行回填 未匹配", "标签分析 商品和 SKU 并行回填 规格框为空 查询正常",
                     "标签分析 按规格导出", "标签分析 商品筛选", "标签分析 产品回填",
                     "标签分析 重绘后可见选值", "标签分析 换规格 子报表返回"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["1421ace0"])
                brief = tr.render(rows[0], task).split("验收摘录")[0]
                for word in ("父产品", "恢复 SKU", "重绘", "可见选值", "查询", "导出"):
                    self.assertIn(word, brief)
                full = tr.render(rows[0], task, full=True)
                for word in ("未匹配", "换产品", "空结果", "四个分栏", "子报表", "返回"):
                    self.assertIn(word, full)
        for task, key in (("标签分析 日报 多个长标签 导出", "545daa70"),
                          ("标签分析 双栏图例", "77ecf826"), ("标签分析 补贴 排序", "9dc9a730"),
                          ("参考片登记 返回修改 SKU", "b31e40e6"), ("视频发布 两级分类", "490b1f80"),
                          ("直接衍生 商品筛选 失败重试", "ebe76810")):
            keys = [r.key for r in tr.rank("剪辑工作台", task)]
            self.assertEqual(keys[:1], [key])
            self.assertNotIn("1421ace0", keys)
        self.assertNotIn("1421ace0", [r.key for r in tr.rank("达人后台", "标签分析 按商品和规格筛选")])

    def test_direct_derivation_focus_and_product_filter_retry(self):
        for task in ("直接衍生分析 归因期 商品筛选", "直接衍生 商品筛选 失败重试",
                     "衍生分析 弹窗 归因期 首屏", "衍生分析 直接进入", "商品筛选 失败重试 窗口状态检查",
                     "直接衍生 归因期候选遮住汇总 商品筛选重试 漏传窗口状态检查", "归因期候选 自动展开 汇总"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["ebe76810"])
                brief = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("直接进入", "自动聚焦", "截图", "商品筛选", "重试", "窗口状态检查", "清除筛选"):
                    self.assertIn(term, brief)
                full = tr.render(rows[0], task, full=True)
                for term in ("1366", "未操作", "汇总", "新建", "重开", "取消", "旧条件", "运行版本"):
                    self.assertIn(term, full)
        for task, key in (("平台核对 自动聚焦 候选遮挡", "822d907e"), ("首页 跨库搜索 失败重试", "8ed60461"),
                          ("成片回传 工程候选 取消", "4fcb7b8d"), ("标签分析 归因期 Tab 日历遮挡", "9dc9a730"),
                          ("准备单 按账户分配 衍生版本", "1b839541"), ("台词输入 抢焦点", "7979ae83")):
            keys = [r.key for r in tr.rank("剪辑工作台", task)]
            self.assertEqual(keys[:1], [key])
            self.assertNotIn("ebe76810", keys)
        self.assertNotIn("ebe76810", [r.key for r in tr.rank("达人后台", "直接衍生 商品筛选 重试")])

    def test_reference_duration_import_is_only_needed_by_duration_requests(self):
        for task in ("引用分析 增加同源时长", "引用校验 时长模块 审片定位", "本地引用分析 保留审片 关键帧定位",
                     "同源时长", "审片精简环境 时长模块", "引用校验 按需导入",
                     "引用校验 无条件导入时长模块 审片精简环境 关键帧定位导入失败"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["071e39cb"])
                brief = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("调用方", "同源时长", "按需", "精简环境", "审片", "时间轴", "打包前"):
                    self.assertIn(term, brief)
                full = tr.render(rows[0], task, full=True)
                for term in ("独立进程", "未加载", "关键帧定位", "未测", "完整回归", "缺少"):
                    self.assertIn(term, full)
        for task, key in (("音频引用 历史工程", "68d3bdcd"), ("协作消息 脚本状态", "f4c63ac3"),
                          ("分镜视频 直达脚本库", "fef8094a"), ("回传 变帧率 审片", "7c45fd8b"),
                          ("共用指标定义 原模块别名", "8fbaad03"), ("窗口测试 依赖清单", "c631a535")):
            keys = [r.key for r in tr.rank("剪辑工作台", task)]
            self.assertEqual(keys[:1], [key])
            self.assertNotIn("071e39cb", keys)
        self.assertNotIn("071e39cb", [r.key for r in tr.rank("达人后台", "引用分析 同源时长")])

    def test_comment_rule_candidate_runs_ui_and_server_checks(self):
        for task in ("评论规则 增加选词行 试算 取消 返回", "评论规则 选词 试算",
                     "评论规则 扩展字段 界面和服务端回归", "评论规则 取消 返回",
                     "评论规则 选词行 测试控件缺少父级查找方法 试算前中断",
                     "选词行 父级查找", "平台评论规则 选词", "评论规则 登记时间 来源"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["8db1f2d8"])
                brief = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("候选", "构建前", "界面", "服务端", "测试控件", "引用"):
                    self.assertIn(term, brief)
                full = tr.render(rows[0], task, full=True)
                for term in ("登记时间", "来源", "试算", "取消", "返回", "失效", "未测", "原断言", "浏览器"):
                    self.assertIn(term, full)
        for task, key in (("评论词云 点词", "a5051403"), ("评论面板 筛选", "a253b2e9"),
                          ("交付规则 按库搜索", "a8ce3315"), ("上传页 公共按钮 VM测试", "799b36d9"),
                          ("分镜核对组件 增加入口", "c631a535")):
            keys = [r.key for r in tr.rank("剪辑工作台", task)]
            self.assertEqual(keys[:1], [key])
            self.assertNotIn("8db1f2d8", keys)
        self.assertNotIn("8db1f2d8", [r.key for r in tr.rank("达人后台", "评论规则 选词 试算")])

    def test_storyboard_color_reset_and_print_evidence(self):
        for task in ("分镜格式 取消 还原和保存 独立核对打印交付", "分镜文字清除字色底色 还原 保存",
                     "编导 分镜清除颜色 两个下拉默认还显示旧颜色", "分镜格式 清除预览仍显示字色和底色",
                     "脚本标色 清除字色与底色", "脚本打印 交付 PDF", "脚本打印 临时文档 站点截图器停止",
                     "分镜打印交付", "打印稿 PDF 文件回读"):
            with self.subTest(task=task):
                rows = tr.rank("自动剪辑工具", task, limit=1)
                self.assertEqual([r.key for r in rows], ["c0f183f4"])
                action = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("字色", "底色", "写入", "读回", "即时预览", "取消", "保存重开", "截图范围", "PDF"):
                    self.assertIn(term, action)
                full = tr.render(rows[0], task, full=True)
                for term in ("还原", "选中片段", "未选", "临时文档", "隔离打印稿", "文件", "内容"):
                    self.assertIn(term, full)
        for task, key in (("脚本标色 调高 摄像分镜核对", "ba85d9e3"),
                          ("润色弹窗 相邻分镜预览", "f165e547"),
                          ("两组对照 截图标签", "4dbdf8d1"),
                          ("脚本库 批量导出 默认格式", "718abd5a")):
            keys = [r.key for r in tr.rank("剪辑工作台", task)]
            self.assertEqual(keys[:1], [key])
            self.assertNotIn("c0f183f4", keys)
        self.assertNotIn("c0f183f4", [r.key for r in tr.rank("达人后台", "脚本打印")])

    def test_script_styling_checks_camera_loader_and_style_only_exports(self):
        for task in ("脚本标色 调高 摄像分镜核对 表格交付", "编导脚本设置行高", "分镜标色",
                     "脚本导出 仅含格式", "脚本表格导出 只有样式 无扩展列",
                     "分镜组件 摄像任务测试 漏加载 脚本导出只有样式 空行数组",
                     "摄像任务 独立加载分镜组件", "脚本调高 只有样式 无扩展列 摄像任务漏加载分镜组件"):
            with self.subTest(task=task):
                rows = tr.rank("自动剪辑工具", task, limit=1)
                self.assertEqual([r.key for r in rows], ["ba85d9e3"])
                action = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("独立加载", "摄像任务", "无附加数据", "仅样式", "样式加扩展列", "回读"):
                    self.assertIn(term, action)
                full = tr.render(rows[0], task, full=True)
                for term in ("基础字段", "空数组", "镜号", "行高", "保存", "浏览器", "全量", "图文位置", "打印页数"):
                    self.assertIn(term, full)
        for task, key in (("分镜核对组件 增加文案复制入口", "c631a535"),
                          ("分镜表 扩展列 末列 横向溢出", "7a63c2ae"),
                          ("脚本库 批量导出 默认格式", "718abd5a"),
                          ("五版缩略图解码后检查行高", "a66e49c2")):
            keys = [r.key for r in tr.rank("剪辑工作台", task)]
            self.assertEqual(keys[:1], [key])
            self.assertNotIn("ba85d9e3", keys)
        self.assertNotIn("ba85d9e3", [r.key for r in tr.rank("达人后台", "脚本标色")])

    def test_storyboard_component_reaches_every_window_test_loader(self):
        for task in ("分镜核对组件 增加文案复制入口", "分镜核对组件 增加入口", "分镜核对 复制文案",
                     "分镜文案复制 点位编辑 互动分析", "点位编辑 文案复制", "互动分析 文案复制",
                     "旧窗口测试 增加组件依赖 脚本加载顺序", "窗口测试 依赖清单",
                     "分镜核对 文案复制方法未加载 旧窗口测试 表格未绘制"):
            with self.subTest(task=task):
                rows = tr.rank("自动剪辑工具", task, limit=1)
                self.assertEqual([r.key for r in rows], ["c631a535"])
                brief = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("点位编辑", "互动分析", "真实组件", "加载顺序", "原断言"):
                    self.assertIn(term, brief)
                full = tr.render(rows[0], task, full=True)
                for term in ("模块清单", "文案复制", "表格", "未测", "新候选", "全量", "独立浏览器"):
                    self.assertIn(term, full)
        for task, key in (("上传页 公共按钮 VM测试", "799b36d9"), ("按函数抽取 衍生任务", "ed633518"),
                          ("分镜视频 直达脚本库", "fef8094a"), ("分镜互动 筛选 Esc", "7dc56c0b"),
                          ("窄屏 表格 末列", "38923eec"), ("桌面上传 独立脚本", "fd80b727")):
            keys = [r.key for r in tr.rank("剪辑工作台", task)]
            self.assertEqual(keys[:1], [key])
            self.assertNotIn("c631a535", keys)
        self.assertNotIn("c631a535", [r.key for r in tr.rank("达人后台", "分镜核对组件 增加入口")])

    def test_version_allocation_shows_account_name_and_number_at_each_step(self):
        for task in ("衍生版本 按账户分配 进入准备单", "分配结果 准备单 账户名称 视频版本",
                     "双账户 准备单 预检 列表 详情", "准备单概览 只有长编号 缺少账户名称 版本预填",
                     "分配本地衍生版本 按账户核对", "准备单 账户名", "准备单 长编号",
                     "准备单 分配结果", "按账号分配衍生版本", "准备单 账号名称"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["1b839541"])
                brief = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("账户名称", "编号", "视频版本", "分配结果", "预检", "列表", "详情", "可见"):
                    self.assertIn(term, brief)
                full = tr.render(rows[0], task, full=True)
                for term in ("双账户", "接口", "预填", "截图", "临时授权", "外部", "未测"):
                    self.assertIn(term, full)
        for task, key in (("准备单 额度停用", "2a8c189e"), ("多创意准备单 退回后重开", "fd3bc102"),
                          ("账户详情 首查", "4937cdd0"), ("样品登记 工作组显示内部编号", "c5c150d1"),
                          ("投放预检 分配", "19af8fd7"), ("上传批次 加入合集 固定产品", "dfe53c72")):
            keys = [r.key for r in tr.rank("剪辑工作台", task)]
            self.assertEqual(keys[:1], [key])
            self.assertNotIn("1b839541", keys)
        self.assertNotIn("1b839541", [r.key for r in tr.rank("达人后台", "准备单 账户名称")])

    def test_returned_creative_mode_is_distinct_from_quota_and_script_copy(self):
        restored = "多创意准备单 退回后重开 变成单创意"
        exported = "投放准备单 两条成片 改额重提 内部导出"
        for query in (restored, exported, "多创意退回变单创意", "准备单 退回 重开",
                      "多创意交接 重提", "修改金额 多创意 另一角色 导出",
                      "准备单 退回后显示默认值", "准备单 退回重新打开", "仅改金额 保留所选成片",
                      "投放准备单 回填 任务类型", "准备单 仅改金额", "单创意 多创意 默认值"):
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query, limit=1)], ["fd3bc102"])
        for query, expected in (("准备单 额度停用 重开", "2a8c189e"),
                                ("退回单 额度停用 重提", "2a8c189e"),
                                ("准备单 退回 重开 额度停用", "2a8c189e"),
                                ("多创意准备单 额度停用 重提", "2a8c189e"),
                                ("模型设置 节点额度", "2a8c189e"),
                                ("联动字段初始化 复制脚本 SKU", "581ee124")):
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query, limit=1)], [expected])
        rows = tr.rank("剪辑工作台", "fd3bc102")
        self.assertEqual(len(rows), 1)
        reopen = tr.render(rows[0], restored).split("验收摘录")[-1]
        for word in ("延迟回调", "快照", "多创意"):
            self.assertIn(word, reopen)
        export = tr.render(rows[0], exported).split("验收摘录")[-1]
        for word in ("改额重提", "另一角色", "内部导出"):
            self.assertIn(word, export)
        self.assertIn("内部导出", tr.render(rows[0], "准备单 只改金额").split("验收摘录")[-1])

    def test_unverified_speech_stays_separate_from_timing_after_edits(self):
        merged = "合并镜头 存疑台词 策略命中"
        versions = "口播 部分确认 另存新版本 编导 剪辑"
        consumers = "未校对口播 转脚本 工程字幕 画布"
        denied = "口播选段核对 旧版 撤销授权 取消"
        for task in (merged, versions, consumers, denied, "低置信口播合并后可能未经核对进入策略和字幕",
                     "口播 部分确认 另存新版本 画布", "低置信度台词 合并", "口播拆分 改字 人工核对",
                     "拆解台词 来源 版本 校对状态", "初版存疑时段 文字",
                     "未核对的口播 转脚本", "未核对台词 复用到策略"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["4faacec0"])
        row, = tr.rank("自动剪辑工具", "4faacec0")
        for task, terms in ((merged, ("两句", "合并", "策略命中", "0", "时码")),
                            (versions, ("编导", "剪辑", "第二版", "第三版", "未发布", "原版")),
                            (consumers, ("策略", "脚本", "工程字幕", "画布", "未核对", "已核对")),
                            (denied, ("旧版", "撤销授权", "取消", "摄像"))):
            with self.subTest(task=task):
                excerpt = tr.render(row, task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, key in (("口播校时 固定字幕 跟随口播", "d71e1f74"),
                          ("字幕校对 按句试听", "7651a704"),
                          ("分镜勾选发布 画布 工程", "f1292e6e"),
                          ("画布历史 采用旧版 台词断句", "acfad795"),
                          ("分镜口播 模型 重复整稿", "07b06a2b"),
                          ("台词转字幕 累计帧", "74fe11e2")):
            with self.subTest(task=task):
                ids = [r.key for r in tr.rank("自动剪辑工具", task)]
                self.assertEqual(ids[:1], [key])
                self.assertNotIn("4faacec0", ids)

    def test_published_selection_reaches_both_timing_consumers(self):
        gap = "参考片拆解 三镜只发布首尾两镜 画布和剪辑工程仍读三镜"
        original = "发布选段 回看完整原版 原始时码"
        for query in (gap, original, "勾选分镜发布 只用所选节奏", "只发布第1和第3镜",
                      "参考片分段 勾选发布 复用节奏", "分镜发布后画布仍读全部行",
                      "参考片拆解 勾选片段 仅发布首尾两镜", "只发布第 1、3 镜",
                      "选择部分分镜 下游工程", "画布和剪辑工程 只提取时间", "工程分配前 选段时长"):
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query, limit=1)], ["f1292e6e"])
        for query, expected in (("摄像 分镜授权 只看第1、3镜", "e3ac5142"),
                                ("参考片分段 只改动作", "590ac973"),
                                ("画布历史 采用旧版", "acfad795"),
                                ("重新选段 拖动出点", "be45bd08"),
                                ("只发布第二版分镜模板", "e1566fdb"),
                                ("团队模板 分镜 发布复制", "e1566fdb")):
            self.assertEqual([r.key for r in tr.rank("剪辑工作台", query)], [expected])
        rows = tr.rank("剪辑工作台", "f1292e6e")
        self.assertEqual(len(rows), 1)
        selected = tr.render(rows[0], gap).split("验收摘录")[-1]
        for word in ("画布实际输入", "工程分配前", "第 1、3 镜", "6 秒"):
            self.assertIn(word, selected)
        history = tr.render(rows[0], original).split("验收摘录")[-1]
        self.assertIn("原始时码", history)
        self.assertIn("第 2 镜", history)

    def test_script_form_title_and_assigned_shots_are_role_specific(self):
        title = "脚本表单 1366 窄屏标题只剩首字 菜单"
        camera = "摄像接单 指派分镜 不可用媒体列 旧授权"
        for task in (title, camera, "给脚本表单加入口", "脚本表单 增加按钮", "脚本标题只剩首字",
                     "脚本表单 窄屏 稿名只剩一个字", "脚本表单 保存按钮 窄屏",
                     "给脚本表单加个操作", "摄像接单 分镜 空列", "脚本表单 窄屏保存按钮挤掉稿名",
                     "摄像 接单 拍摄要求 媒体占位", "分镜授权 摄像 看旧版", "指派分镜 权限 原始快照"):
            with self.subTest(task=task):
                hits = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in hits], ["e3ac5142"])
        for task, expected in (("工程窄窗口 保存按钮", "80035226"),
                               ("分镜表 扩展列 末列 横向溢出", "7a63c2ae"),
                               ("脚本表单 分镜模板", "e1566fdb"),
                               ("脚本传阅 旧授权", "e7e0db27")):
            self.assertEqual([r.key for r in tr.rank("剪辑工作台", task)], [expected])
        self.assertEqual(tr.rank("剪辑工作台", "脚本标题只改错别字"), [])
        hits = tr.rank("剪辑工作台", "e3ac5142")
        self.assertEqual(len(hits), 1)
        layout = tr.render(hits[0], title).split("验收摘录")[-1]
        for word in ("1366", "1920", "稿名", "保存", "菜单"):
            self.assertIn(word, layout)
        assigned = tr.render(hits[0], camera).split("验收摘录")[-1]
        for word in ("第 1、3 镜", "第 2 镜", "媒体列", "旧授权"):
            self.assertIn(word, assigned)

    def test_shared_list_link_waits_for_route_before_verifying_once(self):
        cold = "清单分享链接 冷开只见普通素材库"
        revoked = "清单链接 撤销后不可用"
        stale = "分享链接 切换会话 超时丢弃"
        for task in (cold, revoked, stale, "选片分享链接 路由就绪前丢失",
                     "跨页带参 跳转 核验请求为零", "收件人打开链接只见普通列表",
                     "分享清单链接 素材库 缓存重入", "分享选片 清单链接 冷开 路由就绪 核验",
                     "选片交接 清单直链 素材库路由未就绪"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["a24f075f"])
        row, = tr.rank("自动剪辑工具", "a24f075f")
        for task, terms in ((cold, ("冷开", "四次", "核验一次", "请求")),
                            (revoked, ("指定原片", "撤销", "不可用", "普通素材库")),
                            (stale, ("切换会话", "超时", "丢弃", "迟到"))):
            with self.subTest(task=task):
                excerpt = tr.render(row, task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, key in (("选片交接 菜单和直链 首次查询", "c38f0ed8"),
                          ("受限直链 地址栏 角色导航", "7541a93f"),
                          ("直达素材库 冷启动 列表刷新", "54381aaa")):
            with self.subTest(task=task):
                matches = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(matches[:1], [key])
                self.assertNotIn("a24f075f", matches)
        self.assertEqual(tr.rank("剪辑工作台", "只查看分享链接文案"), [])

    def test_handoff_menu_initial_request_and_direct_link(self):
        cases = [
            ("站内选片交接 管理菜单 方向为空", "c38f0ed8"),
            ("选片交接 旧链接 撤销 另存", "c38f0ed8"),
            ("选片交接 菜单和直链 首次查询", "c38f0ed8"),
            ("接收方从菜单查阅 交接方向", "c38f0ed8"),
            ("弹窗异步默认值 首次查询 重复请求", "c38f0ed8"),
            ("跨库搜索 图片方向", "495dc290"),
            ("平台核对 首次查询", "4f34cc16"),
            ("角色导航 菜单权限 受限直链", "7541a93f"),
            ("重复查询 脚本关联", "ea55a500"),
            ("任务集 脚本成片交付 负责人验收", "325cf947"),
        ]
        for query, expected in cases:
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query)], [expected])

    def test_circulation_expiry_separates_body_and_inbox_timers(self):
        for task in ("脚本传阅到期后返回收件列表，保留意见",
                     "传阅截止后正文已隐藏，收件箱仍有旧行",
                     "传阅截止后保留反馈，返回标题筛选",
                     "定时查收 到期 发给我的 已查看", "传阅 请求往返 真实时钟"):
            with self.subTest(task=task):
                row = tr.rank("剪辑工作台", task, limit=1)[0]
                self.assertEqual(row.key, "75ea3d98")
                output = tr.render(row, task)
                for term in ("请求往返", "请求开始", "收到响应", "剩余有效期", "最早", "收起正文",
                             "未提交意见", "最晚", "复查收件列表", "不能再提交", "标题筛选", "过期行"):
                    self.assertIn(term, output)
                if "真实时钟" in task:
                    self.assertIn("有效行", output)
                if "已查看" in task:
                    self.assertIn("名单总数", output)
        for task, expected in (("脚本传阅 空收件箱", "e7e0db27"),
                               ("脚本传阅 跨区 站点时钟", "49514b8b"),
                               ("分镜 撤销任务 返回", "1f0094a1")):
            with self.subTest(task=task):
                self.assertEqual(tr.rank("剪辑工作台", task, limit=1)[0].key, expected)

    def test_distribution_dates_follow_the_actual_tab_order(self):
        for task in ("编导给脚本分发增加定时开放和截止时间",
                     "核对分发 按 Tab 日历挡住核对按钮",
                     "脚本传阅 立即开放 切回定时开放"):
            with self.subTest(task=task):
                row = tr.rank("自动剪辑工具", task, limit=1)[0]
                self.assertEqual(row.key, "6a5a05f3")
                output = tr.render(row, task)
                for term in ("开放时间排在截止时间之前", "立即开放", "Tab", "焦点",
                             "日历", "按钮中心命中", "直接单击", "返回修改", "重新确认", "不能先点标题"):
                    self.assertIn(term, output)
        for task, expected in (("第三方视频 日报 日历", "d2856af3"),
                               ("标签组 归因期 Tab", "9dc9a730"),
                               ("脚本传阅 到期 收件列表", "75ea3d98")):
            with self.subTest(task=task):
                self.assertEqual(tr.rank("剪辑工作台", task, limit=1)[0].key, expected)

    def test_script_distribution_and_published_list(self):
        cases = [
            ("脚本传阅 分发设置 空收件箱", "e7e0db27"),
            ("按版本传阅脚本 授权时段", "e7e0db27"),
            ("脚本分发 空列表 首次查询", "e7e0db27"),
            ("分发历史 首次打开 轮次值 417 改稿收权", "e7e0db27"),
            ("分发历史 首次查询 轮次", "e7e0db27"),
            ("两轮分发 改稿后收权", "e7e0db27"),
            ("脚本库 发布成功 正式稿不显示 同条件缓存", "e7e0db27"),
            ("脚本库 发布后 列表刷新", "e7e0db27"),
            ("团队模板 空列表 重置", "2d724fc7"),
            ("模板发布 列表查询 返回对象", "4e34b804"),
            ("脚本库 预填 SKU 失焦后换选再复制脚本", "b9c9ce37"),
            ("素材库冷启动 列表刷新", "54381aaa"),
            ("同一脚本 两人改稿 版本冲突", "0cc85901"),
        ]
        for query, expected in cases:
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query)], [expected])

    def test_template_search_uses_same_fields_within_each_views_scope(self):
        for task in ("编导从模板广场按节点名搜索，收藏后再复用",
                     "收藏页按节点名查不到模板，广场搜索正常",
                     "内置模板支持忽略大小写和空格，切换视图找回同一项",
                     "我的收藏 去空格小写词查不到内置模板",
                     "剪辑检索、收藏和复用内置模板", "工作流模板 收藏筛选",
                     "模板复用弹框 按商品节点搜索", "模板广场 收藏 切换视图"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["dab3781e"])
                action = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("只命中节点名", "模板名", "原词", "广场", "收藏页", "复用弹框", "同一模板",
                             "去空格的小写词", "已存记录", "日期", "规格"):
                    self.assertIn(term, action)
                full = tr.render(rows[0], task, full=True)
                for term in ("无命中", "取消收藏", "未收藏", "切换视图"):
                    self.assertIn(term, full)
        for task, expected in (("团队模板 分镜扩展列 复制", "e1566fdb"),
                               ("团队模板 空列表 重置", "2d724fc7"),
                               ("个人作品 搜索后首击收藏", "33cb20c0")):
            self.assertEqual(tr.rank("剪辑工作台", task, limit=1)[0].key, expected)
        self.assertNotIn("dab3781e", [r.key for r in tr.rank("复刻台", "模板广场 节点名 收藏")])
        self.assertNotIn("dab3781e", [r.key for r in tr.rank("剪辑工作台", "已存记录按日期和规格筛选")])

    def test_template_snapshot_preserves_storyboard_fields_by_version(self):
        cases = [
            ("团队模板 分镜扩展列 复制后丢失", "e1566fdb"),
            ("分镜自定义模板 旧版快照 同正文不同列值", "e1566fdb"),
            ("源稿改版 模板预览 旧副本保持原值", "e1566fdb"),
            ("团队脚本模板 预览 复制 分镜丢失", "e1566fdb"),
            ("旧模板 源脚本版本 规格 正文 回读分镜", "e1566fdb"),
            ("分镜表 扩展列 复制和移动按钮看不到", "7a63c2ae"),
            ("团队模板 空列表 重置", "2d724fc7"),
            ("模板发布 列表查询 返回对象", "4e34b804"),
            ("脚本复制 保留产品和 SKU", "581ee124"),
        ]
        for query, expected in cases:
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query)], [expected])

    def test_filter_preset_route_replaces_existing_address_conditions(self):
        for task in ("切换含产品和 SKU 的预设，刷新后保持",
                     "从另一片名应用含产品和 SKU 的个人预设",
                     "素材库 应用筛选预设 旧片名 地址条件优先于路由参数",
                     "原片名 产品 SKU 个人筛选 应用后刷新",
                     "从已有结果切换含产品预设",
                     "跨产品复用筛选预设 刷新后恢复"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["65d88e06"])
                action = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("非空", "地址条件", "路由参数", "原片名", "产品", "SKU",
                             "预设按钮", "实际查询", "刷新"):
                    self.assertIn(term, action)
                full = tr.render(rows[0], task, full=True)
                for term in ("3 条", "1 条", "团队星标", "已有布局", "跨产品", "适用状态"):
                    self.assertIn(term, full)
        for task, expected in (("筛选预设 重登后换片名", "2b50f22b"),
                               ("选好产品直接打开个人筛选，保留产品和关键词", "7618dba9"),
                               ("团队星标返回普通库 入口筛选", "4ebf7ac1"),
                               ("筛选预设 个人标签 名称", "ff3f7bd1"),
                               ("测试样品 镜头预设", "21aec1c2")):
            with self.subTest(task=task):
                self.assertEqual(tr.rank("剪辑工作台", task, limit=1)[0].key, expected)

    def test_personal_filter_first_open_after_product_selection(self):
        for task in ("选好产品直接打开个人筛选，保留产品和关键词",
                     "选择产品后打开个人筛选",
                     "图片库 选好产品直接打开个人筛选预设",
                     "图片库 个人筛选 产品同值失焦重复查库 首次不更新列表",
                     "商用图片 产品切换 个人筛选预设",
                     "个人筛选 首开 输入名称 预设不变",
                     "产品关联框 直接点个人筛选 按钮重建"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["7618dba9"])
                action = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("产品", "去空格", "关键词", "同值失焦", "手动刷新", "直接点",
                             "个人筛选", "原按钮", "首次", "预设"):
                    self.assertIn(term, action)
                full = tr.render(rows[0], task, full=True)
                for term in ("不点空白", "请求次数", "29", "1 条", "5、0、5", "商用图片"):
                    self.assertIn(term, full)
        for task, expected in (("个人筛选 取消命名后再保存", "95af58c5"),
                               ("选产品后个人筛选 取消命名后再保存", "95af58c5"),
                               ("筛选预设 重登后换片名", "2b50f22b"),
                               ("清除产品 保留关键词", "7863a694"),
                               ("成片登记 关联框 失焦 勾选消失", "558aa130"),
                               ("个人标签 筛选预设 标签名称", "ff3f7bd1")):
            with self.subTest(task=task):
                self.assertEqual(tr.rank("剪辑工作台", task, limit=1)[0].key, expected)

    def test_image_registration_keeps_explicit_example_selection_on_same_sku_blur(self):
        for task, expected in (
            ("共用图片登记 规格失焦 公开示例 勾选丢失", ("直接", "同值", "一次", "确认框", "示例提示")),
            ("图片登记 示例勾选被清空", ("首次勾选", "查询", "示例提示")),
            ("SKU 同值失焦 首次勾选", ("同值", "首次勾选", "一次")),
            ("图片登记 换用途 清空重选", ("用途", "清空", "默认关闭")),
            ("公开示例 清空重选", ("清空重选", "默认关闭")),
            ("公开示例 失焦", ("首次勾选", "示例提示")),
            ("图片登记 旧请求延迟返回", ("旧请求", "延迟返回", "当前")),
            ("公开示例 取消不写入 确认参数", ("取消", "写入参数", "规格", "回读")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["005f1a6a"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in expected:
                    self.assertIn(term, excerpt)
        for task, key in (("成片登记 工程关联框 失焦 首次勾选消失", "558aa130"),
                          ("分镜 换规格 慢请求", "67aae2ab"),
                          ("参考示例 撤回 重复提示", "10b4c2d4"),
                          ("企业图 缩略图", "d2dbe58f"),
                          ("企业图片登记标识", "d2dbe58f"),
                          ("复制脚本 沿用产品与SKU", "581ee124"),
                          ("投放账户 失焦 核对结果消失", "32103b0c")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("005f1a6a", keys)
        self.assertNotIn("005f1a6a", [r.key for r in tr.rank("复刻台", "共用图片登记 公开示例")])

    def test_link_revalidation_keeps_first_check_result_and_missing_account_hint(self):
        direct = "选中使用人后直接点核对"
        missing = "投放账户漏选 提示消失"
        changed = "原片核对 处理中换对象 日期变化 迟到响应"
        cancelled = "使用人核对 取消后响应返回"
        for query in (direct, missing, changed, cancelled, "投放账户 首次请求成功但结果消失",
                      "关联框 失焦 校验 旧结果", "同值重验 核对结果被清空",
                      "选择原片后直接核对 第二次点击才显示", "选原片直接点核对",
                      "关联框 同值校验 核对结果被清空", "投放账户 选择后点击核对", "投放账户 结果消失"):
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query, limit=1)], ["32103b0c"])
        for query, expected in (("成片登记 工程关联框 失焦 首次勾选消失", "558aa130"),
                                ("新建工程 脚本关联失焦 重复查询", "ea55a500"),
                                ("投放账户 授权增量", "8f71c0ec")):
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("自动剪辑工具", query)], [expected])
        rows = tr.rank("自动剪辑工具", "32103b0c")
        self.assertEqual(len(rows), 1)
        for query, terms in ((direct, ("只点一次", "失焦", "表格")),
                             (missing, ("漏选", "提示", "补选")),
                             (changed, ("换对象", "日期", "迟到")),
                             (cancelled, ("取消", "旧响应"))):
            with self.subTest(query=query):
                excerpt = tr.render(rows[0], query).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)

    def test_filter_dialog_late_blur_keeps_first_results_not_stale_requests(self):
        first = "准备记录 键入账户直接点筛选 首查零行"
        changed = "原生筛选弹窗 执行中切换条件"
        export = "准备记录 混选 导出"
        for task in (first, changed, export, "准备记录首查零行", "账户输入后直接点击筛选 失焦清空结果",
                     "原生筛选弹窗 先失焦再点击", "输入账户 直接点筛选", "准备记录 失焦后结果消失"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["32103b0c"])
        row, = tr.rank("自动剪辑工具", "32103b0c")
        for task, terms in ((first, ("直接点筛选", "先失焦", "三行", "标识")),
                            (changed, ("执行中切换条件", "旧响应", "新条件")),
                            (export, ("两种格式", "两条", "混选"))):
            with self.subTest(task=task):
                excerpt = tr.render(row, task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        self.assertEqual([r.key for r in tr.rank("自动剪辑工具", "账户多选 输入后直接点击第一条")],
                         ["4b1d8f00"])

    def test_ledger_preview_survives_same_value_notifications_after_success(self):
        fast = "流水登记快速核对后，晚到的同值通知清除预览"
        changed = "资金流水 改金额再改回 重新核对"
        pending = "流水登记 请求尚未结束 同值回调 旧响应"
        cancel = "流水登记 取消确认 保存请求"
        for task in (fast, changed, pending, cancel, "资金流水 输入金额 直接点核对 预览消失",
                     "同值通知 预检成功 按钮回到核对", "改金额再改回 预检失效",
                     "流水登记 首次请求成功 结果消失", "登记流水 两类账户预览",
                     "模拟资金流水 预检", "流水核对 延迟通知"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["708b51f1"])
        row, = tr.rank("自动剪辑工具", "708b51f1")
        previous, = tr.rank("自动剪辑工具", "32103b0c")
        self.assertEqual(row.source, previous.source)
        self.assertNotIn("流水登记", "".join(previous.checks))
        for unrelated in ("发布流水线 核对构建目标", "检查流水线预检结果"):
            self.assertNotIn("708b51f1", [r.key for r in tr.rank("剪辑工作台", unrelated)])
        for task, terms in ((fast, ("立即点击", "Tab", "停顿", "一次成功", "两类账户", "同值通知")),
                            (changed, ("改金额", "改回", "重新核对")),
                            (pending, ("请求尚未结束", "同值回调", "旧响应")),
                            (cancel, ("取消", "保存请求", "明确确认"))):
            with self.subTest(task=task):
                excerpt = tr.render(row, task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, key in (("登记表单 失焦重绑 核对按钮 首次请求为零", "c4eb34f2"),
                          ("选原片 点核对 同值重验", "32103b0c"),
                          ("准备记录 直接筛选 失焦", "32103b0c"),
                          ("多创意准备单 改金额 重提", "fd3bc102"),
                          ("上传日期设置 勾选被延迟搜索清除", "53a0915f")):
            with self.subTest(task=task):
                matches = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(matches[:1], [key])
                self.assertNotIn("708b51f1", matches)

    def test_search_blur_preserves_first_click_on_filtered_row(self):
        direct = "账户多选 输入后直接点击第一条"
        retry = "账户多选 取消重进 换词选第二条"
        clear = "任务统计 没有任务 清除"
        for task in (direct, retry, clear, "任务统计对象 搜索后第一次点选无效",
                     "输入后点不选 失焦刷新", "搜索后首击不选 失焦重绘", "搜索 input change 同词刷新",
                     "账户多选 首次点击无效", "多选 搜索后第一次点击没反应"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["4b1d8f00"])
        for task, expected in (("成片登记 工程关联框 失焦 首次勾选消失", "558aa130"),
                               ("投放账户 失焦 核对结果消失", "32103b0c"),
                               ("多选 候选层遮住预检按钮", "19af8fd7")):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("自动剪辑工具", task)], [expected])
        row, = tr.rank("自动剪辑工具", "4b1d8f00")
        for task, terms in ((direct, ("不按 Tab", "按下", "抬起", "未重绘", "首击即选中")),
                            (retry, ("原选择", "第二条", "总数", "实际查询")),
                            (clear, ("空结果", "清除", "恢复"))):
            with self.subTest(task=task):
                excerpt = tr.render(row, task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)

    def test_upload_date_debounce_cannot_reset_new_category_selection(self):
        rapid = "上传日期设置 输入关键词后立刻选末级品类 勾选产品"
        cancel = "批量设置拍摄日期 剪辑日期 预览取消 版本不变"
        alone = "防抖搜索 只输入关键词 没有后续查询"
        for task in (rapid, cancel, alone, "上传日期 先搜产品再选末级品类",
                     "上传日期设置中残留的搜索请求清除了用户刚选中的产品",
                     "输入关键词 立刻切换品类 延迟搜索", "搜索防抖 分级筛选 重复查询 清空勾选",
                     "防抖搜索 选品类 同一条件重复查询", "品类联动 产品勾选被重置"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["53a0915f"])
        row, = tr.rank("自动剪辑工具", "53a0915f")
        for task, terms in ((rapid, ("末级品类", "勾选", "选填", "防抖", "只查一次")),
                            ("输入关键词 立刻切换品类 延迟搜索", ("末级品类", "只查一次", "选填")),
                            ("搜索防抖 分级筛选 重复查询 清空勾选", ("末级品类", "只查一次", "勾选")),
                            (cancel, ("拍摄日期", "剪辑日期", "预览", "取消", "版本")),
                            (alone, ("只输入关键词", "没有后续查询", "正常"))):
            with self.subTest(task=task):
                excerpt = tr.render(row, task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, key in (("搜索后直接点选 失焦重绘", "4b1d8f00"),
                          ("脚本库 改词 未点筛选 旧勾选 导出", "bb09fafc"),
                          ("清除产品筛选 保留关键词", "7863a694"),
                          ("原片管理 新增范围 两级品类", "6f5c06c1")):
            with self.subTest(task=task):
                hits = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(hits[:1], [key])
                self.assertNotIn("53a0915f", hits)

    def test_mobile_work_search_first_click_writes_and_upload_label_fits(self):
        direct = "移动工作台 作品搜索后第一次点收藏没反应"
        reopen = "个人作品 收藏重开 取消收藏"
        label = "作品页 窄屏上传按钮截字"
        for task in (direct, reopen, label, "个人作品 搜索后直接收藏", "作品页 标题失焦 首次点击丢失",
                     "作品搜索后点收藏 同值失焦", "输入标题 直接点结果写入",
                     "移动工作台 搜索作品 直接收藏", "个人作品 搜索后第一次点收藏",
                     "移动端上传 28像素 文字宽度57像素", "窄屏 上传按钮 文字边界"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["33cb20c0"])
        row, = tr.rank("自动剪辑工具", "33cb20c0")
        for task, terms in ((direct, ("不按 Tab", "失焦", "重查", "一次收藏写入", "作品标识")),
                            ("个人作品 搜索后直接收藏", ("不按 Tab", "一次收藏写入")),
                            (reopen, ("摄像", "剪辑", "编导", "重开", "取消收藏", "回读")),
                            (label, ("上传按钮", "文字边界", "内容区", "图标"))):
            with self.subTest(task=task):
                excerpt = tr.render(row, task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, key in (("任务统计对象 搜索后第一次点选", "4b1d8f00"),
                          ("准备记录 失焦 首批结果", "32103b0c"),
                          ("窄窗口 保存按钮", "80035226"),
                          ("手机 纯图标 返回按钮", "a9ca4424"),
                          ("上传 暂停按钮点不动", "6016f0b2"),
                          ("参考片 重新登记 旧收藏", "f6ca4017")):
            with self.subTest(task=task):
                matches = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(matches[:1], [key])
                self.assertNotIn("33cb20c0", matches)

    def test_video_category_prefill_on_reopening_is_not_a_parent_change(self):
        for task in ("视频发布返回修改时保留两级分类", "给作品编辑和筛选加上一级分类和二级分类联动",
                     "原片设置 两级分类", "成片回传 二级分类", "视频发布 两级分类 返回修改 重开筛选"):
            with self.subTest(task=task):
                row = tr.rank("剪辑工作台", task, limit=1)[0]
                self.assertEqual(row.key, "490b1f80")
                output = tr.render(row, task)
                for term in ("一级默认值", "同值", "换一级", "实际选中值"):
                    self.assertIn(term, output)
        for task, target in (("参考片登记返回修改时保留商品、SKU 和文件", "b31e40e6"),
                             ("原片管理新增范围时沿用产品页两级品类", "6f5c06c1")):
            keys = [r.key for r in tr.rank("剪辑工作台", task)]
            self.assertEqual(keys[:1], [target])
            self.assertNotIn("490b1f80", keys)
        self.assertNotIn("490b1f80", [r.key for r in tr.rank("达人后台", "视频发布 两级分类")])

    def test_category_return_page_and_receipt_scope(self):
        for task, terms in (
            ("第三方登记 预览回退 两级分类", ("预览回退", "二级", "取消")),
            ("成片回传 换文件 分类", ("换文件", "一级未变", "二级")),
            ("验收上传后返回页面和本次登记回执", ("首次入库", "素材库", "普通列表", "类型框")),
            ("上传后返回页 当批回执 普通列表 类型框", ("登记回执", "定位超时", "隔离文件")),
        ):
            with self.subTest(task=task):
                row = tr.rank("剪辑工作台", task, limit=1)[0]
                self.assertEqual(row.key, "490b1f80")
                check = tr.render(row, task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, check)
        self.assertEqual(tr.rank("剪辑工作台", "登记回执 整理本批 单镜头素材")[0].key, "9c78b60c")
        self.assertFalse(tr.rank("剪辑工作台", "只读核对普通列表标题文案"))

    def test_reference_registration_delays_parent_on_return(self):
        for task, terms in (
            ("参考片登记 返回修改 SKU 丢失", ("890 毫秒", "文件", "二次预检", "产品级")),
            ("参考片登记 产品校验延后 SKU 被清空", ("890 毫秒", "二次预检", "文件")),
            ("参考片 返回 SKU", ("原控件", "二次预检")),
            ("产品晚回填 SKU 二次预检", ("晚于", "SKU", "入参", "重开")),
            ("商品 SKU 返回修改 保留文件", ("原控件", "文件", "二次预检", "取消")),
            ("参考片登记 主动换产品 清空旧规格", ("B", "A1", "清空", "B1", "旧响应")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["b31e40e6"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, key in (("复制脚本 沿用产品与SKU", "581ee124"),
                          ("共用图片登记 规格失焦 公开示例", "005f1a6a"),
                          ("多创意准备单 退回重提", "fd3bc102"),
                          ("参考片 撤销登记 同秒重新登记", "f6ca4017")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("b31e40e6", keys)
        for project, task in (("达人后台", "参考片登记 返回修改 SKU 丢失"), ("剪辑工作台", "只读查看参考片登记范围")):
            self.assertNotIn("b31e40e6", [r.key for r in tr.rank(project, task)])

    def test_reference_dialog_initial_state_and_cleanup_are_independent(self):
        for task, terms in (
            ("参考片登记 is_visible 首次进入", ("继承方法", "布尔真", "关闭后重开")),
            ("参考片登记 复用弹窗 布尔真", ("is_visible", "实例初态", "首次进入")),
            ("参考片登记 取消退出 延迟校验 401", ("请求完成事件", "稳定期", "网络异常", "零登记", "零交付")),
            ("参考片登记 关联校验 清退前", ("请求完成事件", "取消", "未完成", "退出")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["b31e40e6"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, key in (("投放预检 内部审片 原型方法", "6d8a12e0"),
                          ("成片图片视图 退出 401", "c38aa04a"),
                          ("临时工作组 清退 默认队列", "45d98302")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("b31e40e6", keys)

    def test_script_copy_preserves_sku_on_initial_load(self):
        cases = [
            ("沿用产品与 SKU 继续新建脚本", "581ee124"),
            ("复制脚本 仅复制正文 产品切换 SKU 被清空", "581ee124"),
            ("脚本复用 初始化后SKU为空", "581ee124"),
            ("复制脚本时保留产品和规格", "581ee124"),
            ("继续新建 配置 正文 全部", "581ee124"),
            ("脚本复制 保留产品和 SKU", "581ee124"),
            ("脚本库 预填 SKU 失焦后换选再复制脚本", "b9c9ce37"),
            ("新建工程 脚本关联失焦 重复查询", "ea55a500"),
        ]
        for query, expected in cases:
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query)], [expected])

    def test_resource_detail_actions_outlive_the_list_request(self):
        for task, expected in (
            ("音频详情 取消交付后重选本人任务", ("已入库", "不重复上传", "重开", "任务选择器", "取消交付")),
            ("资源详情 请求标记清空 按钮点不动", ("加载函数返回", "请求标记", "稳定显示", "点击")),
            ("图片上传 任务选择器 关闭后重开", ("图片", "任务选择器", "重开")),
            ("音频上传后 从资源详情再选任务", ("音频", "本人任务", "不重复上传")),
            ("异步列表 详情加载完成前 切换资源", ("完成前", "切换资源", "旧响应")),
            ("资源详情 关闭后旧响应 弹出任务选择器", ("关闭", "旧响应", "选择器", "不再弹出")),
            ("资源详情 选任务 切换账号 版本与授权", ("账号", "页面", "服务端", "版本", "授权")),
            ("资源详情 关联任务 预检响应 关闭窗口 迟到", ("预检响应", "本次操作", "不再弹出", "不得自动提交")),
            ("音频发布一次 取消交付 详情交同一版本", ("版本标识", "一件", "发布人", "发布一次")),
            ("音频详情 交同版 发布人核对一件", ("同一版本", "一件", "发布人")),
            ("窄屏重开音频详情 交同一版本", ("窄屏", "同一版本", "版本标识")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([row.key for row in rows], ["b79291ae"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in expected:
                    self.assertIn(term, excerpt)
        for task, key in (("收起上传 从传输队列返回交付", "325cf947"),
                          ("图片音频关联任务 全新隔离数据", "e79f0299"),
                          ("任务上传 指定 SKU 入库后交付候选为零", "325cf947"),
                          ("成片详情首次打开没有工程文件列表请求", "1f925d0e"),
                          ("分镜再创作 慢请求 换规格", "67aae2ab"),
                          ("图片详情 标签按钮 间距", "1df7fca0")):
            with self.subTest(task=task):
                keys = [row.key for row in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("b79291ae", keys)
        self.assertNotIn("b79291ae", [row.key for row in tr.rank("达人后台", "音频详情 重选本人任务")])

    def test_task_assignee_refresh_preserves_assignment_intent(self):
        for task in ("编导指定成员，修改需求类型后批量发单，支持公开领取和明确指派",
                     "发单 换任务类型 刷新责任人候选后原成员被清空，变成公开领取",
                     "批量复制 责任人资格", "单发 改成图片选用 保留剪辑指派",
                     "跨岗换类型 责任人重选", "批量发单 指定成员",
                     "脚本派发 必须指定成员", "发单 刷新候选 保留责任人"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["ab1b1bf6"])
                action = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("空值", "成员标识", "仍合格", "重选", "公开领取", "脚本派发",
                             "必须指定成员"):
                    self.assertIn(term, action)
                full = tr.render(rows[0], task, full=True)
                for term in ("单发", "批量复制", "候选顺序", "跨岗", "主动清空",
                             "取消", "提交", "实际收件人"):
                    self.assertIn(term, full)
        for task, expected in (("批量发单 首个截止时间 跨时区", "49514b8b"),
                               ("原片 指定成员 开放按钮", "757c527c"),
                               ("新建任务集 默认本人负责", "1b741b36"),
                               ("无任务集 改派 调整 独立任务", "325cf947"),
                               ("周期发单详情重复展示同一要求", "12b4f1bd")):
            with self.subTest(task=task):
                self.assertEqual(tr.rank("剪辑工作台", task, limit=1)[0].key, expected)
        self.assertNotIn("ab1b1bf6", [r.key for r in tr.rank("达人后台", "发单 指定成员 公开领取")])

    def test_task_upload_and_delivery_are_distinct_from_queue_progress(self):
        cases = [
            ("无任务集 改派 调整 独立任务", "325cf947"),
            ("分组任务 调整改派", "325cf947"),
            ("不关联任务 直接入库", "325cf947"),
            ("任务上传 指定 SKU 入库后交付候选为零", "325cf947"),
            ("收起上传 从传输队列返回交付", "325cf947"),
            ("任务集 脚本成片交付 负责人验收", "325cf947"),
            ("跨会话重新关联原片 交付", "325cf947"),
            ("传输队列快捷键 回到任务交付", "325cf947"),
            ("单条改派 取消改派 给我的 接单", "325cf947"),
            ("接收方重登 给我的 接单", "325cf947"),
            ("同页签 传输队列 本批交付 筛选保留选择", "325cf947"),
            ("原片交付 少于三条 清空搜索不丢选择", "325cf947"),
            ("批量上传 三条文件 部分失败", "f71a2085"),
            ("重登 传输队列 未完成数量", "7fc35934"),
            ("收起上传 查看整批进度", "f71a2085"),
            ("传输队列 未完成数量", "7fc35934"),
            ("批量适用SKU 跨品牌", "de3dbc77"),
        ]
        for query, expected in cases:
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query)], [expected])

    def test_task_group_reference_action_on_first_open_with_default_owner(self):
        for query, terms in (
            ("任务集 本人负责 创建并选参考片", ("不切换", "实际点击")),
            ("默认负责人 首开 按钮不可见", ("可见矩形", "本人")),
            ("任务集 切换负责人 切回本人 关闭重开", ("切回本人", "关闭重开")),
            ("新建任务集 取消选片", ("创建前取消", "创建后取消选片", "关联")),
            ("选择器 默认值延迟写入 无首个变更通知", ("组件桩", "延迟写入", "首个变更通知")),
            ("任务集 显式清空负责人 改回本人", ("显式清空", "不能代选", "改回本人")),
            ("创建并选参考片 放弃关联 返回", ("实际播放", "放弃关联", "返回")),
        ):
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("自动剪辑工具", query, limit=1)], ["1b741b36"])
                row, = tr.rank("剪辑工作台", "1b741b36")
                excerpt = tr.render(row, query).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for query, key in (("任务集 脚本交付 原片交付", "325cf947"),
                           ("负责人变更核对 关闭重开", "e3789805"),
                           ("回收站 还原按钮 重新勾选", "6cba8125")):
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query)], [key])

    def test_scheduled_task_checks_visible_occurrences_of_inherited_requirements(self):
        for query, terms in (
            ("周期发单详情重复展示同一要求", ("出现次数", "一次", "截图")),
            ("周期发布 任务集说明 任务说明 相同", ("首尾空白", "换行")),
            ("父级继承 子项重填 详情重复", ("出现次数", "一次")),
            ("任务集说明 任务说明不同 顺序", ("顺序", "分别", "数量")),
            ("组说明 任务说明 单独填写 空值", ("仅填", "两项都空")),
            ("周期发单 窄屏 要求显示两次", ("390", "截图")),
            ("摄像 任务详情 相邻两行同文", ("截图", "出现次数")),
        ):
            with self.subTest(query=query):
                rows = tr.rank("剪辑工作台", query, limit=1)
                self.assertEqual([r.key for r in rows], ["12b4f1bd"])
                excerpt = tr.render(rows[0], query).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for query, key in (("任务集 本人负责 创建并选参考片", "1b741b36"),
                           ("任务集 追加参考 脚本反查", "50ca6f27"),
                           ("任务集 原片交付", "325cf947"),
                           ("任务报表 末列 短按钮", "8f023ccf")):
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("自动剪辑工具", query, limit=1)], [key])

    def test_script_task_lookup_covers_all_writes_and_counts_visible_tasks_once(self):
        sources = "脚本反查任务 仅交付脚本 仅指定给剪辑"
        unique = "主参考和指定剪辑 同一任务 去重 解除指定"
        rights = "脚本关联任务 办理人权限 降权 数量和详情"
        version = "脚本改版 反查任务 保留当时版本"
        for task in (sources, unique, rights, version, "从脚本反查任务 漏掉交付和指定剪辑",
                     "脚本交付 只看剪辑指定的任务", "脚本库查关联任务", "任务集 追加参考 脚本反查",
                     "从脚本查任务", "脚本关联的任务少了", "脚本查不到交付任务",
                     "脚本反向查询任务", "脚本只交付没引用 查不到任务",
                     "交付的脚本查不到任务", "剪辑交接设置 指定稿件 查不到任务"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["50ca6f27"])
        row, = tr.rank("自动剪辑工具", "50ca6f27")
        for task, terms in ((sources, ("单一来源", "仅交付脚本", "仅指定给剪辑", "四")),
                            (unique, ("同一任务", "去重", "解除", "保留")),
                            (rights, ("权限", "剪辑", "摄像", "数量", "详情", "降权")),
                            (version, ("改版", "当时版本", "撤销"))):
            with self.subTest(task=task):
                excerpt = tr.render(row, task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, key in (("任务集 脚本交付 原片交付", "325cf947"),
                          ("成片回传 原片勾选 反查后台引用", "558aa130"),
                          ("脚本传阅 改稿后收权", "e7e0db27"),
                          ("脚本表单 指派分镜 分镜授权", "e3ac5142")):
            with self.subTest(task=task):
                matches = [r.key for r in tr.rank("自动剪辑工具", task)]
                self.assertEqual(matches[:1], [key])
                self.assertNotIn("50ca6f27", matches)

    def test_batch_cancel_feedback_distinguishes_pending_failure_and_actual_removal(self):
        pending = "批量上传 确认取消后仍显示待发布"
        success = "99张图片 上传后取消检查正式库"
        actions = "上传批次 移除中 保存中 重复点击"
        failure = "上传批次 取消失败 恢复操作"
        for task in (pending, success, actions, failure, "上传完成 取消中 取消失败 暂存入库",
                     "批次取消 固定等待 队列", "上传取消 显示绿色待发布",
                     "异步写操作 固定等待 取消完成", "取消上传 暂存内容误入库",
                     "批量上传 移除中 按钮锁定", "上传完成 确认取消 100张"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["a388673b"])
        row, = tr.rank("自动剪辑工具", "a388673b")
        for task, terms in ((pending, ("待发布", "取消中", "标题", "按钮")),
                            (success, ("99", "100", "关闭", "队列", "正式库")),
                            (actions, ("移除中", "保存中", "重复点击", "写入")),
                            (failure, ("取消失败", "恢复操作", "回读"))):
            with self.subTest(task=task):
                excerpt = tr.render(row, task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, key in (("批量上传 暂停按钮点不动", "6016f0b2"),
                          ("批量上传 预检失败 移除按钮点不动", "99148772"),
                          ("批量上传 缺必填标签 手动发布", "9ea9e336"),
                          ("批量上传 关掉弹窗 部分失败", "f71a2085"),
                          ("追评配图 已落库 卡在保存中", "5dc2bef3")):
            with self.subTest(task=task):
                matches = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(matches[:1], [key])
                self.assertNotIn("a388673b", matches)

    def test_filename_tag_receipts_count_one_status_and_reopen_the_queue(self):
        for task in ("摄像批量直传，按文件名匹配标签，编导核对后在传输队列看结果",
                     "原片上传回执 已补充与待核对重复计数 手选优先 无命中",
                     "传输队列 重开 文件名匹配结论", "文件名标签 部分命中 冲突",
                     "批量直传 匹配状态 汇总", "原片 文件名匹配 人工锁 已核对"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["7d82afae"])
                action = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("每条文件", "匹配状态", "只计一次", "待核对", "已补充", "手选优先",
                             "无命中", "摄像", "编导", "重开", "队列", "人工锁"):
                    self.assertIn(term, action)
                full = tr.render(rows[0], task, full=True)
                for term in ("部分命中", "冲突", "无记录", "非复用", "已核对", "当前可见", "素材详情"):
                    self.assertIn(term, full)
        for task, expected in (("批量上传 缺必填标签 手动发布", "9ea9e336"),
                               ("传输队列 重选原件 续传", "7fc35934"),
                               ("原片上传 进度环 提前100%", "f9a1b031"),
                               ("上传回执 同名旧批", "9c78b60c")):
            with self.subTest(task=task):
                self.assertEqual(tr.rank("剪辑工作台", task, limit=1)[0].key, expected)

    def test_upload_progress_waits_for_final_receipt_and_preserves_byte_offset(self):
        for task, expected in (
            ("上传进度环 末片提前100% 传输队列99%", ("4,194,304", "4,196,603", "2,299", "99%")),
            ("原片上传 弹窗进度 队列不一致", ("弹窗", "传输队列", "99%")),
            ("上传进度 四舍五入 向下取整", ("2,299", "99%", "100%")),
            ("上传进度 100%", ("99%", "100%")),
            ("上传 末段请求已发 回执未到", ("回执", "99%", "离页")),
            ("最后一段 回执未到 已经100%", ("回执", "99%", "100%", "离页")),
            ("上传暂停 旧进度事件", ("暂停", "旧进度事件", "已确认偏移")),
            ("续传偏移 百分比", ("已确认偏移", "百分比", "补传")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["f9a1b031"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in expected:
                    self.assertIn(term, excerpt)
        for task, key in (("上传中断 同名错件 80% 进度", "b4407f52"),
                          ("桌面助手 接管 混合批次 整批重选", "8fd25b3c"),
                          ("传输队列 历史页 仍暂停", "534ac2c4"),
                          ("传输队列 未完成数量", "7fc35934"),
                          ("上传暂停 按钮点不动", "6016f0b2"),
                          ("收起上传 查看整批进度", "f71a2085"),
                          ("双栏图例 金额百分比", "77ecf826")):
            with self.subTest(task=task):
                keys = [row.key for row in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("f9a1b031", keys)
        self.assertNotIn("f9a1b031", [r.key for r in tr.rank("复刻台", "原片上传 进度环提前100%")])
        self.assertFalse(tr.rank("剪辑工作台", "99% 和 100%"))

    def test_receipt_reconciliation_is_independent_of_the_visible_queue_page(self):
        for task, expected in (
            ("传输队列 历史页 桌面助手已完成 仍暂停", ("历史页", "两条", "三条", "离页保护")),
            ("上传队列 跨页回执 离开网页", ("历史页", "额外", "离页保护")),
            ("当前页 入库记录 整批上传", ("模拟", "65", "50", "15")),
            ("分页 本机未确认回执 断网重连", ("断网", "保留", "重新核实", "重复登记")),
            ("桌面助手 回执 权限变化 迟到响应", ("权限变化", "迟到响应", "旧批次")),
            ("助手已上传成功 网页仍暂停", ("三条", "离页保护")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["534ac2c4"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in expected:
                    self.assertIn(term, excerpt)
        for task, key in (("传输队列 未完成数量", "7fc35934"),
                          ("桌面助手 接管 混合批次 整批重选", "8fd25b3c"),
                          ("批量上传 关掉弹窗 部分失败", "f71a2085"),
                          ("上传暂停 刷新重选 同名同大小异内容 417", "6016f0b2"),
                          ("取片回执 补充个人关联", "06e18270")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("534ac2c4", keys)
        self.assertNotIn("534ac2c4", [r.key for r in tr.rank("复刻台", "传输队列 历史页 上传回执")])

    def test_desktop_resume_retains_completed_receipts_and_measures_each_transfer(self):
        for task, expected in (
            ("网页转桌面 混合批次 整批重选", ("36/36", "5/6", "0/5", "0、1、5 字节", "累计登记 3 次")),
            ("桌面助手 接管 已完成回执", ("已完成", "3 条素材", "四种重选入口")),
            ("混合批次 断点 传输量", ("顺序", "断点", "0、1、5 字节")),
            ("桌面续传 重复登记 重传", ("0、1、5 字节", "累计登记 3 次")),
            ("Windows 桌面上传 断点续传", ("0、1、5 字节", "累计登记 3 次")),
            ("桌面接管 整批重选", ("顺序", "已完成", "断点")),
            ("桌面续传 同名不同内容 错误摘要", ("错误摘要", "拒绝", "同名不同内容")),
            ("上传 释放后重新接管", ("释放后重新接管", "回执", "断点")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["8fd25b3c"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in expected:
                    self.assertIn(term, excerpt)
        for task, key in (("上传中断 选错原件", "b4407f52"),
                          ("传输队列 未完成数量", "7fc35934"),
                          ("桌面上传 原片已变化", "86d98a52"),
                          ("取片助手 重传回执 准备拖出", "102cbef2")):
            with self.subTest(task=task):
                keys = [row.key for row in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("8fd25b3c", keys)
        self.assertNotIn("8fd25b3c", [r.key for r in tr.rank("复刻台", "网页转桌面 混合批次 整批重选")])

    def test_upload_pause_works_while_native_primary_action_is_running(self):
        pause = "批量上传 暂停按钮点不动"
        busy = "上传中暂停按钮 没禁用 仍然忙碌"
        resume = "上传暂停 收起重开 切页完成 安全取消"
        wrong = "上传暂停 刷新重选 同名同大小异内容 417"
        for query in (pause, busy, resume, wrong, "三图慢速 首件后暂停 收起重开",
                      "异步提交 原生主按钮 等待上传完成", "慢速上传 原生主按钮 忙碌态",
                      "上传中 点暂停 没有禁用属性", "异步按钮 上传暂停 首件后暂停",
                      "上传时暂停点不了", "多文件上传 暂停按钮 忙碌态"):
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query, limit=1)], ["6016f0b2"])
        row, = tr.rank("剪辑工作台", "6016f0b2")
        for query, terms in ((pause, ("首件", "未完成", "实际点击", "服务端", "数量")),
                             (busy, ("禁用", "忙碌", "遮挡", "命中")),
                             (resume, ("收起重开", "切页", "取消", "发布")),
                             (wrong, ("刷新重选", "异内容", "417", "拒绝"))):
            with self.subTest(query=query):
                excerpt = tr.render(row, query).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for query, expected in (("批量上传 关掉弹窗 部分失败", "f71a2085"),
                                ("上传预检失败 移除按钮", "99148772"),
                                ("审片进度 异步按钮 finally", "640cfff8"),
                                ("本地预演 轮播和提醒 共用暂停按钮", "c74fbd1c"),
                                ("断点续传 上传中断 错件 80%", "b4407f52")):
            with self.subTest(query=query):
                matches = [r.key for r in tr.rank("剪辑工作台", query)]
                self.assertEqual(matches[:1], [expected])
                self.assertNotIn("6016f0b2", matches)

    def test_upload_preflight_failure_unlocks_recovery_and_loads_message_sources(self):
        remove = "批量上传 预检失败 移除按钮点不动"
        replace = "上传预检中止 重选文件 保留其余设置"
        lock = "预检失败 解除交互锁 未定义"
        messages = "消息汇总 新增来源 离线测试导入失败"
        for task in (remove, replace, lock, messages, "上传无音轨视频 移除超时 其余文件继续发布",
                     "批量上传 预检失败 无音轨 移除不了文件", "上传预检失败 列表仍不可点击",
                     "预检中止 交互锁 未解除", "无音轨视频 重选 移除 继续发布",
                     "消息来源 缺少替身", "上传预检 冲突状态 布尔值"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["99148772"])
        row, = tr.rank("自动剪辑工具", "99148772")
        for task, terms in ((remove, ("七个", "无音轨", "实际点击", "移除", "六项", "音频详情")),
                            (replace, ("重选", "中止", "其余设置", "提交")),
                            (lock, ("交互锁", "未定义", "布尔值")),
                            (messages, ("消息汇总", "替身", "隔离模块", "业务断言"))):
            with self.subTest(task=task):
                excerpt = tr.render(row, task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, key in (("批量上传 关掉弹窗 部分失败", "f71a2085"),
                          ("批量上传 缺必填标签 手动发布", "9ea9e336"),
                          ("无音轨 来源标签", "38f5e4fe"),
                          ("无音轨 两种容器 提取 播放", "3a0c4d07"),
                          ("上传页 公共按钮 VM测试", "799b36d9")):
            with self.subTest(task=task):
                matches = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(matches[:1], [key])
                self.assertNotIn("99148772", matches)

    def test_upload_tag_review_does_not_imply_publication(self):
        missing = "批量上传 缺必填标签 滚动定位到标签组"
        retry = "上传补齐标签 待发布文件重新核对 旧提示还在"
        switch = "跨批次 切换品类必填规则 关闭再进入"
        for query in (missing, retry, switch, "批量上传 缺标签", "摄像上传 待核对 手动发布",
                      "批量上传 标签没选", "批量上传 标签核对", "批量上传 补标签后还有失败提示",
                      "批量上传 必填标签 补齐后仍有未完成提示",
                      "批量上传 文件传输完成 标签没填", "摄像上传 标签未选",
                      "待发布文件 核对通过 失败提示未清除", "上传 标签组 聚焦", "上传换品类 必填规则"):
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query, limit=1)], ["9ea9e336"])
        for query, expected in (("批量上传 三条文件 部分失败", "f71a2085"),
                                ("重登 传输队列 未完成数量", "7fc35934"),
                                ("上传 团队标签 到期日 素材卡片 悬停", "c6f0abd4")):
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query)], [expected])
        rows = tr.rank("自动剪辑工具", "9ea9e336")
        self.assertEqual(len(rows), 1)
        for query, words in ((missing, ("滚动", "聚焦", "待核对")),
                             (retry, ("旧提示", "可发布", "手动发布", "已发布")),
                             ("批量上传 必填标签 补齐后仍有未完成提示", ("旧提示", "手动发布")),
                             (switch, ("品类", "关闭再进入", "汇总", "存储"))):
            excerpt = tr.render(rows[0], query).split("验收摘录")[-1]
            for word in words:
                self.assertIn(word, excerpt)

    def test_script_import_sheet_dialog_starts_blocked_and_ignores_stale_checks(self):
        for task in ("工作表弹窗 误用表单显隐方法", "选择工作表 Dialog set_df_property",
                     "脚本批量导回", "未选表 导入按钮仍可点击", "切换工作表 旧响应",
                     "两工作表文件 导回脚本", "脚本导回 目标规格"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["383a3357"])
        self.assertNotIn("383a3357", [r.key for r in tr.rank("剪辑工作台", "脚本导出工作表名称与列顺序")])
        for task, terms in (
            ("导入 两张工作表 空选 按钮未禁用", ("未选择", "核对勾选项", "禁用", "零次")),
            ("工作表 读取出错 捕获初始化异常", ("提示", "禁用", "控制台")),
            ("切表 目标规格 重新勾选 旧响应", ("目标规格", "重新勾选", "旧响应")),
            ("脚本导回 取消 撤销", ("取消", "撤销", "原稿", "回读")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("自动剪辑工具", task, limit=1)
                self.assertEqual([r.key for r in rows], ["383a3357"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, key in (("预约弹窗 toggle_display", "0e65c6ee"),
                          ("取片弹窗 set_df_property", "32d5a306"),
                          ("报表导入 选择文件 CSV", "e7479f9f"),
                          ("脚本分发 空收件箱", "e7e0db27")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("383a3357", keys)

    def test_booking_slot_table_needs_visible_status_and_conflict_reason(self):
        for task in ("预约预检 390 冲突原因", "预约时段 窄屏 状态原因", "预约冲突 选择列", "预约预检 横向表格"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["0dcef7eb"])
        for task, terms in (
            ("预约预检 窄屏只露色点", ("状态文字", "冲突原因", "截图")),
            ("时段预检 选择列 冲突原因", ("有选择列", "无选择列", "色点")),
            ("预约冲突 390 状态文字", ("状态文字", "冲突原因")),
            ("时段预检 表格内层溢出", ("内表", "可见区域")),
            ("预约预检 窄屏 复查 提交 取消释放", ("复查", "提交", "取消", "数据库")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["0dcef7eb"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, expected in (("预约预检 每日上限 他人占用", "a2291e15"),
                               ("预约预检 提交冲突", "8454e710"),
                               ("预约冲突 同时提交", "8454e710"),
                               ("手机390 表格最后一列看不全", "38923eec"),
                               ("分镜表 扩展列 末列 横向溢出", "7a63c2ae")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [expected])
                self.assertNotIn("0dcef7eb", keys)

    def test_booking_retry_returns_the_original_receipt_after_waiting_for_locks(self):
        for task in ("预约中心共用资源抢占，同一申请可重试",
                     "预约确认并发重试，同一请求被判占用冲突",
                     "同一人预约 同一预检 并发确认20次",
                     "两天预约整批重发，不拆分时段",
                     "预约两天 多人重发后时段拆分",
                     "预约 重复提交 人员和资源占用 取消后释放"):
            with self.subTest(task=task):
                row = tr.rank("剪辑工作台", task, limit=1)[0]
                self.assertEqual(row.key, "620747e5")
                output = tr.render(row, task)
                for term in ("保留加锁前", "取得资源锁后若遇占用冲突", "发起人", "请求标识",
                             "完整请求批次", "最新已提交结果", "当前范围", "同一张回执",
                             "不同申请", "没有重复占用"):
                    self.assertIn(term, output)
                check = output.split("验收摘录")[-1]
                if "20次" in task:
                    for term in ("19 次冲突", "20 次均应返回同一回执", "冲突为 0"):
                        self.assertIn(term, check)
                if "取消后" in task:
                    self.assertIn("两类占用均释放", check)
                if "两天" in task:
                    for term in ("三个账号", "相同的两个时段", "不得拆分", "有效占用为零", "重发次数"):
                        self.assertIn(term, check)
        for task, expected in (("预约冲突 同时提交", "8454e710"),
                               ("预约提交冲突 提交后刷新", "8454e710"),
                               ("预约 两场 预检后先占 复查重试", "a2291e15"),
                               ("预约预检 窄屏 内表", "0dcef7eb")):
            with self.subTest(task=task):
                self.assertEqual(tr.rank("剪辑工作台", task, limit=1)[0].key, expected)

    def test_booking_quota_counts_only_available_slots_in_the_same_batch(self):
        for task in ("调整预约策略", "批量预约 限额", "场次预约 每人每天限约一场", "预约 每日限一"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["a2291e15"])
        for task, terms in (
            ("预约预检 每日上限 他人占用", ("第一场", "第二场", "单查", "混合查")),
            ("预约 个人名额 单查 混合查", ("剪辑", "摄像", "可选")),
            ("预约预检 已被他人占用的时段", ("第二场", "可选")),
            ("批量预约 两场空闲 临时名额", ("两场空闲", "上限", "权限")),
            ("预约 两场 预检后先占 复查重试", ("零场", "重新确认", "释放")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("自动剪辑工具", task, limit=1)
                self.assertEqual([row.key for row in rows], ["a2291e15"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task in ("预约冲突 同时提交", "预约 站点时区 跨日", "预约改期 自定义时间",
                     "取片 个人关联 上限", "投放账户 每日上限"):
            with self.subTest(task=task):
                self.assertNotIn("a2291e15", [row.key for row in tr.rank("剪辑工作台", task)])

    def test_batch_task_deadlines_use_one_clock_across_roles(self):
        for task, expected in (
            ("批量发布 首个截止时间", ("15:30", "18:00", "同窗", "个人时区")),
            ("任务排期 首个截止时间和预览不同", ("15:30", "18:00", "同区")),
            ("任务排期 站点时区 跨日 逐行预览", ("跨日", "日期", "执行者", "重开")),
            ("任务排期 个人时区和站点时区 跨日截止时刻", ("跨日", "午夜", "执行者", "重开")),
            ("周期发单 任务详情 跨日截止时刻", ("执行者", "日期", "重开")),
            ("发单到执行 截止时刻 跨岗重开", ("编导", "执行者", "任务详情", "日期")),
            ("批量发单 截止时间 数据库写错", ("提交参数", "持久化", "显示偏差")),
            ("批量发单 跨年 零点零五 改期 执行方读回", ("00:05", "三条", "保存值", "摄像", "剪辑")),
            ("任务排期 跨年", ("三条", "跨年", "00:05", "保存值")),
            ("任务改期 剪辑重开", ("改期", "剪辑", "重开")),
            ("个人需求 脚本发单 截止时间", ("个人需求", "脚本发单", "同区", "原控件")),
            ("脚本传阅 跨区 站点时钟", ("脚本传阅", "跨区", "浏览器模拟")),
            ("原片定时 发布时间上限 二十小时 到点刷新", ("刚过期", "20 小时", "超出一秒", "到点刷新", "站点时钟")),
            ("定时发布 20小时 超出一秒", ("上限", "离线", "后台")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("自动剪辑工具", task, limit=1)
                self.assertEqual([row.key for row in rows], ["49514b8b"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in expected:
                    self.assertIn(term, excerpt)
        for task, key in (("预约中心 站点时区 跨日", "5fa0be36"),
                          ("直播场次 个人时区和站点时区 时间差两小时半", "753c4c12"),
                          ("周期发单详情重复展示同一要求", "12b4f1bd"),
                          ("脚本传阅 改稿后收权", "e7e0db27"),
                          ("原片定时发布 历史实站证据", "703b7ed3"),
                          ("预约弹窗 改期", "0e65c6ee"),
                          ("排期 报表 授权期限 站点日期", "5fa0be36")):
            with self.subTest(task=task):
                keys = [row.key for row in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("49514b8b", keys)
        self.assertNotIn("49514b8b", [row.key for row in tr.rank("达人后台", "批量发单 首个截止时间")])

    def test_appointment_site_date_is_distinct_from_time_precision_and_filters(self):
        cases = [
            ("预约中心 规则组 站点时区 今天跨日 首屏未生效", "5fa0be36"),
            ("场次预约 单场禁用与恢复 日期差一天", "5fa0be36"),
            ("预约列表 首屏日期差一天", "5fa0be36"),
            ("预约列表 用户和站点跨日", "5fa0be36"),
            ("预约列表 详情按钮", "4e504fe0"),
            ("站点日历 个人时区 日期落后一天", "5fa0be36"),
            ("预约 生效日期 跨年闰日", "5fa0be36"),
            ("排期 报表 授权期限 站点日期", "5fa0be36"),
            ("预约时间控件下的个人时区提示与开放时刻不一致", "5fa0be36"),
            ("预约 日历 开放时刻 时区标签", "5fa0be36"),
            ("双身份抢同机位", "5fa0be36"),
            ("同身份双窗约不同资源", "5fa0be36"),
            ("同账号双窗口预约不同资源 取消释放", "5fa0be36"),
            ("平台核对 日期 翻页参数", "4f34cc16"),
            ("预约改期 时间区块", "0e65c6ee"),
            ("预约回填 时间精度", "de295556"),
            ("预约冲突 同时预约", "8454e710"),
            ("重登后日期筛选丢了", "2b50f22b"),
        ]
        for query, expected in cases:
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query)], [expected])
        rule = tr.rank("剪辑工作台", "5fa0be36")[0]
        for query, check in (("预约中心 站点时区 跨日 首屏未生效", "首笔查询"),
                             ("预约 开放时刻 个人时区提示", "时间控件"),
                             ("同账号双窗口预约不同资源", "取消后")):
            self.assertIn(check, tr.render(rule, query).split("验收摘录")[-1])
        self.assertEqual(tr.rank("剪辑工作台", "时间控件 提示文案"), [])

    def test_live_attendance_is_independent_of_planned_overlap(self):
        zone = "直播场次 个人时区和站点时区 时间差两小时半"
        future = "未开播 导入预览 417"
        section = "首次核实在岗 时间控件父段隐藏"
        actual = "直播号 排班和到岗 核实人员时段"
        for query in (zone, future, section, actual, "直播号 跨时区 场次登记",
                      "直播场次 跨时区", "直播号 到岗记录", "直播号 未开播",
                      "直播场次 排班统计导出", "直播号 核实人员", "直播场次 在岗时间看不见",
                      "直播场次 待开播 进行中 结束后", "主播在岗 场控缺席 统计导出",
                      "在岗时间 段落隐藏", "计划交集 个人明细 到岗时长"):
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query, limit=1)], ["753c4c12"])
        for query, expected in (("预约中心 规则组 站点时区 今天跨日", "5fa0be36"),
                                ("预约带入 直播回放 分钟格式", "de295556"),
                                ("直播团队 首次工作组为空 417", "822d907e"),
                                ("预约弹窗 自定义时间", "0e65c6ee")):
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query, limit=1)], [expected])
        rows = tr.rank("自动剪辑工具", "753c4c12")
        self.assertEqual(len(rows), 1)
        for query, words in ((zone, ("06:42", "站点时区", "详情")),
                             ("直播场次 在岗时间看不见", ("父段", "提交")),
                             ("直播场次 排班统计导出", ("60 秒", "35 秒")),
                             ("直播号 未开播", ("导入预览", "服务端")),
                             (future, ("未开播", "进行中", "结束后", "服务端")),
                             (section, ("父段", "输入", "提交", "重开")),
                             (actual, ("60 秒", "35 秒", "缺席", "导出"))):
            excerpt = tr.render(rows[0], query).split("验收摘录")[-1]
            for word in words:
                self.assertIn(word, excerpt)

    def test_entry_filters_are_excluded_only_from_saved_defaults_by_origin(self):
        examples = (
            ("团队星标返回普通库 入口筛选", ("产品页", "缓存", "路由")),
            ("待确认 切回普通库 重登仍保留入口条件", ("重登", "查询", "结果数")),
            ("临时入口 换视图 全新登录", ("换视图", "全新登录")),
            ("待确认入口 重新登录 个人条件", ("默认视图", "查询")),
            ("待确认视图 自动保存默认条件", ("自动保存", "结果数")),
            ("从待确认返回素材库 手选同值", ("手选同值", "取消")),
            ("ERP默认视图 自动保存 入口筛选", ("默认视图", "自动保存")),
            ("团队星标 退出重登 个人手选同值", ("手选同值", "取消", "片名")),
            ("待确认 手动勾同值 后重登", ("手选同值", "重登")),
            ("入口筛选 历史无标记", ("历史无标记", "保留")),
        )
        for query, terms in examples:
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query, limit=1)], ["4ebf7ac1"])
                row, = tr.rank("自动剪辑工具", "4ebf7ac1")
                excerpt = tr.render(row, query).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for query, key in (("素材库待确认 人工锁定 新建议", "9dda11f9"),
                           ("重登 片名 日期 使用次数", "2b50f22b"),
                           ("团队星标 回收保护", "6cba8125"),
                           ("图片列表 首次刷新", "54381aaa"),
                           ("素材库 首次打开 刷新 TypeError", "54381aaa"),
                           ("操作记录 入口条件", "4937cdd0")):
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query, limit=1)], [key])

    def test_saved_filters_survive_login_and_allow_replacement(self):
        cases = [
            ("复用筛选 重新登录 直接替换片名 日期 使用次数", "2b50f22b"),
            ("筛选预设 换片名", "2b50f22b"),
            ("重登 旧片名 条件叠加", "2b50f22b"),
            ("片名换了还是空结果", "2b50f22b"),
            ("重登后日期筛选丢了", "2b50f22b"),
            ("筛选 日期范围 重登丢失", "2b50f22b"),
            ("日期运算符 大小写", "2b50f22b"),
            ("按使用次数筛选 0次", "2b50f22b"),
            ("清空筛选 片名 日期 使用次数", "2b50f22b"),
            ("标准条件 回填 旧版筛选", "2b50f22b"),
            ("筛选预设 旧格式 升级", "2b50f22b"),
            ("替换已保存的筛选条件", "2b50f22b"),
            ("筛选预设 个人标签 名称", "ff3f7bd1"),
            ("清除产品 保留关键词", "7863a694"),
            ("团队模板 筛选重置", "2d724fc7"),
            ("平台核对 日期 翻页参数", "4f34cc16"),
            ("重登 传输队列 未完成数量", "7fc35934"),
        ]
        for query, expected in cases:
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query)], [expected])
        self.assertNotIn("2b50f22b", [r.key for r in tr.rank("剪辑工作台", "原片名称 预览筛选")])

    def test_asset_more_menu_has_commands_before_classification_returns(self):
        first = "素材库先打开更多时缺少分类盲标和回收站"
        pending = "异步分类候选 慢请求 菜单保持展开 关闭重开"
        views = "素材库 图像和列表 来回切换 更多菜单 重复命令"
        choice = "分类盲标 点击时换选 取消核对"
        for task in (first, pending, views, choice, "素材库先点更多 缺少盲标和回收站",
                     "菜单命令异步注册", "素材库盲标入口不见了", "更多菜单第一次点开没有命令",
                     "素材库冷启动 图片视图 更多菜单缺回收站", "回收站入口不见了", "分类与卡片加载前 菜单缺项",
                     "更多菜单首次展开 缺少命令", "素材库 图像和列表 菜单初始化",
                     "回收站 菜单里没有", "分类盲标和回收站 关闭重开才出现",
                     "素材库 更多 缺项", "图片视图 更多菜单 盲标", "分类候选没回来 先点更多",
                     "素材库冷启动 列表刷新 更多菜单 分类盲标"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["ad90661a"])
        row, = tr.rank("自动剪辑工具", "ad90661a")
        for task, terms in ((first, ("1.7 秒", "先打开", "分类盲标", "回收站", "各一项")),
                            (pending, ("保持展开", "响应", "关闭重开", "各一项")),
                            (views, ("图像", "列表", "切换", "重复", "角色")),
                            (choice, ("点击时", "换选", "取消", "无写入"))):
            with self.subTest(task=task):
                excerpt = tr.render(row, task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, key in (("直达素材库 列表挂载之前刷新", "54381aaa"),
                          ("回收站 按名称筛选 还原按钮", "6cba8125"),
                          ("选片交接 管理菜单 方向 首次查询", "c38f0ed8"),
                          ("产品页 商品卡 新菜单 缓存", "c6f0abd4"),
                          ("角色导航 菜单权限 直链", "7541a93f")):
            with self.subTest(task=task):
                matches = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(matches[:1], [key])
                self.assertNotIn("ad90661a", matches)
        for task in ("素材库加载更多原片", "素材库加载更多 分页", "分类盲标 准确率"):
            self.assertNotIn("ad90661a", [r.key for r in tr.rank("剪辑工作台", task)])

    def test_restore_after_filtering_is_distinct_from_list_loading_and_stars(self):
        cases = [
            ("回收站 按名称搜索原片 勾选后还原按钮不见了", "6cba8125"),
            ("摄像 还原原片 批量取消", "6cba8125"),
            ("原片按名称找回 还原", "6cba8125"),
            ("原片误删 恢复", "6cba8125"),
            ("列表刷新 还原按钮不见了", "6cba8125"),
            ("列表刷新 重新勾选 弹窗主按钮隐藏", "6cba8125"),
            ("弹窗主按钮 内联隐藏 原生显隐类", "6cba8125"),
            ("团队星标 回收保护", "6cba8125"),
            ("被引用原片 回收限制", "6cba8125"),
            ("素材库冷启动 列表刷新", "54381aaa"),
            ("从团队星标返回素材库", "4ebf7ac1"),
            ("预约弹窗 显隐方法", "0e65c6ee"),
            ("清空笔迹 按钮禁用", "640cfff8"),
            ("开放原片 代理 封面 权限", "757c527c"),
        ]
        for query, expected in cases:
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query)], [expected])
        self.assertNotIn("6cba8125", [r.key for r in tr.rank("剪辑工作台", "报表更正 重新勾选")])

    def test_blind_archive_preserves_historical_classification_with_current_access(self):
        history = "盲标封存对照过度依赖素材当前分类"
        legacy = "盲标旧对照 取消 确认保留 依据丢失"
        rights = "盲标历史 旧对照 人员权限变化 后重开"
        for task in (history, legacy, rights, "分类盲标 封存后人工改分类 重看报告",
                     "盲标封存 人工改分类", "历史对照 报告摘要 不计分",
                     "旧对照 改分类 失联", "单镜头分类 盲标依据", "盲标 不确定 不计分"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("自动剪辑工具", task, limit=1)], ["41d439a0"])
        row, = tr.rank("剪辑工作台", "41d439a0")
        for task, terms in ((history, ("两条", "人工", "当前分类", "历史", "报告摘要", "不计分")),
                            (legacy, ("旧对照", "取消", "确认保留", "不追算")),
                            (rights, ("人员权限变化", "重开", "有权", "无权", "历史"))):
            with self.subTest(task=task):
                excerpt = tr.render(row, task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, key in (("素材库 更多菜单 分类盲标 回收站", "ad90661a"),
                          ("分类盲标 点击时换选 取消核对", "ad90661a"),
                          ("人工锁定 新建议 待确认筛选", "9dda11f9"),
                          ("分类排队 人工锁定", "b6475180"),
                          ("分类原因 拒判 无建议", "115d42aa")):
            with self.subTest(task=task):
                ids = [r.key for r in tr.rank("自动剪辑工具", task)]
                self.assertEqual(ids[:1], [key])
                self.assertNotIn("41d439a0", ids)

    def test_pending_suggestion_matches_current_batch_and_cannot_override_new_choice(self):
        locked = "人工锁定 新建议 待确认筛选"
        stale = "识别批次 产品规则过期 待确认计数 全选"
        adopt = "旧页面 采用建议 覆盖人工分类"
        manual = "单条手改分类 本人 他人 撤权 版本"
        for task in (locked, stale, adopt, manual,
                     "素材库待确认筛选遗漏人工锁定后的新建议，旧页面能覆盖新分类",
                     "正式分类 AI 建议 人工锁定", "识别批次 失效 全选",
                     "旧页面 改分类 采用建议", "素材库 待确认 全选", "再识别 旧页 采用建议",
                     "待确认筛选 过期建议", "分类建议 规则变更", "旧页面覆盖新分类"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["9dda11f9"])
        row, = tr.rank("自动剪辑工具", "9dda11f9")
        earlier, = tr.rank("自动剪辑工具", "b6475180")
        self.assertEqual(row.source, earlier.source)
        self.assertIn("任务终态", "".join(earlier.checks))
        self.assertNotIn("旧页面", "".join(earlier.checks))
        for task, terms in ((locked, ("人工锁定", "正式分类", "卡片", "详情", "全选", "1 条")),
                            (stale, ("识别批次", "产品规则", "列表", "计数", "全选", "0 条")),
                            (adopt, ("旧页面", "采用建议", "服务端", "回读", "人工分类")),
                            (manual, ("单条手改", "本人", "他人", "撤权", "版本", "回读"))):
            with self.subTest(task=task):
                excerpt = tr.render(row, task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, key in (("分类排队 人工锁定", "b6475180"),
                          ("更新建议 重新分析 人工锁定", "b6475180"),
                          ("新标签页改分类 原预览", "e02fe11c"),
                          ("测试样品 镜头预设", "21aec1c2"),
                          ("分类原因 拒判 无建议", "115d42aa"),
                          ("两人改稿 版本冲突 未保存脚本", "0cc85901")):
            with self.subTest(task=task):
                ids = [r.key for r in tr.rank("自动剪辑工具", task)]
                self.assertEqual(ids[:1], [key])
                self.assertNotIn("9dda11f9", ids)

    def test_classification_conflict_reloads_and_same_account_tabs_requery(self):
        cases = (
            ("旧详情页 采用建议 417 冲突后重读分类", ("417", "冲突类型", "重读", "页面异常")),
            ("417 只返回消息字段 旧分类", ("原生", "消息字段", "真实浏览器")),
            ("同账号两页 采用建议 素材变更通知", ("提交方", "并行标签页", "服务器", "重新加载")),
            ("双页改分类 旧建议 播放和编辑不打断", ("播放", "编辑", "不打断", "通知")),
        )
        for task, terms in cases:
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["9dda11f9"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, key in (("新标签页改分类 原预览", "e02fe11c"),
                          ("盲标封存 人工改分类", "41d439a0"),
                          ("直播团队 工作组 417", "822d907e"),
                          ("参考图 预览后撤回 417", "10b4c2d4")):
            with self.subTest(task=task):
                ids = [r.key for r in tr.rank("自动剪辑工具", task)]
                self.assertEqual(ids[:1], [key])
                self.assertNotIn("9dda11f9", ids)

    def test_preview_access_change_refreshes_the_initiating_window(self):
        cases = [
            ("摄像 开放原片 指定成员 原预览仍显示开放按钮", "757c527c"),
            ("原预览仍显示开放按钮", "757c527c"),
            ("原片开放 取消 确认 查看范围", "757c527c"),
            ("原片查看范围 预览不更新", "757c527c"),
            ("原片 代理 封面 文件权限", "757c527c"),
            ("指定成员 开放按钮还在", "757c527c"),
            ("跨页签通知 本页刷新 预览权限", "757c527c"),
            ("权限变更 发起页刷新", "757c527c"),
            ("变更权限 跨窗通知 发起页", "757c527c"),
            ("开放原片 跨标签页", "757c527c"),
            ("原片权限 取消开放", "757c527c"),
            ("新标签页修改分类 返回原预览", "e02fe11c"),
            ("切换账号 旧预览", "c38aa04a"),
            ("受控成片 附件", "b816aa5c"),
            ("任务上传 确认目标规格", "325cf947"),
        ]
        for query, expected in cases:
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query)], [expected])
        self.assertNotIn("757c527c", [r.key for r in tr.rank("达人后台", "开放原片")])

    def test_audio_reference_checks_preview_access_and_recovery_after_navigation(self):
        for task, expected in (
            ("音频引用 空关联 可用关联", ("空关联", "可用关联", "工程", "版本")),
            ("音频引用 进入历史工程 撤权粗剪", ("自动预览", "播放", "定位", "未处理异常")),
            ("失效粗剪 自动预览 错误弹窗", ("附件", "就地重查", "工程资源")),
            ("历史工程粗剪撤权自动预览报错", ("附件", "播放", "定位", "错误弹窗")),
            ("历史工程 附件拒绝 播放定位", ("附件", "播放", "定位", "工程资源")),
            ("音频引用 切换工程 晚到结果", ("切换工程", "晚到结果", "版本")),
            ("音频引用 窄屏定位 返回原搜索", ("窄屏", "原搜索", "筛选", "摄像")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["68d3bdcd"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in expected:
                    self.assertIn(term, excerpt)
        self.assertNotIn("68d3bdcd", [r.key for r in tr.rank("剪辑工作台", "只读核对音频引用次数")])
        for task, key in (("资源预览中撤权 轮询 原位置刷新", "7f5553a6"),
                          ("队列 失效目标 多条错误", "c0d39362"),
                          ("参考图 确认带入 撤回", "10b4c2d4"),
                          ("受控成片 工程附件 版本", "b816aa5c")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("68d3bdcd", keys)

    def test_access_revoked_in_preview_keeps_local_recovery(self):
        denied = "媒体预览 初始无权限 重新进入"
        active = "图片预览 使用中撤权 详情一起关闭"
        refresh = "剪辑 预览期间授权撤销 403 原位置刷新"
        for query in (denied, active, refresh, "预览期间撤权 原处刷新",
                      "资源预览 撤销授权 画面清除", "图片预览 轮询失效",
                      "查看授权资源时被撤销", "撤销后停止使用原处刷新", "预览被撤销 403",
                      "预览中途收回权限", "预览 403 错误框取代刷新入口"):
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query, limit=1)], ["7f5553a6"])
        for query, expected in (("成片图库 翻页后立即退出 403", "c38aa04a"),
                                ("摄像 开放原片 原预览仍显示开放按钮", "757c527c"),
                                ("成片历史 版本详情 加载失败 重试", "9f6447de")):
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query)], [expected])
        self.assertEqual(tr.rank("剪辑工作台", "401 403"), [])
        rows = tr.rank("自动剪辑工具", "7f5553a6")
        self.assertEqual(len(rows), 1)
        for query, words in ((denied, ("初始无权限", "重新进入", "拒绝")),
                             (active, ("轮询", "媒体读取", "画面")),
                             (refresh, ("原位置刷新", "素材名"))):
            excerpt = tr.render(rows[0], query).split("验收摘录")[-1]
            for word in words:
                self.assertIn(word, excerpt)

    def test_reference_withdrawn_between_preview_and_confirmation_preserves_editing(self):
        response = "参考图预览后撤回 确认带入 旧版本 资产和描述"
        layers = "参考示例刚被撤回时重复提示并遮挡未保存输入"
        input_state = "参考图撤回 未保存标题和运镜提示词 继续修改"
        for query in (response, layers, input_state, "参考图预览后撤回 确认带入 弹两次",
                      "参考图确认时417", "参考图失效重复提示", "示例图撤回后不能继续编辑",
                      "参考图撤权 预览后确认 保留标题", "嵌套弹窗 素材撤回 重复提示",
                      "参考示例 确认时417 弹框和角落提醒", "编导撤回参考图 剪辑带入旧示例",
                      "预览后撤回参考图片", "确认带入示例 授权变化", "运镜提示词 参考图失效"):
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query, limit=1)], ["10b4c2d4"])
        row, = tr.rank("自动剪辑工具", "10b4c2d4")
        for query, terms in ((response, ("资产", "描述", "旧版本", "拒绝")),
                             (layers, ("一次", "编辑窗口", "关闭", "可见")),
                             (input_state, ("标题", "运镜提示词", "继续修改", "保存", "生成"))):
            with self.subTest(query=query):
                excerpt = tr.render(row, query).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for query, key in (("资源预览中撤权 轮询 原位置刷新", "7f5553a6"),
                           ("参考图 预览后撤权 原位置刷新", "7f5553a6"),
                           ("嵌套弹窗 二次确认 焦点恢复", "a9ca4424"),
                           ("企业图撤回 旧标识 下游预览", "d2dbe58f"),
                           ("队列 失效目标 多条错误", "c0d39362"),
                           ("清单侧栏 提示堆叠 遮挡", "9980b3b7")):
            with self.subTest(query=query):
                matches = [r.key for r in tr.rank("剪辑工作台", query)]
                self.assertEqual(matches[:1], [key])
                self.assertNotIn("10b4c2d4", matches)
        self.assertNotIn("10b4c2d4", [r.key for r in tr.rank("剪辑工作台", "改参考图标题文案")])

    def test_history_queue_isolates_only_expected_target_messages(self):
        mixed = "管理员队列 历史任务 失效目标 弹出多条错误"
        isolate = "分类 预览代理 传输记录 队列分开查 原生消息"
        preserve = "任务汇总 临时静默 保留旧会话其他告警"
        denied = "历史任务 失权 名称 重试入口 直接访问"
        for task in (mixed, isolate, preserve, denied, "任务汇总 已回收 已失权 原生消息",
                     "预览代理 队列 失效资源 重试入口", "使用人队列 已回收原片",
                     "历史任务 目标不可访问", "管理员队列 失效目标", "队列弹窗 多条错误",
                     "队列 失效任务 弹错", "管理员队列 连续弹错", "历史任务 资源不可访问",
                     "队列 历史资源 无权限", "原生消息 旧会话告警", "队列 取消的上传 弹错误",
                     "分类 预览代理 失效目标"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["c0d39362"])
        for task, key in (("管理员队列 首次查询", "b5454011"),
                          ("队列弹窗 分栏 读取df失败", "b5454011"),
                          ("图片预览 使用中撤权 详情一起关闭", "7f5553a6"),
                          ("传输队列 重选原件", "7fc35934"),
                          ("发布预检 默认队列 多一条", "45d98302")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("c0d39362", keys)
        rows = tr.rank("自动剪辑工具", "c0d39362")
        self.assertEqual(len(rows), 1)
        for task, terms in ((mixed, ("管理员", "使用人", "已回收", "已失权", "可用任务")),
                            (isolate, ("分类", "预览代理", "传输记录", "接口消息")),
                            (preserve, ("其他告警", "异常", "恢复")),
                            (denied, ("名称", "重试入口", "直接访问", "拒绝"))):
            with self.subTest(task=task):
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)

    def test_browser_qa_signout_evidence_after_page_close(self):
        for task in ("浏览器验收导出后关闭页面，清退主账号和协同账号临时会话",
                     "验收脚本退出 GET 兜底 403 页面已关闭 未清退",
                     "浏览器验收 提前关页 主账号 协同账号",
                     "导出页提前关闭 退出身份复查", "混测脚本 单账号退出预检",
                     "业务断言通过 退出未验证", "临时会话 退出登录"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["570527a7"])
                brief = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("各套", "主账号", "协同账号", "同一隔离上下文", "提前关页",
                             "原生", "POST", "身份复查", "未通过"):
                    self.assertIn(term, brief)
                full = tr.render(rows[0], task, full=True)
                for term in ("单账号", "基线", "finally", "正常结束", "超时", "业务中断",
                             "GET", "原有会话", "剩余 0 条", "归属不明"):
                    self.assertIn(term, full)
        for task, expected in (("成片库 审片弹窗退出登录 401", "c38aa04a"),
                               ("参考片登记 取消退出 延迟校验 401", "b31e40e6"),
                               ("临时工作组 清退 默认队列", "45d98302")):
            self.assertEqual(tr.rank("剪辑工作台", task, limit=1)[0].key, expected)
        for task in ("401 403", "普通弹窗 主动关闭", "导出页关闭", "退出"):
            self.assertNotIn("570527a7", [r.key for r in tr.rank("剪辑工作台", task)])

    def test_gallery_teardown_is_distinct_from_list_loading_and_logout(self):
        cases = [
            ("成片图片视图 快速翻页 立即退出", "c38aa04a"),
            ("翻页后立即退出", "c38aa04a"),
            ("图片视图 退出登录", "c38aa04a"),
            ("图库退出时中止取样", "c38aa04a"),
            ("切换账号 旧预览", "c38aa04a"),
            ("图库请求 登出 401 403", "c38aa04a"),
            ("异步预览 账号切换 中止请求 回调过期", "c38aa04a"),
            ("成片图库关闭后请求没取消", "c38aa04a"),
            ("图片预览 翻页后退出登录", "c38aa04a"),
            ("切换用户 旧预览回调", "c38aa04a"),
            ("素材库冷启动 图片视图 列表刷新", "54381aaa"),
            ("临时会话 退出登录", "570527a7"),
            ("版本详情 迟到响应 重试", "9f6447de"),
        ]
        for query, expected in cases:
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query)], [expected])
        self.assertNotIn("c38aa04a", [r.key for r in tr.rank("剪辑工作台", "401 403")])
        for query, terms in (
            ("审片弹窗 修改状态直接退出", ("已保存", "自动关闭", "新请求")),
            ("操作已保存 弹层仍打开 从此处退出", ("封面", "新请求")),
            ("退出后封面取样 请求顺序 无报错", ("请求顺序", "发起", "无报错")),
            ("消息返回 退出状态 关闭刷新", ("主动关闭", "正常刷新")),
            ("成片列表 离开页面 恢复 退出失败", ("恢复", "退出失败")),
            ("成片库 审片弹窗退出登录 401", ("已保存", "自动关闭")),
        ):
            with self.subTest(query=query):
                rows = tr.rank("剪辑工作台", query, limit=1)
                self.assertEqual([r.key for r in rows], ["c38aa04a"])
                text = tr.render(rows[0], query)
                for term in ("成片列表", "审片弹窗", "消息返回", "退出状态"):
                    self.assertIn(term, text.split("验收摘录")[0])
                for term in terms:
                    self.assertIn(term, text.split("验收摘录")[-1])
        for query in ("临时会话 退出失败", "请求顺序 无报错", "普通弹窗 主动关闭"):
            self.assertNotIn("c38aa04a", [r.key for r in tr.rank("剪辑工作台", query)])

    def test_deployed_list_script_and_team_tag_expiry(self):
        cases = [
            ("团队标签 到期日 素材卡片 悬停", "c6f0abd4"),
            ("团队标签 卡片悬停 到期日 重置", "c6f0abd4"),
            ("预览正常 卡片不显示日期", "c6f0abd4"),
            ("局部发布 列表脚本 表单缓存 回滚", "c6f0abd4"),
            ("部署后 实际加载版本 列表缓存未刷新", "c6f0abd4"),
            ("脚本库表单已刷新 素材列表还是旧版", "c6f0abd4"),
            ("发布回滚 列表和表单脚本", "c6f0abd4"),
            ("个人标签 筛选预设 标签名称", "ff3f7bd1"),
            ("素材库冷启动 列表刷新", "54381aaa"),
            ("浏览器缓存 安装", "8c495e48"),
            ("预检缓存 换片 批量变体", "b59fcdaf"),
            ("脚本库 预填 SKU 失焦后换选再复制脚本", "b9c9ce37"),
        ]
        for query, expected in cases:
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query)], [expected])

    def test_product_card_menu_checks_deployed_form_and_both_entries(self):
        symptom = "产品页仍是旧菜单 商品卡新动作没有出现"
        for query in (symptom, "产品页与创作工具都能打开商品卡", "产品表单新增商品卡动作",
                      "新增表单动作 发布检查", "发布回退 表单脚本 静态资源", "新增商品卡入口 发布检查"):
            with self.subTest(query=query):
                hits = tr.rank("剪辑工作台", query)
                self.assertEqual([r.key for r in hits], ["c6f0abd4"])
                notice = tr.render(hits[0], query)
                self.assertIn("站点缓存", notice)
                self.assertIn("静态资源", notice)
                if query == symptom:
                    for word in ("产品页", "创作工具", "取消", "商品卡"):
                        self.assertIn(word, notice)
        for query, expected in (("产品页 品牌重选", "94d9fa2d"), ("取片弹窗 隐藏勾选框", "32d5a306"),
                                ("脚本库 发布后列表刷新", "e7e0db27")):
            self.assertEqual([r.key for r in tr.rank("剪辑工作台", query)], [expected])
        self.assertEqual(tr.rank("剪辑工作台", "商品卡 卖点证据 录入"), [])

    def test_multitrack_lock_only_keeps_current_cut(self):
        for task in ("多轨编辑 首镜解锁 保存后继续播放粗剪", "多轨只取消锁定 粗剪消失 配置修订号变化",
                     "主表和多轨编辑 只改锁定", "多轨 解除首镜锁定 未配置音轨",
                     "多轨保存 锁定和静音一起改", "多轨 静音和锁定 重新生成",
                     "主表解锁 保留原粗剪", "多轨编辑 音轨配置修订 从0变1",
                     "多轨编辑 保存后当前成片为空", "剪辑工程 只改锁定 继续播放粗剪"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["220fe67c"])
                brief = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("主表", "多轨", "只改锁定", "配置修订", "粗剪", "重新生成"):
                    self.assertIn(term, brief)
                full = tr.render(rows[0], task, full=True)
                for term in ("顺序", "取段", "文案", "时长", "设置", "音轨引用", "商品规格",
                             "工程状态", "未配置", "静音", "播放", "历史", "字幕", "过期"):
                    self.assertIn(term, full)
        for task, expected in (("音频引用 进入历史工程 撤权粗剪", "68d3bdcd"),
                               ("时间线 解除锁定 保存前仍只读", "82143755"),
                               ("锁定首镜 按行号移动", "8aa7aa2d"),
                               ("分镜失效 输出规格", "856dce06"),
                               ("多轨 口播校时 手动字幕 混排", "d71e1f74"),
                               ("多轨混剪 30帧 帧间隔不均", "9af67f10")):
            keys = [r.key for r in tr.rank("剪辑工作台", task)]
            self.assertEqual(keys[:1], [expected])
            self.assertNotIn("220fe67c", keys)
        self.assertNotIn("220fe67c", [r.key for r in tr.rank("达人后台", "多轨编辑 只改锁定")])

    def test_locked_shot_position_protects_indirect_moves_and_insertions(self):
        for task in ("时间线 锁定首镜 按行号移动 普通镜头之间插入",
                     "时间线 锁定镜头被挤到第二行 Ctrl+Shift+上键 插入首行",
                     "锁定分镜 保留位置 普通分镜移动", "时间线 锁定镜头 按行号移动",
                     "锁定首镜 第二镜移到第一行", "时间线 锁定行 快捷键插入",
                     "锁定首镜 Ctrl+Shift+ArrowUp", "按行号移动 经过锁定行",
                     "分镜锁定 其他行插入", "时间线 锁定镜头 混选删除",
                     "锁定镜头 拖放 行号调整", "锁定的分镜 保留位置 正常分镜仍可移动"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["8aa7aa2d"])
                brief = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("按行号移动", "经过", "锁定", "插入", "位置", "普通"):
                    self.assertIn(term, brief)
                full = tr.render(rows[0], task, full=True)
                for term in ("1、2、3", "第二镜", "第三行", "Ctrl+Shift", "普通", "混选删除",
                             "拖放", "待保存", "草稿"):
                    self.assertIn(term, full)
        for task, expected in (("时间线 锁定镜头 保留原片和出入点 手动保存", "82143755"),
                               ("锁定行 中文文件名 换行", "82143755"),
                               ("时间线 出点 Tab 保存第四镜", "5b02b36f"),
                               ("三镜脚本 手动选片 锁定首镜 出点按 Tab 保存确认", "e8e84e91"),
                               ("分镜 移动镜头 指定镜号合并", "43245cc5"),
                               ("同屏对比 首镜锁定 改入点", "fd1def68")):
            keys = [r.key for r in tr.rank("剪辑工作台", task)]
            self.assertEqual(keys[:1], [expected])
            self.assertNotIn("8aa7aa2d", keys)
        self.assertNotIn("8aa7aa2d", [r.key for r in tr.rank("达人后台", "锁定首镜 按行号移动")])

    def test_timeline_locked_shot_readonly_and_active_filename(self):
        for task in ("时间线 锁定镜头 保留原片和出入点 手动保存",
                     "时间线锁定镜头保留原片和入出点", "时间线 锁定首镜 原片 入出点 编辑只读",
                     "锁定首镜仍可编辑 激活行长文件名截断", "锁定行 中文文件名 换行",
                     "时间线 解除锁定 保存前仍只读", "镜头锁定 取消勾选 手动保存",
                     "原生子表 锁定镜头 展开行", "激活锁定行 原片名",
                     "锁定镜头 原片 入点 出点", "剪辑工程 新勾选锁定 原片只读"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["82143755"])
                brief = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("已保存", "新勾选", "原片", "入点", "出点", "只读", "手动保存", "换行"):
                    self.assertIn(term, brief)
                full = tr.render(rows[0], task, full=True)
                for term in ("行内", "展开", "1366", "激活", "横向", "纵向", "普通行",
                             "取消勾选", "重开", "历史版本"):
                    self.assertIn(term, full)
        for task, expected in (("同屏对比 首镜锁定 改入点", "fd1def68"),
                               ("填空镜 锁定首镜", "e8e84e91"),
                               ("时间线 清空第三镜 补片 首镜锁定", "5b02b36f"),
                               ("锁定首镜 本版无历史", "f319b4bc"),
                               ("上传预览 长文件名 失焦 取消", "5cf21f5c"),
                               ("浏览记录 长文件名 操作区", "96218523")):
            keys = [r.key for r in tr.rank("剪辑工作台", task)]
            self.assertEqual(keys[:1], [expected])
            self.assertNotIn("82143755", keys)
        self.assertNotIn("82143755", [r.key for r in tr.rank("达人后台", "时间线 锁定镜头 原片")])

    def test_timeline_pre_save_assertions(self):
        for task in ("三镜脚本 手动选片 锁定首镜 出点按 Tab 保存确认",
                     "验收脚本 填空镜 出点按 Tab 保存前多一行 断言三行失败",
                     "三镜脚本 手动选片 锁住首镜 验收", "时间线 出点 Tab 保存前临时空行",
                     "时间线 子表 保存前 行数断言", "填空镜 复用替换原片步骤",
                     "子表 末格 Tab 保存前多一行", "三镜工程 保存前第四行完全空白",
                     "时间线 保存前后行数 核对首镜锁定"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["e8e84e91"])
                brief = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("填空镜", "保存前", "Tab", "末尾", "未落库", "完全空白",
                             "重开", "恰好三镜", "一秒", "首镜", "可渲染"):
                    self.assertIn(term, brief)
                full = tr.render(rows[0], task, full=True)
                for term in ("入点", "出点", "已有行", "半填", "显式空镜", "确认"):
                    self.assertIn(term, full)
        for task, expected in (("时间线 出点 Tab 保存后仍有第四镜", "5b02b36f"),
                               ("三镜脚本 手动选片 保存后多存第四镜", "5b02b36f"),
                               ("原生子表 末尾空行 半填", "5b02b36f"),
                               ("SKU 赠品数量 Tab 空行拦截保存", "c6f0abd4"),
                               ("片段预览 暂停拖过出点", "be45bd08"),
                               ("锁定首镜 本版无历史", "f319b4bc")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [expected])
                self.assertNotIn("e8e84e91", keys)
        self.assertNotIn("e8e84e91", [r.key for r in tr.rank("达人后台", "子表 末格 Tab 保存前多一行")])

    def test_timeline_tab_placeholder_is_distinct_from_incomplete_and_saved_shots(self):
        for task, terms in (
            ("时间线 出点 Tab 保存第四镜", ("鼠标失焦", "Tab", "三镜", "首镜", "重开")),
            ("最后一格 Tab 子表新增空行", ("鼠标失焦", "Tab", "保存", "重开")),
            ("原生子表 末尾空行 半填", ("末尾", "半填", "已有行", "显式空镜")),
            ("时间线 显式空镜 半填 已有行", ("占位行", "半填", "显式空镜", "已有行")),
            ("缺片状态 待确认 没有确认入口", ("待补素材", "待确认", "确认入口")),
            ("时间线 清空第三镜 补片 首镜锁定", ("清空第三镜", "补片", "首镜", "确认")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["5b02b36f"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, key in (("SKU 赠品数量 Tab 空行拦截保存", "c6f0abd4"),
                          ("画布 缺镜 补选", "8cf85acd"),
                          ("片段预览 暂停拖过出点", "be45bd08"),
                          ("个人标签 回车误提交", "188c2d0d")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("5b02b36f", keys)

    def test_release_check_covers_sku_hook_registration_and_partial_rows(self):
        for task, terms in (
            ("应用钩子 SKU 表单脚本 缓存", ("应用钩子", "SKU", "磁盘", "站点缓存")),
            ("SKU 表单发布后仍是旧逻辑", ("SKU", "磁盘", "站点缓存")),
            ("表单钩子 缓存未更新", ("表单钩子", "站点缓存", "实际返回")),
            ("单据目录 表单钩子 列表钩子", ("单据目录", "表单钩子", "列表钩子", "去重")),
            ("静态资源哈希 表单未更新", ("静态资源", "站点缓存", "实际返回")),
            ("SKU 赠品数量 Tab 空行拦截保存", ("Tab", "空行", "一行", "主品", "赠品")),
            ("SKU 赠品 半填行", ("半填", "保留", "阻止保存")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["c6f0abd4"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, key in (("同商品 互斥规格 买二送一", "74bbb2f3"),
                          ("复制脚本 沿用产品 SKU", "581ee124"),
                          ("预检缓存 换片 批量变体", "b59fcdaf"),
                          ("提交后回调 测试组 默认队列", "45d98302")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("c6f0abd4", keys)
        self.assertNotIn("c6f0abd4", [r.key for r in tr.rank("剪辑工作台", "单支装 买二送一 SKU 赠品数量")])

    def test_fixture_cleanup_checks_post_commit_jobs_and_queue_order(self):
        before = "Frappe 清退测试数据 回滚事务 提交后回调"
        after = "隔离站 删除临时工作组 提交后清理任务 默认队列多一条"
        preserve = "清退样例 原有队列 任务标识与顺序"
        repeat = "临时组清退脚本 提交前后全部队列摘要"
        exact = "原生清理任务 同事务执行 唯一请求"
        for query in (before, after, preserve, repeat, exact, "发布预检 被默认队列拦截 清理任务",
                      "清理测试工作组 提交后框架任务", "临时组清理脚本", "目标导入 测试组清退",
                      "第二次清退临时组 队列124变125", "工作组清理 同步执行 原生方法",
                      "清退脚本 全部队列摘要", "提交后队列复核 站点 操作者",
                      "回滚演练 提交后入队", "清退临时工作组", "清理隔离样例 保留原队列",
                      "删除测试工作组 后台清理任务", "清理测试数据 队列残留", "默认队列数量变化",
                      "测试数据清退 默认队列", "Frappe after_commit 清理任务"):
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query, limit=1)], ["45d98302"])
        for query, expected in (("临时会话 退出登录 清退", "570527a7"),
                                ("发布预检 调度清理 旧媒体引用", "6d1f3dd9"),
                                ("发布预检 调度锁冲突 轮询", "07e10c7b"),
                                ("复用测试数据 缺少镜头预设", "21aec1c2"),
                                ("重登 传输队列 未完成数量", "7fc35934")):
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query, limit=1)], [expected])
        rows = tr.rank("自动剪辑工具", "45d98302")
        self.assertEqual(len(rows), 1)
        for term in ("回滚", "提交后", "标识", "顺序"):
            self.assertIn(term, rows[0].scope)
        for query, terms in ((before, ("回滚", "提交后回调")),
                             (after, ("站点", "入列时刻", "清理方法", "工作组", "创建者", "参数", "完成", "移出")),
                             (repeat, ("可复用", "提交前后", "全部队列", "摘要", "未知")),
                             (exact, ("站点", "测试组", "操作者", "唯一请求", "同事务", "原生方法")),
                             (preserve, ("原有队列", "标识", "顺序", "会话"))):
            excerpt = tr.render(rows[0], query).split("验收摘录")[-1]
            for term in terms:
                self.assertIn(term, excerpt)

    def test_monthly_target_import_replaces_errors_and_preserves_blank_values(self):
        errors = "月度目标导入 负数 小数 重复码 提示堆叠"
        retry = "导入错误 重新选择正确模板 旧提示残留"
        values = "目标导入 空白留原值 0明确"
        for task in (errors, retry, values, "导入错误 选正确文件仍有旧提示",
                     "按月批量导入 连续报错 没有行号", "导入失败没有行号",
                     "批量导入 390 错误提示堆叠", "月度目标导入 连续错误 警示堆叠"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["a17b1a3c"])
        row, = tr.rank("自动剪辑工具", "a17b1a3c")
        for task, terms in ((errors, ("390", "1366", "行号", "原因", "负数", "小数", "重复码")),
                            (retry, ("正确模板", "旧提示", "取消", "两项", "刷新")),
                            (values, ("空白", "原值", "0", "非零"))):
            excerpt = tr.render(row, task).split("验收摘录")[-1]
            for term in terms:
                self.assertIn(term, excerpt)

    def test_shared_metric_module_load_preserves_prior_callers_and_expected_failure(self):
        move = "抽取共享定义 原模块别名 循环依赖"
        fail = "预期失败 模板字段缺失 实际模块导入错误"
        old = "计数目标 公共规则 原报表 订单查询"
        for task in (move, fail, old, "金额与计数目标 抽取共享定义 保留原模块别名",
                     "提取共用指标定义 模块导入失败", "模块导入 未定义名称 旧接口",
                     "抽取公共常量 循环依赖", "计数指标导入 校验 模块加载失败",
                     "共享指标定义 规则模块未定义"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["8fbaad03"])
        row, = tr.rank("自动剪辑工具", "8fbaad03")
        for task, terms in ((move, ("别名", "常量", "循环依赖", "新进程")),
                            (fail, ("模板字段", "未定义", "未测", "预期失败")),
                            (old, ("报表", "目标", "订单", "金额", "计数"))):
            excerpt = tr.render(row, task).split("验收摘录")[-1]
            for term in terms:
                self.assertIn(term, excerpt)
        for task, key in (("清单侧栏 提示堆叠", "9980b3b7"),
                          ("报表导入 选择文件 CSV", "e7479f9f"),
                          ("测试模块 缩进 用例数量", "7cc6f9e5"),
                          ("消息汇总 新增来源 模块导入失败", "99148772"),
                          ("成片历史 详情重试 加载失败", "9f6447de"),
                          ("临时会话 退出登录 清退", "570527a7")):
            with self.subTest(task=task):
                matches = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(matches[:1], [key])
                self.assertFalse({"8fbaad03", "a17b1a3c", "45d98302"}.intersection(matches))

    def test_desktop_upload_script_must_run_beyond_module_import(self):
        for task, expected in (
            ("桌面上传 独立脚本 只导入没执行", ("收集", "8 组", "独立进程", "场景回执")),
            ("独立脚本 测试收集 场景回执", ("退出状态", "8 组", "原断言")),
            ("独立脚本被导入却没有执行", ("收集", "原断言", "场景回执")),
            ("离线脚本只导入模块", ("收集", "场景回执")),
            ("上传回归 模块导入 没有收集用例", ("收集", "场景回执", "独立进程")),
            ("续传夹具 入库依赖 模拟缺失", ("分镜转存", "容量预留", "回收站", "原断言")),
            ("桌面上传入库流程 分镜转存依赖", ("分镜转存", "容量预留", "回收站")),
            ("桌面上传 混合状态批次 离线脚本", ("独立进程", "8 组")),
            ("单测命令成功 八组场景没跑", ("8 组", "场景回执")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["fd80b727"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in expected:
                    self.assertIn(term, excerpt)
        for task, key in (("修改嵌套测试 缩进错误", "7cc6f9e5"),
                          ("团队模板 复用为独立脚本", "4e34b804"),
                          ("上传页 Node 测试 依赖缺失", "799b36d9"),
                          ("消息汇总 新增来源 离线测试", "99148772"),
                          ("混合批次 整批重选", "8fd25b3c"),
                          ("提取共用指标定义 模块导入失败", "8fbaad03"),
                          ("批量混剪 衍生任务 预算控制", "ed633518"),
                          ("桌面上传 原片已变化", "86d98a52")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("fd80b727", keys)
        self.assertNotIn("fd80b727", [r.key for r in tr.rank("达人后台", "独立脚本 测试收集 场景回执")])

    def test_collaboration_messages_only_enrich_target_rows_on_current_page(self):
        for task in ("协作消息按类别筛选，给当前页成片批注补时间码",
                     "脚本状态 单类消息 报错 成片批注时间码",
                     "消息列表 按类别独立筛选", "混合列表 分页后批量补齐",
                     "协作消息 空页", "协作消息 脚本状态 离线测试"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["f4c63ac3"])
                action = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("分页后", "当前页", "批量", "时间码", "空页", "脚本状态", "零次"):
                    self.assertIn(term, action)
                full = tr.render(rows[0], task, full=True)
                for term in ("下一页", "混合页", "原断言", "顺序"):
                    self.assertIn(term, full)
        for task, expected in (("消息汇总 新增来源 离线测试导入失败", "99148772"),
                               ("共享函数 按函数名抽取 离线测试", "ed633518"),
                               ("教程演示 画面 时间码", "0a0fcca7")):
            with self.subTest(task=task):
                self.assertEqual(tr.rank("剪辑工作台", task, limit=1)[0].key, expected)

    def test_shared_submit_checks_include_tests_loading_individual_functions(self):
        for task in ("混剪提交 增加历史校验", "批量混剪 衍生任务 预算控制",
                     "共享函数 按名称提取源码 离线测试", "按函数名抽取源码 测试依赖",
                     "衍生任务 逐个加载函数", "共享提交函数 历史校验"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["ed633518"])
        for task in ("衍生任务 取消 重试 预算", "公共按钮 Node 测试失败",
                     "提取共用指标定义 模块导入失败", "消息汇总 新增来源 离线测试"):
            with self.subTest(task=task):
                self.assertNotIn("ed633518", [r.key for r in tr.rank("剪辑工作台", task)])

    def test_upgrade_backup_checks_are_distinct_from_cleanup(self):
        self.assertEqual({r.key for r in tr.rank("剪辑工作台", "发布预检")},
                         {"8507fd40", "6d1f3dd9"})
        cases = [
            ("升级预检 备份 闲置会话", "8507fd40"),
            ("升级前备份保留已有登录", "8507fd40"),
            ("发布预检 闲置会话", "8507fd40"),
            ("备份时仍有一条闲置会话", "8507fd40"),
            ("兼容更新 在线备份 身份摘要变化", "8507fd40"),
            ("常规零登录流程还有会话", "8507fd40"),
            ("发布预检 核对旧媒体的引用和调度清理", "6d1f3dd9"),
            ("清退本次临时会话", "570527a7"),
            ("隔离站升级 权限元数据", "4efaf309"),
        ]
        self.assertNotIn("8507fd40", [r.key for r in tr.rank("剪辑工作台", "核对媒体文件摘要")])
        for query, expected in cases:
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query)], [expected])

    def test_scheduler_lock_contention_during_upgrade(self):
        cases = [
            ("调度器 数据库互斥锁 锁忙 跳过本轮", "07e10c7b"),
            ("升级预演 scheduler_not_ready 调度进程退出", "07e10c7b"),
            ("发布预检 调度锁冲突 轮询", "07e10c7b"),
            ("调度首次启动遇到锁忙", "07e10c7b"),
            ("调度轮询 数据库异常", "07e10c7b"),
            ("升级预演 调度未就绪", "07e10c7b"),
            ("只读预演 恢复限定调度 受保护的版本切换", "07e10c7b"),
            ("调度恢复 核对原会话和媒体摘要", "07e10c7b"),
            ("调度清理 过期媒体", "6d1f3dd9"),
            ("发布预检 调度清理", "6d1f3dd9"),
            ("兼容升级 备份 会话", "8507fd40"),
            ("脚本版本冲突", "0cc85901"),
        ]
        for query, expected in cases:
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query)], [expected])
        self.assertNotIn("07e10c7b", [r.key for r in tr.rank("剪辑工作台", "数据库互斥锁")])

    def test_exclusive_out_point_preserves_last_visible_frame_and_cut_range(self):
        for task, terms in (
            ("选段试播 出点 停帧", ("599.8", "蓝色", "2999", "绿色", "3000")),
            ("试播 最后一帧 下一段起帧", ("帧号", "上一段", "下一段", "3000")),
            ("切片 出点 跨镜头变色", ("蓝色", "绿色", "实际呈现时间")),
            ("试播 599.999 秒 定位", ("600", "599.8", "固定减", "毫秒")),
            ("试播 时间标记 导出区间", ("标记", "导出区间", "独立解码", "实际切片")),
            ("原片预览 直播回放 出点前一毫秒", ("不早于入点", "出点前", "599.8", "实际呈现时间")),
            ("试播 出点 不越过入点", ("不早于入点", "毫秒")),
            ("多轨表格 快速切换 画布预检 出点", ("下一镜", "引用区间", "暂停时间", "最后一帧")),
            ("跨镜头 引用区间 暂停时间 最后一帧", ("当前选段", "2999", "5999", "8999")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["cda781e7"])
                check = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, check)
        for task, key in (("片段预览 暂停拖过出点", "be45bd08"),
                          ("回看证据 入点 出点暂停", "e4079f8e"),
                          ("预约带入 直播回放 时间精度", "de295556"),
                          ("双播放器 同步播放 拖到结尾", "8024a934"),
                          ("回传变帧率成片 平均帧率 定位偏移", "7c45fd8b")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("cda781e7", keys)
        for project, task in (("剪辑工作台", "只读核对试播按钮文案"),
                              ("复刻台", "选段试播 出点 停帧")):
            self.assertNotIn("cda781e7", [r.key for r in tr.rank(project, task)])

    def test_clip_replay_waits_for_mount_and_distinguishes_duration_from_out_point(self):
        for task, expected in (
            ("镜头证据 首次回看 停在入点", ("播放事件", "进度", "出点暂停", "0.60 秒")),
            ("首次播放 弹窗未挂载 播放被中止", ("延迟挂载", "中止", "手动补播")),
            ("回看 原片总时长 截取时长", ("原片总时长", "0.20", "0.80", "0.60")),
            ("回看证据 入点 出点暂停", ("播放事件", "0.80", "暂停")),
            ("共用播放器 换片 关闭释放", ("旧视频", "释放", "提前关闭")),
            ("取片记录 回看视频 播不动", ("取片记录", "素材库", "释放")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["e4079f8e"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in expected:
                    self.assertIn(term, excerpt)
        for task, key in (("片段预览 暂停拖过出点", "be45bd08"),
                          ("视频元素不存在 播放信息正常", "497096ef"),
                          ("工程归档 接口先返回", "1f925d0e"),
                          ("取片记录 成片预览 快速按 Esc", "ac6eac7e"),
                          ("字幕校对 播放器 按句试听", "7651a704")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("e4079f8e", keys)
        self.assertNotIn("e4079f8e", [r.key for r in tr.rank("复刻台", "镜头证据 首次回看 停在入点")])

    def test_player_mount_and_history_are_separate_from_metadata_and_annotations(self):
        missing = "成片播放请求正常 批注可见 但没有视频"
        account = "浏览记录 元数据加载失败 切号"
        compare = "成片比较 批注回跳 逐帧"
        cover = "作品封面和标题 播放 返回筛选"
        for task in (missing, account, compare, cover, "加入浏览记录 同名变量遮住播放器函数",
                     "浏览记录 成片播放器未挂载", "视频元素不存在 播放信息正常",
                     "作品封面 播放失败 重新加载", "双播放器 切号 加载失败",
                     "浏览记录 作品播放不出来", "成片详情 有批注无视频", "作品封面 视频没有挂载",
                     "播放元数据 浏览记录", "局部常量遮蔽外层函数", "批注可见 视频未挂载",
                     "成片库 播放请求成功 没有视频元素"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["497096ef"])
        row, = tr.rank("自动剪辑工具", "497096ef")
        for task, terms in ((missing, ("视频元素", "分辨率", "播放进度", "批注")),
                            (account, ("元数据", "切号", "失败", "账号", "浏览记录")),
                            ("双播放器 切号 加载失败", ("双播放器", "切号", "浏览记录")),
                            (compare, ("双播放器", "同步停止", "逐帧", "批注回跳", "长短片")),
                            (cover, ("390", "封面", "标题", "720×1280", "筛选"))):
            with self.subTest(task=task):
                excerpt = tr.render(row, task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, key in (("双播放器 同步播放 拖到结尾", "8024a934"),
                          ("成片历史 详情重试 加载失败", "9f6447de"),
                          ("成片详情 工程文件 列表请求", "1f925d0e"),
                          ("弹窗播放器 逐句试听", "7651a704"),
                          ("浏览记录 重开同版 批量导出", "25688880"),
                          ("预约列表 未声明变量", "4e504fe0")):
            with self.subTest(task=task):
                matches = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(matches[:1], [key])
                self.assertNotIn("497096ef", matches)

    def test_mux_packet_timing_is_distinct_from_frame_selection_and_editing(self):
        for query, terms in (
            ("多镜头分段封装 毫秒时间戳舍入偏差", ("49 帧", "逐包", "平均帧率")),
            ("30帧 平均帧率 逐包时长", ("起止", "1600")),
            ("帧数正确 平均帧率偏差", ("49 帧", "平均帧率")),
            ("30帧 49帧 视频封装", ("49 帧", "1600")),
            ("多轨混剪 预览 字幕 导出 帧时间表", ("字幕", "音画总长")),
            ("单帧镜头 多段累积 原声 外加音轨", ("单帧镜头", "原声", "外加音轨")),
            ("视频封装 48 kHz 无 B 帧 包序号", ("无 B 帧", "包序号")),
        ):
            with self.subTest(query=query):
                rows = tr.rank("剪辑工作台", query, limit=1)
                self.assertEqual([r.key for r in rows], ["9af67f10"])
                excerpt = tr.render(rows[0], query).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for query, key in (("多轨混剪 30帧 帧间隔不均", "9af67f10"),
                           ("回传变帧率成片 平均帧率 定位偏移", "7c45fd8b"),
                           ("台词转字幕 末句超出 累计帧", "74fe11e2"),
                           ("工程导出 帧误差 字幕漂移", "5bbb5a22")):
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query, limit=1)], [key])

    def test_player_controls_are_checked_inside_paused_subtitle_preview(self):
        for query, terms in (
            ("暂停核对多区域字幕时预览控件挡住下方台词", ("1366×768", "三处", "暂停")),
            ("竖版预览 控制条 遮挡底部字幕", ("截图", "下方台词")),
            ("字幕被播放控件挡住", ("截图", "下方台词")),
            ("预览 逐帧跳转 鼠标悬停", ("悬停", "逐帧跳转")),
            ("播放器 三处文字 悬停 逐帧跳转", ("悬停", "逐帧跳转")),
            ("小屏 字幕底部被挡 1366", ("截图", "暂停")),
            ("视频内部可见性 容器溢出 控制条", ("视频内部", "容器溢出")),
            ("预览控件 静音 更多 撤销 保存", ("静音", "撤销", "保存")),
        ):
            with self.subTest(query=query):
                rows = tr.rank("剪辑工作台", query, limit=1)
                self.assertEqual([r.key for r in rows], ["b6a82e17"])
                excerpt = tr.render(rows[0], query).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for query, key in (("弹窗播放器 逐句试听", "7651a704"),
                           ("清单侧栏 提示堆叠 遮挡", "9980b3b7"),
                           ("缩小画面 字幕检测", "6a45310d")):
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query, limit=1)], [key])

    def test_srt_import_preserves_visible_manual_breaks(self):
        for query, terms in (
            ("窄屏字幕导入预览将人工换行显示成空格", ("空格", "两行", "自动折行")),
            ("SRT 导入预览 两行合成一行", ("一行", "两行")),
            ("字幕导入 首末字纵坐标", ("390", "1366", "截图", "纵坐标")),
            ("移动表格 white-space 手动换行", ("单元格", "内部元素")),
            ("字幕校对 可见分行", ("可见文字", "纵坐标")),
            ("字幕导入预览 取消 工程未变化", ("取消", "回读", "工程")),
        ):
            with self.subTest(query=query):
                hits = tr.rank("剪辑工作台", query, limit=1)
                self.assertEqual([r.key for r in hits], ["cacb94d4"])
                check = tr.render(hits[0], query).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, check)
        for query, key in (("竖版预览 暂停 控制条遮挡字幕", "b6a82e17"),
                           ("窄屏 分镜台词 末列", "38923eec"),
                           ("字幕校对 弹窗播放器 逐句试听", "7651a704"),
                           ("任务报表 末列 表头换行", "8f023ccf")):
            with self.subTest(query=query):
                keys = [r.key for r in tr.rank("剪辑工作台", query)]
                self.assertEqual(keys[0], key)
                self.assertNotIn("cacb94d4", keys)

    def test_mixed_subtitle_timing_moves_only_explicit_followers(self):
        mix = "多轨 口播校时 手动字幕 混排"
        legacy = "老工程 字幕没有随动标记"
        inherit = "字幕复制 跨镜拆行 标记继承"
        reject = "字幕移动 交叠越界 撤销整组"
        audio = "口播平移 200毫秒 解码音频相关峰"
        for task in (mix, legacy, inherit, reject, audio, "调整口播时手动字幕也跟着移动",
                     "口播偏移 固定字幕也被移动", "独立字幕轨 跟随口播 固定时间",
                     "口播后移200毫秒 手动字幕跟着走", "多轨时间轴 口播跟随 固定时间",
                     "旧版工程 口播校时 缺少标记", "混排字幕 预览导出不一致",
                     "口播位移 字幕固定不动", "字幕随动 音轨更换 版本过期"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["d71e1f74"])
        row, = tr.rank("自动剪辑工具", "d71e1f74")
        for task, terms in ((mix, ("三镜", "200 毫秒", "固定", "起止")),
                            ("调整口播时手动字幕也跟着移动", ("三镜", "200 毫秒", "固定字幕起止不变")),
                            ("旧版工程 口播校时 缺少标记", ("选择", "取消")),
                            (legacy, ("缺少", "选择", "取消", "不变")),
                            (inherit, ("录入", "复制", "跨镜", "拆行", "重开")),
                            (reject, ("交叠", "越界", "版本", "音轨", "撤销", "整组")),
                            (audio, ("解码", "相关峰", "200 毫秒", "预览", "成片"))):
            with self.subTest(task=task):
                excerpt = tr.render(row, task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, key in (("多轨预览 台词转字幕 末句超出", "74fe11e2"),
                          ("固定字幕 单镜 字幕数量 150条", "ca5666b9"),
                          ("口播校正 字幕校对 逐句试听", "7651a704"),
                          ("口播 字幕检测 缩小画面", "6a45310d"),
                          ("工程导出 字幕漂移 逐帧对齐", "5bbb5a22")):
            with self.subTest(task=task):
                matches = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(matches[:1], [key])
                self.assertNotIn("d71e1f74", matches)

    def test_review_sync_at_last_frame_is_distinct_from_clip_seeking(self):
        cases = [
            ("审片 删镜前后 同步比较 末帧", "8024a934"),
            ("短版长版 逐帧前进 播放结束", "8024a934"),
            ("视频对比 播放器时钟相等 画面不同", "8024a934"),
            ("双播放器 同步播放 拖到结尾", "8024a934"),
            ("审片 原画标记 版本意见", "8024a934"),
            ("弹窗播放器 逐句试听", "7651a704"),
            ("预览旧片段 手动定位 拖动出点", "be45bd08"),
            ("工程导出 逐帧对齐", "5bbb5a22"),
            ("同播放器 颜色变化", "91056bd1"),
        ]
        for query, expected in cases:
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query)], [expected])

    def test_returned_variable_rate_video_uses_version_display_times(self):
        examples = (
            ("回传变帧率成片 逐帧定位偏移", "画面编号"),
            ("变帧率成片", "画面编号"),
            ("变帧率标注 复看", "批注回跳"),
            ("可变帧率 平均帧率 错帧", "不等帧距"),
            ("不等帧距 画面编号", "30000/1001"),
            ("VFR 乱序解码 末帧", "显示顺序"),
            ("审片标注回看 同一画面 帧号", "标注"),
            ("多人审片 同一版本 逐帧定位", "回看"),
            ("历史版本 回传片 时间基准", "历史版本"),
            ("回传变帧率 暂停错一帧 画笔底图", "可见像素"),
            ("审片 画笔底图 选中帧 可见像素", "实际解码时间"),
            ("归档时间表正确 浏览器实际跳到下一帧", "媒体回调"),
            ("变帧率转折 长关键帧间隔 短片末尾", "长关键帧间隔"),
            ("时间表缺失 旧版历史时钟", "历史时钟"),
            ("成片批注 点评 停帧", "画笔底图"),
        )
        for query, term in examples:
            with self.subTest(query=query):
                row, = tr.rank("剪辑工作台", query, limit=1)
                self.assertEqual(row.key, "7c45fd8b")
                self.assertIn(term, tr.render(row, query).split("验收摘录")[-1])
        for query, key in (("回传成片 交接预检 小数帧率", "56b6d3e0"),
                           ("审片 删镜前后 同步比较 末帧", "8024a934"),
                           ("工程导出 逐帧对齐", "5bbb5a22")):
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query)], [key])

    def test_fixture_source_is_checked_before_upload_and_after_correction(self):
        silent = "九格选镜 无声色块 来源标签误写合成普通话"
        correction = "历史测试来源 标错语音 另建记录"
        for query in (silent, correction, "九格选镜 上传样片 来源说明", "九宫格 选镜 色块",
                      "上传样片 无音轨 语音标记", "无声样片 来源记录",
                      "复用上传用例 核对测试夹具来源 音视频流", "无声视频标成有声",
                      "无音轨 合成普通话 来源标签", "上传用例 测试样本 来源不符",
                      "复用夹具 媒体声明", "来源记录 样片 音视频流"):
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query, limit=1)], ["38f5e4fe"])
        for query, expected in (("测试样品 镜头预设", "21aec1c2"),
                                ("色块和实拍样片 混合来源", "f3763f8a"),
                                ("色块 成片偏色", "91056bd1")):
            self.assertEqual([r.key for r in tr.rank("剪辑工作台", query)], [expected])
        self.assertEqual(tr.rank("剪辑工作台", "合成普通话"), [])
        rows = tr.rank("剪辑工作台", "38f5e4fe")
        self.assertEqual(len(rows), 1)
        check = tr.render(rows[0], silent)
        for term in ("提交前", "音视频流", "无声", "合成普通话"):
            self.assertIn(term, check)
        history = tr.render(rows[0], correction).split("验收摘录")[-1]
        for term in ("保留", "独立", "语音验收"):
            self.assertIn(term, history)

    def test_video_color_checks_are_distinct_from_sample_and_subtitle_checks(self):
        cases = [
            ("混剪成片 色差 缩放 色彩矩阵", "91056bd1"),
            ("浏览器预览 原片与输出颜色不一致 YUV", "91056bd1"),
            ("视频不同分辨率 未标记 SDR 通道差", "91056bd1"),
            ("纯色色块 成片偏色", "91056bd1"),
            ("混剪 原片和成片颜色不一样", "91056bd1"),
            ("同播放器 颜色变化", "91056bd1"),
            ("混合来源 拼接 输入矩阵 预览代理", "91056bd1"),
            ("标清升高清 跨分辨率 实文件回归", "91056bd1"),
            ("不同输入矩阵 跨分辨率 实文件回归", "91056bd1"),
            ("同类标清 保留矩阵", "91056bd1"),
            ("混合来源 实拍和色块样片", "f3763f8a"),
            ("素材跨分辨率筛选 透明通道", "495dc290"),
            ("缩小画面 字幕缺失 逐帧复核", "6a45310d"),
            ("对比样片色块和实拍来源", "f3763f8a"),
            ("图片透明通道搜索", "495dc290"),
            ("切换输出规格 修改分辨率", "856dce06"),
        ]
        for query, expected in cases:
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query)], [expected])

    def test_automatic_shot_selection_needs_evidence(self):
        cases = [
            ("结构化分镜 镜头类别与时长 开箱 评分为零", "b59fcdaf"),
            ("自动选片 无分类素材 无匹配留空 人工补选", "b59fcdaf"),
            ("自动选片 缺少匹配依据", "b59fcdaf"),
            ("预检缓存 换片 批量变体", "b59fcdaf"),
            ("自动选片 文件名依据 手选标记", "b59fcdaf"),
            ("开箱包装缺两镜 阻断创建 手选后撤销", "b59fcdaf"),
            ("缺镜 阻断创建 手选 撤销", "b59fcdaf"),
            ("画布缺一镜，保留其余补选", "8cf85acd"),
            ("对比样片色块和实拍来源", "f3763f8a"),
            ("镜头类别 识别特征继承", "767fee5e"),
            ("团队模板 无匹配 重置", "2d724fc7"),
            ("核对每句选片候选的排序", "e81332f0"),
        ]
        for query, expected in cases:
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query)], [expected])

    def test_doodle_history_buttons_are_distinct_from_canvas_history(self):
        cases = [
            ("画布涂鸦历史 清空笔迹 撤销重做", "640cfff8"),
            ("异步按钮 finally 重新启用 禁用状态", "640cfff8"),
            ("清空后按钮仍可点击 历史栈", "640cfff8"),
            ("涂鸦导出 单图和封面", "640cfff8"),
            ("清空按钮 未禁用", "640cfff8"),
            ("画布历史切换方法", "acfad795"),
            ("旧画布 撤销重做 缺少正文", "baffcb4c"),
            ("清空产品 保留关键词", "7863a694"),
            ("finally 清退本次临时会话", "570527a7"),
            ("按钮封装 离线测试", "799b36d9"),
        ]
        for query, expected in cases:
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query)], [expected])

    def test_review_progress_uses_final_button_state_and_version(self):
        same_frame = "个人审片进度 同一帧保存后还能再点"
        separate = "审片进度 另一账号无权读取 第二版 双片同步"
        for query in (same_frame, separate, "保存进度 换帧后恢复", "同帧重复保存",
                      "继续审片 上次位置", "按钮 回调结束又可点", "保存按钮 审片进度 第50帧",
                      "审片 保存按钮 同帧重复提交", "审片 同帧保存按钮仍可点"):
            with self.subTest(query=query):
                hits = tr.rank("自动剪辑工具", query, limit=1)
                self.assertEqual([r.key for r in hits], ["640cfff8"])
        rule = tr.rank("剪辑工作台", "640cfff8")[0]
        first = tr.render(rule, same_frame)
        self.assertIn("回调结束", first)
        self.assertIn("同帧", first)
        self.assertIn("移一帧", first)
        for query in (separate, "审片进度 不同账号"):
            self.assertIn("另一账号", tr.render(rule, query).split("验收摘录")[-1])
        self.assertIn("空笔画", tr.render(rule, "清空笔迹 按钮禁用").split("验收摘录")[-1])
        for query, expected in (("审片保存按钮 窄屏裁切", "80035226"),
                                ("审片 逐帧比较 末帧", "8024a934")):
            self.assertEqual([r.key for r in tr.rank("剪辑工作台", query)], [expected])

    def test_canvas_creation_and_shot_selection_are_separate(self):
        cases = [
            ("新建画布 单商品节点 运行流程", ["baffcb4c"]),
            ("空白画布只有商品，怎么补齐流程", ["baffcb4c"]),
            ("旧画布 只有商品 继续手写脚本选片", ["baffcb4c"]),
            ("首页缩略图 四个节点和连线", ["baffcb4c"]),
            ("旧画布 撤销重做 缺少正文", ["baffcb4c"]),
            ("五版缩略图解码后检查行高", ["a66e49c2"]),
            ("画布已连线，第一镜未命中，保留第二镜并手动补选", ["8cf85acd"]),
            ("画布历史切换方法", ["acfad795"]),
            ("画布修改标题", []),
        ]
        for query, expected in cases:
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query)], expected)
        # The other project has its own guidance for running a canvas.
        other = tr.rank("复刻台", "新建画布 单商品节点 运行流程")
        self.assertEqual([r.key for r in other], ["P5"])
        self.assertIn("Fynix复刻台.md", other[0].source)

    def test_canvas_click_does_not_move_unsnapped_nodes_or_change_saved_version(self):
        for task in ("Vue Flow 拖动阈值", "画布 网格吸附 单击变拖动", "画布节点拖动",
                     "点击画布节点弹出保存提示", "画布拖拽节点", "画布未保存 运行保存版",
                     "画布 点击节点 先保存才能运行", "画布吸附 未对齐网格"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["2aadc836"])
        for task, terms in (
            ("画布 点选节点 提示未保存", ("已保存", "未对齐网格", "坐标", "撤销栈")),
            ("画布 自动排列 不同缩放 真实拖动 按键复制", ("缩放", "拖动", "节点数", "撤销")),
            ("画布 点选后直接运行 保存版", ("运行请求", "版本", "SKU", "回读")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["2aadc836"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, expected in (("新建画布 单商品节点 运行流程", "baffcb4c"),
                               ("历史继续创作 未保存提示", "8145e498"),
                               ("播放器暂停后拖动", "be45bd08")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [expected])
                self.assertNotIn("2aadc836", keys)

    def test_canvas_company_image_decodes_in_each_node_at_the_selected_version(self):
        preview = "画布企业图片已选用 图节点与下游运镜仍显示空占位"
        identity = "企业登记标识 图片版本 预览 普通图"
        version = "跨节点传图 同名不同版本 切换色卡"
        stale = "企业图撤回 旧标识 下游预览"
        for query in (preview, identity, version, stale, "画布有图名 下游没有图",
                      "画布图片节点空白", "图片节点只显示名称", "企业图片有名称没图",
                      "画布运镜不显示图片", "画布下游没有图片", "旧画布图片节点取图失败", "企业图和普通图预览",
                      "画布 图片节点 缩略图不显示", "图片节点名称有了 但运镜看不到图",
                      "企业图 运镜", "画布选参考图片 下游空白", "跨节点传递媒体 图片解码",
                      "新建画布 企业图缩略图空白", "企业图片 物理版本 取图"):
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query, limit=1)], ["d2dbe58f"])
        row, = tr.rank("自动剪辑工具", "d2dbe58f")
        for query, terms in ((preview, ("图片节点", "下游运镜", "解码", "同一版")),
                             (identity, ("企业登记标识", "物理版本", "普通图")),
                             (version, ("同名", "色卡", "切换", "版本")),
                             (stale, ("撤回", "旧标识", "权限"))):
            with self.subTest(query=query):
                excerpt = tr.render(row, query).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for query, key in (("版本列表 缩略图解码后 表格行高", "a66e49c2"),
                           ("首页缩略图 四个节点和连线", "baffcb4c"),
                           ("图片创作 分镜视频 历史继续 往返", "8145e498"),
                           ("画布切换方法 采用拆解历史", "acfad795"),
                           ("资源预览 轮询撤权 原位置刷新", "7f5553a6")):
            with self.subTest(query=query):
                matches = [r.key for r in tr.rank("自动剪辑工具", query)]
                self.assertEqual(matches[:1], [key])
                self.assertNotIn("d2dbe58f", matches)
        self.assertEqual(tr.rank("剪辑工作台", "修改画布标题文案"), [])
        self.assertEqual([r.key for r in tr.rank("复刻台", "画布 预览选中 下游输入")], ["P5"])

    def test_export_retry_clears_row_feedback_before_refresh(self):
        for task in ("导出记录重新取回原格式文件，显示每次重取结果",
                     "导出记录 失败重试后文件拿到 原行仍显示重取失败",
                     "报表重取成功 旧提示未清", "导出历史 重取 文件格式不符",
                     "导出记录 同一行再次下载", "重取报表 换筛选 迟到下载",
                     "导出任务 重新下载 失败提示"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["224e6f8d"])
                brief = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("任务生成", "本次重取", "浏览器", "同格式", "刷新前",
                             "同一行", "提示", "按钮", "文件"):
                    self.assertIn(term, brief)
                full = tr.render(rows[0], task, full=True)
                for term in ("无效内容", "格式不符", "缺少内容", "双击", "关窗",
                             "换筛选", "下载事件", "行数", "刷新后"):
                    self.assertIn(term, full)
        for task, expected in (("编导 跨页检索 重取报表", "044d53ca"),
                               ("原生下载 下载事件 网络监听", "db50247a"),
                               ("月度目标导入 错误文件重试", "a17b1a3c"),
                               ("首页跨库搜索 失败后重试", "8ed60461"),
                               ("图片库 批量下载 候选响应", "2228a852")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [expected])
                self.assertNotIn("224e6f8d", keys)

    def test_image_batch_download_preserves_response_permission(self):
        for task in ("图片库允许有导出资格的成员批量保存图片，逐项登记下载用途",
                     "图片库批量下载 候选响应允许但管理员看不到按钮",
                     "批量下载图片 保持原有授权", "图片批量导出 原图 同版附件",
                     "图片库 可下载标记 候选数组", "图片下载用途登记",
                     "图片 批量保存 预检时禁用", "图片下载 候选清单 缺少标记"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["2228a852"])
                brief = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("完整响应", "候选数组", "明确允许", "拒绝", "缺失",
                             "按钮", "空选", "预检", "逐项", "用途登记"):
                    self.assertIn(term, brief)
                full = tr.render(rows[0], task, full=True)
                for term in ("文案", "顺序", "重复点击", "选择变化", "同版附件", "新版",
                             "原图", "仅预览", "开关", "管理员", "编导", "剪辑"):
                    self.assertIn(term, full)
        for task, expected in (("脚本库批量导出 默认格式", "718abd5a"),
                               ("受控成片 附件 活动记录", "b816aa5c"),
                               ("图片附件 恢复关联 底栏", "7d4c12ac"),
                               ("浏览器原生下载 下载事件", "db50247a"),
                               ("图片库 预览期间撤权", "7f5553a6"),
                               ("图片批量改分类 图组回查原图", "ef644e99")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [expected])
                self.assertNotIn("2228a852", keys)

    def test_image_group_history_survives_recategorization(self):
        for task in ("图片批量改分类后，按版本回查已保存的图组、原图和批注",
                     "图组成员按当前分类核对，改分类后历史图组少图、批注消失",
                     "图片整理后已保存图组按版本回查原图和批注",
                     "图片分类调整后保留历史图组和批注", "批量改图片分类 保留已保存图组",
                     "图组 单条改分类 换人回看", "图组 批量调整分类 旧图标记",
                     "图组 历史分类 新增候选", "图组 分类不一致 预检调整",
                     "图组批注 按版本筛选 改分类后少图"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["ef644e99"])
                brief = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("单条", "批量", "同一版本", "历史分类", "当前权限",
                             "资源条件", "新增候选", "当前分类", "不自动回填"):
                    self.assertIn(term, brief)
                full = tr.render(rows[0], task, full=True)
                for term in ("第二张", "恢复原分类", "主批注", "回复", "旧图标记",
                             "预检", "新增版本", "编导", "剪辑", "撤权"):
                    self.assertIn(term, full)
        for task, expected in (("图组批注按版本和单图查找", "cb366a7e"),
                               ("图片批注 切换关联组 找回入口图", "e5e69349"),
                               ("盲标封存 人工改分类 重看旧对照", "41d439a0"),
                               ("素材库 待确认 人工锁定后新建议", "9dda11f9"),
                               ("图组换序 交付数量 待验收", "f319b4bc")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [expected])
                self.assertNotIn("ef644e99", keys)

    def test_image_annotation_scope_needs_list_evidence(self):
        for task in ("图组批注按版本和单图查找，核对岗位分工",
                     "图组切换画面后批注范围没变，误把选图记成按单图筛选",
                     "图片批注 按当前版本筛选", "图组跨版 批注查找",
                     "当前图片 主批注计数 回复", "同图新版 批注零条",
                     "图组批注 从移除项返回标记"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["cb366a7e"])
                action = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("画面切换", "批注列表", "全部版本", "当前版本", "当前图片",
                             "主批注", "回复", "零条"):
                    self.assertIn(term, action)
                full = tr.render(rows[0], task, full=True)
                for term in ("原版", "新版", "图片标识", "移除项", "原标记", "清空筛选", "对照表"):
                    self.assertIn(term, full)
        for task, expected in (("图片批注 切换关联组 切回落在首张", "e5e69349"),
                               ("图片批注 指定目标缺失", "e5e69349"),
                               ("图组换序 交付数量 待验收", "f319b4bc"),
                               ("协作消息 成片批注 时间码", "f4c63ac3"),
                               ("涂鸦导出 单图和封面", "640cfff8")):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [expected])
                self.assertNotIn("cb366a7e", keys)

    def test_canvas_rectangle_selection_requires_its_own_evidence(self):
        for task in ("对照参考系统核实画布框选和节点成组，用于岗位试单",
                     "画布 Shift 空白处拖框 只选中一个节点 发生平移",
                     "画布正反向拖框，单层组合整体选中",
                     "画布 快速松手 失焦后残留选择区域",
                     "画布 逐个多选 视图能力", "Vue Flow 框选", "节点 从空白处拖出矩形"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["7affde98"])
                action = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("逐个加选", "Shift", "空白处", "两个节点", "只选中框内两项", "成组", "未平移", "撤销",
                             "最终矩形", "完整包含", "取消", "失焦"):
                    self.assertIn(term, action)
                full = tr.render(rows[0], task, full=True)
                for term in ("框外", "缩放", "屏幕位置", "文档坐标", "拖动复制", "岗位",
                             "快速松手", "正反向", "单层", "保存重开"):
                    self.assertIn(term, full)
        for task, expected in (("画布点选节点 未保存", "2aadc836"),
                               ("画布 关联框失焦 勾选消失", "558aa130"),
                               ("画布节点拖动", "2aadc836"),
                               ("画布 缺镜 补选", "8cf85acd")):
            with self.subTest(task=task):
                self.assertEqual(tr.rank("剪辑工作台", task, limit=1)[0].key, expected)
        self.assertNotIn("7affde98", [r.key for r in tr.rank("复刻台", "画布框选")])

    def test_interaction_comparison_shares_axes_without_repeating_last_second(self):
        for task in ("同屏对比不同成片的逐秒互动曲线，联动播放和悬停",
                     "同屏对比 短片结束后互动曲线仍显示最后一秒点击数",
                     "四支同屏比较点击和流失，支持窄列上报数换行",
                     "同屏对比 互动曲线零线不齐 纵轴错位",
                     "互动曲线 标题和口径换行 核对顶线和零线",
                     "多支视频同屏比较，切换评论和声音",
                     "同屏对比 短片到尾 切换声音和评论",
                     "同屏对比 图例换行 绘图区底边",
                     "作品比较 多版本悬停逐秒点击", "成片对比 曲线峰值 刻度",
                     "共同播放位置 核对互动数据", "长短片 逐秒互动 评论定位"):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["a575403d"])
                action = tr.render(rows[0], task).split("验收摘录")[0]
                for term in ("时间轴", "数值刻度", "悬停", "零值", "未报", "片尾", "最后一秒", "评论",
                             "顶线", "零线", "屏幕坐标", "换行", "声音", "播放器"):
                    self.assertIn(term, action)
                full = tr.render(rows[0], task, full=True)
                for term in ("第 12 秒", "18 次", "第 2 秒", "11 次", "无报表", "第 3 秒",
                             "1366", "四支", "流失", "上报数", "同一行", "图例", "有效片段"):
                    self.assertIn(term, full)
        for task, expected in (("双播放器 同步播放 逐帧前进", "8024a934"),
                               ("广告明细 逐秒互动 近三天", "6e8d0d5f"),
                               ("作品比较 互动切到投放页", "0bb9b005")):
            with self.subTest(task=task):
                self.assertEqual(tr.rank("剪辑工作台", task, limit=1)[0].key, expected)

    def test_ad_detail_passes_effective_dates_to_second_by_second_interaction(self):
        for task, expected in (
            ("广告明细 逐秒互动 近三天", ("近三天", "窗内", "窗外", "统计数", "返回")),
            ("近三天广告明细 进入逐秒互动 变三十天", ("三十天", "版本", "账户", "归因期")),
            ("广告明细 逐秒曲线 归因期", ("起止日", "服务端", "界面", "统计数")),
            ("逐秒互动 日期范围", ("窗内", "窗外", "返回")),
            ("近三天报表 逐秒日期 同窗", ("前一天", "仅一天", "完整三天", "统计数", "汇总")),
            ("逐秒互动 页签 首末日", ("页签", "请求", "首末日", "账户", "归因期", "版本")),
            ("逐秒互动 返回 恢复分组", ("返回", "查询", "分组")),
            ("广告明细 逐秒互动 窗口外前一天", ("前一天", "窗外", "仅一天", "起止日")),
            ("分日 逐秒互动 当天", ("分日", "起日", "止日", "当天")),
            ("独立打开 逐秒互动 默认周期", ("独立打开", "默认周期", "上级范围")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["6e8d0d5f"])
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in expected:
                    self.assertIn(term, excerpt)
        for task, key in (
            ("作品比较 互动切到投放页 有日账却显示为空", "0bb9b005"),
            ("逐秒点击有值 投放为空", "0bb9b005"),
            ("脚本库 作品详情 归因期 首查", "4937cdd0"),
            ("平台核对 归因期 日期 翻页", "4f34cc16"),
        ):
            with self.subTest(task=task):
                keys = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(keys[:1], [key])
                self.assertNotIn("6e8d0d5f", keys)
        self.assertNotIn("6e8d0d5f", [r.key for r in tr.rank("达人后台", "广告明细 逐秒互动 近三天")])

    def test_comparison_keeps_attribution_dates_and_visible_amounts(self):
        tabs = "作品比较 互动切到投放页 有日账却显示为空"
        amount = "成片对比 非默认归因 缩短一天 两种权限 金额"
        empty = "投放日账 无记录 真零值 权限"
        for query in (tabs, amount, empty, "对比窗口 投放页 近三天", "作品对比 互动页 明细金额",
                      "作品对比 非默认归因", "投放页 近三天 默认归因", "对比窗口与明细日期不一致",
                      "非默认归因 切页", "逐秒点击有值 投放为空", "成片对比 投放账户 金额"):
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query, limit=1)], ["0bb9b005"])
        for query, expected in (("投放账户 授权增量", "8f71c0ec"),
                                ("平台核对 归因期 日期 翻页", "4f34cc16"),
                                ("日结核对 投放日期 归因期", "4f34cc16"),
                                ("截图金额 明细金额", "bc73d292"),
                                ("审片 删镜 同步比较 末帧", "8024a934")):
            self.assertEqual([r.key for r in tr.rank("剪辑工作台", query)], [expected])
        rows = tr.rank("剪辑工作台", "0bb9b005")
        self.assertEqual(len(rows), 1)
        first = tr.render(rows[0], tabs).split("验收摘录")[-1]
        for word in ("互动", "投放", "请求", "日期", "归因"):
            self.assertIn(word, first)
        totals = tr.render(rows[0], amount).split("验收摘录")[-1]
        for word in ("缩短一天", "权限", "金额"):
            self.assertIn(word, totals)
        states = tr.render(rows[0], empty).split("验收摘录")[-1]
        for word in ("无记录", "真零值", "无权"):
            self.assertIn(word, states)

    def test_admin_object_filter_is_applied_before_the_first_query(self):
        entry = "管理员 从指定账户进入 首屏显示全部记录 手动查询才正确"
        logs = "授权记录 操作记录 首个请求没带对象条件"
        clear = "操作记录 清空对象 查全部 再筛选"
        for query in (entry, logs, clear, "账户详情 跳转记录 首查", "授权记录 首屏全部 手动查询才对",
                      "指定账户 首屏全部", "账户详情 授权记录 首次查询", "从账户详情进入操作记录",
                      "操作记录 入口条件丢失", "授权记录 操作记录 首次查询没带对象条件",
                      "操作记录 首次没带筛选条件", "指定账号 首次查询 全部可见",
                      "管理员 操作日志 入口默认值", "管理员从指定账户查授权记录"):
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query, limit=1)], ["4937cdd0"])
        for query, expected in (("管理员队列 首次查询", "b5454011"),
                                ("操作记录 查询失败 重试", "b5454011"),
                                ("操作记录 首次查询失败 重试", "b5454011"),
                                ("队列弹窗 分栏 读取df失败", "b5454011"),
                                ("授权记录 首屏空列表", "b5454011"),
                                ("平台核对 首次查询", "4f34cc16"),
                                ("账户授权 跨账户 消耗汇总", "8f71c0ec")):
            self.assertEqual([r.key for r in tr.rank("剪辑工作台", query, limit=1)], [expected])
        rows = tr.rank("剪辑工作台", "4937cdd0")
        self.assertEqual(len(rows), 1)
        first = tr.render(rows[0], entry).split("验收摘录")[-1]
        for word in ("首个请求", "对象标识", "总数", "手动查询"):
            self.assertIn(word, first)
        reset = tr.render(rows[0], clear).split("验收摘录")[-1]
        for word in ("清空", "管理员可见", "再筛选"):
            self.assertIn(word, reset)

    def test_work_detail_first_query_carries_effective_dates_and_attribution(self):
        first = "脚本库 作品详情 首次打开 金额不一致 日期归因期"
        focus = "作品详情 归因期 自动聚焦 遮住金额列"
        for task in (first, focus, "脚本库 作品详情", "脚本库 归因期 首次查询",
                     "作品详情 起日 止日 首个请求", "作品详情 首次没有消费 手动查询才有",
                     "作品详情 非默认周期 非零金额", "作品详情 回到列表保留原选择",
                     "报表 带条件跳转 首查", "作品详情 延迟赋值"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["4937cdd0"])
        for task, key in (("脚本库 预填 SKU 失焦重选", "b9c9ce37"),
                          ("作品对比 投放 非默认归因 切页", "0bb9b005"),
                          ("平台核对 自动聚焦 账户首行", "822d907e")):
            with self.subTest(task=task):
                matches = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(matches[:1], [key])
                self.assertNotIn("4937cdd0", matches)
        rows = tr.rank("自动剪辑工具", "4937cdd0")
        self.assertEqual(len(rows), 1)
        for task, terms in ((first, ("首个请求", "起日", "止日", "归因期", "非零", "手动查询")),
                            ("报表 带条件跳转 首查", ("首个请求", "手动查询")),
                            (focus, ("自动聚焦", "金额列", "回到列表"))):
            with self.subTest(task=task):
                excerpt = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)

    def test_registration_layout_names_and_focus_do_not_break_first_precheck(self):
        layout = "平台作品登记 分栏补名 打不开"
        direct = "单条卡审 直接点核对 预检为零"
        changed = "作品登记 改值取消确认 退出无写入"
        entries = "卡审 单条和批量 入口"
        for task in (layout, direct, changed, entries, "新建登记表单 分栏没有控件",
                     "登记表单 失焦重绑主按钮 首次点击丢失", "核对按钮 按下抬起 失焦",
                     "平台作品登记 单条卡审 分栏误判 失焦重绑核对按钮",
                     "原生弹窗 分栏被命名 没有输入实例", "原生框架模拟 分栏补名",
                     "卡审 最后一个字段 预检失效", "登记表单 主按钮身份"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["c4eb34f2"])
        row, = tr.rank("自动剪辑工具", "c4eb34f2")
        for task, terms in ((layout, ("构造前", "补名", "输入实例", "模拟")),
                            ("单条卡审 登记表单打不开", ("补名", "输入实例")),
                            ("平台作品登记 单条卡审 首次点击核对", ("一次预检", "零写入")),
                            (direct, ("最后一个字段", "按下", "抬起", "同一按钮", "一次预检", "零写入")),
                            (changed, ("改值", "取消确认", "重新核对", "退出", "回读")),
                            (entries, ("单条", "批量", "作品登记", "卡审", "390", "1366", "1920"))):
            with self.subTest(task=task):
                excerpt = tr.render(row, task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, key in (("管理员队列 首次查询", "b5454011"),
                          ("管理员队列 分栏补名", "b5454011"),
                          ("团队模板 重置 空列表", "2d724fc7"),
                          ("投放账户 失焦 核对结果消失", "32103b0c"),
                          ("账户多选 首次点击无效", "4b1d8f00"),
                          ("个人作品 首次点击 收藏", "33cb20c0"),
                          ("店铺授权 分栏 错行", "a55227b3"),
                          ("取片预检 单条 批量", "32d5a306")):
            with self.subTest(task=task):
                matches = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(matches[:1], [key])
                self.assertNotIn("c4eb34f2", matches)

    def test_shared_heading_selects_the_right_check(self):
        admin = tr.rank("自动剪辑工具", "b5454011")[0]
        reset = tr.rank("自动剪辑工具", "2d724fc7")[0]
        self.assertEqual(admin.source, reset.source)
        registration = tr.rank("自动剪辑工具", "c4eb34f2")[0]
        self.assertEqual(admin.source, registration.source)
        self.assertNotIn("卡审", "".join(admin.checks))
        self.assertNotIn("操作记录", "".join(registration.checks))
        self.assertNotEqual(admin.checks, reset.checks)
        self.assertIn("管理员", "".join(admin.checks))
        self.assertNotIn("管理员", "".join(reset.checks))

    def test_multiple_hits_are_bounded_and_can_be_expanded(self):
        query = "手机 窄屏 保存按钮 焦点 表格 试听"
        hits = tr.rank("自动剪辑工具", query)
        self.assertGreater(len(hits), 1)
        self.assertLessEqual(len(hits), 3)
        self.assertEqual(tr.rank("自动剪辑工具", query, limit=1), hits[:1])
        for hit in hits:
            self.assertEqual(tr.rank("自动剪辑工具", hit.key), [hit])

    def test_pickup_receipt_and_per_version_personal_links_have_separate_caps(self):
        receipt = "取片回执 200 条 过滤已有项和无权限候选"
        select = "补充个人关联 本版已有99条 剩余容量 只选一条"
        mixed = "批量取片 部分成功 已取回素材 补充关联"
        for query in (receipt, select, mixed, "选片上限 批量取片 过滤已有和无权限候选",
                      "取片回执 101条", "取片回执 201 条", "选片清单 扩到200条",
                      "个人选片清单上限", "个人关联候选 选片清单", "取片后补关联",
                      "取回的素材 补关联", "补充关联 候选 上限",
                      "个人关联 101条", "取片回执 200 条 个人关联补充一条 每版 100 项"):
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query, limit=1)], ["06e18270"])
        for query, expected in (("个人标签 101条 权限过滤", "77ae25e5"),
                                ("批量标签 500条 选片清单", "77ae25e5"),
                                ("取片弹窗 混合素材 取消后重开", "32d5a306"),
                                ("取片预览 跳过中间受限项 保留原有顺序", "48583a21")):
            with self.subTest(query=query):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", query, limit=1)], [expected])
        rows = tr.rank("自动剪辑工具", "06e18270")
        self.assertEqual(len(rows), 1)
        for query, targets in ((receipt, ("200", "201", "已有", "无权限")),
                               (select, ("99", "100", "101", "剩余容量")),
                               (mixed, ("部分成功", "已取回", "未取回"))):
            output = tr.render(rows[0], query)
            self.assertIn("200", output.split("验收摘录")[0])
            self.assertIn("100", output.split("验收摘录")[0])
            for word in targets:
                self.assertIn(word, output.split("验收摘录")[-1])
        old = tr.rank("剪辑工作台", "77ae25e5")[0]
        self.assertNotIn("个人选片清单最多容纳 100 条", tr.render(old, old.key))

    def test_first_personal_tag_in_batch_editor_separates_creation_and_linking(self):
        first = "资源批量调整中首次使用个人标签没有可操作入口"
        cancel = "个人标签 空目录 取消创建"
        reuse = "新建个人标签 两条文案预检 取消关联 图片复用"
        save = "个人标签 已有目录 保存关联 重开"
        private = "编导查看同一资源 剪辑的私人标签"
        for task in (first, cancel, reuse, save, private, "个人标签为空 批量调整没法新建",
                     "首次用个人标签", "个人标签没法新建", "个人标签没法创建", "个人标签没有选项",
                     "剪辑没有个人标签", "首次使用个人标签 目录为空 没有新建入口",
                     "剪辑 个人标签 空目录", "图片文案 批量调整 新建个人标签",
                     "个人标签 取消创建", "个人标签 只有空选项", "个人标签 没有创建入口",
                     "创建个人标签 必须先关联原片", "个人标签 取消关联", "个人标签 批量调整 预检文案"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["d6a69d8a"])
        row, = tr.rank("自动剪辑工具", "d6a69d8a")
        for task, terms in ((first, ("空目录", "剪辑", "批量调整", "原片", "创建")),
                            ("个人标签为空 批量调整没法新建", ("空目录", "直接新建", "无须先关联原片")),
                            (cancel, ("取消创建", "目录", "关联", "不变")),
                            (reuse, ("勾选", "两条文案", "预检", "取消关联", "图片", "复用")),
                            (save, ("已有目录", "保存关联", "重开", "原片")),
                            (private, ("编导", "同一资源", "私人标签", "剪辑"))):
            with self.subTest(task=task):
                excerpt = tr.render(row, task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, key in (("个人标签 101条 权限过滤", "77ae25e5"),
                          ("个人标签 回车后自动保存", "188c2d0d"),
                          ("个人标签 取消后已写入", "188c2d0d"),
                          ("个人标签 重登 标签预设", "ff3f7bd1"),
                          ("上传 缺少必填标签 发布", "9ea9e336"),
                          ("资源详情 标签按钮 间距", "1df7fca0")):
            with self.subTest(task=task):
                matches = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(matches[:1], [key])
                self.assertNotIn("d6a69d8a", matches)

    def test_enter_in_live_filter_does_not_submit_ready_delivery(self):
        for task, terms in (
            ("选够作品后在交付搜索框回车会触发提交", ("零选择", "正好达标", "超额", "零次")),
            ("交付弹窗 实时搜索 回车误提交", ("交付请求", "零次")),
            ("实时筛选框 回车 主操作", ("零次", "正好达标")),
            ("跨次搜索勾选 中文输入法确认", ("候选", "上屏", "保留")),
            ("交付搜索框 取消 明确点击 重开", ("回读", "一次", "取消")),
            ("取片 脚本分发 独立筛选 回车", ("取片", "脚本分发", "选择")),
            ("交付搜索框 Enter 选够一条", ("交付请求", "零次")),
        ):
            with self.subTest(task=task):
                rows = tr.rank("剪辑工作台", task, limit=1)
                self.assertEqual([r.key for r in rows], ["69a7f167"])
                check = tr.render(rows[0], task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, check)
        for task, key in (("中文候选确认 弹窗回车误提交", "188c2d0d"),
                          ("输入后直接点击第一条", "4b1d8f00"),
                          ("任务集 原片交付", "325cf947")):
            with self.subTest(task=task):
                hits = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(hits[0], key)
                self.assertNotIn("69a7f167", hits)

    def test_enter_confirms_one_tag_without_saving_the_dialog(self):
        enter = "个人标签 回车后自动保存"
        ime = "标签 中文输入法候选确认 误提交"
        cancel = "多值输入 回车添加标签 取消不写入"
        save = "个人标签 明确保存 跨账号隔离"
        for task in (enter, ime, cancel, save, "编辑个人标签 按Enter弹窗关闭",
                     "多值输入 回车 弹窗关闭", "中文候选确认 弹窗回车误提交",
                     "标签框 回车确认输入项", "个人标签 取消后已写入"):
            with self.subTest(task=task):
                self.assertEqual([r.key for r in tr.rank("剪辑工作台", task, limit=1)], ["188c2d0d"])
        row, = tr.rank("自动剪辑工具", "188c2d0d")
        for task, terms in ((enter, ("弹窗仍在", "取消", "存储", "原值")),
                            (cancel, ("弹窗仍在", "取消", "存储", "原值")),
                            (ime, ("中文输入法", "候选", "上屏", "提交")),
                            (save, ("保存按钮", "重开", "筛选", "另一账号"))):
            with self.subTest(task=task):
                excerpt = tr.render(row, task).split("验收摘录")[-1]
                for term in terms:
                    self.assertIn(term, excerpt)
        for task, key in (("个人标签 101条 权限过滤", "77ae25e5"),
                          ("个人标签 筛选预设 标签名称", "ff3f7bd1"),
                          ("台词输入 中文输入法 快速输入 抢焦点", "7979ae83")):
            with self.subTest(task=task):
                matches = [r.key for r in tr.rank("剪辑工作台", task)]
                self.assertEqual(matches[0], key)
                self.assertNotIn("188c2d0d", matches)

    def test_table_and_evidence_boundaries(self):
        row = tr.rank("自动剪辑工具", "个人标签500条")[0]
        output = tr.render(row, row.key)
        self.assertIn("501", output)
        self.assertIn("101", output)
        self.assertNotIn("第 18 版", output)

    def test_current_source_is_read_without_reinstalling(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / tr.INDEX).write_text("## 测试项目\n- `P1` 版本号\n", encoding="utf-8")
            file = root / "项目提示词" / "测试项目.md"
            file.parent.mkdir()
            for step in ["打开版本列表", "打开版本列表并重新读取"]:
                file.write_text("1. **版本**　" + step, encoding="utf-8")
                self.assertEqual(tr.rank("测试项目", "版本号", root=root)[0].checks, [step])
            file.write_text("", encoding="utf-8")
            with self.assertRaises(ValueError):
                tr.rank("测试项目", "版本号", root=root)

    def test_foreign_working_directory_remains_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = subprocess.run([sys.executable, "-X", "utf8", "-B", str(Path(tr.__file__).resolve()),
                                  "Fynix 剪辑工作台", "摄像 上传 刷新后重新选择 同名不同内容 进度不能丢"],
                                 cwd=tmp, check=True, capture_output=True, encoding="utf-8")
            self.assertIn("b4407f52", run.stdout)
            self.assertIn("分块请求", run.stdout)
            self.assertIn("补传字节", run.stdout)
            self.assertEqual(list(Path(tmp).iterdir()), [])


if __name__ == "__main__":
    unittest.main()
