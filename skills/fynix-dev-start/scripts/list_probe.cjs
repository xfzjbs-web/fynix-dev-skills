// await page.evaluate(require('./list_probe.cjs'), expectedById)
// The caller supplies the current page's expected display values from its own fixture.
module.exports = function checkList(expected) {
    const fail = (reason, line = 0, field = '') => {
        // No business identifiers, URLs or field values in failure output.
        throw new Error(['list_probe', reason, line && 'row=' + line, field].filter(Boolean).join(' '));
    };
    const visible = el => {
        const box = el.getBoundingClientRect();
        return box.width > 0 && box.height > 0 && getComputedStyle(el).visibility === 'visible'
            && (!el.checkVisibility || el.checkVisibility({opacityProperty: true}));
    };
    const shown = (el, selector) => [...el.querySelectorAll(selector)].filter(visible);
    const selectors = {
        title: '.list-subject a',
        revision: '[data-fieldname="revision"], .list-row-amount',
        status: '.indicator-pill, .es-badge',
        fynix_product: '[data-fieldname="fynix_product"]',
        item_code: '[data-fieldname="item_code"]',
    };
    const isMap = obj => obj && typeof obj === 'object' && !Array.isArray(obj) && Object.keys(obj).length;
    if (!isMap(expected)) fail('missing-expectations');
    const roots = shown(document, '.fx-studio-project-list .result-container');
    if (roots.length !== 1) fail('list-count');
    const root = roots[0], rows = shown(root, '.list-row');
    const byId = new Map();
    for (const [i, row] of rows.entries()) {
        const links = shown(row, '.list-subject a[href]');
        if (links.length !== 1) fail('row-link-count', i + 1);
        let id;
        try {
            id = decodeURIComponent(links[0].pathname.split('/').pop());
        } catch {
            fail('invalid-row-link', i + 1);
        }
        if (!id || byId.has(id)) fail('duplicate-or-empty-id', i + 1);
        byId.set(id, row);
    }

    // Validate membership and required fields before any measurements. Hidden columns
    // cannot silently disappear from the input set. Line numbers follow the fixture.
    const cells = [];
    let line = 0;
    for (const [id, fields] of Object.entries(expected)) {
        line++;
        const row = byId.get(id);
        if (!row) fail('missing-row', line);
        if (!isMap(fields)) fail('missing-fields', line);
        for (const [field, value] of Object.entries(fields)) {
            if (!Object.hasOwn(selectors, field) || typeof value !== 'string' || !value.trim())
                fail('invalid-expectation', line);
            const matches = shown(row, selectors[field]);
            if (matches.length !== 1) fail(matches.length ? 'duplicate-field' : 'missing-field', line, field);
            const el = matches[0];
            if (el.innerText.trim() !== value.trim()) fail('wrong-value', line, field);
            cells.push({row, el, line, field});
        }
    }
    if (byId.size !== line) fail('unexpected-row');

    // Rows may scroll vertically. Their own text must fit, including the last glyph.
    if (document.documentElement.scrollWidth > innerWidth + 1) fail('page-overflow');
    for (const box of [root, ...shown(root, '.result')]) {
        if (box.scrollWidth > box.clientWidth + 1) fail('result-overflow');
    }
    const frame = root.getBoundingClientRect();
    for (const {row, el, line, field} of cells) {
        const outer = row.getBoundingClientRect(), cell = el.getBoundingClientRect();
        const left = Math.max(0, frame.left, outer.left, cell.left);
        const right = Math.min(innerWidth, frame.right, outer.right, cell.right);
        const top = Math.max(outer.top, cell.top), bottom = Math.min(outer.bottom, cell.bottom);
        for (let p = el; p && p !== root; p = p.parentElement) {
            if (p.clientWidth && p.scrollWidth > p.clientWidth + 1) fail('inner-overflow', line, field);
        }
        for (const item of [el, ...shown(el, '.ellipsis')]) {
            if ((item.clientWidth && item.scrollWidth > item.clientWidth + 1)
                || (item.clientHeight && item.scrollHeight > item.clientHeight + 2))
                fail('field-clipped', line, field);
        }
        const range = document.createRange();
        range.selectNodeContents(el);
        const glyphs = [...range.getClientRects()].filter(r => r.width && r.height);
        if (!glyphs.length || glyphs.some(r => r.left < left - 1 || r.right > right + 1
            || r.top < top - 2 || r.bottom > bottom + 2)) fail('text-outside', line, field);
    }
    return {width: innerWidth, rows: line, fields: cells.length};
}
