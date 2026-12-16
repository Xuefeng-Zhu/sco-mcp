"""Rank warehouse zones by recent peak humidity, separately from the forecast."""
import csv
from datetime import date, timedelta
from pathlib import Path


def summarize(snapshot, threshold, locations):
    start = snapshot - timedelta(days=21)
    groups = {}
    with Path(__file__).with_name("data").joinpath("warehouse-humidity.csv").open() as stream:
        for row in csv.DictReader(stream):
            day = date.fromisoformat(row["day"])
            site, zone = row["location"], row["zone"]
            if site not in locations or not start <= day < snapshot:
                continue
            values = groups.setdefault((site, zone), {})
            peak = int(row["peak_rh"])
            if day in values or not 0 <= peak <= 100:
                raise ValueError(f"Invalid or duplicate humidity reading for {site}, {zone}, {day}")
            values[day] = peak
    result = []
    for (site, zone), values in groups.items():
        result.append(dict(location=site, zone=zone, first_day=min(values).isoformat(),
                           last_day=max(values).isoformat(), days=len(values),
                           high_days=sum(n > threshold for n in values.values()), peak=max(values.values())))
    return sorted(result, key=lambda item: (-item["high_days"], -item["peak"], item["location"], item["zone"]))
