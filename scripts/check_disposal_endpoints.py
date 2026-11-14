"""Opt-in single-request checks of documented public Overpass alternatives.

Uses public Delhi city-centre coordinates, never a user's position. No retries,
authentication, endpoint discovery, or server changes. Saves real response evidence.
"""
from datetime import datetime, timezone
import json
from pathlib import Path
import time
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


ENDPOINTS = [
    ('private_coffee', 'https://overpass.private.coffee/api/interpreter',
     'https://overpass.private.coffee/'),
    ('vk_maps', 'https://maps.mail.ru/osm/tools/overpass/api/interpreter',
     'https://wiki.openstreetmap.org/wiki/Overpass_API#Public_Overpass_API_instances'),
]
QUERY = '[out:json][timeout:8];nwr(around:5000,28.6139,77.2090)[amenity=recycling];out tags center 60;'


def main():
    evidence = {'checked_at': datetime.now(timezone.utc).isoformat(),
                'coordinates': [28.6139, 77.2090], 'query': QUERY,
                'method': 'GET', 'request_timeout_seconds': 20,
                'purpose': 'One-off connectivity evidence, not collection verification.',
                'instance_list': 'https://wiki.openstreetmap.org/wiki/Overpass_API#Public_Overpass_API_instances',
                'results': []}
    for name, endpoint, policy in ENDPOINTS:
        result = {'name': name, 'endpoint': endpoint, 'policy': policy,
                  'requested_at': datetime.now(timezone.utc).isoformat()}
        started = time.monotonic()
        request = Request(endpoint + '?' + urlencode({'data': QUERY}), headers={
            'User-Agent': 'greenSHIFT/0.1 (one-off local connectivity evaluation)',
            'Accept': 'application/json'})
        try:
            with urlopen(request, timeout=20) as response:
                body = response.read(2_000_001)
                result.update(status=response.status, final_url=response.url,
                              headers=dict(response.headers), bytes=len(body))
                if len(body) > 2_000_000:
                    result['error'] = 'Response exceeded 2 MB evidence bound'
                else:
                    result['body'] = body.decode('utf-8', errors='replace')
                    try:
                        data = json.loads(result['body'])
                        result['element_count'] = len(data.get('elements', []))
                        result['osm3s'] = data.get('osm3s')
                        result['remark'] = data.get('remark')
                    except (ValueError, TypeError, AttributeError) as exc:
                        result['parse_error'] = type(exc).__name__
        except HTTPError as exc:
            result.update(status=exc.code, error=str(exc),
                          headers=dict(exc.headers), body=exc.read(10000).decode('utf-8', errors='replace'))
        except (OSError, ValueError) as exc:
            result.update(error_type=type(exc).__name__, error=str(exc))
        result['elapsed_seconds'] = round(time.monotonic() - started, 3)
        result['completed_at'] = datetime.now(timezone.utc).isoformat()
        evidence['results'].append(result)
        print(name, {key: result.get(key) for key in ('status', 'element_count', 'elapsed_seconds', 'error')}, flush=True)
    output = Path('artifacts/disposal-endpoint-check.json')
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(evidence, indent=2), encoding='utf-8')
    print('Saved', output)


if __name__ == '__main__':
    main()
