"""Playwright against the public read-only image, with two independent tabs."""
import sys
from playwright.sync_api import sync_playwright, expect

base = sys.argv[1] if len(sys.argv)>1 else "http://127.0.0.1:52774/rush/"
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    context = browser.new_context(viewport={"width":1280,"height":900})
    page = context.new_page()
    writes = []
    page.on("request", lambda req: writes.append(req.url) if req.method != "GET" else None)
    page.goto(base, wait_until="networkidle")
    expect(page.locator("#counts")).to_have_text("117 of 140 orders ready · 23 blocked")
    expect(page.locator("#call")).to_contain_text("Cocoa Ridge")
    page.get_by_text("Compare incoming shipments").click()
    expect(page.locator("#alternatives code")).to_have_count(4)
    page.get_by_text("Check individual orders").click()
    expect(page.locator("#orders code")).to_have_count(23)
    page.locator('[data-packs="20"]').click()
    expect(page.locator("#counts")).to_contain_text("127 of 140")
    page.locator('[data-packs="50"]').click()
    expect(page.locator("#counts")).to_contain_text("140 of 140")
    page.set_viewport_size({"width":375,"height":812})
    page.locator('[data-basis="requested"]').click()
    expect(page.locator("#counts")).to_contain_text("143 of 149")
    expect(page.locator("#impact")).to_contain_text("13 packs short")
    page.locator('[data-packs="63"]').click()
    expect(page.locator("#counts")).to_contain_text("149 of 149")
    assert page.evaluate("document.body.scrollWidth <= innerWidth")
    before=page.request.get(base+"api/list_issues").json()
    assert not before["local"]
    page.locator("#alerts > div").filter(has_text="2026-12-14").get_by_text("Simulate inspection").click()
    expect(page.locator("#openCount")).to_have_text("2")
    expect(page.locator("#high")).to_have_text("3")
    other = page.context.new_page()
    other.goto(base, wait_until="networkidle")
    expect(other.locator("#openCount")).to_have_text("3")
    expect(other.locator("#counts")).to_contain_text("117 of 140")
    page.locator("#reset").click()
    expect(page.locator("#openCount")).to_have_text("3")
    assert not writes and page.request.get(base+"api/list_issues").json()==before
    print("Monday scenarios, mobile, independent tabs, inspection reset and no writes passed.")
    browser.close()
