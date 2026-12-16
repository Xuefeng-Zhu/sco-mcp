"""Opt-in end-to-end check. Closes the Dec 14 Issue on a disposable local snapshot."""
import os
import sys

from playwright.sync_api import sync_playwright

if sys.argv[1:] != ["--close-demo-issue"]:
    sys.exit("Run on a fresh disposable snapshot with --close-demo-issue")

base = "http://127.0.0.1:52773/rush/"
auth = {"username": "superuser", "password": os.getenv("SCO_PASSWORD", "SYS")}
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(http_credentials=auth)
    page.goto(base, wait_until="networkidle")
    page.set_default_timeout(15000)
    current = page.request.get(base+"api/list_issues").json()
    assert current["local"] and sum(i["can_close"] for i in current["issues"]) == 3
    issue, = [i for i in current["issues"] if i["can_close"] and i["description"].startswith("2026-12-14")]
    url = base+"api/close_issue"
    body = {"id":issue["id"], "note":"Checked dry storage and moved cartons."}
    assert pw.request.new_context().post(url, data=body).status == 401
    assert page.request.post(url, data=body, headers={"Content-Type":"text/plain"}).status == 400
    assert page.request.post(url, data={}).status == 400
    for invalid in [{"id":None}, {"id":"unknown"}, {"note":"  "}, {"note":"x"*513}]:
        assert page.request.post(url, data={**body, **invalid}).status == 400
    row = page.locator("#alerts > div").filter(has_text="2026-12-14")
    row.get_by_text("Record inspection").click()
    row.get_by_text("Cancel").click()
    row.get_by_text("Record inspection").click()
    row.locator("textarea").fill(body["note"])
    with page.expect_response(url) as saved:
        row.get_by_text("Close issue").click()
    assert saved.value.status == 200, saved.value.text()
    page.get_by_text("Inspection saved.", exact=False).wait_for()
    assert page.request.post(url, data=body).status == 400
    page.reload(wait_until="networkidle")
    assert row.count() == 0 and page.locator(".inspect").count() == 2
    native = page.locator("#native").get_attribute("href")
    assert native.endswith("DASHBOARD=Rush/Dispatch.dashboard")
    viewer = browser.new_page()
    viewer.goto("http://127.0.0.1:52773"+native)
    viewer.locator('[name="IRISUsername"]').fill(auth["username"])
    viewer.locator('[name="IRISPassword"]').fill(auth["password"])
    viewer.locator('[name="IRISLogin"]').click()
    for value in ("55.6%", "52.6%", "North Pole Confections", "Open alerts"):
        viewer.get_by_text(value, exact=True).first.wait_for(timeout=15000)
    rows = " ".join(viewer.locator("body").inner_text().split())
    assert "Open alerts 2 Dry storage" in rows and "High humidity 3 Above" in rows, rows
    print("Inspection recorded once. DeepSee shows 2 open alerts and 3 forecast risk days.")
    browser.close()
