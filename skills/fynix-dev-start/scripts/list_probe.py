"""Read-only 0f1e8ae0 check shared with the Fynix Studio Node Playwright runner."""

from pathlib import Path


_CHECK = Path(__file__).with_suffix(".cjs").read_text(encoding="utf-8").split("module.exports = ", 1)[1]


def check_list(page, expected):
    """Call after the list query and rendering settle. Include every row on this page.

    Use independently known record IDs and expected display strings, for example
    {"SCRIPT-001": {"revision": "V3", "fynix_product": "产品名", "item_code": "规格名"}}
    or {"EDIT-001": {"status": "待确认"}}. Optional field "title" checks the row link.
    Call per role and viewport, including each breakpoint and ±1 px. A mismatch raises
    a Playwright error. Success returns width, row count and checked field count only.
    """
    if not isinstance(expected, dict) or not expected:
        raise ValueError("list_probe missing-expectations")
    return page.evaluate(_CHECK, expected)
