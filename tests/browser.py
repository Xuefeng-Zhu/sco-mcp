"""Optional Playwright smoke test against the local Compose gateway."""
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(http_credentials={"username":"superuser","password":"SYS"},
                            viewport={"width":1280,"height":940})
    page.goto("http://127.0.0.1:52773/rush/",wait_until="networkidle")
    print(page.locator("main").inner_text())
    assert page.locator("#suppliers .line").count() == 6
    assert "7 readings via SCO Data Integration" in page.locator("#site").inner_text()
    assert page.locator("#alerts p").count() == 3
    assert page.locator("#revenue .line").count() == 8
    assert "2027-01-04" in page.locator("output").inner_text()
    page.screenshot(path="dashboard.jpg",type="jpeg",full_page=True,quality=85)
    page.set_viewport_size({"width":375,"height":812})
    page.fill("#lotPicker input","NONE")
    page.click("form button")
    page.get_by_text("No eligible lot for NONE").wait_for(timeout=4000)
    assert page.evaluate("document.body.scrollWidth <= innerWidth")
    browser.close()
