"""Refresh prices.json (today and tomorrow, 15-minute day-ahead prices) for the Kwartly website.

Run by .github/workflows/prices.yml several times a day. Source: Energy-Charts API
(Fraunhofer ISE), data CC BY 4.0 from Bundesnetzagentur | SMARD.de.
"""
import json
import urllib.request
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

ZONES = {'NL': 'NL', 'BE': 'BE', 'DE': 'DE-LU', 'AT': 'AT'}
TZ = ZoneInfo('Europe/Brussels')  # NL, BE, DE and AT share CET/CEST


def fetch(bzn, start, end):
    url = f'https://api.energy-charts.info/price?bzn={bzn}&start={start}&end={end}'
    req = urllib.request.Request(url, headers={'User-Agent': 'kwartly-website'})
    with urllib.request.urlopen(req, timeout=60) as r:
        d = json.load(r)
    return [(t, p) for t, p in zip(d['unix_seconds'], d['price']) if p is not None]


def main():
    today = datetime.now(TZ).date()
    start, end = today.isoformat(), (today + timedelta(days=2)).isoformat()
    out = {'updated': int(datetime.now(TZ).timestamp()), 'today': start,
           'source': 'Energy-Charts (Fraunhofer ISE) · CC BY 4.0 Bundesnetzagentur | SMARD.de', 'zones': {}}
    for key, bzn in ZONES.items():
        try:
            rows = fetch(bzn, start, end)
        except Exception as e:  # keep the other zones if one request fails
            print(key, 'failed:', e)
            continue
        days = {}
        for t, p in rows:
            day = datetime.fromtimestamp(t, TZ).date().isoformat()
            days.setdefault(day, []).append([t, round(p / 10, 2)])  # EUR/MWh -> ct/kWh
        out['zones'][key] = days
        print(key, {d: len(v) for d, v in days.items()})
    if not out['zones']:
        raise SystemExit('no data')
    with open('prices.json', 'w', encoding='utf8') as f:
        json.dump(out, f, separators=(',', ':'))


if __name__ == '__main__':
    main()
