"""Fynix 传输队列的同步 Playwright 定位器。调用方先核实批次并等列表就绪。

button = queue_action(page, "合成 03.mp4", "暂停")
仅返回定位器。实际点击、确认和复查回执由获授权的验收脚本完成。
"""


class QueueProbeError(RuntimeError):
    """Only a stage is exposed, never the page, file name or session."""


def queue_action(page, filename, action, *, timeout_ms=2000):
    """Check a unique row and its exact accessible action without clicking."""
    if (not isinstance(filename, str) or not filename.strip()
            or action not in ("暂停", "继续", "取消", "重试")
            or type(timeout_ms) is not int or timeout_ms < 1):
        raise QueueProbeError("input")
    stage = "queue"
    try:
        queue = page.locator(".fynix-transfers:visible .transfer-table:visible")
        if queue.count() != 1:
            raise QueueProbeError(stage)
        stage = "row"
        name = page.locator(".transfer-name").and_(page.get_by_title(filename, exact=True))
        row = queue.locator("tbody tr:visible").filter(has=name)
        if row.count() != 1:
            raise QueueProbeError(stage)
        stage = "action"
        button = row.locator(".transfer-actions").get_by_role(
            "button", name=f"{action} {filename}", exact=True, include_hidden=True)
        if button.count() != 1:
            raise QueueProbeError(stage)
        if not button.is_visible():
            raise QueueProbeError("hidden")
        if not button.is_enabled(timeout=timeout_ms):
            raise QueueProbeError("disabled")
        stage = "position"
        button.scroll_into_view_if_needed(timeout=timeout_ms)
        if not button.evaluate("""el => {
            const r = el.getBoundingClientRect();
            return el.contains(document.elementFromPoint(r.x + r.width/2, r.y + r.height/2));
        }""", timeout=timeout_ms):
            raise QueueProbeError("obscured")
        stage = "unstable"
        button.click(trial=True, timeout=timeout_ms)
        if row.count() != 1 or button.count() != 1:
            raise QueueProbeError(stage)
        return button
    except QueueProbeError:
        raise
    except Exception:
        raise QueueProbeError(stage) from None
