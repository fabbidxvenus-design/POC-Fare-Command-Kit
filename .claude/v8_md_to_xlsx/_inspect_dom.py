"""Find edit form selector after clicking a row."""
import sys
sys.path.insert(0, '.')
from playwright.sync_api import sync_playwright
from pathlib import Path

Path('_debug').mkdir(exist_ok=True)

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    page.goto('http://localhost:5173', wait_until='networkidle', timeout=15000)
    page.query_selector("div[style*='cursor: pointer']").click()
    page.wait_for_timeout(3000)
    page.query_selector("li[data-menu-id*='/tokuisaki-master']").click()
    page.wait_for_timeout(2000)

    # Run setup: select 業者, search, click row
    panel = page.query_selector(".ant-collapse-panel .ant-select")
    panel.click(); page.wait_for_timeout(400)
    page.locator(".ant-select-item-option-content:has-text('業者')").first.click()
    page.wait_for_timeout(300)
    page.locator("button:has-text('検索')").first.click()
    page.wait_for_timeout(2000)
    rows = page.query_selector_all(".MuiDataGrid-row")
    if rows:
        rows[0].click()
        page.wait_for_timeout(600)

    # Dump main content structure to find edit form
    structure = page.evaluate("""() => {
        const main = document.querySelector('main.ant-layout-content');
        function dump(el, depth) {
            if (depth > 4) return '';
            const tag = el.tagName;
            const cls = (el.className || '').toString().slice(0, 60);
            const rect = el.getBoundingClientRect();
            const text = (el.innerText || '').slice(0, 30).replace(/\\n/g,' ');
            let out = '  '.repeat(depth) + tag + ' [' + cls + '] ' +
                      'x=' + Math.round(rect.x) + ' y=' + Math.round(rect.y) +
                      ' w=' + Math.round(rect.width) + ' h=' + Math.round(rect.height) +
                      ' | ' + text + '\\n';
            for (const child of el.children) out += dump(child, depth+1);
            return out;
        }
        return dump(main, 0).slice(0, 5000);
    }""")
    print(structure)
    page.screenshot(path='_debug/after-row-click.png', full_page=True)
    browser.close()
