"""Opt-in Open-Meteo smoke test for a fresh local snapshot or --live install."""
import argparse
import os
from datetime import date, timedelta

from playwright.sync_api import sync_playwright

parser = argparse.ArgumentParser()
parser.add_argument("--live", action="store_true", help="Expect Open-Meteo to drive the SCO production")
args = parser.parse_args()
base = "http://127.0.0.1:52773/rush/"
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(http_credentials={"username":"superuser", "password":os.getenv("SCO_PASSWORD","SYS")},
                            viewport={"width":375, "height":812})
    api = page.request
    def read(path):
        response = api.get(base+"api/"+path)
        assert response.ok, response.status
        return response.json()

    before = read("humidity_risk")
    issues = read("list_issues")
    assert "live" not in before
    assert api.get(base+"api/humidity_risk?live=maybe").status == 400
    comparison = read("humidity_risk?live=true")
    live = comparison.pop("live")
    assert comparison == before and live["status"] == "ok"
    assert live["source"] == "Open-Meteo" and live["timezone"] == "America/New_York"
    rows = live["forecast"]
    first = date.fromisoformat(rows[0]["day"])
    assert len(rows) == 7
    for i,row in enumerate(rows):
        assert row["day"] == (first+timedelta(days=i)).isoformat()
        assert 0 <= row["humidity"] <= 100
        assert (row["risk"] == "High") == (row["humidity"] > before["threshold"])
    assert live["high_days"] == sum(row["risk"] == "High" for row in rows)
    assert read("list_issues") == issues
    page.goto(base, wait_until="networkidle")
    if args.live:
        assert before["integration"]["source"] == "Open-Meteo"
        assert not before["integration"]["stale"] and before["forecast"] == rows
        assert sum(x["value"] for x in before["high_days"]) == live["high_days"]
        assert len(issues["issues"]) == live["high_days"]
        assert page.locator("#compare").is_hidden()
        assert "Open-Meteo" in page.locator("#credit").inner_text()
    else:
        assert before["integration"]["source"] == "simulated" and len(issues["issues"]) == 3
        assert page.locator("#outlook").is_hidden()
        page.locator("#compare").click()
        page.locator("#liveDays b").first.wait_for()
        assert page.locator("#liveDays b").all_text_contents() == [str(x["humidity"])+"%" for x in rows]
        assert page.locator("#high").inner_text() == "3"
        assert page.locator("#alerts p").count() == 3
        page.locator("#compare").click()
        assert page.locator("#outlook").is_hidden()
        page.route("**/humidity_risk?live=true", lambda route: route.fulfill(json={"live":{"status":"unavailable"}}))
        page.locator("#compare").click()
        page.get_by_text("Live weather unavailable.", exact=False).wait_for()
        assert page.locator("#liveDays b").count() == 0 and page.locator("#days b").count() == 7
    assert page.evaluate("document.body.scrollWidth <= innerWidth")
    print(before["integration"], first, live["high_days"], "high days", len(issues["issues"]), "Issues")
    browser.close()
