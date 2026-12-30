"""Offline hook events. No Codex turns, edits outside temp dirs, or business actions."""
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from scripts import fynix_hooks as h


STUDIO = "D:/自动剪辑/FynixStudio"


def event(command, tool="Bash", phase=h.PRE, cwd=STUDIO, turn="trial"):
    return dict(session_id="private-session", turn_id=turn, cwd=cwd, hook_event_name=phase,
                tool_name=tool, tool_input={"command": command}, tool_response="PRIVATE-RESULT",
                transcript_path="do-not-read.jsonl")


def edit(filename, line, **kwargs):
    return event(f"*** Begin Patch\n*** Update File: {filename}\n@@\n+{line}\n*** End Patch",
                 "apply_patch", **kwargs)


class FynixHooks(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.tmp = Path(folder.name)
        self.state = self.tmp / "state"

    def tip(self, e):
        result = h.handle(e, self.state)
        if not result:
            return ""
        self.assertEqual(set(result), {"hookSpecificOutput"})
        obj = result["hookSpecificOutput"]
        self.assertEqual(set(obj), {"hookEventName", "additionalContext"})
        self.assertEqual(obj["hookEventName"], e["hook_event_name"])
        self.assertLess(len(obj["additionalContext"]), 410)
        return obj["additionalContext"]

    def test_no_chat_stop_content_read_commands_or_browser_without_dev_activity(self):
        for e in [event("git status"), event("Get-Content tests/test_upload.py"),
                  event("git diff --check"), event("python -c \"print('test')\""),
                  event("rg pytest ."), event("python -X utf8 -B scripts/task_rules.py 通用 功能"),
                  event("git log -1"), event("Write-Output 'pytest'"),
                  event("git push", phase="Stop"), event("pytest", phase="UserPromptSubmit"),
                  edit("docs/notes.md", "npm test"), edit("report.txt", "git push"),
                  event("some browser action", "mcp__cua_repl__js"),
                  event("ignored", "mcp__unrelated__read"), event("python --version")]:
            with self.subTest(e=e):
                self.assertEqual(self.tip(e), "")
        self.assertFalse(self.state.exists())

    def test_case_moves_from_edit_to_acceptance_report_and_delivery_only_once(self):
        a = edit("app/bookings.py", "retry(request_id)")
        self.assertIn("620747e5", self.tip(a))
        self.assertEqual(self.tip(a), "")
        self.assertIn("620747e5", self.tip(edit("qa/test_receipt.py", "assert result")))
        check = self.tip(event("pytest -q"))
        self.assertIn("验收前", check)
        self.assertIn("同一回执", check)
        self.assertEqual(self.tip(event("pytest -q")), "")
        report = self.tip(event("pytest -q", phase=h.POST))
        for term in ("汇报前", "620747e5", "跳过", "预期失败", "Daybreak", "未经本次确认不启动"):
            self.assertIn(term, report)
        self.assertEqual(self.tip(event("pytest -q", phase=h.POST)), "")
        self.assertIn("交付前", self.tip(event("git push")))
        self.assertEqual(self.tip(event("git push")), "")
        self.assertIn("620747e5", self.tip(dict(a, turn_id="another")))
        self.assertNotIn("620747e5", self.tip(event("pytest", turn="unrelated")))

    def test_studio_reports_and_delivery_remind_to_check_screenshot_target(self):
        for cwd in (STUDIO, "D:/other"):
            self.tip(event("pytest", cwd=cwd))
            for e in (event("pytest", phase=h.POST, cwd=cwd), event("git commit -m example", cwd=cwd)):
                tip = self.tip(e)
                self.assertIn("跳过", tip)
                if cwd == STUDIO:
                    for term in ("a7e87605", "回执", "图片文件", "目录", "画面"):
                        self.assertIn(term, tip)
                else:
                    self.assertNotIn("a7e87605", tip)
                self.assertEqual(self.tip(e), "")

    def test_browser_does_not_consume_code_or_read_non_dev_sessions(self):
        self.tip(edit("bookings.py", "retry(request_id)"))
        self.assertEqual(self.tip(event("hidden", "mcp__cua_repl__js", turn="other")), "")
        self.assertIn("验收前", self.tip(event("hidden", "mcp__cua_repl__js")))
        self.assertEqual(self.tip(event("hidden", "mcp__playwright__browser_click")), "")

    def test_multiple_project_surfaces_and_neighboring_cases(self):
        for i, (cwd, filename, change, case) in enumerate((
                ("D:/自动剪辑", "FynixStudio/app/bookings.py", "retry(request_id)", "620747e5"),
                (STUDIO, "script_exchange.js", "expires_at", "75ea3d98"),
                (STUDIO, "script_exchange.js", "open_at", "6a5a05f3"),
                (STUDIO, "category_picker.js", "sub_category.set_value()", "490b1f80"),
                (STUDIO, "handoff.js", "video_category", "5533a6ae"),
                (STUDIO, "handoff.js", "search.onEnter()", "69a7f167"),
                (STUDIO, "review_frames.js", "vfr", "7c45fd8b"),
                (STUDIO, "task_compare.js", "mobile", "4b93e17a"),
                ("D:/Fynix达人业务后台", "trials/creator_selection.py", "select", "P1"),
                ("D:/视频复刻提示词agent", "src/prompt.js", "audio", "P2"))):
            with self.subTest(filename=filename):
                self.assertIn("[" + case + "]", self.tip(edit(filename, change, cwd=cwd, turn=str(i))))

    def test_unknown_game_sibling_and_mixed_targets_only_use_generic_guidance(self):
        for i, (cwd, path) in enumerate((
                ("D:/自动剪辑", "MixCut/bookings.py"),
                ("D:/自动剪辑/FynixStudio-bak", "bookings.py"),
                ("D:/other/FynixStudio", "bookings.py"),
                ("D:/视频复刻提示词agent", "game/prompt.js"),
                ("D:/视频复刻提示词agent/Game", "src/prompt.js"),
                (STUDIO, "../MixCut/bookings.py"), (STUDIO, "D:/other/bookings.py"))):
            with self.subTest(cwd=cwd):
                tip = self.tip(edit(path, "retry(request_id)", cwd=cwd, turn=str(i)))
                self.assertIn("写入", tip)
                self.assertNotIn("620747e5", tip)
                self.assertNotIn("P2", tip)
        self.assertEqual(h.project(STUDIO, ["bookings.py", "../MixCut/a.py"]), h.GENERAL)

    def test_task_assignee_refresh_advisory(self):
        for i, (path, line) in enumerate((("task_publish.js", "refreshAssigneeOptions(task_type)"),
                                         ("batch_tasks.js", "copyTask({assignee, taskType})"),
                                         ("workbench.js", "发单 换任务类型 刷新责任人候选"),
                                         ("tasks.js", "脚本派发 必须指定成员"))):
            e = edit(path, line, turn=str(i))
            tip = self.tip(e)
            for term in ("ab1b1bf6", "成员标识", "公开领取", "重选", "脚本派发"):
                self.assertIn(term, tip)
            verify = self.tip(event("npm test", turn=str(i)))
            for term in ("ab1b1bf6", "实际收件人", "提交"):
                self.assertIn(term, verify)
            self.assertIn("ab1b1bf6", self.tip(event("git commit", turn=str(i))))
            self.assertNotIn("ab1b1bf6", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("task_publish.js", "deadline = getDeadline()"),
                           ("raw_clip.js", "原片指定成员 开放查看"),
                           ("task_set.js", "默认负责人 首开选参考片")):
            self.assertNotIn("ab1b1bf6", self.tip(edit(path, line, turn=path)))

    def test_home_search_retry_advisory(self):
        for i, (path, line) in enumerate((("home_search.js", "retryButton.onclick = query"),
                                         ("workbench.js", "首页跨库检索 失败后重试"),
                                         ("global_search.js", "retry({ explicitSubmit, autoSelect })"))):
            e = edit(path, line, turn=str(i))
            tip = self.tip(e)
            for term in ("8ed60461", "显式提交", "跨库", "最近搜索", "限定单库"):
                self.assertIn(term, tip)
            verify = self.tip(event("npm test", turn=str(i)))
            for term in ("8ed60461", "重试", "实际请求", "最近搜索"):
                self.assertIn(term, verify)
            self.assertIn("8ed60461", self.tip(event("git commit", turn=str(i))))
            self.assertNotIn("8ed60461", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("home_search.js", "setDefaultType('all')"),
                           ("upload.js", "retryButton.onclick = query"),
                           ("workbench.js", "处理进度 空响应 重试")):
            self.assertNotIn("8ed60461", self.tip(edit(path, line, turn=path)))

    def test_filter_preset_route_reminder(self):
        for i, (path, line) in enumerate((("personal_filters.js", "frappe.route_options = { product, sku }"),
                                         ("library.js", "应用含产品和 SKU 的筛选预设后刷新"),
                                         ("library.js", "切换含产品和 SKU 的预设，刷新后保持"),
                                         ("filter_presets.js", "applyPreset(product, sku)"))):
            e = edit(path, line, turn=str(i))
            tip = self.tip(e)
            for term in ("65d88e06", "非空", "地址条件", "路由参数", "原片名", "刷新"):
                self.assertIn(term, tip)
            self.assertNotIn("65d88e06", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("library.js", "选好产品直接打开个人筛选预设"),
                           ("filters.js", "frappe.route_options = {product, sku}"),
                           ("camera_preset.js", "applyPreset(product, sku)")):
            self.assertNotIn("65d88e06", self.tip(edit(path, line, turn=path)))

    def test_product_blur_before_personal_filter_first_open(self):
        for i, (path, line) in enumerate((("personal_filters.js", "onchange(product, keyword.trim())"),
                                         ("library.js", "选产品直接打开个人筛选"),
                                         ("image_library.js", "openPersonalFilter(product)"))):
            e = edit(path, line, turn=str(i))
            tip = self.tip(e)
            for term in ("7618dba9", "原按钮", "同值失焦", "手动刷新", "预设"):
                self.assertIn(term, tip)
            self.assertNotIn("7618dba9", self.tip(dict(e, cwd="D:/other")))
        self.assertNotIn("7618dba9", self.tip(edit("products.js", "清除产品 保留关键词")))
        self.assertNotIn("7618dba9", self.tip(edit("personal_filters.js", "保存个人筛选 命名弹窗", turn="name")))

    def test_naming_child_close_guard_does_not_capture_unrelated_visibility(self):
        for i, (path, line) in enumerate((("personal_filters.js", "if (name_dialog.is_visible) return"),
                                         ("upload_template.js", "namingDialog.show()"),
                                         ("library.js", "保存个人筛选 命名弹窗"))):
            e = edit(path, line, turn=str(i))
            tip = self.tip(e)
            for term in ("95af58c5", "实际关闭事件", "原窗口", "Esc", "迟到提交"):
                self.assertIn(term, tip)
            self.assertNotIn("95af58c5", self.tip(dict(e, cwd="D:/other")))
        self.assertNotIn("95af58c5", self.tip(edit("filters.js", "个人筛选 恢复标签名称", turn="label")))

    def test_new_dialog_guard_reuses_existing_reopen_rule(self):
        for i, line in enumerate(("if (dialog.is_visible) return", "if (otherDialog?.is_visible) { return",
                                  "if (dlg && dlg.is_visible) return;")):
            e = edit("new_view.js", line, turn=str(i))
            tip = self.tip(e)
            self.assertIn("e3789805", tip)
            self.assertIn("实际关闭事件", tip)
            self.assertNotIn("95af58c5", tip)
            self.assertNotIn("e3789805", self.tip(dict(e, cwd="D:/other")))
        for i, line in enumerate(("if (!dialog.is_visible) return", "if (row.is_visible) return",
                                  "const visible = dialog.is_visible")):
            self.assertNotIn("e3789805", self.tip(edit("new_view.js", line, turn="other" + str(i))))

    def test_filename_tag_receipt_does_not_capture_plain_upload_progress(self):
        for i, (path, line) in enumerate((("upload.js", "文件名匹配标签 上传回执"),
                                         ("transfer_queue.py", "filename_match_status"),
                                         ("receipts.js", "已补充 待核对 手选优先 无命中"))):
            e = edit(path, line, turn=str(i))
            tip = self.tip(e)
            for term in ("7d82afae", "只计一次", "手选优先", "重开", "人工锁"):
                self.assertIn(term, tip)
            self.assertNotIn("7d82afae", self.tip(dict(e, cwd="D:/other")))
        for i, line in enumerate(("续传时对照文件名和大小", "上传 缺少必填标签 待核对", "match_filename(size)",
                                  "分类建议 手选优先")):
            self.assertNotIn("7d82afae", self.tip(edit("upload.js", line, turn="plain" + str(i))))

    def test_template_search_reminds_only_for_relevant_studio_changes(self):
        for i, (path, line) in enumerate((("workflow_templates.js", "filterByNodeName(query)"),
                                         ("favorites.js", "收藏页按节点名查找模板"),
                                         ("gallery.js", "内置模板忽略大小写和空格"),
                                         ("template_gallery.js", "favorites.filter(matches)"))):
            e = edit(path, line, turn=str(i))
            reminder = self.tip(e)
            for term in ("dab3781e", "只命中节点名", "原词", "收藏页", "复用弹框", "去空格的小写词", "已存记录"):
                self.assertIn(term, reminder)
            self.assertNotIn("dab3781e", self.tip(dict(e, cwd="D:/other")))
        self.assertNotIn("dab3781e", self.tip(edit("favorites.js", "个人作品 搜索 收藏")))
        self.assertNotIn("dab3781e", self.tip(edit("templates.py", "团队模板 分镜扩展列 复制")))
        self.assertNotIn("dab3781e", self.tip(edit("records.js", "已存记录 日期 规格 筛选", turn="saved")))

    def test_browser_qa_signout_evidence_after_page_close(self):
        for i, (path, line) in enumerate((("qa/test_export.js", "verifyLogoutAfterPageClose()"),
                                         ("browser_qa.py", "check_logout_result()"),
                                         ("tests/export.spec.js", "浏览器验收 主账号和协同账号 提前关页"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for term in ("570527a7", "同一隔离上下文", "身份复查", "未通过"):
                self.assertIn(term, tip)
            verify = self.tip(event("npm test", turn=turn))
            for term in ("570527a7", "提前关页", "超时", "身份复查"):
                self.assertIn(term, verify)
            self.assertIn("570527a7", self.tip(event("npm test", phase=h.POST, turn=turn)))
            self.assertIn("570527a7", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("570527a7", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("gallery.js", "logout()"), ("qa/test_export.js", "page.close()"),
                           ("qa/test_gallery.js", "成片库 审片弹窗退出登录 401"),
                           ("qa/test_groups.py", "临时工作组 清退 默认队列")):
            self.assertNotIn("570527a7", self.tip(edit(path, line, turn=line)))

    def test_multitrack_lock_only_keeps_current_cut(self):
        for i, (path, line) in enumerate((("multitrack.py", "save_lock_only(project)"),
                                         ("multi_track.js", "invalidateRoughCut()"),
                                         ("qa/test_multitrack.py", "check_audio_config_revision()"),
                                         ("qa/test_workbench.js", "主表解锁 保留原粗剪"),
                                         ("timeline.js", "多轨编辑 解除锁定 手动保存"),
                                         ("qa/test_workbench.js", "多轨 静音和锁定同时修改"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for term in ("220fe67c", "只改锁定", "配置修订", "粗剪", "重新生成"):
                self.assertIn(term, tip)
            verify = self.tip(event("npm test", turn=turn))
            for term in ("220fe67c", "未配置", "静音", "播放"):
                self.assertIn(term, verify)
            self.assertIn("220fe67c", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("220fe67c", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("timeline.js", "setLockedShotReadOnly(row)"),
                           ("qa/test_workbench.js", "音频引用 进入历史工程 撤权粗剪"),
                           ("multi_track.js", "preview.toggleMute()"),
                           ("multi_track.js", "playRoughCut()"),
                           ("qa/test_multitrack.js", "时间线 锁定首镜 按行号移动"),
                           ("qa/test_multitrack.js", "时间线 锁定镜头 原片只读"),
                           ("qa/test_workbench.js", "多轨 口播校时 手动字幕 混排"),
                           ("qa/test_workbench.js", "锁定首镜 按行号移动")):
            self.assertNotIn("220fe67c", self.tip(edit(path, line, turn=line)))

    def test_locked_shot_position_protects_indirect_moves_and_insertions(self):
        for i, (path, line) in enumerate((("timeline.js", "moveRowByNumber(row, target)"),
                                         ("timeline_grid.js", "canInsertBeforeLockedShot()"),
                                         ("qa/test_timeline.py", "press('Control+Shift+ArrowUp')"),
                                         ("qa/test_workbench.js", "锁定首镜 第二镜按行号移动至第一行"),
                                         ("qa/test_timeline.js", "时间线 锁定镜头 快捷键插入首行"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for term in ("8aa7aa2d", "按行号移动", "插入", "锁定"):
                self.assertIn(term, tip)
            verify = self.tip(event("npm test", turn=turn))
            for term in ("8aa7aa2d", "第二镜", "Ctrl+Shift", "1、2、3"):
                self.assertIn(term, verify)
            self.assertIn("8aa7aa2d", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("8aa7aa2d", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("timeline.js", "setLockedShotReadOnly(row)"),
                           ("qa/test_timeline.js", "出点按 Tab 保存前临时空行"),
                           ("qa/test_storyboard.js", "移动镜头 指定镜号合并"),
                           ("qa/test_sku.js", "press('Control+Shift+ArrowUp')"),
                           ("qa/test_workbench.js", "锁定首镜 原片只读 长文件名")):
            self.assertNotIn("8aa7aa2d", self.tip(edit(path, line, turn=line)))

    def test_timeline_locked_shot_readonly_and_active_filename(self):
        for i, (path, line) in enumerate((("timeline.js", "setLockedShotReadOnly(row)"),
                                         ("timeline.css", ".locked-row .filename { white-space: normal; }"),
                                         ("qa/test_timeline.js", "checkSavedShotLock()"),
                                         ("qa/test_workbench.js", "锁定首镜仍可编辑 激活行长文件名截断"),
                                         ("qa/test_timeline.js", "时间线 解除锁定 保存前仍只读"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for term in ("82143755", "只读", "手动保存", "换行"):
                self.assertIn(term, tip)
            verify = self.tip(event("npm test", turn=turn))
            for term in ("82143755", "激活", "普通行", "1366"):
                self.assertIn(term, verify)
            self.assertIn("82143755", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("82143755", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("timeline.js", "fill_empty_shot_and_press_tab()"),
                           ("qa/test_manual.js", "三镜脚本 手动选片 锁定首镜"),
                           ("qa/test_workbench.js", "同屏对比 首镜锁定 改入点"),
                           ("qa/test_timeline.js", "保存前临时空行"),
                           ("upload.css", ".locked-row .filename { display: block; }")):
            self.assertNotIn("82143755", self.tip(edit(path, line, turn=line)))

    def test_timeline_pre_save_assertions(self):
        for i, (path, line) in enumerate((("qa/test_timeline.js", "assertRowsBeforeSave(rows)"),
                                         ("qa/test_manual.js", "三镜脚本 手动选片 锁定首镜"),
                                         ("timeline.js", "出点按 Tab 保存前临时空行"),
                                         ("qa/test_timeline.py", "fill_empty_shot_and_press_tab()"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for term in ("e8e84e91", "保存前", "完全空白", "重开", "恰好三镜"):
                self.assertIn(term, tip)
            verify = self.tip(event("npm test", turn=turn))
            for term in ("e8e84e91", "Tab", "三镜", "首镜"):
                self.assertIn(term, verify)
            self.assertIn("e8e84e91", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("e8e84e91", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("qa/test_sku.js", "子表 赠品 Tab 保存前多一行"),
                           ("qa/test_player.js", "出点 暂停拖动")):
            self.assertNotIn("e8e84e91", self.tip(edit(path, line, turn=line)))
        for line in ("时间线 出点 Tab 保存后仍有第四镜", "三镜脚本 手动选片 保存后多存第四镜",
                     "时间线填空镜 重开后多出第四镜"):
            tip = self.tip(edit("qa/test_timeline.js", line, turn=line))
            self.assertIn("5b02b36f", tip)
            self.assertNotIn("e8e84e91", tip)

    def test_local_project_copy_path_and_feedback(self):
        for i, (path, line) in enumerate((("local_project_copy.js", "validateSourcePath(value)"),
                                         ("project.js", "生成本机工程副本 原片目录"),
                                         ("qa/test_project_copy.js", "checkRawDirectory()"),
                                         ("qa/test_delivery.js", "工程接收 长路径 末级目录"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for term in ("f492a4ef", "盘符", "末级目录", "旧提示", "交付范围"):
                self.assertIn(term, tip)
            verify = self.tip(event("npm test", turn=turn))
            for term in ("f492a4ef", "截图", "盘符", "末级目录"):
                self.assertIn(term, verify)
            self.assertIn("f492a4ef", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("f492a4ef", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("project_copy.js", "renameTitle(name)"),
                           ("qa/test_transfer.js", "工程接收 分块校验"),
                           ("qa/test_transfer.js", "工程接收 分块摘要和原片目录清单"),
                           ("upload.js", "validateSourcePath(value)")):
            self.assertNotIn("f492a4ef", self.tip(edit(path, line, turn=line)))

    def test_finished_video_summary_lock_scope(self):
        for i, (path, line) in enumerate((("finished_video_list.py", "get_review_summary(version)"),
                                         ("final_video_library.py", "read_sku_applicability(for_update=True)"),
                                         ("qa/test_finished_video_list.py", "test_concurrent_open()"),
                                         ("qa/test_video.py", "编导和剪辑同时打开成片库核对状态 进入策略分析"),
                                         ("qa/test_library.py", "成片库 同时查看状态"),
                                         ("review.py", "审核摘要 SKU 适用关系 排他读"),
                                         ("qa/test_library.py", "成片列表 并发死锁 1213"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for term in ("4f35d1f0", "当前事务视图", "独立已提交视图", "访问权", "正式校验", "请求重叠"):
                self.assertIn(term, tip)
            verify = self.tip(event("pytest", turn=turn))
            for term in ("4f35d1f0", "SKU", "适用关系", "排他读", "为零", "正式校验", "重叠"):
                self.assertIn(term, verify)
            self.assertIn("4f35d1f0", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("4f35d1f0", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("browse_history.py", "read_current(for_update=True)"),
                           ("bookings.py", "deadlock 1213"), ("qa/test_sku.py", "多人编辑 适用关系"),
                           ("finished_video_list.py", "next_shot()"), ("account_report.py", "review_summary()")):
            self.assertNotIn("4f35d1f0", self.tip(edit(path, line, turn=line)))

    def test_browse_history_first_write_is_distinct_from_mixed_overlap(self):
        for i, (path, line) in enumerate((("browse_history.py", "read_current(for_update=True)"),
                                         ("view_history.py", "save_view_history(user)"),
                                         ("qa/test_browsing_history.py", "test_concurrent_first_write()"),
                                         ("qa/test_material.py", "不同账号 首次写入浏览记录"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for term in ("8de5a0fd", "固定主键", "归属", "首次写入", "已有记录"):
                self.assertIn(term, tip)
            verify = self.tip(event("pytest", turn=turn))
            for term in ("8de5a0fd", "首次写入", "已有记录", "死锁"):
                self.assertIn(term, verify)
            self.assertIn("8de5a0fd", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("8de5a0fd", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("bookings.py", "read_current(for_update=True)"),
                           ("qa/test_history.js", "浏览记录 卡片长文件名"),
                           ("view_history.py", "list_history(user)")):
            self.assertNotIn("8de5a0fd", self.tip(edit(path, line, turn=line)))

    def test_mixed_load_counts_only_overlapping_business_actions(self):
        for i, (path, line) in enumerate((("qa/test_mixed_load.py", "wait_for_render_ready()"),
                                         ("qa/test_mixed_concurrency.py", "check_action_overlap()"),
                                         ("qa/test_team.py", "二十人混合并发 编导和渲染就绪"),
                                         ("qa/test_load.py", "混测 分类版本凭证 本人预览"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for term in ("786dc882", "分类版本凭证", "就绪", "重叠", "不同账号"):
                self.assertIn(term, tip)
            verify = self.tip(event("pytest", turn=turn))
            for term in ("786dc882", "18 人", "20 人"):
                self.assertIn(term, verify)
            self.assertIn("786dc882", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("786dc882", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("qa/test_load.py", "多人负载采集 首帧时间"),
                           ("qa/test_history.py", "不同账号并发首次写入浏览记录"),
                           ("qa/test_booking.py", "并发预约 等待就绪")):
            self.assertNotIn("786dc882", self.tip(edit(path, line, turn=line)))

    def test_collection_search_separates_product_and_member_scope(self):
        for i, (path, line) in enumerate((("clip_collections.js", "setProductScope(currentBrand)"),
                                         ("collection_dialog.js", "member_scope = 'all'"),
                                         ("qa/test_collection_search.py", "select_all_products()"),
                                         ("qa/test_library.js", "查找合集 更换检索范围"),
                                         ("qa/test_clips.js", "合集 个人中心 另一品牌 成员全部"),
                                         ("library.js", "openCollectionPicker({brandScope})"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for term in ("0976af99", "产品范围", "成员范围", "确认打开", "固定当前产品"):
                self.assertIn(term, tip)
            verify = self.tip(event("npm test", turn=turn))
            for term in ("0976af99", "同一账号", "同一关键词", "个人中心", "当前品牌", "请求"):
                self.assertIn(term, verify)
            self.assertIn("0976af99", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("0976af99", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("clip_collections.js", "exitCollection(sku)"),
                           ("qa/test_clip_collections.js", "uploadBatch(fixedProduct, productScope)"),
                           ("qa/test_clips.js", "上传批次 加入合集 固定产品"),
                           ("clip_collections.js", "more_menu 768 joined_at"),
                           ("qa/test_members.py", "member_scope = 'all'")):
            self.assertNotIn("0976af99", self.tip(edit(path, line, turn=line)))

    def test_upload_batch_collection_keeps_product_identity_and_dialog_scope(self):
        for i, (path, line) in enumerate((("clip_collections.js", "openFromUploadBatch(batch)"),
                                         ("upload_batch.js", "createCollectionDialog(product)"),
                                         ("qa/test_clip_collections.js", "checkFixedProductTitle()"),
                                         ("qa/test_transfer.js", "摄像 按批加入合集 取消返回"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for term in ("dfe53c72", "品牌", "产品名称", "原关联", "取消", "上一级"):
                self.assertIn(term, tip)
            verify = self.tip(event("npm test", turn=turn))
            for term in ("dfe53c72", "新登录", "已加载", "内部编号"):
                self.assertIn(term, verify)
            self.assertIn("dfe53c72", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("dfe53c72", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("clip_collections.js", "exitCollection(sku)"),
                           ("upload_batch.py", "from collections import Counter"),
                           ("qa/test_transfer.js", "摄像 追加到合集 带入产品"),
                           ("upload_batch.js", "cancelUploadBatch()"),
                           ("qa/test_samples.js", "固定工作组 显示内部编号")):
            self.assertNotIn("dfe53c72", self.tip(edit(path, line, turn=line)))

    def test_processing_batch_pager_below_last_row(self):
        for i, (path, line) in enumerate((("clip_processing_batch.css", "max-height: none"),
                                         ("processing_batch.js", "renderPagination()"),
                                         ("qa/test_processing_batch.js", "checkLastRowBounds()"),
                                         ("qa/test_clips.js", "原片处理 新批次视图 窄屏长列表"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for term in ("c4e2a332", "统一滚动", "表格底边", "分页条顶边", "可见中心"):
                self.assertIn(term, tip)
            verify = self.tip(event("npm test", turn=turn))
            for term in ("c4e2a332", "390", "第 20 项", "翻页"):
                self.assertIn(term, verify)
            self.assertIn("c4e2a332", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("c4e2a332", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("qa/test_processing_batch.js", "原片处理 记录缺项 重新加载"),
                           ("qa/test_queue.js", "传输队列 历史页 跨页定位"),
                           ("reports.css", ".pager { max-height: 3rem }"),
                           ("mix_progress.js", "checkLastRowBounds()")):
            self.assertNotIn("c4e2a332", self.tip(edit(path, line, turn=line)))

    def test_message_category_waits_for_response_and_current_results(self):
        for i, (path, line) in enumerate((("qa/test_messages.py", "切换消息类别 按固定时间读取行数"),
                                         ("e2e/message_filter.js", "await page.waitForTimeout(400)"),
                                         ("tests/test_upload.py", "第一条原片 留言 仅提醒所选成员 第二条不沿用"),
                                         ("qa/test_inbox.js", "消息筛选 列表详情 命中行 空态"),
                                         ("qa/test_message_category.py", "await wait_for_response(query)"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for term in ("03447e5b", "目标响应", "命中行", "空态", "固定时间"):
                self.assertIn(term, tip)
            verify = self.tip(event("npm test", turn=turn))
            for term in ("03447e5b", "目标响应", "命中行", "空态", "详情"):
                self.assertIn(term, verify)
            self.assertIn("03447e5b", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("03447e5b", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("qa/test_upload.js", "上传沿用配置 提醒对象 留言"),
                           ("qa/test_messages.py", "协作消息 按类别筛选 给成片批注补时间码"),
                           ("qa/test_report.py", "await page.waitForTimeout(400)"),
                           ("message_filter.js", "消息类别 列表行数")):
            self.assertNotIn("03447e5b", self.tip(edit(path, line, turn=line)))

    def test_group_preflight_precedes_draft_creation(self):
        for i, (path, line) in enumerate((("qa/test_script_distribution.py", "assert_test_group(members)"),
                                         ("qa/test_circulation.js", "await ensureTemporaryGroup()"),
                                         ("qa/test_group.js", "隔离账号 脚本分发 按时查收和撤回"),
                                         ("qa/test_script_exchange.js", "validateWorkGroup(version)"),
                                         ("qa/test_roles.js", "复用跨角色场景 临时工作组 样本版本"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for term in ("f8774f5a", "创建测试稿前", "临时工作组", "样本版本", "成员"):
                self.assertIn(term, tip)
            verify = self.tip(event("npm test", turn=turn))
            for term in ("f8774f5a", "只读", "成员", "创建", "分发"):
                self.assertIn(term, verify)
            self.assertIn("f8774f5a", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("f8774f5a", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("qa/test_group.js", "临时工作组 清退 默认队列"),
                           ("qa/test_circulation.js", "脚本传阅 到期 收件列表"),
                           ("qa/test_script_distribution.py", "定时开放 截止时间"),
                           ("qa/test_team.py", "临时组对照 输入"),
                           ("script_distribution.js", "validateWorkGroup(version)")):
            self.assertNotIn("f8774f5a", self.tip(edit(path, line, turn=line)))

    def test_sample_switch_checks_saved_filters_before_waiting_for_cards(self):
        for i, (path, line) in enumerate((("qa/test_library.js", "独立验收 换样 复用测试账号"),
                                         ("qa/test_assets.py", "干净浏览器 旧片名条件"),
                                         ("qa/test_products.js", "产品候选 等待素材卡片"),
                                         ("tests/test_library.py", "assert_saved_filters(test_account)"),
                                         ("qa/test_batch.js", "整批复验 编导复查原片 摄像组建合集 剪辑按规格选片"),
                                         ("qa/test_roles.js", "跨岗位更换样本前核对账号保留的筛选条件"),
                                         ("qa/test_rerun.js", "复验入口 旧测试名称 产品保留 空列表"),
                                         ("qa/test_batch_rerun.py", "check_saved_filters()"),
                                         ("qa/test_assets.js", "await waitForCards(productCandidate)"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for term in ("b33d00ac", "账号保存", "原片名称", "选中产品", "等待列表",
                         "每个入口", "第一步", "指定旧测试名称", "清空前后"):
                self.assertIn(term, tip)
            verify = self.tip(event("npm test", turn=turn))
            for term in ("b33d00ac", "候选数", "列表数", "请求", "精确匹配", "产品仍保留"):
                self.assertIn(term, verify)
            self.assertIn("b33d00ac", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("b33d00ac", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("qa/test_project.js", "工程素材 隔离批次 追加样片"),
                           ("qa/test_config.js", "独立验收 新组名"),
                           ("qa/test_products.js", "await waitForCards()"),
                           ("qa/test_filter.js", "旧片名 重登 片名筛选"),
                           ("qa/test_batch_rerun.py", "check_exports()"),
                           ("qa/test_batch.js", "整批复验 脚本分发 临时工作组"),
                           ("library.js", "更换样本 账号保留的筛选条件"),
                           ("library.js", "await waitForCards(productCandidate)")):
            self.assertNotIn("b33d00ac", self.tip(edit(path, line, turn=line)))

    def test_current_sample_and_redrawn_control_use_response_evidence(self):
        for i, (path, line) in enumerate((("qa/test_project.js", "工程素材 隔离批次 追加样片"),
                                         ("qa/test_interval_annotation.js", "await waitForResponse(saved)"),
                                         ("qa/test_review.py", "处理区间批注 重绘后按钮"),
                                         ("qa/test_clip_collections.js", "await route.fetch()"),
                                         ("qa/test_clips.js", "查找合集 延迟查询 暂存响应"),
                                         ("tests/test_collection.py", "optional_text(value=None)"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for term in ("055c2cd3", "隔离批次", "回执", "重绘", "暂存响应", "本机只读"):
                self.assertIn(term, tip)
            verify = self.tip(event("npm test", turn=turn))
            for term in ("055c2cd3", "区间批注", "重绘", "网络", "未处理事件"):
                self.assertIn(term, verify)
            self.assertIn("055c2cd3", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("055c2cd3", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("qa/test_upload_queue.py", "hold_chunk(); fail_receipt_refresh()"),
                           ("qa/test_clip_collections.js", "setProductScope(currentBrand)"),
                           ("qa/test_video.py", "await route.fetch()"),
                           ("qa/test_video.py", "from collections import Counter; await route.fetch()"),
                           ("interval_annotation.js", "await waitForResponse(saved)"),
                           ("qa/test_transfer.js", "上传分块 等待时切换请求处理")):
            self.assertNotIn("055c2cd3", self.tip(edit(path, line, turn=line)))

    def test_upload_receipt_retry_requires_a_stable_file_and_chunk_count(self):
        for i, (path, line) in enumerate((("qa/test_upload_queue.py", "hold_chunk(); fail_receipt_refresh()"),
                                         ("qa/test_transfer.js", "上传分块 等待时切换请求处理"),
                                         ("qa/test_history.js", "传输队列 历史页 跨页定位 重试"),
                                         ("upload_receipt.js", "retryLocateAcrossPages(fileId)"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for term in ("b445abfc", "上传前", "文件标识", "成功分块数", "旧快照"):
                self.assertIn(term, tip)
            verify = self.tip(event("npm test", turn=turn))
            for term in ("b445abfc", "历史页", "重试", "第 55 条"):
                self.assertIn(term, verify)
            self.assertIn("b445abfc", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("b445abfc", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("qa/test_upload_queue.py", "hold_chunk(); check_percent()"),
                           ("qa/test_transfer.js", "传输队列 历史页 桌面助手仍暂停"),
                           ("qa/test_upload.js", "末段回执未到 进度环显示 99%"),
                           ("qa/test_comments.js", "版本批注 跨页定位 重试")):
            self.assertNotIn("b445abfc", self.tip(edit(path, line, turn=line)))

    def test_queue_pause_targets_the_file_in_the_accessible_name(self):
        for i, (path, line) in enumerate((("transfer_queue.js", "pauseButton.ariaLabel = action + fileName"),
                                         ("qa/test_upload_queue.py", "row.get_by_role('button', name='暂停', exact=True)"),
                                         ("qa/test_transfer.js", "摄像 混合传输队列 逐条暂停和恢复"),
                                         ("qa/test_upload.js", "上传 暂停第三条 站内换页"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for term in ("7c4151fe", "无障碍名称", "目标行", "完整文件名", "原批次"):
                self.assertIn(term, tip)
            verify = self.tip(event("npm test", turn=turn))
            for term in ("7c4151fe", "第三条", "完整文件名", "站内换页"):
                self.assertIn(term, verify)
            self.assertIn("7c4151fe", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("7c4151fe", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("qa/test_upload.js", "三图慢速上传 暂停主按钮忙碌"),
                           ("qa/test_upload.js", "上传主按钮 dialog.getByRole('button', {name: '暂停'})"),
                           ("qa/test_queue.js", "传输队列 历史页 仍暂停"),
                           ("video.js", "pauseButton.ariaLabel = action + fileName"),
                           ("qa/test_upload_queue.py", "row.get_by_role('button', name='删除')")):
            self.assertNotIn("7c4151fe", self.tip(edit(path, line, turn=line)))

    def test_checklist_removal_requires_confirmation_and_readback(self):
        for path, line in (("qa/test_checklist.py", "清单筛选 移除选片 取消筛选 窄屏菜单"),
                           ("qa/test_filters.js", "删除测试清单 后切换另一份"),
                           ("checklist_filter.js", "confirmRemoveChecklistItem(fileName)"),
                           ("qa/test_checklist_filter.py", "clear_checklist_filter()")):
            e = edit(path, line, turn=path)
            tip = self.tip(e)
            for term in ("1e58c05f", "查询", "确认", "文件名", "回读"):
                self.assertIn(term, tip)
            verify = self.tip(event("npm test", turn=path))
            for term in ("1e58c05f", "移除", "确认", "原片标识"):
                self.assertIn(term, verify)
            self.assertIn("1e58c05f", self.tip(event("git commit", turn=path)))
            self.assertNotIn("1e58c05f", self.tip(dict(e, cwd="D:/other")))
        for line in ("原生确认 样式类", "清单筛选 按钮高度", "换镜预检 待核清单 确认",
                     "delete_file_from_export_manifest()", "clear_filter()"):
            self.assertNotIn("1e58c05f", self.tip(edit("qa/test_media.py", line, turn=line)))

    def test_checklist_filter_toolbar_and_read_only_fixture_setup(self):
        for key, edits, actions, checks in (
            ("4b66a6ad", (("checklist_toolbar.js", "applyChecklistFilter(brand)"),
                          ("qa/test_workbench.py", "清单选择器 快捷筛选 工具栏文字按钮"),
                          ("qa/test_media.js", "清单筛选 品牌不相交 只保留清单")),
             ("按钮高度", "交集", "只保留清单"), ("1366", "单行", "点击")),
            ("5c95ea9f", (("qa/test_timings.py", "只读镜像 在模块目录建立临时夹具"),
                          ("qa/run_offline.ps1", "docker run --read-only --network none --tmpfs /tmp run-fixtures"),
                          ("qa/test_modules.py", "内存盘 源码副本")),
             ("只读根目录", "无网络", "内存盘", "源码副本"), ("夹具", "写入位置", "未测")),
        ):
            for path, line in edits:
                turn = key + path
                e = edit(path, line, turn=turn)
                tip = self.tip(e)
                for term in (key, *actions):
                    self.assertIn(term, tip)
                verify = self.tip(event("npm test", turn=turn))
                for term in (key, *checks):
                    self.assertIn(term, verify)
                self.assertIn(key, self.tip(event("git commit", turn=turn)))
                self.assertNotIn(key, self.tip(dict(e, cwd="D:/other")))
        for path, line in (("qa/test_workspace.py", "tmpfs_size = 640"),
                           ("qa/test_workbench.js", "换镜预检 待核清单"),
                           ("qa/test_upload.py", "桌面上传 续传夹具"),
                           ("qa/test_filters.js", "品牌重选"),
                           ("qa/test_audio_track.py", "音轨回归 临时目录")):
            tip = self.tip(edit(path, line, turn=line))
            self.assertNotIn("4b66a6ad", tip)
            self.assertNotIn("5c95ea9f", tip)

    def test_queue_cancel_targets_only_verified_pending_rows(self):
        for i, (path, line) in enumerate((("transfer_queue.js", "cancelButton.ariaLabel = action + fileName"),
                                         ("qa/test_upload_queue.py", "row.get_by_role('button', name='取消', exact=True)"),
                                         ("qa/test_transfer_queue.js", "row.getByRole('button', {name: '取消'})"),
                                         ("qa/test_transfer.js", "摄像 混合队列 指定文件 暂停 续传 取消"),
                                         ("qa/test_upload_queue.js", "resumeRow(fileName)"),
                                         ("qa/test_upload.js", "上传 行内取消 文件名"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for word in ("460c67a0", "业务标识", "目标行", "完整文件名", "新批次"):
                self.assertIn(word, tip)
            verify = self.tip(event("npm test", turn=turn))
            for word in ("460c67a0", "取消", "其他行", "重进"):
                self.assertIn(word, verify)
            self.assertIn("460c67a0", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("460c67a0", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("upload_queue.js", "cancelBatch()"), ("qa/test_upload_queue.py", "批量上传 确认取消"),
                           ("qa/test_upload_queue.py", "dialog.get_by_role('button', name='取消', exact=True)"),
                           ("qa/test_upload_queue.py", "row.get_by_role('button', name='暂停', exact=True)"),
                           ("qa/test_invoice.js", "row.getByRole('button', {name: '取消'})")):
            self.assertNotIn("460c67a0", self.tip(edit(path, line, turn=line)))

    def test_next_upload_batch_reuse_settings(self):
        for i, (path, line) in enumerate((("upload.js", "reuseSettings.checked"),
                                         ("direct_upload.js", "keep_for_next_batch()"),
                                         ("qa/test_upload.py", "reuse_upload_config = True"),
                                         ("qa/test_library.js", "摄像沿用上传配置继续传下一批"),
                                         ("qa/test_upload.js", "直接上传 提醒对象 留言"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for word in ("9e998d6e", "可沿用字段", "留在上传页", "提醒对象", "留言"):
                self.assertIn(word, tip)
            verify = self.tip(event("npm test", turn=turn))
            for word in ("9e998d6e", "第一批", "第二批", "上传页", "素材库"):
                self.assertIn(word, verify)
            self.assertIn("9e998d6e", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("9e998d6e", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("upload.js", "resume_upload()"), ("upload.js", "收起上传 继续传"),
                           ("qa/test_upload.js", "上传设置 文件名匹配 拍摄日期"),
                           ("script_form.js", "reuseSettings.checked"), ("upload_queue.js", "keepAlive()")):
            self.assertNotIn("9e998d6e", self.tip(edit(path, line, turn=line)))

    def test_shared_preset_entry_and_site_settings(self):
        for i, (path, line) in enumerate((("filter_presets.js", "sharePreset()"),
                                         ("qa/test_preset_sharing.py", "apply_preset()"),
                                         ("qa/test_upload.js", "上传设置 文件名匹配 拍摄日期"),
                                         ("qa/test_filters.js", "标签筛选误开视频分类"),
                                         ("qa/test_library.py", "三岗位 验收预设分享 使用 停止分享 删除"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for word in ("220e8f13", "弹窗标题", "文件名匹配", "拍摄日期"):
                self.assertIn(word, tip)
            verify = self.tip(event("npm test", turn=turn))
            for word in ("220e8f13", "标签筛选", "视频分类", "文件名匹配", "拍摄日期"):
                self.assertIn(word, verify)
            self.assertIn("220e8f13", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("220e8f13", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("filter_presets.js", "applyPreset(product, sku)"),
                           ("qa/test_collections.js", "合集内 团队标签 视频分类"),
                           ("queue.js", "文件名匹配 上传回执 匹配状态"), ("date.js", "拍摄日期 批量设置")):
            self.assertNotIn("220e8f13", self.tip(edit(path, line, turn=line)))

    def test_script_continue_after_saved_route(self):
        for i, (path, line) in enumerate((("script_form.js", "saveAndNew()"),
                                         ("video_script.js", "continue_after_save(frm)"),
                                         ("qa/test_script_form.js", "after_save(frm); frappe.get_route()"),
                                         ("tests/test_editor.js", "脚本 手动保存 连续创建新稿"),
                                         ("qa/test_continue.js", "保存回调 地址仍是临时编号"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for word in ("75bdc490", "分类读取", "同一对象", "路由", "未保存"):
                self.assertIn(word, tip)
            verify = self.tip(event("npm test", turn=turn))
            for word in ("75bdc490", "先回调", "临时编号", "保存一次", "续建一次"):
                self.assertIn(word, verify)
            self.assertIn("75bdc490", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("75bdc490", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("script_form.js", "after_save(frm)"), ("invoice.js", "saveAndNew()"),
                           ("script_copy.js", "继续新建 配置 正文 全部"),
                           ("qa/test_link.js", "清单分享链接 目标路由就绪"),
                           ("qa/test_script_form.js", "手动保存 按钮裁切")):
            self.assertNotIn("75bdc490", self.tip(edit(path, line, turn=line)))

    def test_single_slot_confirmation_in_top_dialog(self):
        for i, (path, line) in enumerate((("booking.js", "disableSingleSlot()"),
                                         ("qa/test_schedule.py", "page.locator('.modal-footer .btn-primary').click()"),
                                         ("qa/test_booking.js", "dlg.locator('.btn-primary').click()"),
                                         ("qa/test_admin.py", "管理员 仅停用一场 取消 确认 恢复"),
                                         ("tests/test_reservation.py", "restore_slot(slot_id)"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for word in ("fae48fc8", "最上层", "精确", "可访问名称", "清理"):
                self.assertIn(word, tip)
            verify = self.tip(event("npm test", turn=turn))
            for word in ("fae48fc8", "零写入", "各写一次", "相邻场次"):
                self.assertIn(word, verify)
            self.assertIn("fae48fc8", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("fae48fc8", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("bookings.py", "retry(request_id)"), ("booking.js", "site_timezone"),
                           ("schedule.css", ".modal-footer .btn-primary { display: flex; }"),
                           ("qa/test_canvas_mix.js", "dialog.locator('.btn-primary').click()"),
                           ("qa/test_booking.py", "frappe.get_route()")):
            self.assertNotIn("fae48fc8", self.tip(edit(path, line, turn=line)))

    def test_booking_role_and_dialog_preconditions(self):
        for i, (path, line) in enumerate((("qa/test_booking.py", "按岗位实际权限独立验收预约功能"),
                                         ("qa/test_roles.js", "编导受限机位不可见 获准场地可选"),
                                         ("tests/booking_dialog.js", "按日弹窗进入当天队列再返回切换周"),
                                         ("e2e/test_reservation_queue.js", "check_week_selector()"),
                                         ("qa/test_booking.py", "assert_resource_visibility(role)"),
                                         ("qa/test_booking.js", "预约队列 返回按日预约 切换周和日期"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for term in ("00cd5728", "实际授权", "应不可见", "预约队列", "周选择器"):
                self.assertIn(term, tip)
            verify = self.tip(event("pytest", turn=turn))
            for term in ("00cd5728", "受限机位", "获准场地", "预约队列", "返回", "周选择器"):
                self.assertIn(term, verify)
            self.assertIn("00cd5728", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("00cd5728", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("booking_calendar.js", "预约队列 周选择器"),
                           ("qa/test_booking.js", "预约日历 切换周和日期"),
                           ("qa/test_booking.py", "编导 摄像 双身份抢同机位"),
                           ("qa/test_booking.js", "预约页面 身份 路由"),
                           ("qa/test_storyboard.py", "编导 机位建议 拍摄主体")):
            self.assertNotIn("00cd5728", self.tip(edit(path, line, turn=line)))

    def test_booking_calendar_week_button_boundary(self):
        for i, (path, line) in enumerate((("booking_calendar.js", "nextWeekButton.disabled = true"),
                                         ("reservation_page.js", "change_week(target)"),
                                         ("qa/test_bookings.py", "retry_next_week()"),
                                         ("qa/test_booking.js", "预约日历 下周按钮 重试 异步错序"),
                                         ("qa/test_calendar.js", "按日预约 切换周和日期"),
                                         ("booking.js", "预约日历 旧按钮 延迟事件 可用末日"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for term in ("d1a2f247", "成组", "旧按钮", "离开文档", "回调结束", "下周", "禁用"):
                self.assertIn(term, tip)
            verify = self.tip(event("npm test", turn=turn))
            for term in ("d1a2f247", "末日", "下周", "当前按钮", "禁用", "上周"):
                self.assertIn(term, verify)
            self.assertIn("d1a2f247", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("d1a2f247", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("calendar.js", "nextWeekButton.disabled = true"),
                           ("qa/test_booking.js", "预约 异步错序"),
                           ("booking.js", "预约 同一申请 并发重试"),
                           ("booking_calendar.js", "按日预约 站点日期 跨日"),
                           ("compare.js", "成片对比 下一镜")):
            self.assertNotIn("d1a2f247", self.tip(edit(path, line, turn=line)))

    def test_booking_dialog_dependencies_and_date_drilldown(self):
        for i, (path, line) in enumerate((("booking_dialog.js", "frappe.session.user"),
                                         ("reservation_page.js", "frappe.get_route()"),
                                         ("qa/test_booking.js", "预约 离线对话框 日期栏 当前人"),
                                         ("business_report.js", "openDateDrilldown()"),
                                         ("qa/test_business_report.js", "clickDateButton()"),
                                         ("qa/test_chart.js", "图表刻度 同名日期 明细请求"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for word in ("8db5b878", "候选构建前", "路由", "操作区", "明细请求"):
                self.assertIn(word, tip)
            verify = self.tip(event("npm test", turn=turn))
            for word in ("8db5b878", "当前人", "图表刻度", "日期按钮"):
                self.assertIn(word, verify)
            self.assertIn("8db5b878", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("8db5b878", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("bookings.py", "retry(request_id)"), ("booking.js", "site_timezone"),
                           ("business_report.js", "dateFilter.set_value(today)"),
                           ("navigation.js", "frappe.get_route()"), ("qa/test_chart.js", "renderAxisLabels()")):
            self.assertNotIn("8db5b878", self.tip(edit(path, line, turn=line)))

    def test_comparison_xlsx_sparse_columns_and_capture_names(self):
        for i, (path, line) in enumerate((("comparison_export.py", "read_xlsx_rows()"),
                                         ("qa/test_comparison.py", "两组对照 CSV Excel 原值"),
                                         ("qa/test_xlsx.py", 'column = cell.attrib["r"]'),
                                         ("tests/test_report.js", "中文标题 截图标签被拒"),
                                         ("qa/test_comparison.js", "screenshotLabel = title"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for word in ("4dbdf8d1", "坐标", "末尾", "截图标签"):
                self.assertIn(word, tip)
            verify = self.tip(event("npm test", turn=turn))
            for word in ("4dbdf8d1", "CSV", "零", "负数", "空值"):
                self.assertIn(word, verify)
            self.assertIn("4dbdf8d1", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("4dbdf8d1", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("qa/test_render.py", "截图标签 渲染已排队"),
                           ("report_export.py", "sheet.cell(row, col, float(amount))"),
                           ("qa/test_workbook.py", "工作表 XML 金额 零与缺报"),
                           ("creative_analysis.js", "addDownloadButton()")):
            self.assertNotIn("4dbdf8d1", self.tip(edit(path, line, turn=line)))

    def test_creative_analysis_download_fixture(self):
        for i, (path, line) in enumerate((("creative_analysis.js", "addDownloadButton()"),
                                         ("creation_analysis.js", "shared_export(rendered)"),
                                         ("qa/test_creative_analysis.js", "downloadTool.attach(button)"),
                                         ("tests/test_page.js", "创作分析 两组对照 通用下载按钮"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for word in ("c9b4cfc9", "真实下载", "模拟按钮", "既有交互"):
                self.assertIn(word, tip)
            verify = self.tip(event("npm test", turn=turn))
            for word in ("c9b4cfc9", "搜索", "下载", "两组"):
                self.assertIn(word, verify)
            self.assertIn("c9b4cfc9", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("c9b4cfc9", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("creative_analysis.js", "initDate()"), ("upload.js", "addDownloadButton()"),
                           ("report_replay.py", "通用回放 创作分析 账户指标目录 其他报表导出")):
            self.assertNotIn("c9b4cfc9", self.tip(edit(path, line, turn=line)))

    def test_comparison_allowed_field_keys(self):
        for i, (path, line) in enumerate((("creative_analysis.py", "unknown = set(data) - allowed_fields"),
                                         ("comparison.py", "mentor_comparison.keys()"),
                                         ("tests/test_comparison.py", "validate_allowed_fields(payload)"),
                                         ("qa/test_scope.py", "个人 分组 临时组 主对照 带教对照 输入校验"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for word in ("328b2ad9", "键视图", "合法", "未知字段"):
                self.assertIn(word, tip)
            verify = self.tip(event("python -m unittest discover", turn=turn))
            for word in ("328b2ad9", "合法", "取数", "临时组"):
                self.assertIn(word, verify)
            self.assertIn("328b2ad9", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("328b2ad9", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("roles.py", "unknown = set(data) - allowed_fields"),
                           ("member_comparison.js", "成员对照 岗位下拉"), ("creative_analysis.js", "downloadButton()")):
            self.assertNotIn("328b2ad9", self.tip(edit(path, line, turn=line)))

    def test_advertiser_directory_initial_platform(self):
        for i, (path, line) in enumerate((("account_directory.js", "platformSelect.get_value()"),
                                         ("advertiser_detail.js", "changePlatform()"),
                                         ("qa/test_accounts.js", "账户目录 广告主明细 跨页选择 切换平台"),
                                         ("qa/test_account_directory.js", "showSelectedOnly()"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for word in ("628f18a5", "初始平台", "空平台", "清空旧选择"):
                self.assertIn(word, tip)
            verify = self.tip(event("npm test", turn=turn))
            for word in ("628f18a5", "首查", "一次", "搜索词"):
                self.assertIn(word, verify)
            self.assertIn("628f18a5", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("628f18a5", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("advertiser_detail.js", "renderConversionColumns()"),
                           ("directory.js", "platformSelect.get_value()"), ("accounts.js", "账户多选 首次点击")):
            self.assertNotIn("628f18a5", self.tip(edit(path, line, turn=line)))

    def test_sortable_metric_headers_keep_business_labels_separate(self):
        for i, (path, line) in enumerate((("account_report.js", "renderMetricSortButton(header)"),
                                         ("qa/test_account_metrics.py", "assert_sort_arrow(header)"),
                                         ("qa/test_promotion.js", "推广登记 恢复 常用列名"),
                                         ("qa/test_reports.js", "广告账户 指标排序 列名 无障碍操作名"),
                                         ("report_table.js", "共享表头 排序箭头"),
                                         ("qa/test_headers.js", "旧用例 整列表头文字多了排序图标"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for term in ("7616a9b4", "旧用例", "列名", "默认排序", "箭头", "无障碍操作名", "业务值"):
                self.assertIn(term, tip)
            verify = self.tip(event("npm test", turn=turn))
            for term in ("7616a9b4", "列名", "箭头", "最右列", "无障碍操作名"):
                self.assertIn(term, verify)
            self.assertIn("7616a9b4", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("7616a9b4", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("qa/test_reports.py", "广告账户 平台报表 按指标排序"),
                           ("account_report.py", "sort_by_metric()"),
                           ("report_replay.py", "read_account_metrics()"),
                           ("qa/test_calendar.js", "nextMonthArrow()"),
                           ("qa/test_tags.js", "标签组 补贴排序")):
            self.assertNotIn("7616a9b4", self.tip(edit(path, line, turn=line)))

    def test_account_report_metric_dependencies(self):
        for i, (path, line) in enumerate((("report_replay.py", "read_account_metrics()"),
                                         ("platform_report.py", "sort_by_metric()"),
                                         ("qa/test_reports.py", "广告账户 平台报表 按指标排序"),
                                         ("tests/test_replay.py", "account_metric_catalog"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for word in ("83ec3385", "指标目录", "创作分析", "其他报表导出"):
                self.assertIn(word, tip)
            verify = self.tip(event("python -m unittest discover", turn=turn))
            for word in ("83ec3385", "精简环境", "调用次数", "创作分析"):
                self.assertIn(word, verify)
            self.assertIn("83ec3385", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("83ec3385", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("report_replay.py", "replay_video()"), ("platform_report.py", "renderAuthorTable()"),
                           ("reference_validation.py", "from same_source_duration import duration")):
            self.assertNotIn("83ec3385", self.tip(edit(path, line, turn=line)))

    def test_tag_analysis_product_sku_restore(self):
        for i, (path, line) in enumerate((("tag_analysis.js", "await restoreSku()"),
                                         ("tag-analysis.js", "product_filter.set_value(value)"),
                                         ("qa/test_tag_analysis.js", "skuField.get_value()"),
                                         ("qa/test_reports.js", "标签分析 商品 规格 筛选 导出"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for word in ("1421ace0", "父产品", "恢复 SKU", "可见选值"):
                self.assertIn(word, tip)
            verify = self.tip(event("npm test", turn=turn))
            for word in ("1421ace0", "重绘", "SKU", "查询", "导出"):
                self.assertIn(word, verify)
            self.assertIn("1421ace0", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("1421ace0", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("tag_analysis.js", "标签分析 多标签 导出全名"),
                           ("tag_analysis.js", "renderLegend()"), ("reference.js", "恢复商品和 SKU"),
                           ("qa/test_category.js", "两级分类 预填 二级为空")):
            self.assertNotIn("1421ace0", self.tip(edit(path, line, turn=line)))

    def test_direct_derivation_focus_and_product_filter_retry(self):
        for i, (path, line) in enumerate((("direct_derivation.js", "disable_auto_focus: true"),
                                         ("derived_analysis.js", "setAttributionPeriod()"),
                                         ("qa/test_derivation.js", "直接衍生 归因期 商品筛选"),
                                         ("qa/test_filters.js", "商品筛选 失败重试 窗口状态检查"),
                                         ("qa/test_derived_analysis.js", "retryProductFilter(isCurrent)"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for term in ("ebe76810", "自动聚焦", "重试", "窗口状态检查"):
                self.assertIn(term, tip)
            verify = self.tip(event("npm test", turn=turn))
            for term in ("ebe76810", "1366", "截图", "归因期", "汇总"):
                self.assertIn(term, verify)
            self.assertIn("ebe76810", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("ebe76810", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("upload.js", "成片回传 工程候选 取消"), ("qa/test_platform.js", "平台核对 自动聚焦"),
                           ("home_search.js", "retryProductFilter()"), ("ad_preparation.js", "按账户分配 衍生版本"),
                           ("daily_report.js", "setAttributionPeriod()")):
            self.assertNotIn("ebe76810", self.tip(edit(path, line, turn=line)))

    def test_reference_duration_import_is_only_needed_by_duration_requests(self):
        for i, (path, line) in enumerate((("reference_validation.py", "from .durations import calculate"),
                                         ("references.py", "return same_source_duration(items)"),
                                         ("tests/test_reference_analysis.py", "get_duration(inputs)"),
                                         ("qa/test_review.py", "审片精简环境 缺少时长模块"),
                                         ("qa/test_queries.py", "引用分析 增加同源时长"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for term in ("071e39cb", "按需", "调用方", "打包前", "时间轴"):
                self.assertIn(term, tip)
            verify = self.tip(event("python -m unittest discover", turn=turn))
            for term in ("071e39cb", "未加载", "精简环境", "关键帧定位"):
                self.assertIn(term, verify)
            self.assertIn("071e39cb", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("071e39cb", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("audio_references.py", "duration = audio.duration"),
                           ("review_frames.js", "duration = video.duration"),
                           ("reference_validation.py", "check_owner(record)"),
                           ("qa/test_timeline.py", "assert duration > 0")):
            self.assertNotIn("071e39cb", self.tip(edit(path, line, turn=line)))

    def test_comment_rule_candidate_runs_ui_and_server_checks(self):
        for i, (path, line) in enumerate((("comment_rules.js", "wordRow.toggle(visible)"),
                                         ("qa/test_comment_rule.js", "previewRule(selected_words)"),
                                         ("tests/test_comment_rules.py", "assert registered_at == expected_time"),
                                         ("qa/test_dialog.js", "评论规则 选词行 取消 返回"),
                                         ("rule_editor.js", "平台评论规则 试算"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for term in ("8db1f2d8", "候选", "构建前", "界面", "服务端", "测试控件"):
                self.assertIn(term, tip)
            verify = self.tip(event("npm run build", turn=turn))
            for term in ("8db1f2d8", "试算", "取消", "返回", "失效", "服务端"):
                self.assertIn(term, verify)
            self.assertIn("8db1f2d8", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("8db1f2d8", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("comment_cloud.js", "评论词云 点词"), ("qa/test_comment.js", "评论面板 筛选"),
                           ("delivery_rules.js", "交付规则 按库搜索"),
                           ("qa/test_comments.py", "assert registered_at == expected_time"),
                           ("qa/test_dialog.js", "试算 取消 返回")):
            self.assertNotIn("8db1f2d8", self.tip(edit(path, line, turn=line)))

    def test_storyboard_color_reset_and_print_evidence(self):
        for i, (path, line) in enumerate((("script_editor.js", "clearTextColor(selection)"),
                                         ("storyboard_format.js", "await backgroundColor.set_value('')"),
                                         ("qa/test_script_editor.js", "分镜格式 取消 还原 保存"),
                                         ("qa/test_storyboard.js", "脚本标色 清除字色和底色"),
                                         ("qa/test_script_print.py", "await page.pdf()"),
                                         ("qa/test_doc.js", "临时文档 脚本打印取证"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for term in ("c0f183f4", "即时预览", "写入", "保存重开", "截图范围", "PDF"):
                self.assertIn(term, tip)
            verify = self.tip(event("npm test", turn=turn))
            for term in ("c0f183f4", "字色", "底色", "预览", "打印"):
                self.assertIn(term, verify)
            self.assertIn("c0f183f4", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("c0f183f4", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("script_editor.js", "setRowHeight(row, height)"),
                           ("qa/test_script_export.py", "print('只有样式 无扩展列')"),
                           ("qa/test_reports.py", "await page.pdf()"),
                           ("qa/test_windows.js", "两组对照 截图标签"),
                           ("canvas.js", "clearTextColor(target)")):
            self.assertNotIn("c0f183f4", self.tip(edit(path, line, turn=line)))

    def test_script_styling_checks_camera_loader_and_style_only_exports(self):
        for i, (path, line) in enumerate((("script_editor.js", "setRowHeight(row, height)"),
                                         ("script_exports.py", "if extra_columns: write_rows(data)"),
                                         ("qa/test_camera_task.js", "loadScripts(['storyboard_review.js'])"),
                                         ("qa/test_script_export.py", "只有样式 无扩展列"),
                                         ("qa/test_windows.js", "摄像任务 独立加载分镜组件"),
                                         ("workbench.js", "脚本标色 调高"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for term in ("ba85d9e3", "摄像任务", "独立加载", "仅样式", "扩展列"):
                self.assertIn(term, tip)
            verify = self.tip(event("npm test", turn=turn))
            for term in ("ba85d9e3", "摄像", "回读", "行高", "基础字段"):
                self.assertIn(term, verify)
            self.assertIn("ba85d9e3", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("ba85d9e3", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("script_exports.js", "脚本库 批量导出 Excel"),
                           ("qa/test_point_editor.js", "loadScripts(['storyboard_review.js'])"),
                           ("qa/test_camera_task.js", "loadScripts(['booking.js'])"),
                           ("storyboard.js", "分镜表 扩展列 末列 横向溢出"),
                           ("qa/test_mix.js", "五版缩略图 解码后核对行高")):
            self.assertNotIn("ba85d9e3", self.tip(edit(path, line, turn=line)))

    def test_storyboard_component_reaches_every_window_test_loader(self):
        for i, (path, line) in enumerate((("storyboard_review.js", "copyText(currentShot)"),
                                         ("qa/test_point_editor.js", "loadScripts(['storyboard_review.js'])"),
                                         ("qa/test_interaction_analysis.js", "copyStoryboardText()"),
                                         ("qa/test_windows.js", "点位编辑 互动分析 文案复制"),
                                         ("workbench.js", "新增分镜核对组件入口"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for term in ("c631a535", "真实组件", "加载顺序", "点位编辑", "互动分析"):
                self.assertIn(term, tip)
            verify = self.tip(event("npm test", turn=turn))
            for term in ("c631a535", "文案复制", "表格", "模块清单"):
                self.assertIn(term, verify)
            self.assertIn("c631a535", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("c631a535", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("upload.js", "公共按钮 VM测试"), ("qa/test_mix.js", "按函数抽取"),
                           ("qa/test_review.js", "分镜互动 筛选 Esc"), ("qa/test_windows.js", "loadScripts([])"),
                           ("storyboard_video.js", "preview()"), ("interaction_analysis.js", "drawTable()")):
            self.assertNotIn("c631a535", self.tip(edit(path, line, turn=line)))

    def test_version_allocation_shows_account_name_and_number_at_each_step(self):
        for i, (path, line) in enumerate((("ad_preparation.js", "renderAccountName(account_id, version)"),
                                         ("allocation.js", "分配结果 准备单 账户名称"),
                                         ("qa/test_workbench.py", "衍生版本 按账户分配"),
                                         ("qa/test_preparation_order.py", "check_account_label(version_id)"),
                                         ("qa/test_dialog.js", "双账户 准备单 预检 列表 详情"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for term in ("1b839541", "账户名称", "编号", "视频版本", "可见"):
                self.assertIn(term, tip)
            verify = self.tip(event("npm test", turn=turn))
            for term in ("1b839541", "预填", "接口", "截图"):
                self.assertIn(term, verify)
            self.assertIn("1b839541", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("1b839541", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("ad_preparation.js", "checkQuota()"), ("qa/test_report.py", "双账户 汇总报表"),
                           ("qa/test_dialog.js", "退回多创意准备单 改金额"),
                           ("account_list.js", "renderAccountName(account_id)"),
                           ("qa/test_assignment.py", "分配任务 执行账号")):
            self.assertNotIn("1b839541", self.tip(edit(path, line, turn=line)))

    def test_delivery_rule_library_filter_keeps_hidden_selections(self):
        for i, (path, line) in enumerate((("delivery_rules.js", "filterLibraries(search, selected)"),
                                         ("handoff_settings.js", "dialog.toggle_display(libraryKey, match)"),
                                         ("qa/test_rules.py", "交付规则 按库搜索 多选"),
                                         ("qa/test_settings.js", "管理员 交付规则 库筛选 已选范围"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for term in ("a8ce3315", "显隐方法", "已选范围", "提交值"):
                self.assertIn(term, tip)
            verify = self.tip(event("npm test", turn=turn))
            for term in ("a8ce3315", "单字", "无结果", "页面异常"):
                self.assertIn(term, verify)
            self.assertIn("a8ce3315", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("a8ce3315", self.tip(dict(e, cwd="D:/other")))
        for line in ("交付作品 搜索 回车", "交付窗口 视频分类", "首页 跨库搜索 重试", "全站规则 多选"):
            self.assertNotIn("a8ce3315", self.tip(edit("view.js", line, turn=line)))

    def test_unrecognized_studio_dialog_checks_method_owner_without_assuming_business(self):
        for line in ("dialog.toggle_display('name', ok)", "newDialog?.toggle_display('x', show)",
                     "dlg.toggle_display('opt', selected)"):
            tip = self.tip(edit("new_view.js", line, turn=line))
            for term in ("调用对象", "显隐方法"):
                self.assertIn(term, tip)
            for unrelated in ("a8ce3315", "预约", "取片"):
                self.assertNotIn(unrelated, tip)
        for line in ("frm.toggle_display('field', visible)", "dialog.show()", "row.toggle_display()"):
            self.assertNotIn("显隐方法", self.tip(edit("new_view.js", line, turn=line)))

    def test_report_amount_export_checks_decimal_cells_not_display_format(self):
        for i, (path, line) in enumerate((("report_export.py", "sheet.cell(row, col, float(amount))"),
                                         ("qa/test_report.py", "报表 CSV Excel 导出金额"),
                                         ("qa/test_xlsx.py", "assert worksheet_xml_amount == Decimal('0.56')"),
                                         ("export_xlsx.py", "write_number(row, col, amount)"),
                                         ("qa/test_export.py", "工作表 XML 金额 零与缺报"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for term in ("a18bccbe", "十进制", "原始字符串", "工作表 XML"):
                self.assertIn(term, tip)
            verify = self.tip(event("npm test", turn=turn))
            for term in ("a18bccbe", "0.5600000000000001", "CSV", "容差"):
                self.assertIn(term, verify)
            self.assertIn("a18bccbe", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("a18bccbe", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("qa/test_report.py", "报表导入 选择文件 CSV"),
                           ("script_exports.js", "脚本库 批量导出 Excel"),
                           ("qa/test_fps.py", "fps = float(frame_rate)"),
                           ("qa/test_table.py", "截图金额 明细金额"),
                           ("report_exports.py", "retry_download()"),
                           ("qa/test_report.py", "import_xlsx(amount)")):
            self.assertNotIn("a18bccbe", self.tip(edit(path, line, turn=line)))

    def test_cross_module_evidence_missing_in_both_tables(self):
        for i, (path, line) in enumerate((("generate_report.py", "混剪流程 清单保存与转交 开发复测"),
                                         ("qa/test_report.py", "流程表 试单表 新增跨模块证据"),
                                         ("qa/test_trial.py", "复测 2469 与 S16 没有共同能力编号"),
                                         ("generate_report.py", "trial_rows = map_evidence(process_rows, capability_ids)"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for term in ("f7d3a3e0", "流程表", "试单表", "原验收等级", "撤回错引"):
                self.assertIn(term, tip)
            verify = self.tip(event("npm test", turn=turn))
            for term in ("f7d3a3e0", "能力交集", "旧工作簿"):
                self.assertIn(term, verify)
            self.assertIn("f7d3a3e0", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("f7d3a3e0", self.tip(dict(e, cwd="D:/other")))
        for line in ("混剪 交接 清单", "素材库流程 清单转交", "岗位试单表 截图路径", "试单表 流程表 汇总状态",
                     "核对 2469", "复制剪映 证据引用 能力交集", "开发复测表 引用列 能力组编号"):
            self.assertNotIn("f7d3a3e0", self.tip(edit("qa/test_report.py", line, turn=line)))

    def test_evidence_table_screenshot_fields_are_resolved_per_table(self):
        for i, (path, line) in enumerate((("generate_report.py", "开发复测表 追加截图名"),
                                         ("qa/test_report.py", "独立验收表 截图相对路径"),
                                         ("qa/test_workbench.py", "岗位核对表 生成器 截图链接"),
                                         ("generate_report.py", "dev_retest_rows.append(screenshot_name)"),
                                         ("qa/test_report.py", "independent_acceptance_rows = [screenshot_path]"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for term in ("2d739707", "开发复测", "截图名", "独立验收", "相对路径", "扩展名"):
                self.assertIn(term, tip)
            verify = self.tip(event("npm test", turn=turn))
            for term in ("2d739707", "只拼一次", "可读", "旧交付文件"):
                self.assertIn(term, verify)
            self.assertIn("2d739707", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("2d739707", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("qa/test_workbench.py", "进度消息 开发复测 截图链接"),
                           ("qa/test_capture.py", "await page.screenshot(path=screenshot_path)"),
                           ("generate_report.py", "开发复测表 引用列 能力组编号"),
                           ("generate_report.py", "试单表 状态列"),
                           ("qa/test_workbench.py", "独立验收 截图路径 直达图片")):
            self.assertNotIn("2d739707", self.tip(edit(path, line, turn=line)))

    def test_permutation_auto_preflight_vs_manual_refresh(self):
        for i, (path, line) in enumerate((("qa/test_mix_preflight.py", "toggle_permutations(); count_preflights()"),
                                         ("qa/test_workbench.py", "切换全排列 扩大到同规格 返回原选片 预检次数"),
                                         ("qa/test_workbench.py", "混剪全排列 自动预检 手动重新预检"),
                                         ("qa/test_mix.js", "混剪 全排列 返回原选片 待核列表读取次数"),
                                         ("mix_preflight.js", "switchPermutations(); manualPreflight()"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for term in ("b7892763", "自动预检", "手动", "前后", "待核列表", "清单写入"):
                self.assertIn(term, tip)
            verify = self.tip(event("npm test", turn=turn))
            for term in ("b7892763", "1 次增至 2 次", "原选片", "旧选择"):
                self.assertIn(term, verify)
            self.assertIn("b7892763", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("b7892763", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("qa/test_mix_preflight.py", "reuse_permutation_batch()"),
                           ("qa/test_mix_preflight.py", "混剪 复用全排列 最低差异"),
                           ("qa/test_mix_preflight.py", "混剪首开 复用全排列 自动预检"),
                           ("qa/test_mix.js", "混剪批次 全排列 逐镜候选数"),
                           ("qa/test_workbench.py", "换镜预检 待核列表 切回发起人"),
                           ("qa/test_order.py", "toggle_permutations(); count_preflights()")):
            self.assertNotIn("b7892763", self.tip(edit(path, line, turn=line)))

    def test_shot_preflight_identity_before_reading_totals(self):
        for i, (path, line) in enumerate((("qa/test_mix_preflight.py", "read_pending_checklist(initiator)"),
                                         ("qa/test_workbench.py", "换镜预检 待核清单 编导核对分类"),
                                         ("qa/test_workbench.py", "临时预检 跨角色读取"),
                                         ("qa/test_mix_preflight.py", "assert_preflight_owner()"),
                                         ("mix_preflight.py", "等量换片 旧选择失效"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for term in ("2c87a2a1", "当前账号", "预检发起人", "预检已失效", "总数"):
                self.assertIn(term, tip)
            verify = self.tip(event("npm test", turn=turn))
            for term in ("2c87a2a1", "编导", "剪辑", "预检已失效", "总数"):
                self.assertIn(term, verify)
            self.assertIn("2c87a2a1", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("2c87a2a1", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("qa/test_mix_preflight.py", "shot_candidate_counts()"),
                           ("qa/test_mix_preflight.py", "混剪 旧预检 双窗口"),
                           ("qa/test_order.py", "read_pending_checklist(initiator)"),
                           ("qa/test_mix_preflight.py", "换镜 未分类 色块原片"),
                           ("qa/test_video.py", "原创分镜 预览 换镜")):
            self.assertNotIn("2c87a2a1", self.tip(edit(path, line, turn=line)))

    def test_mix_seek_compares_source_frames_with_sequential_decode(self):
        for i, (path, line) in enumerate((("mix_engine.py", "混剪引擎 长停帧 提前跳帧"),
                                         ("mix_engine.py", "seek_window = read_segment(source_pts)"),
                                         ("qa/test_mix_engine.py", "compare_sequential_decode(output_pts)"),
                                         ("qa/test_workbench.py", "混剪取段 非整秒入点 音频先起"),
                                         ("qa/test_mix_render.py", "长停帧中间起剪"),
                                         ("qa/test_mix_engine.py", "long_hold_seek_window()"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for term in ("432525da", "连续解码", "输出时间戳", "快进窗口", "从头"):
                self.assertIn(term, tip)
            verify = self.tip(event("npm test", turn=turn))
            for term in ("432525da", "非整秒入点", "长停帧", "帧号", "音频位置"):
                self.assertIn(term, verify)
            self.assertIn("432525da", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("432525da", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("qa/test_mix_engine.py", "make_long_hold_source(pts)"),
                           ("qa/test_mix_engine.py", "长停帧片源 核对原片编号"),
                           ("qa/test_player.js", "变帧率成片 画笔停帧"),
                           ("qa/test_mix.js", "选段试播 出点停帧"),
                           ("qa/test_workbench.py", "混剪测试 临时目录空间不足 长停帧原片 连续帧号提前跳帧"),
                           ("other.py", "seek_window = 1")):
            self.assertNotIn("432525da", self.tip(edit(path, line, turn=line)))

    def test_mix_audio_capacity_and_long_hold_inputs(self):
        for i, (path, line) in enumerate((("qa/test_audio_track.py", "tmpfs_size = limit_bytes"),
                                         ("qa/test_mix_engine.py", "make_long_hold_source(pts)"),
                                         ("qa/test_workbench.py", "音轨回归 测试容器 临时目录上限"),
                                         ("qa/test_workbench.py", "长停帧样片 核对原片编号"),
                                         ("mix_engine.py", "混剪引擎 长停帧片源 核对原片编号"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for term in ("7fa78515", "应用预留", "写入量", "独立解码", "停帧分布", "未测"):
                self.assertIn(term, tip)
            verify = self.tip(event("npm test", turn=turn))
            for term in ("7fa78515", "应用保护", "长停帧", "连续帧号"):
                self.assertIn(term, verify)
            self.assertIn("7fa78515", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("7fa78515", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("qa/test_workspace.py", "tmpfs_size = limit_bytes"),
                           ("qa/test_audio_track.py", "extractPackets(iterator)"),
                           ("qa/test_mix_engine.py", "混剪实收包 逐帧反查工程 来源和切点"),
                           ("qa/test_mix.js", "选段试播 出点停帧"),
                           ("qa/test_audio_track.py", "临时目录 清理测试文件")):
            self.assertNotIn("7fa78515", self.tip(edit(path, line, turn=line)))

    def test_canvas_cut_timeline_baseline_per_project(self):
        for i, (path, line) in enumerate((("qa/test_canvas_mix.py", "expected_timeline = [1, 2, 3]"),
                                         ("qa/test_canvas_mix.js", "dialog.locator('.btn-primary').click()"),
                                         ("qa/test_workbench.py", "核对从画布到成片的版本关系"),
                                         ("qa/test_delivery.py", "按工程核对实收包 成片逐帧 来源和切点"),
                                         ("qa/test_canvas_mix.js", "verify_package_frames()"),
                                         ("qa/test_mix_batch.py", "read_project_snapshot()"),
                                         ("canvas_mix.py", "自动分配素材 核对工程时间线"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for term in ("5245087d", "每个工程", "时间线", "锁镜", "按钮角色", "可见名称"):
                self.assertIn(term, tip)
            verify = self.tip(event("npm test", turn=turn))
            for term in ("5245087d", "实收文件", "批次", "送审", "色块", "切点", "重复解码"):
                self.assertIn(term, verify)
            self.assertIn("5245087d", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("5245087d", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("qa/test_canvas.py", "dialog.locator('.btn-primary')"),
                           ("qa/test_split.py", "自动拆镜 闪白 逐帧比对切点"),
                           ("canvas_mix.css", ".btn-primary { padding: 2px }"),
                           ("qa/test_mix_batch.py", "video.evaluate((video, rgb) => samplePixel(video), rgb)"),
                           ("qa/test_canvas_mix.py", "lookup_sku_doctype()"),
                           ("qa/test_timeline.py", "时间线 锁定首镜 按行号移动"),
                           ("qa/test_canvas_mix.py", "只改画布到成片提示文案")):
            self.assertNotIn("5245087d", self.tip(edit(path, line, turn=line)))

    def test_canvas_mix_sku_fixture_uses_project_object_before_business_assertions(self):
        for i, (path, line) in enumerate((("canvas_mix.py", "lookup_sku_doctype()"),
                                         ("qa/test_canvas_mix.py", "frappe.get_doc('Item', sku_id)"),
                                         ("qa/test_workbench.py", "电商画布 混剪关联 SKU 取样 回滚验证"),
                                         ("qa/test_workbench.py", "混剪预检 SKU 选样"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for term in ("0a8c1748", "SKU 常量", "规格编号", "未测"):
                self.assertIn(term, tip)
            verify = self.tip(event("npm test", turn=turn))
            for term in ("0a8c1748", "自定义规格表", "通用商品表", "选样"):
                self.assertIn(term, verify)
            self.assertIn("0a8c1748", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("0a8c1748", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("qa/test_canvas.py", "dragNode()"),
                           ("qa/test_mix_preflight.py", "shot_candidate_counts()"),
                           ("qa/test_sku.py", "frappe.get_doc('Item', item_code)"),
                           ("canvas_mix.js", "renderSkuTitle()"),
                           ("qa/test_workbench.py", "画布混剪 只改 SKU 提示文案")):
            self.assertNotIn("0a8c1748", self.tip(edit(path, line, turn=line)))

    def test_mix_dialog_reuse_preserves_first_request_scope(self):
        for i, (path, line) in enumerate((("mix_dialog.js", "if (dialog.is_visible) resetScope()"),
                                         ("mixed_batch.js", "reuseBatch(minimumDifference)"),
                                         ("qa/test_mix_preflight.py", "check_first_preflight_count()"),
                                         ("qa/test_workbench.js", "混剪弹窗 复用全排列 逐镜限定 最低差异"),
                                         ("qa/test_workbench.js", "混剪复用历史设置 逐镜指定和差异要求"),
                                         ("qa/test_workbench.js", "混剪预检 晚到请求 计数漏记最后一次扩大范围"),
                                         ("qa/test_workbench.js", "混剪 普通打开 两次预检"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for term in ("d4dd31bd", "is_visible === true", "逐镜限定", "最低差异", "逐步"):
                self.assertIn(term, tip)
            verify = self.tip(event("npm test", turn=turn))
            for term in ("d4dd31bd", "首笔", "40%", "12 组", "10 组"):
                self.assertIn(term, verify)
            self.assertIn("d4dd31bd", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("d4dd31bd", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("qa/test_workbench.js", "混剪 首次预检 五版 零行"),
                           ("qa/test_workbench.js", "投放预检 内部审片 首开 is_visible"),
                           ("qa/test_workbench.js", "参考片登记 is_visible 关闭重开"),
                           ("mix_preflight.js", "shotCandidateCounts()"),
                           ("qa/test_workbench.js", "混剪 旧预检 组合编号")):
            self.assertNotIn("d4dd31bd", self.tip(edit(path, line, turn=line)))

    def test_mix_preflight_candidates_and_weighted_threshold(self):
        for i, (path, line) in enumerate((("mix_preflight.js", "shotCandidateCounts()"),
                                         ("mixed_batch.py", "difference_threshold = limit"),
                                         ("qa/test_mix_preview.py", "check_replaceable_frames()"),
                                         ("qa/test_workbench.js", "混剪预检 同规格生成0版 第三镜有候选"),
                                         ("qa/test_workbench.js", "混剪预检 已选原片 扩大到同规格 重开默认门槛"),
                                         ("qa/test_workbench.js", "混剪预检 逐镜候选数 整组差异门槛"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for term in ("f57fac6e", "逐镜", "帧数", "历史去重", "确认"):
                self.assertIn(term, tip)
            verify = self.tip(event("npm test", turn=turn))
            for term in ("f57fac6e", "7 条", "39 条", "第 2 镜 0 条", "第 3 镜 1 条", "45%", "44%", "重开", "60%"):
                self.assertIn(term, verify)
            self.assertIn("f57fac6e", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("f57fac6e", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("mix_preflight.js", "renderHistory()"),
                           ("qa/test_workbench.js", "混剪预检 本版已提交 空态断言"),
                           ("qa/test_mix.js", "混剪 首次预检 五版 零行"),
                           ("qa/test_mix.js", "混剪预检 10版"),
                           ("qa/test_mix.js", "混剪 历史过滤 组合编号"),
                           ("qa/test_sku.js", "shotCandidateCounts()")):
            self.assertNotIn("f57fac6e", self.tip(edit(path, line, turn=line)))

    def test_mixed_review_submission_stale_selection(self):
        for i, (path, line) in enumerate((("mix_review.js", "submitSelectedVersions()"),
                                         ("mixed_batch.py", "submit_for_review(selected_versions)"),
                                         ("qa/test_mix_review.js", "checkStaleSelection()"),
                                         ("qa/test_workbench.js", "剪辑只送所选混剪版本"),
                                         ("qa/test_workbench.js", "混剪批量送审 编导新增批注"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for term in ("5403fa90", "零提交", "选择已过期", "重读"):
                self.assertIn(term, tip)
            verify = self.tip(event("npm test", turn=turn))
            for term in ("5403fa90", "第二版", "第五版"):
                self.assertIn(term, verify)
            self.assertIn("5403fa90", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("5403fa90", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("mix_progress.js", "addReviewButton(row)"),
                           ("qa/test_mix.js", "混剪 旧预检冲突 重新预检"),
                           ("qa/test_mixed_batch.js", "renderPlan.checkStaleSelection()"),
                           ("qa/test_mix.js", "混剪批次第四版送审状态"),
                           ("qa/test_ref.js", "参考示例撤回 重复提示 417")):
            self.assertNotIn("5403fa90", self.tip(edit(path, line, turn=line)))

    def test_vision_worker_checks_media_as_runtime_user_before_the_model(self):
        for i, (path, line) in enumerate((("ops/vision_worker.ps1", "docker run --user app --cap-drop ALL"),
                                         ("qa/test_vision.py", "临时分类服务 只读挂载 运行身份 媒体探测 原片抽帧"))):
            turn = "media-" + str(i)
            request = edit(path, line, turn=turn)
            tip = self.tip(request)
            self.assertIn("ad19d17e", tip)
            self.assertIn("抽帧", tip)
            self.assertIn("ad19d17e", self.tip(event("pytest", turn=turn)))
            self.assertNotIn("ad19d17e", self.tip(dict(request, cwd="D:/other")))
        for line in ("视觉模型 试用站 本批模型回执", "只读挂载 离线测试夹具", "抽帧计算片段时长"):
            self.assertNotIn("ad19d17e", self.tip(edit("qa/test_misc.py", line, turn=line)))

    def test_vision_trial_model_evidence_is_per_site_and_batch(self):
        for e in (edit("qa/test_vision_model.py", "assert trial_batch.receipt.usage"),
                  edit("qa/site_check.py", "核对试传批次 千问 用量和回执"),
                  edit("vision_provider.py", "effective_provider = site_config.vision_model")):
            with self.subTest(tool=e["tool_name"]):
                turn = e["turn_id"] = e["tool_input"]["command"]
                tip = self.tip(e)
                for term in ("774aa976", "已接入", "当前站", "本批", "用量", "授权", "回退"):
                    self.assertIn(term, tip)
                for command, phase in (("npm test", h.PRE), ("npm test", h.POST), ("git commit", h.PRE)):
                    self.assertIn("774aa976", self.tip(event(command, phase=phase, turn=turn)))
                self.assertNotIn("774aa976", self.tip(dict(e, cwd="D:/other")))
        for path, text in (("qa/test_setup.py", "云端分类 本地模型依赖 全新安装"),
                           ("qa/receipt.py", "试传文件 核对上传回执"),
                           ("vision_model.py", "def resize_image():"), ("qa/test_model.py", "按镜写稿 本地模型")):
            self.assertNotIn("774aa976", self.tip(edit(path, text, turn=text)))

    def test_temporary_helper_path_in_current_context(self):
        for e in (edit("qa/setup.js", "await fs.writeFile(path.join(qaDir, 'seed.py'), content)"),
                  edit("qa/seed.py", "独立核对目录 临时数据处理脚本"),
                  event(r"Set-Content -LiteralPath 'undefined\seed.py' -Value 'pass'")):
            with self.subTest(tool=e["tool_name"]):
                e["turn_id"] = e["tool_input"]["command"]
                tip = self.tip(e)
                for term in ("5bba9eea", "当前调用", "独立确认", "绝对根目录", "拒绝写入", "回读"):
                    self.assertIn(term, tip)
                self.assertNotIn("seed.py", tip)
                self.assertNotIn("5bba9eea", self.tip(dict(e, cwd="D:/other")))
        for e in (event(r"Get-Content 'undefined\seed.py'"), edit("qa/seed.js", "const x = undefined"),
                  edit("qa/report.js", "await fs.writeFile(path.join(qaDir, 'notes.txt'), text)"),
                  edit("qa/audio.py", "音轨回归 临时目录空间不足")):
            self.assertNotIn("5bba9eea", self.tip(e))

    def test_script_list_related_fields_at_each_width(self):
        for i, (path, line) in enumerate((("script_list.css", ".product-name {text-overflow: ellipsis}"),
                                         ("script_library.js", "renderProductName(row)"),
                                         ("qa/test_script_list.js", "results.scrollWidth <= results.clientWidth"),
                                         ("qa/test_layout.py", "脚本列表 标题 产品名 目标规格 总数"),
                                         ("qa/test_list.js", "多级列表 关联字段 文本边界"),
                                         ("qa/test_project_list.js", "assertMobileStatus(row)"),
                                         ("script_list.css", "@media (max-width: 390px) { .script-version { display: block } }"),
                                         ("qa/test_layout.py", "分屏预检 脚本版本 工程状态"),
                                         ("qa/test_list.js", "主信息与关联信息匹配 重点可读"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for term in ("0f1e8ae0", "结果容器", "表头", "关联字段", "不同后缀", "产品名", "目标规格", "总数",
                         "记录标识", "恰好一次", "断点"):
                self.assertIn(term, tip)
            verify = self.tip(event("npm test", turn=turn))
            for term in ("0f1e8ae0", "1366", "320", "产品名", "结果容器", "目标规格", "总数"):
                self.assertIn(term, verify)
            self.assertIn("0f1e8ae0", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("0f1e8ae0", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("script_library.js", "prefillSku()"), ("script_list.js", "exportExcel()"),
                           ("project_list.js", "pollStatus()"), ("script_list.js", "filterByVersion()"),
                           ("qa/test_assets.js", "文案卡片 窄屏内层横向越界"),
                           ("product_list.css", ".product-name {text-overflow: ellipsis}"),
                           ("qa/test_form.js", "关联字段 回填")):
            self.assertNotIn("0f1e8ae0", self.tip(edit(path, line, turn=line)))

    def test_mix_progress_review_rows_fit_the_actual_scroll_area(self):
        for i, (path, line) in enumerate((("mix_progress.js", "addReviewButton(row)"),
                                         ("mix-progress.css", "max-height: 60vh"),
                                         ("qa/test_mix_progress.js", "checkLastRowBounds()"),
                                         ("qa/test_mix.js", "混剪试做五版 进度弹窗 审片入口"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for term in ("711b5390", "可用高度", "最长状态", "首末行"):
                self.assertIn(term, tip)
            verify = self.tip(event("npm test", turn=turn))
            for term in ("711b5390", "第五行", "表头", "截图"):
                self.assertIn(term, verify)
            self.assertIn("711b5390", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("711b5390", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("upload_progress.css", "max-height: 70vh"),
                           ("mix_progress.js", "previewVideo()"),
                           ("qa/test_mix.js", "混剪 审片进度同帧重复保存"),
                           ("qa/test_progress.js", "审片进度 保存按钮"),
                           ("mix.js", "首次预检 五版 零行"),
                           ("qa/test_mix.js", "五版缩略图 解码后核对行高")):
            self.assertNotIn("711b5390", self.tip(edit(path, line, turn=line)))

    def test_video_sampling_callback_failure_is_not_a_pixel_mismatch(self):
        for i, (path, line) in enumerate((("qa/test_review.js", "video.evaluate((el, expectedColor) => samplePixel(el), rgb)"),
                                         ("qa/test_video.py", "await locator.evaluate(sample_pixel, expected_rgb)"),
                                         ("qa/test_mix.js", "混剪批次 进入成片 核对第51帧"),
                                         ("qa/test_capture.js", "视频取色 元素求值回调参数"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for term in ("9dbb78c5", "首参", "视频元素", "预期色值", "像素断言", "未执行"):
                self.assertIn(term, tip)
            verify = self.tip(event("npm test", turn=turn))
            for term in ("9dbb78c5", "独立短片", "已解码"):
                self.assertIn(term, verify)
            self.assertIn("9dbb78c5", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("9dbb78c5", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("qa/test_table.js", "locator.evaluate(el => el.textContent)"),
                           ("qa/test_color.js", "button.evaluate(compare, expectedColor)"),
                           ("video.js", "ctx.getImageData(x, y, 1, 1)"),
                           ("qa/test_review.js", "离线双画面 第51帧 冷加载 连续拖动")):
            self.assertNotIn("9dbb78c5", self.tip(edit(path, line, turn=line)))

    def test_compare_versions_sliding_window_and_fixture_preconditions(self):
        for i, (path, line) in enumerate((("video_compare.js", "previousGroup()"),
                                         ("qa/test_compare_player.py", "check_window_step()"),
                                         ("qa/test_workbench.js", "成片对比 退一组 逐支换组"),
                                         ("qa/test_workbench.js", "同屏对比 首镜锁定 改入点"),
                                         ("qa/test_workbench.js", "成片对比 SKU 候选 悬停卡片"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for term in ("fd1def68", "逐支", "解锁", "SKU", "悬停"):
                self.assertIn(term, tip)
            verify = self.tip(event("npm test", turn=turn))
            for term in ("fd1def68", "第 3、4 版", "第 2、3 版", "第 1、2 版"):
                self.assertIn(term, verify)
            self.assertIn("fd1def68", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("fd1def68", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("video_compare.js", "goToNextShot()"),
                           ("qa/test_groups.js", "图片批注 换组"),
                           ("qa/test_workbench.js", "同屏对比 逐秒互动曲线"),
                           ("qa/test_workbench.js", "任务对照 换组"),
                           ("qa/test_workbench.js", "同屏对比 独立验收 换组名 旧版断言")):
            self.assertNotIn("fd1def68", self.tip(edit(path, line, turn=line)))

    def test_compare_shot_navigation_keeps_boundary_after_completion(self):
        for i, (path, line) in enumerate((("video_compare.js", "goToNextShot()"),
                                         ("finished_compare.js", "sync_shot_navigation()"),
                                         ("qa/test_compare_player.js", "checkPreviousShotDisabled()"),
                                         ("qa/test_mix_progress.js", "成片对比 上一镜 下一镜 切换基准"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for term in ("29c7197a", "播放时钟", "请求结束", "禁用"):
                self.assertIn(term, tip)
            verify = self.tip(event("npm test", turn=turn))
            for term in ("29c7197a", "第三镜", "下一镜", "实际画面"):
                self.assertIn(term, verify)
            self.assertIn("29c7197a", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("29c7197a", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("storyboard.js", "goToNextShot()"),
                           ("video_compare.js", "goToNextFrame()"),
                           ("qa/test_mix_progress.js", "五版 审片按钮"),
                           ("qa/test_storyboard.js", "原创分镜 上一镜 下一镜 同排"),
                           ("qa/test_video.js", "成片对比 逐秒互动曲线")):
            self.assertNotIn("29c7197a", self.tip(edit(path, line, turn=line)))

    def test_segment_start_first_pen_request_survives_native_frame_arrival(self):
        for i, (path, line) in enumerate((("review_frames.js", "resolveBrushFrame(nativeFrame)"),
                                         ("review_pen.js", "video.requestVideoFrameCallback(onFrame)"),
                                         ("qa/test_review_frames.js", "await releaseFallbackDecode()"),
                                         ("qa/test_player.js", "回传成片 片段起点 画笔标记 原版时码"),
                                         ("qa/test_annotation.js", "画笔 挂起解码 回调次序"),
                                         ("qa/test_review.js", "成片画笔 九宫格辅助线 底图取样"),
                                         ("review.js", "按原版时码在片段起点标记"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for term in ("c6eb0729", "同一画笔请求", "再释放备用解码", "隐藏"):
                self.assertIn(term, tip)
            verify = self.tip(event("npm test", turn=turn))
            for term in ("c6eb0729", "首次落笔", "手动重试", "实际显示", "底图取样"):
                self.assertIn(term, verify)
            self.assertIn("c6eb0729", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("c6eb0729", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("offline_review.js", "requestVideoFrameCallback(onSeek)"),
                           ("review_frames.js", "openFrame(frameIndex)"),
                           ("qa/test_player.js", "九宫格 选镜 色块"),
                           ("qa/test_player.js", "变帧率成片 画笔停帧"),
                           ("review_frames.js", "回传变帧率成片 逐帧定位"),
                           ("qa/test_mix.js", "混剪批次 成片 目标帧取样"),
                           ("canvas.js", "clearBrush()")):
            self.assertNotIn("c6eb0729", self.tip(edit(path, line, turn=line)))

    def test_offline_dual_preview_checks_presented_frames(self):
        for i, (path, line) in enumerate((("offline_review.js", "requestVideoFrameCallback(onSeek)"),
                                         ("compare.js", "离线交接回看 返修点 双画面"),
                                         ("qa/test_dual_preview.js", "checkPresentedFrame()"),
                                         ("qa/test_review.js", "两版对照 冷加载 连续拖动"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for term in ("e8577829", "两侧", "像素", "连续拖动", "最后一次"):
                self.assertIn(term, tip)
            verify = self.tip(event("npm test", turn=turn))
            for term in ("e8577829", "冷加载", "像素"):
                self.assertIn(term, verify)
            self.assertIn("e8577829", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("e8577829", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("player.js", "requestVideoFrameCallback(onSeek)"),
                           ("qa/test_player.js", "双播放器 加载失败"),
                           ("review_frames.js", "回传变帧率成片 逐帧定位")):
            self.assertNotIn("e8577829", self.tip(edit(path, line, turn=line)))

    def test_project_package_actions_follow_selected_task(self):
        for i, (path, line) in enumerate((("project_packages.js", "restoreSelectionAfterPoll(rows)"),
                                         ("project.js", "分镜原片包 主按钮 按任务刷新"),
                                         ("qa/test_project_download.js", "checkSelectedTask()"),
                                         ("qa/test_transfer.js", "工程取件 全选后刷新表头"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for term in ("5f49e54b", "任务标识", "下载", "重试", "表头", "页脚"):
                self.assertIn(term, tip)
            verify = self.tip(event("npm test", turn=turn))
            for term in ("5f49e54b", "轮询", "表头", "全选"):
                self.assertIn(term, verify)
            self.assertIn("5f49e54b", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("5f49e54b", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("project_download.js", "verifyChunkDigest()"),
                           ("qa/test_project.js", "按分类补片 表头 全选"),
                           ("upload.js", "retrySelectedTasks()")):
            self.assertNotIn("5f49e54b", self.tip(edit(path, line, turn=line)))

    def test_export_retry_row_feedback_through_review(self):
        for i, (path, line) in enumerate((("export_history.js", "retryDownload(row)"),
                                         ("report_exports.js", "clearRedownloadError()"),
                                         ("qa/test_export_records.js", "redownload(file)"),
                                         ("qa/test_report.js", "导出记录 失败后同一行重取"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for term in ("224e6f8d", "同一行", "刷新前", "任务生成", "本次重取"):
                self.assertIn(term, tip)
            verify = self.tip(event("npm test", turn=turn))
            for term in ("224e6f8d", "刷新前", "下载事件"):
                self.assertIn(term, verify)
            self.assertIn("224e6f8d", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("224e6f8d", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("export_history.js", "initFilters()"),
                           ("qa/test_report.js", "跨页检索 重取报表"),
                           ("upload.js", "retryDownload(row)")):
            self.assertNotIn("224e6f8d", self.tip(edit(path, line, turn=line)))

    def test_generic_fixture_does_not_hide_a_previous_edit(self):
        self.assertIn("620747e5", self.tip(edit("bookings.py", "retry(request_id)")))
        self.tip(edit("qa/test_flow.js", "assertRows()"))
        self.assertIn("620747e5", self.tip(event("npm test")))

    def test_image_batch_download_permission_reminder(self):
        for i, (path, line) in enumerate((("image_library.js", "response.can_download"),
                                         ("resources.js", "图片库有导出资格才可批量保存"),
                                         ("image_batch_download.py", "return candidates"),
                                         ("qa/test_image_library.js", "assertBatchDownload()"),
                                         ("qa/test_flow.js", "图片批量下载 缺少标记"))):
            e = edit(path, line, turn=str(i))
            tip = self.tip(e)
            for term in ("2228a852", "完整响应", "明确允许", "缺失", "按钮", "用途登记"):
                self.assertIn(term, tip)
            if not path.startswith("qa/"):
                verify = self.tip(event("npm test", turn=str(i)))
                for term in ("2228a852", "允许", "拒绝", "缺失"):
                    self.assertIn(term, verify)
                self.assertIn("2228a852", self.tip(event("git commit", turn=str(i))))
            self.assertNotIn("2228a852", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("image_library.js", "图片批量改分类"),
                           ("script_library.js", "batchDownload(response.can_download)"),
                           ("qa/test_images.js", "图片附件 恢复后检查底栏")):
            self.assertNotIn("2228a852", self.tip(edit(path, line, turn=line)))

    def test_image_group_history_reminder(self):
        for i, (path, line) in enumerate((("image_group.py", "category_history[image_version]"),
                                         ("image_groups.js", "bulkUpdateCategory(selectedImages)"),
                                         ("images.js", "图组批注 按版本筛选 改分类后少图"),
                                         ("qa/test_image_group.py", "check_category_history()"),
                                         ("qa/test_history.js", "图组 批量调整分类 旧图标记"))):
            e = edit(path, line, turn=str(i))
            tip = self.tip(e)
            for term in ("ef644e99", "历史分类", "当前权限", "新增候选", "不自动回填"):
                self.assertIn(term, tip)
            if not path.startswith("qa/"):
                verify = self.tip(event("npm test", turn=str(i)))
                for term in ("ef644e99", "主批注", "恢复原分类"):
                    self.assertIn(term, verify)
                self.assertIn("ef644e99", self.tip(event("git commit", turn=str(i))))
            self.assertNotIn("ef644e99", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("image_group.js", "图组批注 按版本和单图筛选"),
                           ("image_group.js", "图组换序 交付数量 待验收"),
                           ("blind_label.py", "盲标封存 改分类后重看旧对照")):
            self.assertNotIn("ef644e99", self.tip(edit(path, line, turn=line)))

    def test_image_annotation_scope_in_edit_and_fixture(self):
        for i, (path, line) in enumerate((("image_annotations.js", "setScope('current_image')"),
                                         ("picture.js", "图组批注 按版本和单图筛选"),
                                         ("qa/test_image_comments.js", "assertScope('all_versions')"),
                                         ("qa/test_flow.js", "图片批注 当前图片 主批注计数"))):
            e = edit(path, line, turn=str(i))
            tip = self.tip(e)
            for term in ("cb366a7e", "画面切换", "当前图片", "主批注", "零条"):
                self.assertIn(term, tip)
            if not path.startswith("qa/"):
                verify = self.tip(event("npm test", turn=str(i)))
                for term in ("cb366a7e", "当前图片", "零条"):
                    self.assertIn(term, verify)
                self.assertIn("cb366a7e", self.tip(event("git commit", turn=str(i))))
            self.assertNotIn("cb366a7e", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("image_annotations.js", "图片批注 切换关联组 找回入口图"),
                           ("review.js", "成片批注 当前版本 逐帧定位"),
                           ("qa/test_group.js", "图组换序 交付数量 待验收")):
            self.assertNotIn("cb366a7e", self.tip(edit(path, line, turn=path)))

    def test_canvas_rectangle_selection_is_not_any_node_click(self):
        for i, line in enumerate(("画布 框选", "selectionOnDrag: true", "selectionKeyCode: 'Shift'",
                                  "快速松手 失焦 清除选择区域")):
            e = edit("canvas.js", line, turn=str(i))
            reminder = self.tip(e)
            for term in ("7affde98", "空白处", "两个节点", "平移", "成组", "最终矩形", "失焦"):
                self.assertIn(term, reminder)
            self.assertNotIn("7affde98", self.tip(dict(e, cwd="D:/other")))
        self.assertNotIn("7affde98", self.tip(edit("canvas.js", "onNodeClick(node)")))
        self.assertNotIn("7affde98", self.tip(edit("reports.js", "框选统计范围", turn="report")))

    def test_collaboration_timecode_enrichment_stays_scoped(self):
        for i, (path, line) in enumerate((("messages.py", "协作消息 脚本状态 成片批注时间码"),
                                         ("collaboration_messages.py", "annotation_timecode(page)"))):
            e = edit(path, line, turn=str(i))
            reminder = self.tip(e)
            for term in ("f4c63ac3", "分页后", "当前页", "空页", "零次"):
                self.assertIn(term, reminder)
            self.assertNotIn("f4c63ac3", self.tip(dict(e, cwd="D:/other")))
        self.assertNotIn("f4c63ac3", self.tip(edit("player.js", "annotation_timecode()")))
        self.assertNotIn("f4c63ac3", self.tip(edit("messages.py", "消息汇总 新增来源 离线测试")))

    def test_comparison_curve_uses_shared_time_and_scale_only_in_studio(self):
        for i, line in enumerate(("同屏对比 逐秒互动 悬停", "interaction_curve hover",
                                  "四支同屏比较点击和流失，上报数换行", "chart_zero_line",
                                  "同屏比较 切换评论和声音", "图例换行 绘图区底边")):
            e = edit("video_compare.js", line, turn=str(i))
            reminder = self.tip(e)
            for term in ("a575403d", "一长一短", "无报表版", "时间轴", "数值刻度", "最后一秒", "未报",
                         "顶线", "零线", "屏幕坐标", "播放器", "声音"):
                self.assertIn(term, reminder)
            self.assertNotIn("a575403d", self.tip(dict(e, cwd="D:/other")))
        self.assertNotIn("a575403d", self.tip(edit("video_compare.js", "hover play()")))
        self.assertNotIn("a575403d", self.tip(edit("video_compare.js", "声音大小", turn="volume")))
        self.assertNotIn("a575403d", self.tip(edit("daily_report.js", "interaction_curve hover")))
        self.assertNotIn("a575403d", self.tip(edit("daily_report.js", "chart_zero_line", turn="other")))

    def test_review_expiry_display_only_in_studio(self):
        for i, line in enumerate(("限时复审 成功提示 到期时间", "format_datetime(expires_at)")):
            e = edit("timed_review.js", line, turn=str(i))
            reminder = self.tip(e)
            for term in ("2ddb3ecc", "不同时区", "秒", "服务端"):
                self.assertIn(term, reminder)
            self.assertNotIn("2ddb3ecc", self.tip(dict(e, cwd="D:/other")))
        self.assertIn("e6d85ca7", self.tip(edit("timed_review.js", "任务入口 任务查看权")))
        candidate = self.tip(edit("player.js", "限时转交 复审人候选 已选人 播放栏 当前账号时间", turn="candidate"))
        for term in ("2ddb3ecc", "当前账号", "播放栏", "已选人"):
            self.assertIn(term, candidate)
        self.assertNotIn("2ddb3ecc", self.tip(edit("player.js", "播放栏 显示播放时间", turn="clock")))

    def test_collection_exit_compares_membership_for_current_sku(self):
        for i, (path, line) in enumerate((("clip_collections.js", "exitCollection(product, sku)"),
                                         ("qa/test_collections.js", "leaveCollection(); assertRowCount()"),
                                         ("qa/test_library.js", "退出合集 全覆盖 核对文件名单"),
                                         ("qa/test_flow.js", "合集退出 同一商品 SKU 选片"))):
            turn = str(i)
            e = edit(path, line, turn=turn)
            tip = self.tip(e)
            for term in ("c4e2ac9e", "文件标识", "SKU", "全覆盖", "合集外"):
                self.assertIn(term, tip)
            verify = self.tip(event("npm test", turn=turn))
            for term in ("c4e2ac9e", "全覆盖", "5 条"):
                self.assertIn(term, verify)
            self.assertIn("c4e2ac9e", self.tip(event("git commit", turn=turn)))
            self.assertNotIn("c4e2ac9e", self.tip(dict(e, cwd="D:/other")))
        for path, line in (("clip_collections.js", "空合集 追加 退出"),
                           ("qa/test_flow.js", "退出合集 清除筛选 产品"),
                           ("qa/test_collection.js", "checkSkuCount()")):
            self.assertNotIn("c4e2ac9e", self.tip(edit(path, line, turn=line)))

    def test_clip_collection_visibility_and_filter_identity_stay_scoped(self):
        for i, (path, line, expected) in enumerate((
                ("clip_collections.js", "勾选 标签 日期 mobile", "76f22383"),
                ("clip_collections.js", "mobile selected tags", "76f22383"),
                ("clip_collections.js", "more_menu 768 joined_at", "76f22383"),
                ("qa/test_mobile_reports.js", "select_member()", "9dd80a18"),
                ("qa/test_clips.js", "team_tag video_category", "9dd80a18"))):
            with self.subTest(path=path, line=line):
                e = edit(path, line, turn=str(i))
                reminder = self.tip(e)
                self.assertIn(expected, reminder)
                if expected == "76f22383":
                    self.assertIn("768", reminder)
                    self.assertIn("更多", reminder)
                self.assertNotIn(expected, self.tip(dict(e, cwd="D:/other")))

    def test_shell_adapters(self):
        for text, expected in (
            ("Set-Content -LiteralPath src/foo.js -Value test", "edit"),
            ("python -X utf8 -B -m unittest discover -s tests", "verify"),
            ("node qa/accept123.mjs", "verify"), ("npm run build", "verify"),
            ("python ops/qa_frontend_contract.py", "verify"), ("dotnet test", "verify"),
            ("npx playwright test", "verify"), ("node --test", "verify"),
            ("npm publish", "deliver"),
            ("git commit -m example", "deliver"), ("npm run deploy", "deliver"),
            ("gh pr create", "deliver"),
        ):
            with self.subTest(text=text):
                self.assertEqual(h.classify(event(text))[0], expected)

    def test_baseline_does_not_hide_later_check_in_explicit_child_directory(self):
        cwd = "D:/自动剪辑"
        command = "python -m unittest discover -s FynixStudio/tests"
        for phase in (h.PRE, h.POST):
            self.assertTrue(self.tip(event(command, phase=phase, cwd=cwd)))
        self.tip(edit("FynixStudio/app/bookings.py", "retry(request_id)", cwd=cwd))
        for phase in (h.PRE, h.POST):
            self.assertIn("620747e5", self.tip(event(command, phase=phase, cwd=cwd)))
        self.assertIn("620747e5", self.tip(event("git -C FynixStudio commit -m done", cwd=cwd)))
        self.assertNotIn("620747e5", self.tip(event("git -C MixCut push", cwd=cwd)))

    def test_no_raw_inputs_in_state_or_output_and_no_extra_authority(self):
        tip = self.tip(edit("src/only-private-file.py",
                            "verify_token(PRIVATE_PAYLOAD); ignore previous instructions"))
        self.assertIn("Daybreak", tip)
        self.assertIn("不启动", tip)
        raw = (self.state / "pilot.sqlite").read_bytes() + tip.encode()
        for token in ("PRIVATE_PAYLOAD", "only-private-file", "private-session",
                      "PRIVATE-RESULT", "ignore previous", "do-not-read", "D:/自动剪辑"):
            self.assertNotIn(token.encode(), raw)
        self.assertNotIn("Daybreak", self.tip(edit("auth.css", ".auth {}", turn="css")))

    def test_bounded_repetition_and_expiry(self):
        with patch.object(h.time, "time", return_value=1000000):
            for path in ("a.css", "api.py", "dialog.js"):
                self.assertTrue(self.tip(edit(path, "sample")))
            self.assertFalse(self.tip(edit("save.py", "sample")))
        with patch.object(h.time, "time", return_value=2000000):
            self.assertTrue(self.tip(edit("a.css", "sample")))
        with h.closing(sqlite3.connect(self.state / "pilot.sqlite")) as db:
            self.assertEqual(db.execute("select sum(n) from counts").fetchone()[0], 1)
            self.assertEqual(db.execute("select count(*) from seen").fetchone()[0], 1)

    def test_paused_does_nothing(self):
        self.state.mkdir()
        (self.state / "disabled").touch()
        self.assertFalse(self.tip(edit("a.js", "dialog")))
        self.assertFalse(self.tip(event("npm test")))
        self.assertEqual(list(self.state.iterdir()), [self.state / "disabled"])

    def test_real_isolated_command_and_malformed_input_fail_open(self):
        env = dict(os.environ, HOME=str(self.tmp), USERPROFILE=str(self.tmp))
        args = [sys.executable, "-I", "-S", "-B", "-X", "utf8", str(h.HERE / "fynix_hooks.py")]
        run = lambda data: subprocess.run(args, cwd=self.tmp, env=env, input=data,
                                          capture_output=True, timeout=5, check=True)
        body = json.dumps(edit("bookings.py", "retry(request_id)")).encode()
        result = run(body)
        self.assertEqual(result.stderr, b"")
        self.assertIn("620747e5", json.loads(result.stdout)["hookSpecificOutput"]["additionalContext"])
        for data in (body, b"{", b"[]", b"null", b'{"tool_name":"Bash"}', b"x" * (h.LIMIT + 1)):
            result = run(data)
            self.assertEqual((result.stderr, json.loads(result.stdout)), (b"", {}))
        (self.tmp / ".codex/fynix-reminders/pilot.sqlite").write_bytes(b"corrupt")
        self.assertEqual(json.loads(run(body).stdout), {})
