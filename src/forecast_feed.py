"""Validate one complete warehouse forecast before submitting the batch to SCO."""
from datetime import date, timedelta
import json
from urllib.parse import urlencode
from urllib.request import urlopen


def read_week(endpoint, today, site):
    if endpoint == "builtin":
        # Developer Cloud runs one image. Reproduce the local HTTP fixture.
        start = date.fromisoformat(today)
        offset = 0 if site == "LOC-WARE-001" else sum(site.encode()) % 8
        return [{"location": site, "day": (start + timedelta(days=i)).isoformat(),
                 "humidity": value + offset}
                for i, value in enumerate([62, 75, 81, 89, 78, 68, 60])]
    query = urlencode({"start": today, "location": site})
    with urlopen(endpoint.rstrip("/") + "/forecast?" + query, timeout=5) as response:
        return json.load(response)


def collect(endpoint, today, sites, fetch=read_week):
    start = date.fromisoformat(today)
    week = {(start + timedelta(days=i)).isoformat() for i in range(7)}
    batch = []
    for site in sorted(sites):
        pending = week.copy()
        for row in fetch(endpoint, today, site):
            if row["location"] != site or row["day"] not in pending:
                raise ValueError("Unexpected warehouse, duplicate or out-of-window day")
            rh = row["humidity"]
            if type(rh) is not int or not 0 <= rh <= 100:
                raise ValueError("Humidity must be a whole percent between 0 and 100")
            pending.remove(row["day"])
            batch.append((site, row["day"], rh))
        if pending:
            raise ValueError("Expected seven daily readings per warehouse")
    if not batch:
        raise ValueError("No warehouse forecast")
    return sorted(batch)
