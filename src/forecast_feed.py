"""Validate one complete warehouse forecast before submitting the batch to SCO."""
from datetime import date, timedelta
from http.client import HTTPException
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


# The contest has one warehouse, in Harrisburg, Pennsylvania.
ZONE = "America/New_York"
METRIC = "relative_humidity_2m_max"
PROVIDER = "https://api.open-meteo.com/v1/forecast"


def open_meteo(site, coordinates, today, *, opener=urlopen):
    """Validate the complete local week before caching any outdoor forecast."""
    latitude, longitude = map(float, coordinates.split(","))
    if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
        raise ValueError("Invalid warehouse coordinates")
    query = urlencode(dict(latitude=latitude, longitude=longitude, daily=METRIC,
                            timezone=ZONE, forecast_days=7))
    with opener(PROVIDER + "?" + query, timeout=6) as response:
        data = json.load(response)
    if data["timezone"] != ZONE or data["daily_units"][METRIC] != "%":
        raise ValueError("Unexpected timezone or humidity unit")
    daily = data["daily"]
    if len(daily["time"]) != 7 or len(daily[METRIC]) != 7:
        raise ValueError("Expected seven daily maxima")
    readings = [{"location": site, "day": day, "humidity": rh}
                for day, rh in zip(daily["time"], daily[METRIC])]
    return collect(PROVIDER, today, [site], lambda *_: readings)


def live_week(cache, site, coordinates, now, fetch=open_meteo):
    """Caller serializes refreshes. Never serve a failed or previous-day week."""
    from zoneinfo import ZoneInfo
    today = now.astimezone(ZoneInfo(ZONE)).date().isoformat()
    key = [site, coordinates, today]
    if cache and cache.get("key") == key and now.timestamp() < cache["expires"]:
        return cache
    try:
        rows = fetch(site, coordinates, today)
    except (OSError, HTTPException, ValueError, TypeError, KeyError, AttributeError):
        return dict(key=key, expires=now.timestamp()+60, status="unavailable")
    return dict(key=key, expires=now.timestamp()+1800, status="ok", rows=rows,
                fetched=now.strftime("%Y-%m-%dT%H:%M:%SZ"))
