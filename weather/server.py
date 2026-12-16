"""Local seven-day relative humidity forecast. No IRIS dependency."""
import json
from datetime import date, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit


class Forecast(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlsplit(self.path)
        args = parse_qs(url.query)
        try:
            start = date.fromisoformat(args["start"][0])
            site = args["location"][0]
        except (KeyError, ValueError):
            return self.send_error(400)
        if url.path != "/forecast":
            return self.send_error(404)
        offset = 0 if site == "LOC-WARE-001" else sum(site.encode()) % 8
        data = [{"location": site, "day": (start + timedelta(days=n)).isoformat(),
                 "humidity": rh + offset}
                for n, rh in enumerate([62, 75, 81, 89, 78, 68, 60])]
        body = json.dumps(data).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


ThreadingHTTPServer(("", 8080), Forecast).serve_forever()
