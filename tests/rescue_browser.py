"""Playwright against the public read-only image, with two independent tabs."""
import sys
import json
from playwright.sync_api import sync_playwright, expect

base = sys.argv[1] if len(sys.argv)>1 else "http://127.0.0.1:52774/rush/"
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    context = browser.new_context(viewport={"width":1280,"height":900})
    page = context.new_page()
    writes = []
    requests = []
    def observe(req):
        if req.method == "POST" and req.url == base+"mcp":
            requests.append(req.post_data_json)
        elif req.method != "GET":
            writes.append(req.url)
    page.on("request",observe)
    page.goto(base, wait_until="networkidle")
    expect(page.locator("#counts")).to_have_text("117 of 140 orders ready · 23 blocked")
    expect(page.locator("#call")).to_contain_text("Cocoa Ridge")
    page.get_by_text("Compare incoming shipments").click()
    expect(page.locator("#alternatives code")).to_have_count(4)
    page.get_by_text("Check individual orders").click()
    expect(page.locator("#orders code")).to_have_count(23)
    for key,phrase in [("call","Cocoa Ridge"),("packs","129 of 140"),("lot","2027-01-14"),("hold","140 to 133")]:
        with page.expect_response(base+"mcp") as reply:
            page.locator(f'[data-ask="{key}"]').click()
        expect(page.locator("#answer")).to_contain_text(phrase)
        page.locator("#wire summary").click()
        wire=json.loads(page.locator("#rpc").text_content())
        assert wire["request"]==requests[-1] and wire["response"]==reply.value.json()
        assert wire["request"]["method"]=="tools/call" and not wire["response"]["result"]["isError"]
    assert len(requests)==4
    expect(page.locator("#counts")).to_contain_text("117 of 140")
    page.locator("#goal").fill("120")
    expect(page.locator("#targets")).to_contain_text("+5 packs")
    page.locator("#goal").fill("135")
    page.get_by_role("button",name="Max protected +33 packs").click()
    expect(page.locator("#counts")).to_contain_text("135 of 140")
    page.get_by_role("button",name="Date & ID +5 → +6").click()
    expect(page.locator("#clients")).to_contain_text("CUST005")
    expect(page.locator("#clients")).to_contain_text("CUST008")
    page.locator('[data-packs="6"]').click()
    for policy,ready in zip(["priority","same_day","most_orders"],[119,121,122]):
        page.locator(f'[data-strategy="{policy}"]').click()
        expect(page.locator("#counts")).to_contain_text(f"{ready} of 140")
    page.locator('[data-packs="20"]').click()
    expect(page.locator("#trade")).to_contain_text("4 gained · 2 displaced")
    expect(page.locator("#horizon")).to_contain_text("69 short")
    page.locator('[data-strategy="priority"]').click()
    page.locator('[data-packs="20"]').click()
    expect(page.locator("#counts")).to_contain_text("127 of 140")
    page.locator('[data-packs="50"]').click()
    expect(page.locator("#counts")).to_contain_text("140 of 140")
    page.set_viewport_size({"width":375,"height":812})
    page.locator("#hold").select_option(index=1)
    expect(page.locator("#counts")).to_contain_text("133 of 140")
    expect(page.locator("#holdImpact")).to_contain_text("7 lost")
    expect(page.locator("#targets button:disabled")).to_have_count(3)
    assert page.evaluate("document.body.scrollWidth <= innerWidth")
    with page.expect_download() as download:
        page.locator("#download").click()
    receipt=json.loads(download.value.path().read_text())
    assert receipt["simulation"] and receipt["result"]==wire["response"]["result"]["structuredContent"]
    assert receipt["arguments"]["hold_lot"]==receipt["result"]["hold_lot"]
    page.locator("#clear").click()
    expect(page.locator("#counts")).to_contain_text("117 of 140")
    page.locator('[data-packs="50"]').click()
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
