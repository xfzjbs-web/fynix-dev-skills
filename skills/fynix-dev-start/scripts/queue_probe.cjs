"use strict";

// Same contract as queue_probe.py. The caller verifies the batch and waits for loading first.
class QueueProbeError extends Error {}

async function queueAction(page, filename, action, {timeout = 2000} = {}) {
    if (typeof filename !== "string" || !filename.trim() ||
        !["暂停", "继续", "取消", "重试"].includes(action) ||
        !Number.isSafeInteger(timeout) || timeout < 1) throw new QueueProbeError("input");
    let stage = "queue";
    try {
        const queue = page.locator(".fynix-transfers:visible .transfer-table:visible");
        if (await queue.count() !== 1) throw new QueueProbeError(stage);
        stage = "row";
        const name = page.locator(".transfer-name").and(page.getByTitle(filename, {exact: true}));
        const row = queue.locator("tbody tr:visible").filter({has: name});
        if (await row.count() !== 1) throw new QueueProbeError(stage);
        stage = "action";
        const button = row.locator(".transfer-actions").getByRole("button", {
            name: action + " " + filename, exact: true, includeHidden: true
        });
        if (await button.count() !== 1) throw new QueueProbeError(stage);
        if (!await button.isVisible()) throw new QueueProbeError("hidden");
        if (!await button.isEnabled({timeout})) throw new QueueProbeError("disabled");
        stage = "position";
        await button.scrollIntoViewIfNeeded({timeout});
        const hit = await button.evaluate(el => {
            const r = el.getBoundingClientRect();
            return el.contains(document.elementFromPoint(r.x + r.width/2, r.y + r.height/2));
        }, undefined, {timeout});
        if (!hit) throw new QueueProbeError("obscured");
        stage = "unstable";
        await button.click({trial: true, timeout});
        if (await row.count() !== 1 || await button.count() !== 1) throw new QueueProbeError(stage);
        return button;
    } catch (error) {
        if (error instanceof QueueProbeError) throw error;
        throw new QueueProbeError(stage);
    }
}

module.exports = {queueAction, QueueProbeError};
