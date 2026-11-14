"""Opt-in live provider contract check; saves real responses, never fixtures.

Run python scripts/check_providers.py --output artifacts/provider-check.json.
Coordinates default to Delhi city centre, not a user's position.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import alerts
import hydro
import server


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--lat', type=float, default=28.6139)
    p.add_argument('--lon', type=float, default=77.2090)
    p.add_argument('--output', type=Path, default=Path('artifacts/provider-check.json'))
    args = p.parse_args()
    if not -90 <= args.lat <= 90 or not -180 <= args.lon <= 180:
        p.error('Invalid coordinates')
    calls = {'environment': lambda: server.environment(args.lat, args.lon),
             'disposal': lambda: server.disposal(args.lat, args.lon),
             'sources': lambda: server.source_exploration(args.lat, args.lon),
             'satellite': lambda: server.satellite_scenes(args.lat, args.lon),
             'official_alerts': alerts.official_alerts}
    def run(item):
        name, call = item
        try:
            return name, call()
        except Exception as exc:
            return name, {'available': False, 'error_type': type(exc).__name__}
    with ThreadPoolExecutor(max_workers=5) as pool:
        results = dict(pool.map(run, calls.items()))
    if 'lat' in results['environment']:
        results['water'] = hydro.water_report(results['environment'], server.fetch_json)
    record = {'checked_at': datetime.now(timezone.utc).isoformat(),
              'coordinates': [args.lat, args.lon], 'purpose': 'Live connectivity and schema evidence; not model accuracy or environmental impact.',
              'results': results}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(record, indent=2, ensure_ascii=False), encoding='utf-8')
    for name, value in results.items():
        if name == 'environment':
            print(name, {key: value.get(key, {}).get('available') for key in ('weather', 'air', 'river')})
        elif name == 'water':
            print(name, 'forecast:', value['forecast']['available'], 'rainfall comparison:', value['drought']['status'])
        else:
            print(name, 'available:', value.get('available'), 'items:', len(value.get('alerts', value.get('points', value.get('scenes', [])))))
    print('Saved', args.output)


if __name__ == '__main__':
    main()
